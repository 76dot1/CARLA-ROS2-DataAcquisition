"""Execute the real environment main body with external OS/ROS APIs doubled."""
import ast
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'scripts/run_m4_scenario_dds_environment.py'

class EnvironmentClockGateTests(unittest.TestCase):
    def run_main(self,clock=True,python='/usr/bin/python3',system=True,packages=True):
        # Extract unchanged main AST only: bypass CLI parsing, not the environment gate.
        tree=ast.parse(SCRIPT.read_text('utf8'))
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main')
        records={};sequence=[]
        def write(path,value):
            records[Path(path).name]=value;sequence.append(Path(path).name)
        supervisor=Mock(side_effect=lambda *a: sequence.append('DDS_SUPERVISOR_DOUBLE') or 0)
        smoke=SimpleNamespace(read=Mock(return_value={'entry_session_id':'m4dds-entry-offline56','test_profile':'C7'}),
            validate_approval=Mock(),write_new=write,_driver=lambda:None,
            phase_test=SimpleNamespace(PROFILE='P5',replay=SimpleNamespace(PROFILE='P163'),
                c7=SimpleNamespace(PROFILE='C7'),supervise=supervisor))
        def external_process(argv,**kwargs):
            if argv[0]=='dpkg-query':return SimpleNamespace(returncode=0 if packages else 1,stdout='packages',stderr='')
            self.assertEqual(argv[0],'/usr/bin/python3')
            return SimpleNamespace(returncode=0 if system else 1,stdout=json.dumps({'status':'PASS' if system else 'FAIL'}),stderr='')
        parent=ModuleType('rosgraph_msgs');parent.__path__=[]
        msg=ModuleType('rosgraph_msgs.msg');msg.Clock=type('Clock',(),{'__module__':'rosgraph_msgs.msg'})
        parent.msg=msg
        real_read=Path.read_text;real_file=Path.is_file
        def read_text(path,*a,**kw):
            return 'ID=ubuntu\nVERSION_ID=22.04' if path.as_posix()=='/etc/os-release' else real_read(path,*a,**kw)
        def is_file(path):
            if path.as_posix()=='/usr/bin/python3':return True
            if path.as_posix()=='/home/WSL_USER/.venvs/m4-scenario-runner-0916/bin/python':return False
            return real_file(path)
        with tempfile.TemporaryDirectory(prefix='r56-env-',dir=ROOT/'results') as tmp:
            out=Path(tmp)
            ns=dict(ROOT=ROOT,OUT=out,APPROVAL=out/'not-an-actual-approval.json',EXPECTED=SCRIPT,
                ARGS=SimpleNamespace(entry_session='m4dds-entry-offline56'),smoke=smoke,
                related_processes=lambda:[],Path=Path,os=os,sys=sys,json=json,datetime=datetime,subprocess=subprocess)
            exec(compile(ast.Module(body=[main],type_ignores=[]),str(SCRIPT),'exec'),ns)
            modules={'rosgraph_msgs':parent if clock else None,'rosgraph_msgs.msg':msg if clock else None}
            with patch.dict(sys.modules,modules),patch.dict(os.environ,{'WSL_DISTRO_NAME':'Ubuntu-22.04'}),\
                 patch.object(sys,'executable',python),patch.object(Path,'read_text',read_text),\
                 patch.object(Path,'is_file',is_file),patch.object(subprocess,'run',side_effect=external_process):
                try:result=ns['main']();error=None
                except Exception as exc:result=None;error=str(exc)
        return records,sequence,supervisor,result,error

    def test_clock_success_records_before_supervisor(self):
        r,seq,s,result,error=self.run_main()
        self.assertIsNone(error);self.assertEqual(result,0);s.assert_called_once()
        self.assertLess(seq.index('environment-actual.json'),seq.index('DDS_SUPERVISOR_DOUBLE'))
        self.assertEqual(r['environment-actual.json']['clock_import'],dict(python='/usr/bin/python3',
            ros_contexts_created=0,dds_participants=0,status='PASS',module='rosgraph_msgs.msg',symbol='Clock'))

    def test_missing_clock_records_and_blocks_supervisor(self):
        r,seq,s,_,error=self.run_main(clock=False)
        self.assertEqual(error,'CLOCK_IMPORT_NOT_VERIFIED_NO_RETRY');s.assert_not_called()
        value=r['environment-actual.json']['clock_import']
        self.assertEqual(value['status'],'FAIL');self.assertIn('ModuleNotFoundError',value['error'])

    def test_wrong_interpreter_blocks_and_records(self):
        r,_,s,_,error=self.run_main(python='/some/venv/bin/python')
        self.assertEqual(error,'CLOCK_IMPORT_NOT_VERIFIED_NO_RETRY');s.assert_not_called()
        self.assertIn('CLOCK_SYSTEM_PYTHON_REQUIRED',r['environment-actual.json']['clock_import']['error'])

    def test_system_probe_failure_still_blocks(self):
        r,_,s,_,error=self.run_main(system=False)
        self.assertEqual(error,'SYSTEM_ROS_PYTHON_NOT_VERIFIED_NO_RETRY');s.assert_not_called()
        self.assertEqual(r['environment-actual.json']['clock_import']['status'],'PASS')

    def test_package_failure_still_blocks(self):
        _,_,s,_,error=self.run_main(packages=False)
        self.assertEqual(error,'PACKAGES_NOT_VERIFIED');s.assert_not_called()

    def test_actual_entry_chain_has_no_resume55_hook(self):
        for name in ['scripts/m4_dds_entry.ps1','scripts/invoke_m4_scenario_dds.ps1',
                     'scripts/m4_scenario_dds_bootstrap.bash','scripts/run_m4_scenario_dds_environment.py']:
            text=(ROOT/name).read_text('utf8')
            for banned in ('BASH_ENV','WSLENV','import_gate.bash','clock_probe.py'):
                self.assertNotIn(banned,text,(name,banned))
        text=SCRIPT.read_text('utf8')
        self.assertNotIn('rclpy.init(',text)
        self.assertNotIn('Context(',text)
        self.assertNotIn('Node(',text)

if __name__=='__main__':unittest.main()

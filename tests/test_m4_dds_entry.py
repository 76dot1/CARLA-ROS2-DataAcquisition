"""Local Windows Bash + Python stub, not WSL/Bash-on-Linux or DDS actual."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-34'
SH=Path(shutil.which('git')).parent.parent/'usr/bin/sh.exe'
EVENTS=[]


def posix(path):
    p=str(Path(path).resolve()).replace('\\','/')
    return '/'+p[0].lower()+p[2:]


class LocalBootstrapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=OUT/('bash-'+str(os.getpid()));cls.base.mkdir()
        cls.project=cls.base/'한글 공백 project';(cls.project/'scripts').mkdir(parents=True)
        cls.output=cls.project/'results'/'offline';cls.output.mkdir(parents=True)
        cls.approval=cls.output/'approval.json';cls.approval.write_text('{}',encoding='utf8')
        cls.script=cls.project/'scripts/run_m4_scenario_dds_environment.py'
        cls.script.write_text('import json,os,sys\nprint(json.dumps(dict(argv=sys.argv,setup=os.environ.get("ENTRY_SETUP_TEST")),ensure_ascii=False))\n',encoding='utf8')
        cls.setup=cls.base/'setup test.bash'
        cls.setup.write_text('set -- changed-by-source\nexport ENTRY_SETUP_TEST=1\n',encoding='utf8')
        cls.bootstrap=ROOT/'scripts/m4_scenario_dds_bootstrap.bash'
        cls.args=['--python',posix(sys.executable),'--script',posix(cls.script),
                  '--project-root',posix(cls.project),'--output',posix(cls.output),
                  '--approval',posix(cls.approval),'--entry-session','m4dds-entry-offline',
                  '--setup',posix(cls.setup),'--mode','approved-smoke']

    def run_entry(self,args):
        env=dict(os.environ,PYTHONIOENCODING='utf-8');env.pop('MSYS2_ARG_CONV_EXCL',None)
        command=[str(SH),'--noprofile','--norc',posix(self.bootstrap),*args]
        p=subprocess.run(command,capture_output=True,encoding='utf8',timeout=10,env=env)
        EVENTS.append(dict(case=self.id(),command=command,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr))
        return p

    def test_actual_local_shell_to_python_with_Hangul_spaces_and_source_argument_mutation(self):
        p=self.run_entry(self.args);self.assertEqual(0,p.returncode,p.stderr)
        value=json.loads(p.stdout);self.assertEqual(self.script.resolve(),Path(value['argv'][0]).resolve())
        self.assertEqual('1',value['setup']);self.assertEqual('m4dds-entry-offline',value['argv'][-1])
        self.assertEqual(['--output','--approval','--entry-session'],value['argv'][1::2])
        self.assertIn('ENTRY_BEFORE_SETUP',p.stderr);self.assertIn('ENTRY_EXEC',p.stderr)

    def test_missing_script_argument(self):
        p=self.run_entry(self.args[:2]+self.args[4:]);self.assertEqual(64,p.returncode)

    def test_directory_target(self):
        a=self.args.copy();a[3]=posix(self.project);p=self.run_entry(a);self.assertEqual(66,p.returncode)

    def test_bad_position_order(self):
        a=self.args.copy();a[:4]=a[2:4]+a[:2];p=self.run_entry(a);self.assertEqual(64,p.returncode)

    def test_extra_position(self):self.assertEqual(64,self.run_entry(self.args+['extra']).returncode)

    def test_executable_missing(self):
        a=self.args.copy();a[1]=posix(self.base/'missing-python.exe');self.assertEqual(66,self.run_entry(a).returncode)

    def test_python_option_cannot_be_script(self):
        a=self.args.copy();a[3]='-B';self.assertEqual(64,self.run_entry(a).returncode)

    def test_wrong_named_target_regular_file(self):
        a=self.args.copy();a[3]=posix(self.setup);self.assertEqual(66,self.run_entry(a).returncode)

    def test_wrong_entry_session(self):
        a=self.args.copy();a[11]='resume33';self.assertEqual(64,self.run_entry(a).returncode)

    def test_wrong_approval_output_relationship(self):
        a=self.args.copy();a[9]=posix(self.script);self.assertEqual(66,self.run_entry(a).returncode)

    def test_consumed_approval_is_rejected(self):
        used=Path(str(self.approval)+'.used.json');used.write_text('OFFLINE FIXTURE',encoding='utf8')
        try:self.assertEqual(73,self.run_entry(self.args).returncode)
        finally:used.unlink()  # Only the known fixture file created in this test.

    def test_old_nested_shell_mechanism_and_direct_bash_difference(self):
        raw=json.loads((OUT/'ps-02/native-legacy-argv.json').read_text(encoding='utf8'))
        # Actual .NET raw remainder; only unavailable binaries/setup replaced by local stubs.
        remainder=raw['raw'].split(' -- ',1)[1]
        noop=self.base/'noop.bash';noop.write_text(':\n',encoding='utf8')
        # Avoid altering quoting or $0/$1 construction. Stub Python records its received argv.
        capture=self.base/'python-argv.bash'
        capture.write_text("printf 'ARGC=%s\\n' \"$#\"; printf 'ARG=<%s>\\n' \"$@\"\n",encoding='utf8')
        modeled=remainder.replace('/bin/bash','/usr/bin/sh').replace('/opt/ros/humble/setup.bash',posix(noop))
        modeled=modeled.replace('/usr/bin/python3',"/usr/bin/sh "+posix(capture))
        env=dict(os.environ);env.pop('MSYS2_ARG_CONV_EXCL',None)
        p=subprocess.run([str(SH),'--noprofile','--norc','-c',modeled],capture_output=True,encoding='utf8',timeout=10,env=env)
        direct=raw['argv'][3:];direct[0]=str(SH)
        direct[4]=direct[4].replace('/opt/ros/humble/setup.bash',posix(noop)).replace('/usr/bin/python3','/usr/bin/sh '+posix(capture))
        q=subprocess.run(direct,capture_output=True,encoding='utf8',timeout=10,env=env)
        EVENTS.append(dict(case='legacy_shell_model_NOT_historical_WSL_trace',modeled_shell=remainder,
            substitutions=dict(shell='/usr/bin/sh',setup=posix(noop),python_recorder=posix(capture)),
            outer_exit=p.returncode,outer_stdout=p.stdout,outer_stderr=p.stderr,
            direct_exit=q.returncode,direct_stdout=q.stdout,direct_stderr=q.stderr))
        self.assertEqual(0,p.returncode,p.stderr);self.assertIn('ARG=<>',p.stdout)
        self.assertEqual(0,q.returncode,q.stderr);self.assertIn('/run_phase2_linux.py>',q.stdout)
        self.assertNotIn('ARG=<>',q.stdout)
        # An empty Python script operand reproduces the directory __main__ failure on Windows too.
        x=subprocess.run([sys.executable,'-X','utf8','-B',''],cwd=self.project,capture_output=True,encoding='utf8',timeout=10)
        EVENTS.append(dict(case='empty_python_target_reproduction',exit_code=x.returncode,stderr=x.stderr))
        self.assertNotEqual(0,x.returncode);self.assertIn("can't find '__main__'",x.stderr)


if __name__=='__main__':unittest.main()

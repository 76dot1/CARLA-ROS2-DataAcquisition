"""One approved environment check + one existing supervisor invocation, no retry."""
import argparse
import re
import datetime
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--approval',type=Path,required=True)
p.add_argument('--entry-session',required=True)
ARGS=p.parse_args()
OUT=ARGS.output.resolve(strict=True)
APPROVAL=ARGS.approval.resolve(strict=True)
EXPECTED=ROOT/'scripts/run_m4_scenario_dds_environment.py'
if (not Path(sys.argv[0]).is_absolute() or Path(sys.argv[0]).resolve()!=EXPECTED or
    not EXPECTED.is_file() or not OUT.is_relative_to(ROOT/'results') or
    APPROVAL!=OUT/'approval.json' or not APPROVAL.is_file() or
    not re.fullmatch(r'm4dds-entry-[a-zA-Z0-9-]+',ARGS.entry_session)):
    raise RuntimeError('LINUX_ENTRY_CONTRACT')
spec=importlib.util.spec_from_file_location('scenario_smoke',ROOT/'scripts/check_m4_scenario_dds.py')
smoke=importlib.util.module_from_spec(spec);spec.loader.exec_module(smoke)


def related_processes():
    # Only relevant Python/ROS command lines; never collect arbitrary environments.
    found=[]
    for d in Path('/proc').iterdir():
        if not d.name.isdigit() or int(d.name)==os.getpid():continue
        try:
            comm=(d/'comm').read_text().strip()
            if not any(x in comm.lower() for x in ('python','ros','dds')):continue
            args=(d/'cmdline').read_bytes().decode(errors='replace').split('\0')
            if not any(x in ' '.join(args).lower() for x in ('scenario_dds','check_m4_dds','ros2','roscore')):continue
            values={}
            for raw in (d/'environ').read_bytes().split(b'\0'):
                key,_,value=raw.partition(b'=')
                if key.decode(errors='replace') in ('ROS_DOMAIN_ID','RMW_IMPLEMENTATION','ROS_LOCALHOST_ONLY'):
                    values[key.decode()]=value.decode(errors='replace')
            found.append(dict(pid=int(d.name),comm=comm,args=args,ros_environment=values,
                              start_ticks=(d/'stat').read_text().split()[21]))
        except (FileNotFoundError,PermissionError):continue
    return found


def main():
    approval=smoke.read(APPROVAL)
    smoke.validate_approval(approval)
    if approval.get('entry_session_id')!=ARGS.entry_session or Path(str(APPROVAL)+'.used.json').exists():
        raise RuntimeError('ENTRY_APPROVAL_BINDING_OR_REUSE')
    cwd=os.getcwd()
    smoke.write_new(OUT/'phase2-entered.json',dict(pid=os.getpid(),utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        distribution=os.environ.get('WSL_DISTRO_NAME'),python=sys.executable,script=str(EXPECTED),argv=sys.argv,entry_session_id=ARGS.entry_session,
        cwd=cwd,expected_cwd=str(ROOT),cwd_matches_root=Path(cwd).resolve()==ROOT))
    if Path(cwd).resolve()!=ROOT:raise RuntimeError('LINUX_WORKING_DIRECTORY_MISMATCH')
    if os.environ.get('WSL_DISTRO_NAME')!='Ubuntu-22.04':raise RuntimeError('DISTRIBUTION_MISMATCH')
    old={k:os.environ.get(k) for k in ('ROS_DOMAIN_ID','RMW_IMPLEMENTATION','ROS_LOCALHOST_ONLY','PYTHONPATH')}
    before=related_processes()
    smoke.write_new(OUT/'related-processes-before.json',before)
    if any(p['ros_environment'].get('ROS_DOMAIN_ID','0')=='142' for p in before):raise RuntimeError('DOMAIN142_IN_USE')
    os.environ.update(ROS_DOMAIN_ID='142',RMW_IMPLEMENTATION='rmw_fastrtps_cpp',ROS_LOCALHOST_ONLY='1',PYTHONDONTWRITEBYTECODE='1')
    os.environ['ROS_LOG_DIR']=str(OUT/'ros-logs')
    os.environ['PYTHONPATH']=str(ROOT/'src')+(os.pathsep+os.environ['PYTHONPATH'] if os.environ.get('PYTHONPATH') else '')
    env=dict(os_release=Path('/etc/os-release').read_text(),process_environment_before=old,
             process_environment_selected={k:os.environ.get(k) for k in old},interpreters={})
    packages=['ros-humble-rclpy','ros-humble-std-msgs','ros-humble-rmw-fastrtps-cpp','ros-humble-fastrtps']
    p=subprocess.run(['dpkg-query','-W','-f=${Package}\t${Version}\n',*packages],capture_output=True,text=True,timeout=10)
    env['packages']=dict(exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr)
    for name,python in [('system','/usr/bin/python3'),('sr_venv','/home/WSL_USER/.venvs/m4-scenario-runner-0916/bin/python')]:
        if not Path(python).is_file():env['interpreters'][name]=dict(status='NOT_FOUND',python=python);continue
        command=[python,'-B',str(ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-33/phase2_probe.py')]
        try:
            p=subprocess.run(command,capture_output=True,text=True,timeout=15)
            env['interpreters'][name]=dict(command=command,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr,
                                          result=json.loads(p.stdout))
        except Exception as exc:env['interpreters'][name]=dict(command=command,status='FAIL',error=repr(exc))
    # Already inside the fixed /usr/bin/python3 entry after Humble setup.
    # Import only: no shell hook, ROS Context/Node, or additional participant.
    env['clock_import']=dict(python=sys.executable,ros_contexts_created=0,dds_participants=0)
    try:
        if sys.executable!='/usr/bin/python3':raise RuntimeError('CLOCK_SYSTEM_PYTHON_REQUIRED')
        from rosgraph_msgs.msg import Clock
        env['clock_import'].update(status='PASS',module=Clock.__module__,symbol=Clock.__name__)
    except Exception as exc:
        env['clock_import'].update(status='FAIL',error=repr(exc))
    smoke.write_new(OUT/'environment-actual.json',env)
    system=env['interpreters']['system']
    if system.get('exit_code')!=0 or system.get('result',{}).get('status')!='PASS':
        raise RuntimeError('SYSTEM_ROS_PYTHON_NOT_VERIFIED_NO_RETRY')
    if env['packages']['exit_code']!=0:raise RuntimeError('PACKAGES_NOT_VERIFIED')
    if env['clock_import']['status']!='PASS':raise RuntimeError('CLOCK_IMPORT_NOT_VERIFIED_NO_RETRY')
    print('ENVIRONMENT_PASS_SMOKE_START',flush=True)
    phase=approval.get('test_profile') in (smoke.phase_test.PROFILE,smoke.phase_test.replay.PROFILE,smoke.phase_test.c7.PROFILE)
    result=(smoke.phase_test.supervise(smoke._driver(),OUT/'batch',APPROVAL) if phase else
        smoke.c_test.batch.supervise(smoke._driver(),OUT/'batch',APPROVAL) if approval.get('test_profile')==smoke.c_test.batch.PROFILE else smoke.supervise(OUT/'actual-01',APPROVAL))
    born=[smoke.read(p) for p in ((OUT/'batch').glob('*/[cp]*-born.json') if phase or approval.get('test_profile')==smoke.c_test.batch.PROFILE else (OUT/'actual-01').glob('[cp]*-born.json'))]
    residual=[v['pid'] for v in born if Path('/proc',str(v['pid'])).exists()]
    smoke.write_new(OUT/'processes-after.json',dict(owned_pids=[v['pid'] for v in born],owned_residual_pids=residual,
                                                  related_processes=related_processes()))
    if residual:result=1
    return result


if __name__=='__main__':
    code=1;error=None
    try:code=main()
    except BaseException as exc:error=dict(error=repr(exc),traceback=traceback.format_exc());print(json.dumps(error),flush=True)
    smoke.write_new(OUT/'phase2-linux-exit.json',dict(exit_code=code,error=error,automatic_retry=0))
    raise SystemExit(code)

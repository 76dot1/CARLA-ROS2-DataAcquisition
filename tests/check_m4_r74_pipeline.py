"""Connected offline rehearsal. No WSL, CARLA, ROS, UAC, or live authority issuance.

Production writers and consumers run against an isolated copied source tree.
Windows process/window/diagnostic ports are replaced only in the PS harness.
Linux bootstrap execution is explicitly NOT_VERIFIED; argv and Python entry run.
"""
import argparse
import importlib.util
import json
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'src'), str(ROOT/'scripts')]
from m4_live3_delivery import (deliver_helpers, write_preparation_metadata,
                              verify_delivery, write_uac_notification)
from autonomy.adapters.scenario_live3_authority import source_paths, sha, write_new
from autonomy.adapters import scenario_runtime

PWSH = Path('C:/Users/WINDOWS_USER/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe')
R73 = ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-73'
RUNS = ('m4sr-live3-12455ac5c84b4f479c706096dad93bb5',
        'm4sr-live3-459060134e8440b1b9df1ec3a20f19f8')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def fixture(parent, index, *, observation_waiver=False):
    root = parent/f'case-{index}'/'project 한글 space'
    root.mkdir(parents=True)
    manifest = {n: sha(ROOT/n) for n in source_paths(ROOT)}
    for n in manifest:
        target = root/n
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/n, target)
    write_new(root/'OFFLINE_ONLY.json', dict(actual_authorization=False,
        fixture=True, native_execution_forbidden=True))
    folder = root/'prepare-attempt-01';folder.mkdir()
    # Deterministic fixture binding, never issued under the real results/m4 root.
    run = 'm4sr-live3-'+f'{7400+index:032x}'
    deliver_helpers(ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-65/actual',
        ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-66/prepare-attempt-01/import-only.bash',
        folder, 'm4sr-live3-e1b742dbb257432698dc14631d196b8f', run)
    a = read(R73/'execution/prepare-attempt-01/approval-pending-diagnostics.json')
    a.update(run_id=run, session_id=run, approval_id=run.replace('m4sr-', 'm4-'),
        source_manifest=manifest, diagnostics_ready=False,
        instruction_sha256=hashlib.sha256(b'R74_OFFLINE_FIXTURE_NOT_ACTUAL_APPROVAL').hexdigest(),
        delivery_manifest_sha256=sha(folder/'delivery-manifest.json'))
    if observation_waiver:
        a.update(observation_ready=False,observation_status='NOT_CONFIRMED',
                 observation_confirmation_waiver=dict(authorized=True,run_id=run,
                     instruction_sha256=a['instruction_sha256']))
    # Existing authority writer, not a substitute JSON serializer.
    write_new(folder/'approval-pending-diagnostics.json',a)
    write_preparation_metadata(folder,manifest)
    verify_delivery(folder)
    write_uac_notification(folder,'OFFLINE FIXTURE ONLY: no UAC request or execution approval')
    return root, folder, a


def validate_python_boundary(root, folder, approval):
    captured = read(root/'runtime-argv.json')
    v = captured['Arguments']
    assert captured['Executable']=='wsl.exe'
    assert v[:6]==['-d','Ubuntu-22.04','--exec','/bin/bash','--noprofile','--norc']
    assert len(v)==23
    assert v[7::2]==['--python','--script','--project-root','--output','--approval','--entry-session','--setup','--mode']
    wsl=lambda p: '/mnt/'+str(p)[0].lower()+str(p)[2:].replace(chr(92),'/')
    assert v[6]==wsl(root/'scripts/m4_scenario_dds_bootstrap.bash')
    assert v[8]=='/home/WSL_USER/.venvs/m4-scenario-runner-0916/bin/python'
    assert v[10]==wsl(root/'scripts/run_m4_scenario.py')
    assert v[12]==wsl(root) and v[14]==wsl(root/'results/m4'/approval['run_id'])
    assert v[16]==wsl(folder/'approval.json') and v[18]==approval['run_id']
    assert v[20:]==['/opt/ros/humble/setup.bash','--mode','approved-live3']
    # Assert the actual bootstrap's exec contract; no claim of Linux execution.
    bash=(root/'scripts/m4_scenario_dds_bootstrap.bash').read_bytes()
    assert b'\r' not in bash and not bash.startswith(b'\xef\xbb\xbf')
    assert b'exec "$entry_python" -u -B "$entry_script" --execute --approval "$entry_approval"' in bash
    assert b'--output "$entry_output" --preparation-receipt "$live3_checks/runtime-dispatch.json"' in bash
    checks=root/'results/m4'/(approval['run_id']+'-checks')
    output=root/'results/m4'/approval['run_id']
    path=checks/'runtime-dispatch.json'
    spec=importlib.util.spec_from_file_location('r74_actual_entry',root/'scripts/run_m4_scenario.py')
    entry=importlib.util.module_from_spec(spec);spec.loader.exec_module(entry)
    entry.ROOT=root
    observed=[]
    def stop_before_resources(r,o,a,**kwargs):
        proof=scenario_runtime.validate_preparation(r,kwargs['preparation_path'],a,kwargs['approval_path'])
        observed.append(proof)
        return dict(status='OFFLINE_STOP_BEFORE_CARLA_ROS_AND_SR',actual=False)
    original_read=Path.read_text
    def proc_identity(path,*args,**kwargs):
        if path.as_posix()=='/proc/self/stat':return ' '.join(['0']*22)
        return original_read(path,*args,**kwargs)
    cwd=Path.cwd()
    try:
        os.chdir(root)
        with patch.object(sys,'argv',[str(root/'scripts/run_m4_scenario.py'),'--execute',
                  '--approval',str(folder/'approval.json'),'--output',str(output),
                  '--preparation-receipt',str(path)]), \
             patch.object(scenario_runtime,'execute',side_effect=stop_before_resources), \
             patch.object(Path,'read_text',proc_identity), patch.dict(os.environ):
            exit_code=entry.main()
    finally:os.chdir(cwd)
    assert exit_code==1 and len(observed)==1
    assert type(observed[0]['rpc_preparation_world_id']) is int
    assert 'carla' not in sys.modules and 'rclpy' not in sys.modules
    return dict(status='PASS',world_id=observed[0]['rpc_preparation_world_id'],
        python_entry='REAL_ARGPARSE_APPROVAL_VALIDATE_PREPARATION',native_linux_exec='NOT_VERIFIED',
        runtime_resources='NOT_RUN',expected_entry_exit=1)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--observation-waiver',action='store_true',help='Offline fixture only, never claims user observation')
    args=parser.parse_args();out=args.output.resolve();out.mkdir(exist_ok=False)
    source_dir=out/'test-sources';source_dir.mkdir()
    for name in ('check_m4_r74_pipeline.py','check_m4_r74_pipeline.ps1'):
        shutil.copyfile(ROOT/'tests'/name,source_dir/name)
    write_new(out/'test-source-manifest.json',{p.name:sha(p) for p in source_dir.iterdir()})
    results=[]
    for index,saved in enumerate(RUNS,1):
        root,folder,a=fixture(out,index,observation_waiver=args.observation_waiver)
        argv=[str(PWSH),'-NoProfile','-File',str(ROOT/'tests/check_m4_r74_pipeline.ps1'),
            '-FixtureRoot',str(root),'-SavedRun',saved]
        write_new(root/'harness-invocation.json',dict(argv=argv,python=sys.executable,python_version=sys.version,
            cwd=str(Path.cwd()),started_utc=datetime.now(timezone.utc).isoformat()))
        result=subprocess.run(argv,capture_output=True,encoding='utf-8',timeout=60)
        write_new(root/'harness-exit.json',dict(code=result.returncode,ended_utc=datetime.now(timezone.utc).isoformat()))
        (root/'harness.stdout.log').write_text(result.stdout,encoding='utf-8')
        (root/'harness.stderr.log').write_text(result.stderr,encoding='utf-8')
        row=dict(saved_run=saved,ps_exit=result.returncode,status='FAIL')
        try:
            assert result.returncode==0,result.stderr
            row['python']=validate_python_boundary(root,folder,a);row['status']='PASS'
        except Exception as exc:row['error']=str(exc)
        results.append(row)
        if row['status']!='PASS':break
    write_new(out/'summary.json',dict(scope='CONNECTED_OFFLINE_DELIVERY_REHEARSAL',cases=results,
        actual_cycles=0,WSL=0,UAC=0,CARLA=0,ROS=0,pass_count=sum(r['status']=='PASS' for r in results),
        native_linux_environment='NOT_VERIFIED',actual_authority_issued=False,
        observation_waiver_fixture=args.observation_waiver))
    print(json.dumps(results,ensure_ascii=False))
    return 0 if len(results)==2 and all(r['status']=='PASS' for r in results) else 1


if __name__=='__main__':raise SystemExit(main())

"""Offline collection/execution attestations. No CARLA imports or calls."""
from pathlib import Path
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone, timedelta

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).parent
stage=sys.argv[1]
modules={'new':['test_m3_detector_scheduler'], 'new-final':['test_m3_detector_scheduler'],
         'related':['test_m3_rfdetr','test_m3_vehicle_detection','test_m3_radar_startup','test_m3_radar_geometry','test_m3_b2b_recovery',
                    'test_m3_front_bringup','test_m3_shadow_ingress','test_m3_shadow_collector',
                    'test_m3_world','test_final_capture','test_m2_coordinates','test_m2_localization','test_m2_shadow'],
         'windows':['all'], 'wsl':['all']}[stage]
with (OUT/(stage+'-environment.json')).open('x',encoding='utf-8') as f:
    json.dump(dict(at=datetime.now(timezone(timedelta(hours=9))).isoformat(),python=sys.version,
        executable=sys.executable,os_release=Path('/etc/os-release').read_text() if stage=='wsl' else None),f,indent=2)
env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1'
env['PYTHONPATH']=os.pathsep.join((str(ROOT/'src'),str(ROOT/'tests')))
records=[]
for module in modules:
    loader="unittest.defaultTestLoader.discover('tests')" if module=='all' else f"unittest.defaultTestLoader.loadTestsFromName('{module}')"
    code="import unittest,sys; s="+loader+"; print('COLLECTED='+str(s.countTestCases()),flush=True); r=unittest.TextTestRunner(verbosity=2).run(s); sys.exit(0 if r.wasSuccessful() else 1)"
    p=subprocess.run([sys.executable,'-c',code],cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    name=stage+'-tests.log' if module=='all' else stage+'-'+module+'.log'
    with (OUT/name).open('xb') as f:f.write(p.stdout)
    text=p.stdout.decode('utf-8',errors='replace')
    collection=re.search(r'COLLECTED=(\d+)',text);run=re.search(r'Ran (\d+) tests? in ([\d.]+)s',text)
    record=dict(module=module,collected=int(collection[1]) if collection else None,
                executed=int(run[1]) if run else None,seconds=float(run[2]) if run else None,exit_code=p.returncode,log=name)
    records.append(record);print(json.dumps(record),flush=True)
    if p.returncode or not run or record['collected']!=record['executed']:
        print(text[-9000:]);break
with (OUT/(stage+'-tests.json')).open('x',encoding='utf-8') as f:json.dump(records,f,indent=2)
sys.exit(0 if all(r['exit_code']==0 and r['collected']==r['executed'] for r in records) and len(records)==len(modules) else 1)

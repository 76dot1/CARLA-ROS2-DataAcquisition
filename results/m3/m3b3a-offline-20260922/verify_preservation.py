"""Final read-only preservation check. Writes this run's new attestation only."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path

out=Path(__file__).resolve().parent
root=out.parents[2]
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=root).decode('utf-8').strip()
before=read(out/'before.json')
checks={}
for name in ('unrelated','original_source'):
    entries=before[name]
    checks[name]=dict(count=len(entries),mismatch=[p for p,s in entries.items() if digest(root/p)!=s.lower()])
previous=read(root/'results/m3/m3b2d-offline-20260922/verification.json')['source']
checks['b2d_tested_source_fixture']=dict(count=len(previous),mismatch=[e['path'] for e in previous if digest(root/e['path'])!=e['sha256'].lower()])
for name,directory,manifest in (
    ('first_blocked','m3b2b-20260922-front-empty-01','m3b2b-20260922-audit/run-original-manifest.json'),
    ('diagnostic_blocked','m3b2b-20260922-front-empty-diagnostic-02','m3b2b-diagnostic-rerun-20260922-audit/run-manifest.json'),
    ('actual_success','m3b2b-20260922-front-empty-geometry-03','m3b2b-geometry-rerun-20260922-audit/run-manifest.json'),
):
    entries=read(root/'results/m3'/manifest);bad=[]
    for e in entries:
        p=root/'results/m3'/directory/e['path']
        if not p.is_file() or p.stat().st_size!=e['bytes'] or digest(p)!=e['sha256'].lower():bad.append(e['path'])
    checks[name]=dict(count=len(entries),mismatch=bad)
assert not any(c['mismatch'] for c in checks.values()),checks
assert not git('diff','--cached','--name-only')
assert git('rev-parse','HEAD')==before['head']
files=['src/autonomy/m3_vehicle_detection.py','tests/test_m3_vehicle_detection.py']
results={s:read(out/(s+'-tests.json')) for s in ('new','related','windows','wsl')}
assert all(r['exit_code']==0 and r['collected']==r['executed'] for records in results.values() for r in records)
assert results['windows'][0]['executed']==results['wsl'][0]['executed']==748
parsed=[p.name for p in out.glob('*.json') if read(p) is not None]
record=dict(at=datetime.now(timezone(timedelta(hours=9))).isoformat(),
    status='M3-B3A Front RGB vehicle-candidate detection interface offline foundation PASS',
    actual_vehicle_detector='NOT_IMPLEMENTED / NOT_RUN',actual_carla_runs=0,actual_api_calls=0,
    actual_model_inference=0,checks=checks,tests=results,json_parsed=parsed,
    source=[dict(path=p,sha256=digest(root/p)) for p in files],
    logs=[dict(path=p.name,sha256=digest(p)) for p in out.glob('*.log')],
    saved_image_check=read(out/'saved-image-check.json'),
    git=dict(head=git('rev-parse','HEAD'),remote_tracking_main=git('rev-parse','refs/remotes/origin/main'),
             branch=git('branch','--show-current'),staged=[]))
with (out/'verification.json').open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2)
assert read(out/'verification.json')==record
print(json.dumps(checks,ensure_ascii=False,indent=2))

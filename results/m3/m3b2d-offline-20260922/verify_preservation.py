"""Read-only evidence/source audit; writes only this task's new attestation."""
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

out = Path(__file__).resolve().parent
root = out.parents[2]
def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))
def digest(path):
    return hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()
def git(*args):
    return subprocess.check_output(['git', *args], cwd=root).decode('utf-8').strip()
before = read(out / 'before.json')
checks = {}
for name in ('unrelated', 'original_source'):
    entries = before[name]
    bad = [p for p, sha in entries.items() if digest(root / p) != sha.lower()]
    checks[name] = dict(count=len(entries), mismatch=bad)
previous = read(root / 'results/m3/m3b2bv-offline-20260922/verification.json')['files']
checks['previous_654_tested_source'] = dict(count=len(previous), mismatch=[e['path'] for e in previous if digest(root / e['path']) != e['sha256'].lower()])
for name, directory, manifest in (
    ('first_blocked', 'm3b2b-20260922-front-empty-01', 'm3b2b-20260922-audit/run-original-manifest.json'),
    ('diagnostic_blocked', 'm3b2b-20260922-front-empty-diagnostic-02', 'm3b2b-diagnostic-rerun-20260922-audit/run-manifest.json'),
    ('actual_success', 'm3b2b-20260922-front-empty-geometry-03', 'm3b2b-geometry-rerun-20260922-audit/run-manifest.json'),
):
    entries = read(root / 'results/m3' / manifest)
    bad = []
    for e in entries:
        p = root / 'results/m3' / directory / e['path']
        if not p.is_file() or p.stat().st_size != e['bytes'] or digest(p) != e['sha256'].lower():
            bad.append(e['path'])
    checks[name] = dict(count=len(entries), mismatch=bad)
files = ['src/autonomy/m3_radar_startup.py', 'tests/test_m3_radar_startup.py', 'tests/fixtures/m3_b2b_startup_radar.json']
parsed = [p.name for p in out.glob('*.json') if read(p) is not None]
result = dict(at=datetime.now(timezone(timedelta(hours=9))).isoformat(),
              status='M3-B2D Radar startup velocity validity offline foundation PASS',
              checks=checks, source=[dict(path=p,sha256=digest(root/p)) for p in files],
              parsed_json=parsed, windows=read(out/'windows-tests.json'),
              wsl=read(out/'wsl-tests.json'), related=read(out/'related-tests.json'),
              replay=read(out/'replay-summary.json'),
              windows_python_verified_after_tests=sys.version,
              actual_carla_runs=0, actual_api_calls=0,
              git=dict(head=git('rev-parse','HEAD'), branch=git('branch','--show-current'),
                       staged=git('diff','--cached','--name-only')))
assert not any(c['mismatch'] for c in checks.values()), checks
assert result['git']['staged'] == ''
with (out/'verification.json').open('x',encoding='utf-8') as f:
    json.dump(result,f,ensure_ascii=False,indent=2)
assert read(out/'verification.json') == result
print(json.dumps(checks,ensure_ascii=False,indent=2))

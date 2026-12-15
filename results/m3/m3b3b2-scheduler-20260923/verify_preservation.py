"""Read-only repository/evidence checks; writes only this stage's new audit JSON."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import json
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).parent
def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def git(*args):
    p = subprocess.run(['git', *args], cwd=ROOT, capture_output=True)
    if p.returncode:
        raise RuntimeError((args, p.returncode, p.stderr.decode(errors='replace')))
    return p.stdout.decode('utf-8').strip()
before = read(OUT/'before.json')
checks = {}
for category in ('source', 'unrelated'):
    entries = before[category]
    mismatches = [name for name, digest in entries.items() if sha(ROOT/name).lower() != digest.lower()]
    checks[category] = dict(count=len(entries), mismatches=mismatches)
    assert not mismatches, (category, mismatches)
manifests = [
    ('m3b2b-20260922-audit/run-original-manifest.json', 'm3b2b-20260922-front-empty-01'),
    ('m3b2b-diagnostic-rerun-20260922-audit/run-manifest.json', 'm3b2b-20260922-front-empty-diagnostic-02'),
    ('m3b2b-geometry-rerun-20260922-audit/run-manifest.json', 'm3b2b-20260922-front-empty-geometry-03')]
checks['evidence'] = []
for manifest, directory in manifests:
    entries = read(ROOT/'results/m3'/manifest)
    for row in entries:
        path = ROOT/'results/m3'/directory/row['path']
        assert path.stat().st_size == row['bytes'], str(path)
        assert sha(path).lower() == row['sha256'].lower(), str(path)
    checks['evidence'].append(dict(manifest=manifest, count=len(entries), unchanged=True))
checks['tests'] = {}
for stage, expected in [('new-final', 41), ('related', 446), ('windows', 811), ('wsl', 811)]:
    rows = read(OUT/(stage+'-tests.json'))
    assert sum(r['collected'] for r in rows) == expected
    assert sum(r['executed'] for r in rows) == expected
    assert all(r['exit_code'] == 0 for r in rows)
    checks['tests'][stage] = dict(collected=expected, executed=expected, exit_code=0)
files = ['src/autonomy/m3_detector_scheduler.py', 'tests/test_m3_detector_scheduler.py',
         'docs/M3_B3B2_DETECTOR_SCHEDULER_OFFLINE_2026-09-23.md',
         'STATUS.md', 'NEXT_ACTIONS.md', 'docs/DECISIONS.md', 'docs/DEVELOPMENT_LOG.md']
checks['current_files'] = {name:sha(ROOT/name) for name in files}
report = ROOT/files[2]
links = re.findall(r'\]\(([^)]+)\)', report.read_text(encoding='utf-8'))
checks['report_links'] = links
assert all((report.parent/link).exists() for link in links if not link.startswith(('http:', 'https:', '#')))
checks['git'] = dict(branch=git('branch','--show-current'), head=git('rev-parse','HEAD'),
    remote_tracking_main=git('rev-parse','origin/main'), staged=git('diff','--cached','--name-only').splitlines(),
    modified=git('diff','--name-only').splitlines(), untracked=git('ls-files','--others','--exclude-standard').splitlines())
assert checks['git']['head'] == before['head'] == checks['git']['remote_tracking_main']
assert checks['git']['branch'] == 'main' and not checks['git']['staged']
checks['git']['operation_markers'] = [name for name in ('index.lock','MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-merge','rebase-apply') if (ROOT/'.git'/name).exists()]
assert not checks['git']['operation_markers']
git('diff','--check','--',*files)
checks['diff_check'] = 'PASS'
checks['actual_carla_or_model_inference_this_stage'] = 'NOT_RUN'
checks['at_kst'] = datetime.now(timezone(timedelta(hours=9))).isoformat()
with (OUT/'final-preservation.json').open('x',encoding='utf-8') as f:
    json.dump(checks, f, indent=2, ensure_ascii=False)
assert read(OUT/'final-preservation.json') == checks
print(json.dumps({k:checks[k] for k in ('source','unrelated','evidence','tests','diff_check','at_kst')},ensure_ascii=False,indent=2))
print('modified=',len(checks['git']['modified']),'untracked=',len(checks['git']['untracked']),'staged=',len(checks['git']['staged']))

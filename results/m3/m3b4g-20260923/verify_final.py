import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];out=Path(__file__).parent
run=ROOT/'results/m3/m3b4g-20260923-sensor-only-lead-01'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
manifest=read(out/'run-original-manifest.json')
changed=[r['path'] for r in manifest if hashlib.sha256((run/r['path']).read_bytes()).hexdigest()!=r['sha256']]
json_count=0;lines=0
for p in run.rglob('*'):
    if p.suffix=='.json':read(p);json_count+=1
    if p.suffix=='.jsonl':
        for line in p.read_text().splitlines():json.loads(line);lines+=1
source=read(out/'source-before-run.json')
source_changed=[p for p,h in source.items() if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
before=read(out/'before.json')
allowed={'STATUS.md','NEXT_ACTIONS.md','docs/DECISIONS.md','docs/DEVELOPMENT_LOG.md','scripts/run_m3_detector_shadow.py','src/autonomy/adapters/m3_detector_adapter.py'}
unrelated=[p for p,h in before['protected'].items() if p not in allowed and hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
checked=sum(p not in allowed for p in before['protected'])
r=dict(original_run_files=len(manifest),run_changed=changed,json_parse_files=json_count,jsonl_parse_lines=lines,
    source_files=len(source),source_changed=source_changed,unrelated_checked=checked,unrelated_changed=unrelated,
    passed=not changed and not source_changed and not unrelated)
(out/'final-integrity.json').write_text(json.dumps(r,indent=2))
print(json.dumps(r))

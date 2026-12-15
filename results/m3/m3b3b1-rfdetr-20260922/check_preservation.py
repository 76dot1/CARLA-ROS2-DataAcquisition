from pathlib import Path
import hashlib,json,subprocess
from datetime import datetime,timezone,timedelta
O=Path('results/m3/m3b3b1-rfdetr-20260922')
b=json.loads((O/'before.json').read_text());r=json.loads((O/'benchmark-result.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
v=dict(at=datetime.now(timezone(timedelta(hours=9))).isoformat())
for group in ('source','unrelated'):
 differences=[p for p,h in b[group].items() if not Path(p).is_file() or sha(Path(p))!=h]
 v[group]=dict(count=len(b[group]),unchanged=not differences,differences=differences)
 assert not differences
v['evidence']=[]
for m,d in [
 ('m3b2b-20260922-audit/run-original-manifest.json','m3b2b-20260922-front-empty-01'),
 ('m3b2b-diagnostic-rerun-20260922-audit/run-manifest.json','m3b2b-20260922-front-empty-diagnostic-02'),
 ('m3b2b-geometry-rerun-20260922-audit/run-manifest.json','m3b2b-20260922-front-empty-geometry-03')]:
 manifest=Path('results/m3')/m;root=Path('results/m3')/d;rows=json.loads(manifest.read_text())
 differences=[]
 for row in rows:
  p=root/row['path'].replace(chr(92),'/')
  if not p.exists() or p.stat().st_size!=row['bytes'] or sha(p)!=row['sha256']:differences.append(row['path'])
 v['evidence'].append(dict(root=str(root),count=len(rows),unchanged=not differences,differences=differences))
 assert not differences,differences
v['new_source_hashes']={p:sha(Path(p)) for p in ('src/autonomy/m3_rfdetr.py','tests/test_m3_rfdetr.py','scripts/benchmark_m3_rfdetr.py')}
v['regression']={}
for stage in ('new','related','windows','wsl'):
 rows=json.loads((O/(stage+'-tests.json')).read_text())
 assert all(x['exit_code']==0 and x['collected']==x['executed'] for x in rows)
 v['regression'][stage]=dict(collected=sum(x['collected'] for x in rows),executed=sum(x['executed'] for x in rows),exit_code=0)
v['staged']=subprocess.check_output(['git','diff','--cached','--name-only'],text=True).splitlines()
assert not v['staged']
v['head']=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
v['tracking_main']=subprocess.check_output(['git','rev-parse','origin/main'],text=True).strip()
v['existing_project_environment_unchanged']=json.loads((O/'environment-after.json').read_text())['existing_project_freeze_unchanged']
v['actual_carla_runs']=0
with (O/'preservation-and-regression.json').open('x') as f:json.dump(v,f,indent=2)
print(json.dumps(v))

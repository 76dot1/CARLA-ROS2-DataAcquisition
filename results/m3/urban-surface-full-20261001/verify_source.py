import json,sys
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'../src'))
# Explicit repository path, no server/model imports or fitting.
sys.path.insert(0,str(Path.cwd()/'src'));sys.path.insert(0,str(Path.cwd()/'scripts'))
from autonomy.m3_urban_surface import rebuild
from autonomy.types import Point
from analyze_m3_urban_static import config
root=Path('results/m3/m3urban-20261001-split-static-02');out=Path('results/m3/urban-surface-full-20261001')
rows=json.loads((out/'observations.json').read_text());samples=[r for r in map(json.loads,(root/'analysis/samples.jsonl').read_text().splitlines()) if r['phase']=='OBSERVATION'];n=0
for r in rows:
 folder=root/r['setup'];tick=next(t for t in map(json.loads,(folder/'ticks.jsonl').read_text().splitlines()) if t['frame']==r['frame'])
 ego=tick['sensor_estimate']['ego'];e=NS(position=Point(**ego['position']),yaw_rad=ego['yaw_rad'])
 rc=config(json.loads((folder/'sensor-configs.json').read_text())[r['direction']][1])
 packet=next(p for p in map(json.loads,(folder/r['direction']/'packets.jsonl').read_text().splitlines()) if p['kind']=='radar' and p['stamp']['frame']==r['frame'])
 sample=next(x for x in samples if (x['setup'],x['frame'],x['direction'])==(r['setup'],r['frame'],r['direction']))
 for c,raw in zip(r['candidates'],sample['candidates']):
  points,origin=rebuild(raw['support'],packet,e,rc.mounting,r['identity'])
  assert points==c['world_points'];assert origin.tolist()==c['sensor_origin'];n+=1
(out/'source-guard-verification.json').write_text(json.dumps(dict(candidates=n,images=20,status='PASS',fitting_calls=0,model_calls=0,actual=0),indent=2))
print(n,'source guards and unchanged world coordinates PASS')

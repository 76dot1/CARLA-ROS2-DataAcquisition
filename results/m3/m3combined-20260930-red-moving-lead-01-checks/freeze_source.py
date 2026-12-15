import hashlib,json,subprocess
from pathlib import Path
folder=Path(__file__).parent
old=json.loads(Path('results/m3/combined-red-offline-20260930/source-manifest.json').read_text())
for p in ('config/m3_combined_red_scenario.json','config/m3_combined_red_perception_route.json','scripts/prepare_m3_combined_red.py'):
 assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==old[p],p
cfg=json.loads(Path('results/m3/m3combined-20260930-lead-signal-02/front/config.json').read_text())
expected=sorted((x,y,z) for x in (-2.452479839324951,2.439901828765869) for y in (-.9183481335639954,.9183651804924011) for z in (.0037063956260681152,1.4939839839935303))
assert sorted(map(tuple,cfg['bounding_box_corners']))==expected
manifest={str(p).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for root in ('src','scripts','config') for p in Path(root).rglob('*') if p.suffix in ('.py','.ps1','.json')}
(folder/'source-manifest.json').write_text(json.dumps(manifest,indent=2))
status=subprocess.check_output(['git','status','--porcelain=v1','-uall'],text=True)
paths=[line[3:] for line in status.splitlines() if Path(line[3:]).is_file()]
(folder/'working-tree-before.json').write_text(json.dumps({p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths},indent=2))
(folder/'evaluation-policy.json').write_text(json.dumps(dict(
 deceleration='>=3 consecutive strict signal-dominant approach samples, >=0.10s; actual lead route speed >0.05 and forward displacement >0.005m; ego sensor/GT and target decrease. No 1s decel gate.',
 stop='sensor/GT ego <=0.2 m/s continuously >=1s; normal only; lead termination hold after RED+16s planned brake only',
 phase_clock='GREEN2 consume to RED consume [12.5,13.25]; source and monotonic distinct',
 evidence='periodic full capacity13->10; event4->7; same total bytes; actual next consumed image explicitly distinct from trigger frame, same-frame association only',
 body='exact local corners from original successful MKZ config; all actual corners road15/lane1/nonjunction and margins; mismatch abort',
 actual_budget=1,renderer='Default, RHI RECORD_ONLY',config_unchanged=True),indent=2))
print('source files',len(manifest),'config/geometry unchanged, body exact match')

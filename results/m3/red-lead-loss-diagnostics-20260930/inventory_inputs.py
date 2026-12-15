import json,hashlib
from pathlib import Path
root=Path('results/m3/m3combined-20260930-red-moving-lead-01');out=Path(__file__).parent
def lines(name):return [json.loads(x) for x in (root/name).read_text().splitlines()]
packets=lines('front/packets.jsonl');poses={r['frame']:r['ego'] for r in lines('signal-ticks.jsonl')}
leads={r['camera_frame']:r for r in json.loads((root/'sensor-lead-observations.json').read_text())}
events=json.loads((root/'association-events.json').read_text())
images={}
for p in root.rglob('inventory.jsonl'):
 for row in [json.loads(x) for x in p.read_text().splitlines()]:images.setdefault(row['frame'],[]).append(str(p.parent/row['file']))
rows=[]
for frame in (10413,10415,10417,10419):
 radar=[r for r in packets if r['kind']=='radar' and r['stamp']['frame']==frame]
 row=dict(frame=frame,full_rgb=images.get(frame,'NOT_SAVED'),detector_original_candidates='NOT_SAVED',
  radar_detections=len(radar[0]['detections']) if radar else 'NOT_SAVED',radar_source='front/packets.jsonl',
  sensor_ego='signal-ticks.jsonl' if frame in poses else 'NOT_SAVED',
  association='NOT_SAVED' if not any(r['camera_frame']==frame for r in events) else 'association-events.json',
  selector_result=leads.get(frame,'NOT_SAVED'),
  config='scenario.json + front/config.json + execution source/config manifest',
  runtime_selector_route_hash='NOT_SAVED; source chain + frozen perception file available',replay='INCOMPLETE_INPUTS_NO_REPLAY')
 rows.append(row)
manifest=json.loads(Path('results/m3/m3combined-20260930-red-moving-lead-01-checks/source-manifest.json').read_text())
config_hashes={p:h for p,h in manifest.items() if p.startswith('config/') and ('combined' in p or 'signal' in p)}
r=dict(frames=rows,config_hashes=config_hashes,run_inventory_files=len([p for p in root.rglob('*') if p.is_file()]),
 raw_bytes=sum(p.stat().st_size for p in root.rglob('*') if p.is_file()),
 scope='All run JSON/JSONL and image inventories inspected; no retained raw detector-output file. Crops/other frame images cannot substitute. No inference or actual.')
(out/'input-availability.json').write_text(json.dumps(r,indent=2))
print(json.dumps([{k:v for k,v in r.items() if k!='selector_result'} for r in rows],indent=2))

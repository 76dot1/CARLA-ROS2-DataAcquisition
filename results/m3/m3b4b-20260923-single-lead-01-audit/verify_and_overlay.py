from pathlib import Path
import json,hashlib,math,datetime,subprocess
from PIL import Image,ImageDraw
root=Path.cwd();run=Path('results/m3/m3b4b-20260923-single-lead-01');out=Path('results/m3/m3b4b-20260923-single-lead-01-audit')
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));rows=lambda p:[json.loads(s) for s in p.read_text().splitlines()]
assoc=rows(run/'radar-camera-association.jsonl');raw={r['stamp']['frame']:r for r in rows(run/'front/packets.jsonl') if r['kind']=='radar'}
for a in assoc:
 p=raw[a['radar_frame']];assert len(p['detections'])==len(a['points'])
 assert p['stamp']['timestamp_s']==a['camera_timestamp_s']==a['radar_timestamp_s']
 for point,original in zip(a['points'],p['detections']):
  assert point['raw']==original
  d=original['depth_m'];az=original['azimuth_rad'];alt=original['altitude_rad']
  xyz=(d*math.cos(alt)*math.cos(az),d*math.cos(alt)*math.sin(az),d*math.sin(alt))
  cam=(xyz[0]+2.5399018287658692-1.5,xyz[1],xyz[2]+.8-2.)
  u,v=640+640*cam[1]/cam[0],360-640*cam[2]/cam[0]
  assert all(math.isclose(x,y,rel_tol=0,abs_tol=1e-9) for x,y in zip((u,v),point['pixel_uv']))
  inside=[c['raw_detection_index'] for c in a['candidates'] if c['bbox_xyxy_px'][0]<=u<=c['bbox_xyxy_px'][2] and c['bbox_xyxy_px'][1]<=v<=c['bbox_xyxy_px'][3]]
  assert inside==point['candidate_indices']
# Clean overlay at second PRESELECTED overlay frame; this frame also has immutable BGRA.
frame=load(run/'overlays/inventory.json')[1]['frame'];a=next(a for a in assoc if a['camera_frame']==frame)
d=next(d for d in rows(run/'detections.jsonl') if d['camera_frame']==frame)
im=Image.frombytes('RGBA',(1280,720),(run/f'front/images/{frame:08d}.bgra').read_bytes(),'raw','BGRA').convert('RGB');draw=ImageDraw.Draw(im)
for c in a['candidates']:draw.rectangle(c['bbox_xyxy_px'],outline='orange',width=1)
for p in a['points']:
 u,v=p['pixel_uv'];color={'UNIQUE':'lime','AMBIGUOUS':'magenta','UNMATCHED':'gray'}[p['status']]
 draw.ellipse((u-2,v-2,u+2,v+2),fill=color)
draw.rectangle(d['gt']['bbox'],outline='cyan',width=2)
draw.rectangle((0,0,1280,53),fill='black');draw.text((10,8),f'Actual frame {frame}: orange candidate >=0.10; cyan GT (evaluation only)',fill='white')
draw.text((10,30),'Radar: lime UNIQUE / magenta AMBIGUOUS / gray UNMATCHED. No bbox expansion.',fill='white')
im.save(out/'association-overlays/representative-clean.png')
crop=im.crop((540,325,740,465)).resize((1000,700),Image.Resampling.NEAREST);draw=ImageDraw.Draw(crop)
draw.rectangle((0,0,1000,28),fill='black');draw.text((8,8),f'5x pixels, actual frame {frame}: cyan GT / orange candidates / magenta ambiguous Radar',fill='white')
crop.save(out/'association-overlays/representative-detail.png')
manifest=load(out/'run-original-manifest.json');hashof=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert all(hashof(run/r['path'])==r['sha256'] for r in manifest)
old=load(Path('results/m3/m3b3b4-20260923-single-lead-01-audit/run-original-manifest.json'))
assert all(hashof(Path('results/m3/m3b3b4-20260923-single-lead-01')/r['path'])==r['sha256'] for r in old)
unt=load(Path('results/m3/m3b3b2-scheduler-20260923/before.json'))['unrelated'];assert all(hashof(p)==h for p,h in unt.items())
v=load(Path('results/m3/m3b4a-minimal-association-20260923/validation.json'));assert all(hashof(p)==h for p,h in v['source_hashes'].items())
all_overlay=[dict(path=p.relative_to(out).as_posix(),bytes=p.stat().st_size,sha256=hashof(p)) for p in (out/'association-overlays').glob('*.png')]
(out/'all-overlay-hashes.json').write_text(json.dumps(all_overlay,indent=2))
total=sum(p.stat().st_size for folder in (run,out,Path('results/m3/m3b4b-20260923-single-lead-01-server')) for p in folder.rglob('*') if p.is_file());assert total<209715200
r=dict(at=datetime.datetime.now().astimezone().isoformat(),same_frame_frames=len(assoc),raw_tuple_projection_bbox_audit_points=sum(len(a['points']) for a in assoc),passed=True,projection_abs_tolerance_px=1e-9,original_run_hashes_unchanged=len(manifest),historical_b3b4_hashes_unchanged=len(old),unrelated_hashes_unchanged=len(unt),tested_source_hashes_unchanged=True,total_evidence_bytes_at_audit=total,budget_bytes=209715200,actual_runs=1,representative_frame=frame)
(out/'integrity.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))

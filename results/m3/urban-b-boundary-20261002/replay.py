"""One saved-timeline structural replay; never invent unavailable RGB."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,'src')
from autonomy.m3_urban_ego import UrbanEgoControl,cache_signal,route_from,project_static
from autonomy.m3_signal_control import SignalSample
from autonomy.controller import Controller
from autonomy.types import Point,Stamp,Source,Signal,TrafficSignalObservation,EgoState
from autonomy.sensor_contract import SimulationClock
base=Path('results/m3/m3urban-20261002-ego-only-01');out=Path('results/m3/urban-b-boundary-20261002')
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
lines=lambda p:[json.loads(l) for l in p.read_text(encoding='utf-8-sig').splitlines()]
rows=lines(base/'control.jsonl');poses={r['frame']:r for r in lines(base/'signal-ticks.jsonl')};signals=lines(base/'signal-frames.jsonl')
result=read(base/'result.json');ticks=read(base/'tick-requests.json');assessment=read(Path(str(base)+'-checks/assessment.json'))
manifest=read(Path(str(base)+'-checks/source-manifest.json'));doc=read(Path('config/m3_urban_town02_candidate.json'));b=result['binding']['bindings']
files=[base/n for n in ('control.jsonl','signal-frames.jsonl','signal-ticks.jsonl','result.json','tick-requests.json')]
digests={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
proof={}
for old,name in [('adapter-before.py','src/autonomy/adapters/m3_urban_ego.py'),('control-before.py','src/autonomy/m3_urban_ego.py')]:
 data=(out/old).read_bytes();proof[name]=hashlib.sha256(data).hexdigest()==manifest[name]
control=UrbanEgoControl(doc,b,Controller(),result['environment']['front_bumper_m'] if 'front_bumper_m' in result['environment'] else 2.4399018287658692)
control.manager.index=1
# Follow recorded sensor poses. No re-simulation, no GT pose input, no future B insertion.
records=[]
for row in rows:
 if row['frame'] not in [13736,13737,13738,*range(13914,13920)]:continue
 p=poses[row['frame']]['ego'];stamp=Stamp(Source(p['stamp']['source']),p['stamp']['timestamp_s'],p['stamp']['frame'],p['stamp']['valid'])
 ego=EgoState(Point(**p['position']),p['speed_mps'],p['yaw_rad'],stamp)
 projection=project_static(control.route,ego.position);control.hint=projection.segment;control.front_hint=projection.segment
 record=dict(frame=row['frame'],time=row['time'],actual_mode=row['mode'],actual_relevant=row['signal_id'],actual_front_s=row['front_s'],retired=row['retired_signals'],saved_rgb=False,preobservation='NOT_RECONSTRUCTIBLE_NO_RGB')
 if row['frame']>=13914:
  _,r=control.step(ego,{},SimulationClock(row['time'],row['frame']))
  record.update(replay_mode=r['mode'],replay_relevant=r['signal_id'],replay_source=None,replay_age=None,replay_color=None)
 records.append(record)
raw=list(base.rglob('*.bgra'));available=sorted({int(p.stem) for p in raw})
report=dict(status='STRUCTURAL_REPLAY_ONLY',source_before_matches_actual=proof,recorded_actual_status=result['status'],actual_assessment_status=assessment['status'],tick_count=len(ticks),timeline=records,available_raw_frames=available,b_saved_signal=[s for s in signals if s['signal_id']=='461'],b_saved_signal_availability='AFTER_CONTROL_OR_NOT_CONSUMED; exact monotonic NOT_RECORDED',rgb13918_available=13918 in available,post13919_control_frames=0,corrected_pixel_replay='NOT_RUN_NO_RAW_AFTER_A_RETIREMENT',original_hashes=digests)
with (out/'saved-timeline.json').open('x',encoding='utf-8') as f:json.dump(report,f,indent=2)
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==digests[str(p)] for p in files)
print(json.dumps(report,indent=2))

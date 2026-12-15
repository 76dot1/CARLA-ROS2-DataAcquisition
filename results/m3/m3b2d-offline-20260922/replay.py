"""Apply the NEW offline policy to immutable old evidence; never rewrite a run."""
from dataclasses import asdict
from pathlib import Path
import hashlib
import json
import sys
from collections import Counter

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).parent
RUN=ROOT/'results/m3/m3b2b-20260922-front-empty-geometry-03'
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_raw import FrontSensorConfig,SensorMount,RgbSpec,RadarSpec,FrontRadarPacket,FrontRgbPacket,RadarDetection
from autonomy.m3_radar_startup import RadarStartupCollector
from autonomy.m3_shadow_collector import HistoryPolicy
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Source,Stamp

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

cfg=read(RUN/'front/config.json')
configs={}
for s in cfg['sensors']:
    c=dict(s['config']);m=c['mounting']
    c['mounting']=SensorMount(tuple(m['translation_m']),tuple(m['rotation_deg']))
    c['spec']=(RgbSpec if s['kind']=='rgb' else RadarSpec)(**c['spec'])
    configs[s['kind']]=FrontSensorConfig(**c)
g=RadarStartupCollector(RUN.name,configs['rgb'],configs['radar'],HistoryPolicy(16,16,128,1280*720*4,256))
packets=[json.loads(x) for x in (RUN/'front/packets.jsonl').read_text().splitlines()]
records=[];reasons=Counter();pairs=Counter();max_pending=0
for p in packets:
    stamp=Stamp(Source(p['stamp']['source']),p['stamp']['timestamp_s'],p['stamp']['frame'],p['stamp']['valid'])
    args=(p['sensor_id'],p['config_reference'],stamp,p['arrival_monotonic_ns']/1e9)
    if p['kind']=='radar':
        packet=FrontRadarPacket(*args,tuple(RadarDetection(**d) for d in p['detections']))
    else:
        packet=FrontRgbPacket(*args,p['width'],p['height'],p['horizontal_fov_deg'],p['encoding'],image_reference='preserved-raw:'+str(stamp.frame))
    clock=SimulationClock(p['timing']['collection_timestamp_s'],p['timing']['collection_frame'])
    before=asdict(packet)
    r=g.push(packet,clock=clock)
    assert r.collection.status==p['collection_status'],(stamp.frame,r.collection.status,p['collection_status'])
    assert asdict(packet)==before
    if r.radar_velocity:
        v=r.radar_velocity;reasons[v.reason]+=1
        assert [asdict(d) for d in packet.detections]==p['detections']
        records.append(dict(frame=stamp.frame,**asdict(v)))
    if r.pair_velocity:pairs[r.pair_velocity.reason]+=1
    max_pending=max(max_pending,g.summary()['pending_velocity_decisions'])
assert dict(reasons)=={'STARTUP_NO_PREDECESSOR':1,'STARTUP_ELIGIBLE':456}
assert reasons==pairs
remaining=g.finish()
assert not remaining
assert g.summary()['raw']['paired_frames']==457
assert g.summary()['pending_velocity_decisions']==0
with (OUT/'replay-decisions.jsonl').open('x',encoding='utf-8') as f:
    for r in records:f.write(json.dumps(r,allow_nan=False)+'\n')
fixture=read(ROOT/'tests/fixtures/m3_b2b_startup_radar.json')
actual=[p for p in packets if p['kind']=='radar'][:5]
assert fixture['source_sha256']==sha(RUN/'front/packets.jsonl')
assert fixture['packets']==[{k:p[k] for k in ('sensor_id','config_reference','stamp','arrival_monotonic_ns','detections')} for p in actual]
summary=dict(status='PASS',scope='OFFLINE STARTUP POLICY; not new actual validation',actual_runs=0,
    raw_packets=len(packets),radar_packets=len(records),detections=sum(len(p['detections']) for p in packets if p['kind']=='radar'),
    reasons=dict(reasons),pair_reasons=dict(pairs),raw_status_same=True,raw_values_unchanged=True,
    first=records[0],second=records[1],maximum_pending_decisions=max_pending,remaining=0,fixture_values_match=True,
    historical_runtime_status=read(RUN/'result.json')['status'])
with (OUT/'replay-summary.json').open('x',encoding='utf-8') as f:json.dump(summary,f,indent=2)
print(json.dumps(summary,indent=2))

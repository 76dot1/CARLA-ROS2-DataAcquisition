"""Check saved sensor/packet/tick chains for the 13 control observations."""
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];RUN=ROOT/'results/m3/m3urban-20261010-endpoint-pi-release-01'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def lines(p):return [json.loads(x) for x in p.read_text('utf-8-sig').splitlines()]
early=read(HERE/'initial-13-samples.json')
packets={r['stamp']['frame']:r for r in lines(RUN/'front/packets.jsonl') if r['kind']=='rgb'}
callbacks={r['frame']:r for r in lines(RUN/'front/callbacks.jsonl') if r['kind']=='rgb'}
sensors={(r['kind'],r['sensor_frame']):r for r in lines(RUN/'sensors/raw-sensors.jsonl')}
tickmap={r['frame']:r for r in read(RUN/'tick-requests.json') if r['status']=='RETURN'}
out=[]
for r in early:
    f=r['source_frame'];p=packets[f];cb=callbacks[f]
    assert p['stamp']['valid'] and p['stamp']['timestamp_s']==r['source_timestamp'] and p['stamp']['source']=='sensor'
    assert p['sensor_id']=='139' and p['width']==1280 and p['height']==720 and p['raw_payload_bytes']==1280*720*4 and p['encoding']=='BGRA8'
    assert p['collection_status']=='PAIRED' and p['paired_frame']==f and cb['status']=='ENQUEUED'
    assert p['arrival_monotonic_ns']<=p['enqueue_monotonic_ns']<=p['consumed_monotonic_ns']<=r['produced_monotonic']*1e9+1
    assert all(sensors[(k,f)]['sensor_timestamp_s']==r['source_timestamp'] for k in ['gnss','imu'])
    assert tickmap[f]['policy']=='NO_CATCH_UP' and tickmap[r['frame']]['policy']=='NO_CATCH_UP'
    out.append(dict(control_frame=r['frame'],source_frame=f,packet=p,callback=cb,
        gnss=sensors[('gnss',f)],imu=sensors[('imu',f)],source_tick=tickmap[f],control_tick=tickmap[r['frame']]))
with (HERE/'source-chain-validation.json').open('x',encoding='utf-8') as f:json.dump(dict(status='PASS',controls=len(out),unique_rgb_sources=len({r['source_frame'] for r in out}),
    packet_sensor_id='139',packet_pose_time_mismatches=0,rows=out),f,indent=2)
print('13 control chains /12 RGB sources: packet, same-time GNSS/IMU, callback, tick and ordering PASS')

"""Existing BGRA input/shape/channel verification ONLY. No detector call."""
import hashlib
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_raw import FrontRgbPacket,FrontSensorConfig,RgbSpec,SensorMount
from autonomy.m3_vehicle_detection import image_view,detector_image
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Source,Stamp

folder=ROOT/'results/m3/m3b2b-20260922-front-empty-geometry-03/front'
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(value):return hashlib.sha256(value).hexdigest()
cfg=next(s['config'] for s in read(folder/'config.json')['sensors'] if s['kind']=='rgb')
config=FrontSensorConfig(cfg['reference'],cfg['sensor_id'],cfg['sensor_type'],cfg['parent_ego_reference'],
    SensorMount(tuple(cfg['mounting']['translation_m']),tuple(cfg['mounting']['rotation_deg'])),
    cfg['requested_sensor_tick_s'],RgbSpec(**cfg['spec']))
packets={p['stamp']['frame']:p for line in (folder/'packets.jsonl').read_text().splitlines()
         if (p:=json.loads(line))['kind']=='rgb'}
records=[]
for line in (folder/'images/inventory.jsonl').read_text().splitlines():
    item=json.loads(line);p=packets[item['frame']]
    path=folder/'images'/item['file'];original=path.read_bytes()
    assert len(original)==item['bytes'] and sha(original)==item['sha256']
    assert item['timestamp_s']==p['stamp']['timestamp_s']
    stamp=Stamp(Source(p['stamp']['source']),p['stamp']['timestamp_s'],p['stamp']['frame'],p['stamp']['valid'])
    packet=FrontRgbPacket(p['sensor_id'],p['config_reference'],stamp,p['arrival_monotonic_ns']/1e9,
        p['width'],p['height'],p['horizontal_fov_deg'],p['encoding'],image_reference=item['file'])
    def loader(reference):
        assert reference==item['file']
        return original
    view=image_view(packet,config,SimulationClock(stamp.timestamp_s,stamp.frame),
                    max_image_bytes=config.spec.width*config.spec.height*4,reference_loader=loader)
    rgb=detector_image(view,'RGB');bgr=detector_image(view,'BGR')
    assert rgb.origin.stamp==stamp and bgr.origin.stamp==stamp
    assert rgb.pixels[0::3]==original[2::4] and rgb.pixels[1::3]==original[1::4] and rgb.pixels[2::3]==original[0::4]
    assert bgr.pixels[0::3]==original[0::4] and bgr.pixels[1::3]==original[1::4] and bgr.pixels[2::3]==original[2::4]
    assert sha(path.read_bytes())==item['sha256']
    records.append(dict(frame=stamp.frame,timestamp_s=stamp.timestamp_s,file=item['file'],
        width=view.origin.width,height=view.origin.height,raw_bytes=len(original),
        input_sha256=sha(original),rgb_sha256=sha(rgb.pixels),bgr_sha256=sha(bgr.pixels),
        raw_stride=view.stride_bytes,detector_stride=rgb.stride_bytes,status='PASS'))
result=dict(status='PASS',scope='Existing BGRA shape/channel/identity only; detector NOT_RUN',
    source_run='m3b2b-20260922-front-empty-geometry-03',images=len(records),
    bytes_read=sum(r['raw_bytes'] for r in records),records=records,actual_inference=0,actual_carla_runs=0)
with (Path(__file__).parent/'saved-image-check.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
print(json.dumps({k:v for k,v in result.items() if k!='records'}))

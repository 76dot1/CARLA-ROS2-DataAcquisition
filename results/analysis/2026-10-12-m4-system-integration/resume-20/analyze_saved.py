"""Resume20: immutable recorded outputs only. No model, CARLA, RPC or subprocess.

Run from repository root using the existing Windows client-check Python -B.
SavedBackend returns prior worker outputs; it NEVER recomputes inference.
Rejected-box point membership is descriptive geometry, NOT a lead candidate.
"""
from collections import Counter
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import statistics
import struct
import sys
from types import SimpleNamespace
import zlib

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
sys.path.insert(0, str(ROOT / 'src'))
from autonomy.m3_raw import (FrontSensorConfig, SensorMount, RgbSpec, RadarSpec,
    FrontRgbPacket, FrontRadarPacket, RadarDetection, radar_detection_error)
from autonomy.m3_vehicle_detection import (DetectorMetadata, DetectionBatch,
    RawDetection, CandidatePolicy, detect_candidates)
from autonomy.m3_radar_camera import RadarCameraShadow, project_camera, _rotation
from autonomy.m3_radar_startup import RadarGeneration, RadarVelocityValidity
from autonomy.types import Source, Stamp
from autonomy.sensor_contract import SimulationClock

RUN = ROOT / 'results/m4/m4sr-20261013-town02-follow-19'
FRAMES = (114212, 114214, 114216, 114218, 114219, 114220)
VEHICLES = ('car', 'motorcycle', 'bus', 'truck')

def read_rows(path):
    return [json.loads(x) for x in path.read_text(encoding='utf8').splitlines()]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def stamp(value):
    return Stamp(Source(value['source']), value['timestamp_s'], value['frame'], value['valid'])

def canonical(value):
    return json.loads(json.dumps(value))

def iou(a, b):
    intersection = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    return intersection / ((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection)

def box_points(points, bbox):
    return [p for p in points if p['pixel_uv'] is not None and
            bbox[0] <= p['pixel_uv'][0] <= bbox[2] and bbox[1] <= p['pixel_uv'][1] <= bbox[3]]

def box_detail(detection, points, reference):
    b = detection['bbox_xyxy_px']
    hits = box_points(points, b)
    depths = sorted(p['raw']['depth_m'] for p in hits)
    return {**detection, 'width_px': b[2]-b[0], 'height_px': b[3]-b[1],
        'area_px2': (b[2]-b[0])*(b[3]-b[1]), 'center_px': [(b[0]+b[2])/2, (b[1]+b[3])/2],
        'image_boundary_margin_px': min(b[0], b[1], 1280-b[2], 720-b[3]),
        'iou_with_114218_selected_box': iou(b, reference),
        'geometric_radar_hits_without_class_or_confidence_acceptance': len(hits),
        'radar_depth_min_m': min(depths) if depths else None,
        'radar_depth_median_m': statistics.median(depths) if depths else None,
        'radar_depth_max_m': max(depths) if depths else None,
        'raw_radial_velocity_median_mps': statistics.median(p['raw']['velocity_mps'] for p in hits) if hits else None}

def configs(manifest, session):
    result=[]
    for kind, typ, spec in [('rgb','sensor.camera.rgb',RgbSpec(1280,720,90.)),
                           ('radar','sensor.other.radar',RadarSpec(30.,10.,60.,1500))]:
        s=next(s for s in manifest['sensors'] if s['kind']==kind)
        result.append(FrontSensorConfig(f'{session}-{kind}-{s["id"]}',str(s['id']),typ,
            str(manifest['ego_id']),SensorMount(tuple(s['mount_xyz']),(0.,0.,0.)),0.,spec))
    return result

class SavedBackend:
    def __init__(self, response):
        self.response=response
        self.metadata=DetectorMetadata(**response['metadata'])
        self.calls=0
    def detect(self, image):
        self.calls+=1
        assert canonical(asdict(image.origin))==self.response['origin']
        assert sha(image.pixels)==self.response['payload_sha256']
        return DetectionBatch('SUCCESS',image.origin,self.metadata,
            tuple(RawDetection(tuple(d['bbox_xyxy_px']),d['raw_label'],d['confidence'],d['raw_class_id'])
                  for d in self.response['detections']),True)

def replay(row, response, camera, radar, session, pixels):
    """Real project filters/projection operating on already-recorded detections."""
    clock=SimulationClock(**row['clock'])
    rgb=FrontRgbPacket(camera.sensor_id,camera.reference,stamp(row['rgb_stamp']),0.,1280,720,90.,'BGRA8',pixels)
    backend=SavedBackend(response)
    policy=CandidatePolicy('B3B4-collection-0.05-NOT-production',tuple((n,'VEHICLE') for n in VEHICLES),.05,'RGB',1280*720*4,300)
    times=iter((0.,0.))
    detected=detect_candidates(rgb,camera,backend,policy,clock=clock,monotonic_clock=lambda:next(times))
    old=row['producer']['detection']
    assert canonical(asdict(detected))['candidates']==old['candidates']
    assert canonical(asdict(detected))['raw_detections']==old['raw_detections']==response['detections']
    for key in ('raw_detection_count','candidate_count','rejected_by_class','rejected_by_confidence','rejected_malformed','issues'):
        assert canonical(asdict(detected.diagnostics))[key]==old['diagnostics'][key]
    raw=row['radar_raw']
    packet=FrontRadarPacket(raw['sensor_id'],raw['config_reference'],stamp(raw['stamp']),raw['arrival_monotonic_s'],
        tuple(RadarDetection(**d) for d in raw['detections']))
    v=row['producer']['association']['radar_velocity_validity']
    validity=RadarVelocityValidity(RadarGeneration(**v['generation']),stamp(v['stamp']),
        v['raw_packet_valid'],v['raw_velocity_field_valid'],v['geometry_usable'],v['startup_eligible'],v['reason'],
        stamp(v['predecessor']) if v['predecessor'] else None,v['raw_rejection_reason'])
    bridge=RadarCameraShadow(session,camera,radar)
    trace=[]
    bridge.candidate_trace_sink=lambda frame,items:trace.extend(items)
    bridge.retain(packet,validity,clock=clock)
    bridge.consume((SimpleNamespace(detection=detected,age_frames_at_publication=0,age_simulation_s_at_publication=0.),))
    rebuilt=canonical(bridge.records()[-1]); recorded=row['producer']['association']
    # Original run used Linux libm; analysis uses Windows. Keep all decisions and
    # raw values exact, measure only recomputed trigonometric roundoff separately.
    assert {k:v for k,v in rebuilt.items() if k!='points'}=={k:v for k,v in recorded.items() if k!='points'}
    maximum_roundoff=0.
    assert len(rebuilt['points'])==len(recorded['points'])
    for new,old_point in zip(rebuilt['points'],recorded['points']):
        geometry=('radar_local_xyz_m','camera_local_xyz_m','pixel_uv')
        assert {k:v for k,v in new.items() if k not in geometry}=={k:v for k,v in old_point.items() if k not in geometry}
        for key in geometry:
            if new[key] is None or old_point[key] is None:assert new[key]==old_point[key]
            else:
                delta=max(abs(x-y) for x,y in zip(new[key],old_point[key]))
                maximum_roundoff=max(maximum_roundoff,delta)
                assert delta<1e-10, (clock.frame,key,delta)
    return {'frame':clock.frame,'stored_backend_reads':backend.calls,'fresh_model_inference_calls':0,
            'detection_filter_equal':True,'association_discrete_and_raw_equal':True,
            'geometry_max_abs_roundoff':maximum_roundoff,'candidate_filter_trace':trace}

def rgb_bytes(bgra):
    result=bytearray(1280*720*3)
    for target,source in enumerate((2,1,0)):
        result[target::3]=bgra[source::4]
    return bytes(result)

def save_png(path, rgb):
    # Lossless raw decoder for visual review: original size, no image alterations.
    def chunk(kind,data):
        return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
    rows=b''.join(b'\0'+rgb[y*3840:(y+1)*3840] for y in range(720))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1280,720,8,2,0,0,0))+
                     chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))

def gt_projection(decision, camera):
    """Independent saved GT check only; NEVER passed to replay/selection."""
    gap=decision['gt']['gap']; tf=gap['ego_transform']
    rot=_rotation(SensorMount(tuple(tf['location_m']),tuple(tf['rotation_deg'])))
    def ego_local(point):
        delta=[point[i]-tf['location_m'][i] for i in range(3)]
        return tuple(sum(rot[j][i]*delta[j] for j in range(3)) for i in range(3))
    projected=[project_camera(tuple(q[i]-camera.mounting.translation_m[i] for i in range(3)),camera.spec)
               for q in map(ego_local,gap['lead_world_corners'])]
    box=[min(p[0] for p in projected),min(p[1] for p in projected),max(p[0] for p in projected),max(p[1] for p in projected)]
    return {'frame':decision['clock']['frame'],'gt_gap_m':gap['longitudinal_gt_gap_m'],
        'projected_gt_bbox_px':box,'role':'INDEPENDENT_ANALYSIS_ONLY; not detector or selector input'}

def analyze():
    front=read_rows(RUN/'sensors/front-observations.jsonl')
    byframe={r['clock']['frame']:r for r in front}
    worker=read_rows(RUN/'worker/requests.jsonl')
    responses={r['origin']['stamp']['frame']:r for r in worker if r['kind']=='RESULT'}
    parent_stages=read_rows(RUN/'worker/parent-stages.jsonl')
    commands=read_rows(RUN/'sensors/commands.jsonl')
    actuation=read_rows(RUN/'sensors/actuation-evaluation.jsonl')
    manifest=json.loads((RUN/'sensors/sensor-ownership.json').read_text())
    session=manifest['session_id'];camera,radar=configs(manifest,session)
    ref=byframe[114218]['producer']['selection']['bbox']
    analysis=[];replayed=[]
    for frame in FRAMES:
        r=byframe[frame]
        path=RUN/'sensors'/r['rgb_raw_file']
        pixels=zlib.decompress(path.read_bytes())
        assert len(pixels)==1280*720*4 and sha(pixels)==r['rgb_sha256']
        rgb=rgb_bytes(pixels)
        save_png(OUT/'images'/f'{frame}.png',rgb)
        item={'frame':frame,'simulation_timestamp_s':r['clock']['timestamp_s'],'width':1280,'height':720,
            'bgra_sha256':sha(pixels),'compressed_sha256':sha(path.read_bytes()),'detector_rgb_sha256':sha(rgb),
            'raw_path':str(path.relative_to(ROOT)),'png_path':str((OUT/'images'/f'{frame}.png').relative_to(ROOT)),
            'raw_radar_count':len(r['radar_raw']['detections']),
            'valid_radar_point_count':sum(radar_detection_error(RadarDetection(**p),60.) is None for p in r['radar_raw']['detections'])}
        if frame not in responses:
            item.update(model_inference='NOT_RUN_THIS_FRAME',producer=r['producer'],
                reused_origin_frame=114218,reused_age_s=r['clock']['timestamp_s']-byframe[114218]['clock']['timestamp_s'])
        else:
            response=responses[frame];p=r['producer'];points=p['association']['points'];d=p['detection']
            request=next(v for v in parent_stages if v['stage']=='REQUEST_PREPARE' and v.get('request_id')==response['request_id'])
            deadline=next(v for v in parent_stages if v['stage']=='REQUEST_DEADLINE' and v.get('request_id')==response['request_id'])
            validated=next(v for v in parent_stages if v['stage']=='RESULT' and v['state']=='VALIDATED' and v.get('request_id')==response['request_id'])
            assert request['origin']==response['origin']
            assert request['session_id']==response['session_id']==session
            assert deadline['payload_sha256']==response['payload_sha256']==sha(rgb)
            assert validated['parent_elapsed_s']==response['parent_elapsed_s']<deadline['timeout_s']
            replayed.append(replay(r,response,camera,radar,session,pixels))
            raw=d['raw_detections'];vehicles=[v for v in raw if v['raw_label'] in VEHICLES]
            overlapping=[box_detail(v,points,ref) for v in raw if iou(v['bbox_xyxy_px'],ref)>.5]
            item.update(model_inference='RECORDED_SUCCESS_NOT_REINFERRED',request_id=response['request_id'],
                origin=response['origin'],payload_matches=sha(rgb)==response['payload_sha256'],
                request_response_origin_and_hash_equal=True,
                parent_elapsed_s=response['parent_elapsed_s'],worker_elapsed_s=response['worker_elapsed_s'],
                input_transform=response['input_transform'],raw_detection_count=len(raw),diagnostics=d['diagnostics'],
                vehicle_max=box_detail(max(vehicles,key=lambda v:v['confidence']),points,ref),
                vehicle_candidates=[box_detail(v,points,ref) for v in vehicles],
                overlapping_full_boxes=overlapping,association_candidates=p['association']['candidates'],
                forward_radar_points=sum(v['radar_local_xyz_m'][0]>0 for v in points),
                image_fov_points=sum(v['pixel_uv'] is not None and 0<=v['pixel_uv'][0]<1280 and 0<=v['pixel_uv'][1]<720 for v in points),
                point_status=dict(Counter(v['status'] for v in points)),
                selection=p['selection'],raw_detections=raw)
        analysis.append(item)
    trajectory=[]
    for r in front:
        if 'detection' not in r['producer']:continue
        p=r['producer'];v=[x for x in p['detection']['raw_detections'] if x['raw_label'] in VEHICLES]
        trajectory.append({'frame':r['clock']['frame'],'timestamp_s':r['clock']['timestamp_s'],
            'max_vehicle_confidence':max(x['confidence'] for x in v) if v else None,
            'selected_confidence':p['selection']['diagnostics']['confidence'],
            'association_candidates':len(p['association']['candidates'])})
    normal=[r for r in actuation if r['event']=='APPLICATION' and r.get('reason','').startswith('NORMAL_SENSOR_')]
    confirmed=[r for r in actuation if r['event']=='CONTROL_CONFIRMED' and r.get('reason','').startswith('NORMAL_SENSOR_')]
    # Keep original readback schema, never infer the number from Behavior FOLLOW alone.
    events220=[r for r in actuation if r.get('clock',{}).get('frame') in (114220,114221)]
    gt=[gt_projection(r,camera) for r in actuation if r['event']=='DECISION' and r['clock']['frame'] in FRAMES]
    raw_manifest=json.loads((OUT.parent/'resume-19/actual-evidence-final-sha256.json').read_text())
    mismatches=[name for name,digest in raw_manifest.items() if sha((ROOT/name).read_bytes())!=digest]
    source_manifest=json.loads((RUN/'source-manifest.json').read_text())['files']
    relevant=['src/autonomy/m3_vehicle_detection.py','src/autonomy/m3_rfdetr.py','src/autonomy/m3_detector_input.py',
        'src/autonomy/m3_radar_camera.py','src/autonomy/m3_sensor_lead.py','src/autonomy/adapters/scenario_sensors.py',
        'src/autonomy/adapters/scenario_detector_process.py','scripts/scenario_detector_worker.py',
        'src/autonomy/adapters/scenario_bridge.py','src/autonomy/adapters/scenario_session.py','src/autonomy/adapters/scenario_actuation.py']
    source_check={name:sha((ROOT/name).read_bytes())==source_manifest[name] for name in relevant}
    result={'scope':'SAVED_OUTPUT_REPLAY_AND_GEOMETRY_ONLY','actual_runs':0,'new_model_inferences':0,
        'frames':analysis,'trajectory':trajectory,'replays':replayed,'independent_gt_projection':gt,
        'gt_geometry_114220':'NOT_RECORDED in DECISION; no interpolation or GT selector input',
        'normal_applications':len(normal),'normal_behaviors':dict(Counter(r['reason'] for r in normal)),
        'normal_confirmation_matching_requires_saved_schema':len(confirmed),
        'terminal_events':events220,'termination':[r for r in commands if r.get('event')=='FOLLOW_TERMINATED'],
        'original_manifest_files':len(raw_manifest),'raw_hash_mismatches':mismatches,'source_at_actual_matches':source_check,
        'limits':['raw_detections means RF-DETR predict outputs after score > 0.05, not full network logits',
            'box overlap is spatial correspondence, not persistent model query or actor identity',
            'geometric support of a rejected box never becomes an eligible lead',
            'installed rfdetr source inspected today; historical package file hash not recorded']}
    (OUT/'analysis.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    return result

if __name__=='__main__':
    result=analyze()
    print(json.dumps({'frames':len(result['frames']),'saved_output_replays':len(result['replays']),
        'raw_files_preserved':result['original_manifest_files'],'mismatches':result['raw_hash_mismatches'],
        'normal_commands':result['normal_applications'],'actual_or_inference_runs':0},indent=2))

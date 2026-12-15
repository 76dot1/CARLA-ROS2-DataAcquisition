"""Fixed saved samples only, after server exit. No CARLA/GT-driven selection."""
import argparse,json,hashlib,math,sys,time
from pathlib import Path
from dataclasses import asdict
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_raw import FrontSensorConfig,SensorMount,RgbSpec,RadarSpec,FrontRgbPacket,RadarDetection
from autonomy.types import Stamp,Source,Point
from autonomy.sensor_contract import SimulationClock
from autonomy.m3_vehicle_detection import detect_candidates,CandidatePolicy,DetectorMetadata
from autonomy.m3_rfdetr import RFDetrVehicleBackend
from autonomy.m3_detector_input import DetectorInput
from autonomy.m3_radar_camera import polar_to_local,radar_to_camera,project_camera,_rotation
from autonomy.m3_single_lead import project_bbox,iou
from autonomy.m3_urban_measurement import world_point,unique_projection
from autonomy.m3_gap import percentile
from autonomy.route import Route

WEIGHTS='/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth'
SHA='d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d'
IDENTITY=SensorMount((0.,0.,0.),(0.,0.,0.))


def config(d):
    spec=RgbSpec(**d['spec']) if d['sensor_type']=='sensor.camera.rgb' else RadarSpec(**d['spec'])
    return FrontSensorConfig(d['reference'],d['sensor_id'],d['sensor_type'],d['parent_ego_reference'],
        SensorMount(tuple(d['mounting']['translation_m']),tuple(d['mounting']['rotation_deg'])),d['requested_sensor_tick_s'],spec)


def camera_matrix(pose,mount):
    import numpy as np
    c,s=math.cos(pose['yaw_rad']),math.sin(pose['yaw_rad'])
    world_to_ego=np.array([[c,s,0.],[s,-c,0.],[0.,0.,1.]])
    rot=np.array(_rotation(mount)).T
    matrix=np.eye(4);matrix[:3,:3]=rot@world_to_ego
    matrix[:3,3]=-matrix[:3,:3]@np.array(pose['position'])-rot@np.array(mount.translation_m)
    return matrix.tolist()


def surface(points,ego,route,prior):
    if ego is None:return dict(valid=False,reason='SENSOR_POSE_NOT_READY',gap_m=None)
    e=NS(position=Point(**ego['position']),yaw_rad=ego['yaw_rad'])
    try:
        front,_=unique_projection(route,world_point(e,(prior['front_m'],0.,0.)))
        values=[unique_projection(route,world_point(e,p))[0]-front for p in points]
        if len(values)<6:raise ValueError('SUPPORT_BELOW_6')
        if min(values)<=0:raise ValueError('NOT_AHEAD')
        lo,hi=max(values)-prior['path_extent_bound_m'],min(values)
        if lo>hi:raise ValueError('MIXED_SUPPORT_EXTENT')
        return dict(valid=True,surface_clearance_m=percentile(values,.1),conditional_rear_interval_m=[lo,hi],gap_m=None,reason='SURFACE_NOT_REAR',velocity='NOT_EVALUATED')
    except ValueError as exc:return dict(valid=False,reason=str(exc),gap_m=None,velocity='NOT_EVALUATED')


def evaluation_surfaces(points,gt,box):
    # Offline proximity to yaw-only GT box planes, NOT actor ID in Radar data.
    ego=NS(position=Point(*gt['ego']['position']),yaw_rad=gt['ego']['yaw_rad'])
    lead=gt['lead'];c,s=math.cos(lead['yaw_rad']),math.sin(lead['yaw_rad']);ext=box['extent'];loc=box['location']
    result=[]
    for p in points:
        w=world_point(ego,p);dx=w.x_m-lead['position'][0];dy=w.y_m-lead['position'][1]
        x=c*dx+s*dy-loc[0];y=s*dx-c*dy-loc[1];z=w.z_m-lead['position'][2]-loc[2]
        distances={'rear':abs(x+ext[0]),'front':abs(x-ext[0]),'side':abs(abs(y)-ext[1]),'top_bottom':abs(abs(z)-ext[2])}
        near_box=all(abs(v)<=e+.3 for v,e in zip((x,y,z),ext))
        result.append(dict(local_gt_xyz=[x,y,z],near_expanded_box=near_box,nearest_plane=min(distances,key=distances.get),plane_distances_m=distances))
    return result


def analyze(root):
    import numpy as np
    import torch
    from PIL import Image,ImageDraw
    from rfdetr import RFDETRNano
    from rfdetr.assets.coco_classes import COCO_CLASSES
    root=Path(root);out=root/'analysis';out.mkdir(exist_ok=False)
    plan=json.loads((root/'plan.json').read_text());doc=json.loads(Path(plan['route_file']).read_text())
    route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in doc['route']])
    if hashlib.sha256(Path(WEIGHTS).read_bytes()).hexdigest()!=SHA:raise RuntimeError('WEIGHTS_CHANGED')
    if not torch.cuda.is_available():raise RuntimeError('CUDA_UNAVAILABLE')
    model=RFDETRNano(pretrain_weights=WEIGHTS,device='cuda',resolution=384);model.model.model.to('cuda').eval()
    inp=DetectorInput(model,torch,512)
    def predict(image):
        array=np.frombuffer(image.pixels,dtype=np.uint8).reshape(720,1280,3).copy()
        with torch.inference_mode():return inp.predict(array)
    backend=RFDetrVehicleBackend(predict,DetectorMetadata('rfdetr','Nano512-offline-fixed-samples','cuda:0','1.10.1',SHA),COCO_CLASSES)
    policy=CandidatePolicy('raw0.05-association0.10',tuple((n,'VEHICLE') for n in ('car','motorcycle','bus','truck')),.05,'RGB',1280*720*4,300)
    rows=[]
    with (out/'samples.jsonl').open('x') as log:
        for setup in plan['setups']:
            folder=root/setup['name']
            if not (folder/'ticks.jsonl').exists():continue
            ticks={r['frame']:r for r in map(json.loads,(folder/'ticks.jsonl').read_text().splitlines())}
            cfgs=json.loads((folder/'sensor-configs.json').read_text());actors=json.loads((folder/'actors.json').read_text())
            for direction in ('front','left'):
                cam,rad=map(config,cfgs[direction]);pair=folder/direction
                radar={r['stamp']['frame']:r for r in map(json.loads,(pair/'packets.jsonl').read_text().splitlines()) if r['kind']=='radar'}
                for entry in map(json.loads,(pair/'images/inventory.jsonl').read_text().splitlines()):
                    raw=(pair/'images'/entry['file']).read_bytes()
                    if hashlib.sha256(raw).hexdigest()!=entry['sha256']:raise RuntimeError('RAW_HASH_MISMATCH')
                    frame=entry['frame'];stamp=Stamp(Source.SENSOR,entry['timestamp_s'],frame,True)
                    packet=FrontRgbPacket(cam.sensor_id,cam.reference,stamp,0.,1280,720,90.,'BGRA8',raw)
                    result=detect_candidates(packet,cam,backend,policy,clock=SimulationClock(stamp.timestamp_s,frame))
                    row=dict(setup=setup['name'],direction=direction,frame=frame,time=stamp.timestamp_s,detector=asdict(result),candidates=[],radar_same_frame=frame in radar)
                    tick=ticks.get(frame);rp=radar.get(frame)
                    if rp and rp['stamp']['timestamp_s']!=stamp.timestamp_s:raise RuntimeError('SAME_FRAME_TIMESTAMP_MISMATCH')
                    projected=[]
                    if rp:
                        for index,d in enumerate(rp['detections']):
                            local=polar_to_local(RadarDetection(**d));pixel=project_camera(radar_to_camera(local,rad.mounting,cam.mounting),cam.spec)
                            projected.append(dict(index=index,pixel=pixel,ego_point=radar_to_camera(local,rad.mounting,IDENTITY),raw=d))
                    # All candidates and support calculated without GT input.
                    for candidate in result.candidates:
                        if candidate.confidence<.10:continue
                        x0,y0,x1,y1=candidate.bbox_xyxy_px
                        support=[p for p in projected if p['pixel'] and x0<=p['pixel'][0]<=x1 and y0<=p['pixel'][1]<=y1]
                        ego=tick['sensor_estimate']['ego'] if tick else None
                        row['candidates'].append(dict(candidate=asdict(candidate),support_count=len(support),support=support,
                            measurement=surface([p['ego_point'] for p in support],ego,route,plan['body_prior'])))
                    # GT evaluator added only after every sensor candidate is fixed.
                    if tick:
                        gt=tick['evaluation_only'];truth=project_bbox(gt['lead']['vertices'],camera_matrix(gt['ego'],cam.mounting),1280,720,90.)
                        row.update(phase=tick['phase'],sensor_pose_status=tick['sensor_estimate']['status'],gt_projection=truth,gt_projection_limit='yaw-only ego camera extrinsic; pitch/roll NOT_RECORDED')
                        for candidate in row['candidates']:
                            candidate['evaluation_iou']=iou(candidate['candidate']['bbox_xyxy_px'],truth['bbox']) if truth['bbox'] else None
                            candidate['evaluation_surfaces']=evaluation_surfaces([p['ego_point'] for p in candidate['support']],gt,actors['lead_bbox'])
                    row['projected_in_image']=sum(p['pixel'] is not None and 0<=p['pixel'][0]<1280 and 0<=p['pixel'][1]<720 for p in projected)
                    row['radar_velocity_eligible']=rp.get('velocity_eligible') if rp else None
                    image=Image.fromarray(np.frombuffer(raw,np.uint8).reshape(720,1280,4)[:,:,[2,1,0]].copy());draw=ImageDraw.Draw(image)
                    for candidate in row['candidates']:
                        draw.rectangle(candidate['candidate']['bbox_xyxy_px'],outline='yellow',width=1)
                    if tick and truth['bbox']:draw.rectangle(truth['bbox'],outline='lime',width=3)
                    for p in projected:
                        if p['pixel']:
                            x,y=p['pixel']
                            if 0<=x<1280 and 0<=y<720:draw.ellipse((x-2,y-2,x+2,y+2),fill='red')
                    name=f'{setup["name"]}-{direction}-{frame}.jpg';image.save(out/name,quality=90)
                    row['overlay']=name;log.write(json.dumps(row,allow_nan=False)+'\n');log.flush();rows.append(row)
                    print(setup['name'],direction,frame,result.status,len(row['candidates']),flush=True)
    summary=[]
    for setup in plan['setups']:
        for direction in ('front','left'):
            group=[r for r in rows if r['setup']==setup['name'] and r['direction']==direction]
            for row in group:
                best=max(row['candidates'],key=lambda c:c.get('evaluation_iou') or 0,default=None)
                summary.append(dict(setup=setup['name'],direction=direction,frame=row['frame'],phase=row.get('phase'),status=row['detector']['status'],
                    candidate_count=len(row['candidates']),gt_visibility=row.get('gt_projection',{}).get('visibility'),
                    evaluator_best=best,overlay=row['overlay'],sensor_pose_status=row.get('sensor_pose_status')))
    (out/'summary.json').write_text(json.dumps(dict(input=inp.record,weights_sha256=SHA,sample_count=len(rows),samples=summary,scope='OFFLINE_STATIC_SENSOR_STUDY_NOT_TRACKING_OR_CONTROL'),indent=2,allow_nan=False))
    print('ANALYSIS_COMPLETE',len(rows),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root');a=p.parse_args();analyze(a.root)

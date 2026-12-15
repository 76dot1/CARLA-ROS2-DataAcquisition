"""One four-scene stationary collection. No retries, driving, or inference."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.lane_radar_static_trial import StaticRadarTrialAdapter, prepare_map
from autonomy.adapters.m1_session_adapter import SessionObserver, validate_snapshot, compare_snapshots, now
from autonomy.lane_change_route import load_plan
from autonomy.pi_trial_io import write_json_new

SCENES=(('A_EMPTY',None,None),('B_FRONT',80.,'FRONT'),('C_SIDE',60.,'SIDE'),('D_REAR',40.,'REAR'))
SETTLE_FRAMES=20
OBSERVE_FRAMES=60


def load_inputs():
    read=lambda name:json.loads((ROOT/name).read_text('utf-8'))
    plan=load_plan(read('config/m3_lane_change_town06.json'),(ROOT/'tests/fixtures/town06_road40.xodr').read_bytes())
    return plan,read('config/m3_lane_sensor_collection.json'),read('config/m3_lane_change_sensors.json')


def summarize(rows, expected):
    """Posthoc matching uses GT only here, never in the observation producer."""
    counts={k:Counter() for k in ('FRONT','SIDE','REAR')}
    reception={}; packets=Counter(); reasons=Counter(); hits=matched=0
    invalid_ego=0; max_sensor_speed=0.; safety=True
    for r in rows:
        sample=r['sample']; clock=sample['clock']; gt=r['evaluation_only']
        safety &= gt['safety_ok']
        ego=sample['estimate']['ego']
        if ego is None: invalid_ego+=1
        else: max_sensor_speed=max(max_sensor_speed,ego['speed_mps'])
        for sid,mount in gt['mount_readback'].items():
            stat=reception.setdefault(sid,dict(current=0,missing=0,raw_returns=0))
            raw=sample.get('raw_radar',{}).get(sid)
            current=raw and raw['stamp']['frame']==clock['frame'] and abs(raw['stamp']['timestamp_s']-clock['timestamp_s'])<=1e-6
            stat['current' if current else 'missing']+=1
            if current: stat['raw_returns']+=len(raw['detections'])
        for p in sample.get('report',{}).get('packets',[]):
            packets[p['status']]+=1; reasons.update(p['reasons'])
        for region in sample.get('report',{}).get('regions',[]):
            counts[region['region']][region['status']]+=1
            if region['region']!=expected: continue
            for point in region['returns']:
                if point['lane_relation']!='TARGET_RETURN': continue
                hits+=1
                target=gt['target']
                if target:
                    xyz=[point['position_project'][k] for k in ('x_m','y_m','z_m')]
                    # Diagnostic +/-20cm box correspondence, not an identity claim.
                    if all(min(v[a] for v in target['vertices'])-.2 <= xyz[a] <= max(v[a] for v in target['vertices'])+.2 for a in range(3)):
                        matched+=1
    states={k:dict(v) for k,v in counts.items()}
    data_ok=bool(rows) and invalid_ego==0 and all(v['missing']==0 for v in reception.values()) and bool(reception)
    data_ok &= packets.get('VALID',0)==len(rows)*len(reception)
    data_ok &= packets.get('INVALID',0)==0 and packets.get('STALE',0)==0 and packets.get('UNKNOWN',0)==0
    empty_unknown=all(v.get('UNKNOWN',0)==len(rows) for v in counts.values())
    detected=matched>0 and counts.get(expected,{}).get('RISK',0)>0 if expected else empty_unknown
    return dict(frames=len(rows),states=states,reception=reception,packet_status=dict(packets),packet_reasons=dict(reasons),
        data_valid=bool(data_ok),invalid_ego_frames=invalid_ego,max_sensor_speed_mps=max_sensor_speed,
        target_region_returns=hits,gt_box_corresponding_returns=matched,
        max_gt_planar_speed_mps=max((r['evaluation_only']['ego']['planar_speed_mps'] for r in rows),default=None),
        max_drift_xy_m=max((r['evaluation_only']['drift_xy_m'] for r in rows),default=None),
        safety_ok=bool(safety),result=('OBSERVED' if expected else 'UNKNOWN_CONFIRMED') if data_ok and safety and detected else
        ('NOT_DETECTED' if data_ok and safety and expected else 'NOT_CONFIRMED'),clearance_ready=False)


def execute(output, adapter_factory=StaticRadarTrialAdapter, observer_factory=SessionObserver):
    out=Path(output);out.mkdir(parents=True,exist_ok=False)
    result=dict(status='FAIL',run_id=out.name,started=now(),scenes=[],errors=[],driving='NOT_RUN',lane_change='NOT_RUN')
    adapter=None;before=None
    try:
        plan,config,policy=load_inputs()
        write_json_new(out/'invocation.json',dict(argv=sys.argv,scenes=SCENES,settle=SETTLE_FRAMES,observe=OBSERVE_FRAMES,
            config=config,policy=policy,dt=.05,gt_stop_limits=dict(planar_speed_mps=.05,drift_xy_m=.05)))
        before=observer_factory().snapshot('127.0.0.1',port=2000,rpc_timeout_s=30)
        validate_snapshot(before,expected_map='Town06');write_json_new(out/'pre.json',before)
        adapter=adapter_factory(out/'sensors',plan,policy)
        adapter.connect('127.0.0.1',2000,30)
        result['environment']=adapter.prepare(config)
        with (out/'scenes.jsonl').open('x',encoding='utf-8') as stream:
            for name,station,expected in SCENES:
                scene=dict(name=name,expected=expected,status='STARTED',target_setup=adapter.set_target(station))
                result['scenes'].append(scene);rows=[]
                print(name+' full brake, stationary Radar collection',flush=True)
                for index in range(SETTLE_FRAMES+OBSERVE_FRAMES):
                    sample=adapter.sample_collection()
                    gt=adapter.evaluation_only()
                    row=dict(scene=name,index=index,phase='SETTLE' if index<SETTLE_FRAMES else 'OBSERVE',sample=sample,evaluation_only=gt)
                    stream.write(json.dumps(row,allow_nan=False)+'\n');stream.flush()
                    if not gt['safety_ok']: raise RuntimeError('INDEPENDENT_STATIONARY_SAFETY_FAILURE')
                    for sid,readback in gt['mount_readback'].items():
                        cfg=adapter.configs[next(k for k,v in adapter.configs.items() if v.sensor_id==sid)]
                        if any(abs(a-b)>.02 for a,b in zip(readback['translation_m'],cfg.mounting.translation_m)) or abs(readback['yaw_deg']-cfg.mounting.rotation_deg[1])>.1:
                            raise RuntimeError('ACTUAL_SENSOR_MOUNT_MISMATCH')
                    if index>=SETTLE_FRAMES:
                        if gt['target'] and gt['target']['planar_speed_mps']>.05: raise RuntimeError('STATIC_TARGET_MOVED')
                        rows.append(row)
                scene.update(status='COLLECTED',assessment=summarize(rows,expected))
                print(json.dumps(scene['assessment']),flush=True)
        result['status']='COLLECTED_PENDING_CLEANUP_SERVER_EXIT'
    except BaseException:
        result['errors'].append(traceback.format_exc())
    finally:
        if adapter is not None:
            try: adapter.emergency_brake()
            except Exception: result['errors'].append(traceback.format_exc())
            try: result['cleanup']=adapter.close()
            except Exception: result['errors'].append(traceback.format_exc())
        if before is not None:
            try:
                post=observer_factory().snapshot('127.0.0.1',port=2000,rpc_timeout_s=30)
                write_json_new(out/'post.json',post)
                result['restoration']=compare_snapshots(before,post,expected_map='Town06')
            except Exception: result['errors'].append(traceback.format_exc())
        if result['errors'] or not result.get('cleanup',{}).get('ok') or not result.get('restoration',{}).get('ok'):
            result['status']='FAIL'
        result['finished']=now();write_json_new(out/'result.json',result)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--actual-authorized',action='store_true')
    args=p.parse_args()
    if not args.actual_authorized:
        load_inputs();print('OFFLINE_INPUTS_VALID; NOT_RUN');sys.exit(0)
    result=execute(args.output);print(json.dumps(result,indent=2));sys.exit(1 if result['status']=='FAIL' else 0)

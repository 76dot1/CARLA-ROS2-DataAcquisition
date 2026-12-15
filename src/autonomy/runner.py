"""One tick owner; visible, real-time-paced M1 closed-loop execution."""
from dataclasses import asdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from .adapters.carla_adapter import CarlaAdapter
from .behavior import decide,BehaviorConfig
from .controller import Controller,endpoint_target
from .evaluation import evaluate
from .route import Route
from .types import Point,RouteProgress,WorldState


DIAGNOSTIC_PATH = Path(__file__).resolve().parents[2]/'results/m1/collision-diagnostic.json'


def diagnostic_proof(path, map_name):
    """Validate recorded contact evidence, not current code or sensor delivery."""
    raw = path.read_bytes()
    proof = json.loads(raw)
    env, probe = proof['environment'], proof['probe']
    if (proof['status'] != 'PASS' or probe['status'] != 'PASS'
            or proof['cleanup']['ok'] is not True or probe['obstacle_absent'] is not True):
        raise ValueError('Collision diagnostic did not pass')
    if (env['client_version'], env['server_version'], env['map']) != ('0.9.16', '0.9.16', map_name):
        raise ValueError('Collision diagnostic environment mismatch')
    obstacle = probe['obstacle_id']
    if type(obstacle) is not int or obstacle <= 0:
        raise ValueError('Invalid diagnostic obstacle')
    events = probe['events']
    if not isinstance(events, list) or not events:
        raise ValueError('Missing diagnostic contact')
    matched = False
    for event in events:
        if (type(event['frame']) is not int or event['frame'] < 0
                or type(event['other_actor_id']) is not int
                or any(type(event[k]) not in (int, float) or not math.isfinite(event[k])
                       or event[k] < 0 for k in ('timestamp_s', 'impulse'))):
            raise ValueError('Invalid diagnostic event')
        matched |= event['other_actor_id'] == obstacle
    if not matched:
        raise ValueError('No contact with diagnostic obstacle')
    return {'status': 'PASS', 'sha256': hashlib.sha256(raw).hexdigest(),
            'validation_scope': 'recorded contact and environment; not current code attestation'}


def record_error(meta, stage, exc):
    meta['errors'].append({'stage': stage, 'type': type(exc).__name__, 'message': str(exc)})


def merge_collisions(meta, events):
    if not isinstance(events, list):
        raise ValueError('Collision query did not return a list')
    for event in events:
        if event not in meta['collisions']:
            meta['collisions'].append(event)


def save_result(output, meta):
    """Only publish complete JSON; preserve partial files on storage failure."""
    try:
        data = json.dumps(meta, indent=2, allow_nan=False)
        temporary = output/'result.json.tmp'
        temporary.write_text(data, encoding='utf-8')
        temporary.replace(output/'result.json')
    except Exception as exc:
        record_error(meta, 'result_save', exc)
        meta['status'] = 'FAIL'
        print(f'Result save failed at {output}: {type(exc).__name__}: {exc}', file=sys.stderr)


def run(config,output,host,cruise_speed=None,offset=0,interrupt_at=None,capture=False,*,adapter_factory=None):
    output.mkdir(parents=True,exist_ok=False)
    (output/'frames').mkdir()
    root=Path(__file__).resolve().parents[2]
    hashes={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in ('src','config') for p in sorted((root/folder).rglob('*')) if p.is_file() and p.suffix in ('.py','.json')}
    meta={'status':'FAIL','started_at':datetime.now().astimezone().isoformat(),
          'scope':'M1 near-straight closed-loop; curved routes NOT_RUN',
          'hashes':hashes,'config':config,'offset_m':offset,'capture':capture,
          'capture_spec':'640x360 RGB 10Hz, PNG; observation only; 200MiB limit',
          'planned_interrupt_step':interrupt_at,'images':[], 'errors':[], 'collisions':[]}
    for key,args in (('commit',['rev-parse','HEAD']),('git_status',['status','--short'])):
        try:
            proc=subprocess.run(['git',*args],cwd=root,capture_output=True,text=True,timeout=5)
            meta[key]=proc.stdout.strip() if proc.returncode==0 else 'unavailable'
        except (OSError,subprocess.TimeoutExpired):meta[key]='unavailable'
    # Default M1 path is unchanged; M2-B injects a GT adapter with a logging-only tap.
    adapter=CarlaAdapter() if adapter_factory is None else adapter_factory()
    speed=cruise_speed if cruise_speed is not None else config['cruise_speed_mps']
    meta['cruise_speed_mps']=speed
    samples=[]
    wall_start=time.monotonic()
    outcome='FAIL'
    injected_interrupt=False
    stage='diagnostic'
    try:
        meta['collision_sensor_proof']=diagnostic_proof(DIAGNOSTIC_PATH, config['map'])
        stage='manifest'
        (output/'manifest.json').write_text(json.dumps(meta,indent=2,allow_nan=False),encoding='utf-8')
        stage='route'
        route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in config['route']])
        stage='connect'
        adapter.connect(host)
        stage='prepare'
        meta['environment']=adapter.prepare(config,offset,capture)
        env=meta['environment']
        if ((env['client_version'],env['server_version'],env['map']) != ('0.9.16','0.9.16',config['map'])
                or env['collision_listening'] is not True):
            raise ValueError('Prepared environment or collision subscription mismatch')
        stage='run'
        controller=Controller(meta['environment']['wheelbase_m'],meta['environment']['max_steer_rad'])
        ego=adapter.read_ego()
        start_time=ego.stamp.timestamp_s
        meta['initial_state']=asdict(ego)
        projection=route.project(ego.position)
        hint=projection.segment
        stop_ticks=0
        print(f"READY: vehicle={meta['environment']['vehicle_id']}, camera follows vehicle; start in 3 seconds",flush=True)
        time.sleep(3)
        loop_wall=time.monotonic()
        with (output/'samples.jsonl').open('w',encoding='utf-8') as stream:
            for step in range(2400):
                if step==interrupt_at:
                    injected_interrupt=True
                    raise KeyboardInterrupt('Injected interruption at tick boundary')
                if time.monotonic()-wall_start>300:raise TimeoutError('Wall-clock deadline')
                ego=adapter.read_ego()
                lead,signal=adapter.read_observations()
                projection=route.project(ego.position,hint)
                hint=projection.segment
                remaining=route.length-projection.s
                lookahead=4.+.3*ego.speed_mps
                route_state=RouteProgress(route.at(projection.s+lookahead),max(0.,min(1.,projection.s/route.length)),False,ego.stamp)
                world=WorldState(ego,lead,signal,route_state,ego.stamp)
                target=endpoint_target(decide(world,BehaviorConfig(cruise_speed_mps=speed)),remaining)
                command=controller.step(ego,target,config['dt'])
                adapter.apply_control(command)
                frame=adapter.tick()
                observed=adapter.read_ego()
                after=route.project(observed.position,hint)
                end_distance=math.hypot(observed.position.x_m-route.points[-1].x_m,observed.position.y_m-route.points[-1].y_m)
                sample={'step':step,'input_frame':ego.stamp.frame,'frame':frame,
                        'simulation_seconds':observed.stamp.timestamp_s,'elapsed_s':observed.stamp.timestamp_s-start_time,
                        'wall_seconds':time.monotonic()-loop_wall,'source':observed.stamp.source.value,'valid':observed.stamp.valid,
                        'x_m':observed.position.x_m,'y_m':observed.position.y_m,'yaw_rad':observed.yaw_rad,
                        'speed_mps':observed.speed_mps,'target_speed_mps':target.speed_mps,
                        'progress_m':after.s,'remaining_m':route.length-after.s,'cross_track_m':after.lateral,
                        'endpoint_distance_m':end_distance,'lane_margin_m':adapter.lane_margin(),
                        'behavior':target.behavior.value,'reasons':list(target.reasons),
                        'steer':command.steer,'throttle':command.throttle,'brake':command.brake}
                samples.append(sample)
                stream.write(json.dumps(sample,allow_nan=False)+'\n')
                stream.flush()
                if capture:
                    adapter.save_images(output/'frames',meta['images'])
                    if step%40==0 and sum(p.stat().st_size for p in (output/'frames').glob('*.png'))>200*1024**2:raise RuntimeError('Capture budget exceeded')
                merge_collisions(meta,adapter.events())
                if meta['collisions']:raise RuntimeError('Collision detected')
                if sample['lane_margin_m']<0:raise RuntimeError('Vehicle footprint outside lane')
                if abs(sample['cross_track_m'])>1:raise RuntimeError('Cross-track guard')
                if after.s<-.5 or after.s>route.length+1:raise RuntimeError('Route progress outside permitted range')
                if abs(sample['remaining_m'])<=1 and end_distance<=1 and observed.speed_mps<=.2:stop_ticks+=1
                else:stop_ticks=0
                if step%100==0:print(f"step={step} s={after.s:.1f} v={observed.speed_mps:.2f} cross={after.lateral:.3f}",flush=True)
                if stop_ticks>=20:
                    meta['terminal_behavior']='FINISHED'
                    break
                time.sleep(max(0.,(step+1)*config['dt']-(time.monotonic()-loop_wall)))
            else:raise TimeoutError('Simulation deadline')
        # Drain asynchronous collision/camera callbacks while preserving single tick ownership.
        stage='drain'
        adapter.emergency_brake()
        for _ in range(10):
            adapter.tick()
            time.sleep(.05)
            if capture:adapter.save_images(output/'frames',meta['images'])
        merge_collisions(meta,adapter.events())
        stage='evaluation'
        meta['evaluation']=evaluate(samples,speed,offset)
        outcome='PASS' if meta['evaluation']['pass'] is True else 'FAIL'
    except KeyboardInterrupt as exc:
        outcome='EXPECTED_INTERRUPT' if injected_interrupt else 'INTERRUPTED'
        meta['error']=str(exc)
        meta['interruption']={'kind':outcome,'message':str(exc),'stage':stage}
    except Exception as exc:
        meta['error']=f'{type(exc).__name__}: {exc}'
        record_error(meta,stage,exc)
    finally:
        try:adapter.emergency_brake()
        except Exception as exc:
            meta['brake_error']=str(exc)
            record_error(meta,'brake',exc)
        try:merge_collisions(meta,adapter.events())
        except Exception as exc:
            meta['collision_error']=str(exc)
            record_error(meta,'collision_query',exc)
        try:
            meta['cleanup']=adapter.close()
            merge_collisions(meta,meta['cleanup']['collisions'])
            if meta['cleanup']['collision_query_ok'] is not True:
                raise RuntimeError('Cleanup collision query incomplete')
        except Exception as exc:
            meta.setdefault('cleanup',{})['ok']=False
            record_error(meta,'cleanup',exc)
        meta['status']=(outcome if not meta['errors'] and not meta['collisions']
                        and meta['cleanup'].get('ok') is True else 'FAIL')
        meta['sample_count']=len(samples)
        meta['finished_at']=datetime.now().astimezone().isoformat()
        meta['wall_seconds']=time.monotonic()-wall_start
        save_result(output,meta)
    return meta

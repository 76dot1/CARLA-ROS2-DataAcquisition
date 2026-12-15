"""Fault injection and one-step controller sensitivity; never connects to CARLA."""
import argparse
import copy
from dataclasses import asdict,replace
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.localization import SensorEgoProvider,TimingPolicy
from autonomy.sensor_contract import GnssMeasurement,ImuMeasurement,SimulationClock
from autonomy.sensor_coordinates import MapGeoReference,PlanarMount,PROFILE
from autonomy.types import Point,Stamp,Source,EgoState,MotionTarget,Behavior
from autonomy.route import Route
from autonomy.controller import Controller,endpoint_target
from autonomy.shadow_metrics import distribution


def pair(frame,x=None):
    # Independent synthetic forward geolocation fixture, zero-origin Town02 profile.
    x=frame*.05 if x is None else x
    scale=6378137*.9996
    stamp=Stamp(Source.SENSOR,frame*.05,frame,True)
    return GnssMeasurement('g',0.,math.degrees(math.atan(math.sinh(x/scale))),0.,stamp),ImuMeasurement('i',math.pi/2,(0.,0.,9.81),(0.,0.,0.),stamp)


def fault_injections():
    report={}
    cases={'missing_gnss':'MISSING_MEASUREMENT','missing_imu':'MISSING_MEASUREMENT','missing_3_frames':'MISSING_MEASUREMENT',
           'duplicate':'DUPLICATE_FRAME','out_of_order':'OUT_OF_ORDER','delayed_timestamp':'STALE_MEASUREMENT',
           'future_frame':'FUTURE_MEASUREMENT','wrong_source':'INVALID_SOURCE','nan':'INVALID_GNSS','inf':'INVALID_IMU'}
    for name,expected in cases.items():
        provider=SensorEgoProvider(MapGeoReference(0,0,'Town02',PROFILE),PlanarMount(),TimingPolicy(.1,.1))
        initial=provider.update(*pair(1),SimulationClock(.05,1))
        provider.update(*pair(2),SimulationClock(.1,2))
        provider.update(*pair(3),SimulationClock(3*.05,3))
        g,i=pair(4)
        if name=='missing_gnss':g=None
        elif name=='missing_imu':i=None
        elif name=='missing_3_frames':g=i=None
        elif name=='duplicate':g,i=pair(3)
        elif name=='out_of_order':g,i=pair(2)
        elif name=='delayed_timestamp':g=replace(g,stamp=replace(g.stamp,timestamp_s=.01));i=replace(i,stamp=g.stamp)
        elif name=='future_frame':g,i=pair(5)
        elif name=='wrong_source':g=replace(g,stamp=replace(g.stamp,source=Source.GROUND_TRUTH))
        elif name=='nan':g=replace(g,latitude_deg=float('nan'))
        elif name=='inf':i=replace(i,compass_rad=float('inf'))
        invalid=[provider.update(g,i,SimulationClock(.2,4))]
        next_frame=5
        if name=='missing_3_frames':
            invalid.extend(provider.update(None,None,SimulationClock(f*.05,f)) for f in (5,6));next_frame=7
        first=provider.update(*pair(next_frame,100.),SimulationClock(next_frame*.05,next_frame))
        second=provider.update(*pair(next_frame+1,100.05),SimulationClock((next_frame+1)*.05,next_frame+1))
        ok=(initial.ego is None and all(r.status==expected and r.ego is None for r in invalid)
            and first.status=='INITIALIZING' and first.ego is None and second.status=='READY' and abs(second.ego.speed_mps-1)<1e-5)
        report[name]=dict(expected=expected,statuses=[r.status for r in invalid],no_state=all(r.ego is None for r in invalid),
            restart_status=first.status,recovery_status=second.status,recovery_speed=second.ego.speed_mps if second.ego else None,pass_=ok)
    return dict(status='PASS' if all(r['pass_'] for r in report.values()) else 'FAIL',cases=report,
                scope='Offline state/baseline validation only; actual vehicle emergency brake NOT_RUN')


def sensitivity(folder):
    rows=[json.loads(s) for s in (folder/'sensors/shadow.jsonl').read_text().splitlines()]
    config=json.loads((ROOT/'config/m1_route.json').read_text())
    environment=json.loads((folder/'gt_trial/run/result.json').read_text())['environment']
    route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in config['route']])
    ctl=Controller(environment['wheelbase_m'],environment['max_steer_rad']);hint=0
    cases={k:[] for k in ('lateral_plus','lateral_minus','longitudinal_plus','longitudinal_minus','speed_plus','speed_minus','yaw_plus','yaw_minus','combined')}
    def target(ego):
        projection=route.project(ego.position,hint)
        motion=MotionTarget(route.at(projection.s+4+.3*ego.speed_mps),20/3.6,False,Behavior.CRUISE,(),ego.stamp)
        return endpoint_target(motion,route.length-projection.s)
    for row in rows:
        g=row['gt'];ego=EgoState(Point(**g['position']),g['speed_mps'],g['yaw_rad'],Stamp(Source.GROUND_TRUTH,**{k:g['stamp'][k] for k in ('timestamp_s','frame','valid')}))
        projection=route.project(ego.position,hint);hint=projection.segment
        before=copy.deepcopy(ctl);nominal=ctl.step(ego,target(ego))
        for name,values in cases.items():
            dx=dy=dv=dyaw=0.
            if name.startswith('lateral') or name=='combined':
                amount=-.05 if name.endswith('minus') else .05
                dx,dy=-math.sin(ego.yaw_rad)*amount,math.cos(ego.yaw_rad)*amount
            elif name.startswith('longitudinal'):
                amount=-.05 if name.endswith('minus') else .05
                dx,dy=math.cos(ego.yaw_rad)*amount,math.sin(ego.yaw_rad)*amount
            if name.startswith('speed') or name=='combined':dv=-.15 if name.endswith('minus') else .15
            if name.startswith('yaw') or name=='combined':dyaw=-.01 if name.endswith('minus') else .01
            changed=replace(ego,position=Point(ego.position.x_m+dx,ego.position.y_m+dy,ego.position.z_m),speed_mps=max(0,ego.speed_mps+dv),yaw_rad=ego.yaw_rad+dyaw)
            command=copy.deepcopy(before).step(changed,target(changed))
            delta={k:abs(getattr(command,k)-getattr(nominal,k)) for k in ('steer','throttle','brake')}
            values.append(dict(**delta,frame=row['simulation_frame'],gt_speed_mps=ego.speed_mps,remaining_m=route.length-projection.s))
    return dict(scope='One-step response at logged GT states with nominal integral history; not a stability or closed-loop proof',
        perturbation=dict(position_m=.05,speed_mps=.15,yaw_rad=.01),
        cases={k:{field:distribution(r[field] for r in items) for field in ('steer','throttle','brake')} for k,items in cases.items()},
        moving_gt_over_1mps={k:{field:distribution(r[field] for r in items if r['gt_speed_mps']>1) for field in ('steer','throttle','brake')} for k,items in cases.items()},
        worst_cases={k:{field:max(items,key=lambda r:r[field]) for field in ('steer','throttle','brake')} for k,items in cases.items()})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    report=dict(fault_injection=fault_injections(),controller_sensitivity=sensitivity(args.input))
    (args.output/'offline-checks.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(report,allow_nan=False))
    raise SystemExit(0 if report['fault_injection']['status']=='PASS' else 1)

"""Explicit synthetic states, not simulated vehicle dynamics or actual evidence."""
from dataclasses import dataclass,replace
import importlib.util,json,math
from pathlib import Path
from types import SimpleNamespace
from autonomy.adapters.pi_straight_adapter import StraightPIAdapter
from autonomy.adapters.m1_session_adapter import WEATHER
from autonomy.m3_urban_ego import route_from
from autonomy.m3_pi_straight import make_control
from autonomy.sensor_contract import SimulationClock
from autonomy.types import EgoState,Point,Source,Stamp

ROOT=Path(__file__).resolve().parents[1]
def load(path):return json.loads((ROOT/path).read_text('utf-8'))
spec=importlib.util.spec_from_file_location('pi_straight_runner',ROOT/'scripts/run_m3_pi_straight.py')
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)

class Observer:
    def snapshot(self,host):
        return dict(client_version='0.9.16',server_version='0.9.16',map='Town02',
            actors={'vehicle.*':[],'walker.*':[],'sensor.*':[]},
            settings=dict(synchronous_mode=False,no_rendering_mode=False,fixed_delta_seconds=None),
            weather={k:0. for k in WEATHER},view=dict(location=dict(x=0.,y=0.,z=0.),rotation=dict(pitch=0.,yaw=0.,roll=0.)))

@dataclass
class VehicleCommand:
    steer:float=0.
    throttle:float=0.
    brake:float=0.

class Vehicle:
    def __init__(self):self.commands=[];self.fail=False
    def apply_control(self,command):
        if not isinstance(command,VehicleCommand):raise TypeError('VehicleControl required')
        self.commands.append(command)
        if self.fail:raise RuntimeError('SYNTHETIC_APPLY_FAILURE')

class Adapter(StraightPIAdapter):
    execution_scope='SYNTHETIC_OFFLINE'
    last=None;fault=None
    def __init__(self,folder,document):
        type(self).last=self;self.document=document;self.output=folder;self.route=route_from(document)
        self._carla=SimpleNamespace(VehicleControl=VehicleCommand);self._vehicle=Vehicle();self._snapshot=None
        self.frame=99;self.closed=False;self.worker_error=None;self.tick_requests=[];self.body_checks=[]
        self.phase='STARTUP';self.bodymargin=1.
    def connect(self):pass
    def prepare(self,config):
        if self.fault=='prepare':raise RuntimeError('SYNTHETIC_PREPARE_FAILURE')
        return dict(wheelbase_m=2.8604736328125,max_steer_rad=.7,front_bumper_m=2.439901828765869,
            physics={'synthetic':True},body_corners=self.document['body_corners_carla'],settings={'synthetic':True},
            weather='SYNTHETIC_CLEAR',client_version='0.9.16',server_version='0.9.16',collision_listening=True)
    def control_sensor_step(self):
        self.frame+=1;clock=SimulationClock(self.frame*.05,self.frame)
        t=max(0.,(self.frame-104)*.05)
        progress=min(max(0.,t-.05)*5.5,self.route.length-.20)
        speed=0. if t<=.05 or progress>=self.route.length-.20 else 5.5
        position=self.route.at(progress);proj=self.route.project(position,max(0,int(progress*2)-2))
        yaw=self.document['route'][proj.segment]['yaw_rad']
        stamp=Stamp(Source.DERIVED,clock.timestamp_s,clock.frame,True)
        self.ego=EgoState(position,speed,yaw,stamp)
        self._snapshot=SimpleNamespace(frame=clock.frame,timestamp=SimpleNamespace(elapsed_seconds=clock.timestamp_s))
        if self.fault=='sensor' and self.frame==110:self.ego=replace(self.ego,stamp=replace(stamp,valid=False))
        if self.fault=='clock' and self.frame==110:clock=SimulationClock(clock.timestamp_s+.1,clock.frame)
        if self.fault=='body' and self.frame==110:self.bodymargin=-.1
        if self.fault=='apply' and self.frame==110:self._vehicle.fail=True
        if self.fault=='traffic' and self.frame==110:raise RuntimeError('UNEXPECTED_DYNAMIC_TRAFFIC')
        if self.fault=='signal' and self.frame==110:raise RuntimeError('UNEXPECTED_RELEVANT_SIGNAL')
        if self.fault=='interrupt' and self.frame==110:raise KeyboardInterrupt('SYNTHETIC_INTERRUPT')
        if self.fault=='timeout' and self.frame==110:raise TimeoutError('SYNTHETIC_TIMEOUT')
        return clock,self.ego
    def evaluation_ego(self):
        return replace(self.ego,stamp=replace(self.ego.stamp,source=Source.GROUND_TRUTH,valid=True))
    def lane_margin(self):return self.bodymargin
    def close(self):
        self.closed=True
        if self.fault=='cleanup':raise RuntimeError('SYNTHETIC_CLEANUP_FAILURE')
        return dict(ok=True,collisions=[])


def metric_rows(speeds_kmh, *, dt=.05, distance_per_tick=.2, brakes=None):
    doc=load('config/m3_pi_straight_route.json');plan=load('config/m3_pi_straight_candidate.json')
    env=dict(wheelbase_m=2.86,max_steer_rad=.7,front_bumper_m=2.44)
    control=make_control(doc,env,plan);rows=[]
    for i,speed in enumerate(speeds_kmh):
        s=i*distance_per_tick;p=control.route.at(s)
        clock=SimulationClock(10+i*dt,200+i);stamp=Stamp(Source.DERIVED,clock.timestamp_s,clock.frame,True)
        ego=EgoState(p,speed/3.6,doc['route'][min(int(s*2),240)]['yaw_rad'],stamp)
        _,row=control.step(ego,{},clock)
        from dataclasses import asdict
        row.update(sensor_ego=asdict(ego),evaluation_only=dict(ego=asdict(replace(ego,stamp=replace(stamp,source=Source.GROUND_TRUTH))),whole_body_margin_m=1.),
                   attempted=True,returned=True,cycle_completed=True)
        # Explicit math fixtures: commands are assigned, not predicted vehicle response.
        row['command'].update(throttle=.1 if brakes is None or brakes[i]==0 else 0.,brake=0. if brakes is None else brakes[i])
        rows.append(row)
    return rows

def metric_result(policy='release_positive_on_target'):
    plan=load('config/m3_pi_straight_candidate.json');plan['controller_integral_policy']=policy
    return dict(scope='SYNTHETIC_OFFLINE',plan=plan,rows_complete=True,normal_endpoint=True,errors=[],secondary_errors=[],
                cleanup=dict(ok=True,collisions=[]),restoration=dict(ok=True),worker_error=None)

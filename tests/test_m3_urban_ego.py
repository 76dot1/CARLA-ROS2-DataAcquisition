import copy
from dataclasses import asdict
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest

from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.adapters.m1_session_adapter import WEATHER
from autonomy.adapters.m3_urban_ego import UrbanEgoAdapter,corner_margin
from autonomy.m3_signal_control import SignalSample
from autonomy.m3_urban_ego import UrbanEgoControl,bind_geometry,route_from,cache_signal
from autonomy.controller import Controller
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Point,Stamp,Source,EgoState,Signal,TrafficSignalObservation
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_m3_urban_ego as runner

ROOT=Path(__file__).resolve().parents[1]
def load(name):return json.loads((ROOT/name).read_text())
def sample(frame,color=Signal.GREEN,ident="467"):
    stamp=Stamp(Source.DERIVED,frame*.05,frame,True)
    return cache_signal(SignalSample(TrafficSignalObservation(True,color,10.,stamp),stamp,(1,1,4,4),{},0.,None),dict(identity=ident,actor_id=33 if ident=="467" else 44))
def small_doc():
    return dict(route=[dict(x_m=i*.5,y_m=0,z_m=0,yaw_rad=0,lane_width_m=4.) for i in range(21)],
                analysis=dict(junction_route_s=[2.5,3.]))
def bindings():
    return [dict(identity='467',actor_id=33,activate_s=0.,stop_s=2.),dict(identity='461',actor_id=44,activate_s=3.,stop_s=6.)]


class ControlTests(unittest.TestCase):
    def step(self,c,frame,x,color=Signal.GREEN,ident='467',startup=False):
        clock=SimulationClock(frame*.05,frame);ego=EgoState(Point(x,0),0.,0.,Stamp(Source.SENSOR,frame*.05,frame,True))
        return c.step(ego,{ident:sample(frame,color,ident)},clock,startup=startup)

    def test_two_targets_retire_and_green_not_inherited(self):
        c=UrbanEgoControl(small_doc(),bindings(),Controller(),.4)
        self.step(c,100,0,startup=True);self.step(c,101,0,startup=True)
        _,r=self.step(c,102,1.8);self.assertEqual(r['retired_signals'],1)
        _,r=self.step(c,103,2.4);self.assertFalse(r['signal']['relevant'])
        _,r=self.step(c,104,3.,ident='461');self.assertEqual(r['signal']['state'],'unknown');self.assertEqual(r['green_count'],1)
        _,r=self.step(c,105,3.,ident='461');self.assertEqual(r['signal']['state'],'green')

    def test_missing_and_stale_abort_not_cruise(self):
        for mode in ('missing','stale'):
            c=UrbanEgoControl(small_doc(),bindings(),Controller(),.4)
            clock=SimulationClock(5.,100);ego=EgoState(Point(0,0),0,0,Stamp(Source.SENSOR,5.,100,True))
            cmd,r=c.step(ego,{} if mode=='missing' else {'467':sample(94)},clock)
            self.assertEqual(cmd.brake,1);self.assertEqual(r['mode'],'ABORT')

    def test_explicit_disabled_and_panel_actual_caps(self):
        c=UrbanEgoControl(small_doc(),bindings(),Controller(),.4)
        self.step(c,100,0,startup=True);_,r=self.step(c,101,0)
        self.assertIsNone(r['lead']);self.assertEqual(r['lead_mode'],'DISABLED_BY_SCENARIO')
        self.assertIn('lead=DISABLED',r['panel']);self.assertEqual(r['target']['speed_mps'],min(v for v in r['caps'].values() if v is not None))

    def test_b_stop_distinct_from_endpoint(self):
        c=UrbanEgoControl(small_doc(),bindings(),Controller(),.4);c.manager.index=1
        _,r=self.step(c,100,3.6,Signal.RED,'461')
        self.assertEqual(r['mode'],'STOP_SIGNAL');self.assertIn('signal',r['binding']);self.assertNotIn('endpoint',r['binding'])


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.doc=load('config/m3_urban_town02_candidate.json');self.ref=load('config/m3_urban_signal_reference.json')['signals']
        self.current=[dict(r,actor_id=900+i,group_ids=[900+i]) for i,r in enumerate(self.ref)]

    def test_fresh_ids_and_real_stop_not_landmark(self):
        b=bind_geometry(self.doc,self.ref,self.current)
        self.assertEqual([x['actor_id'] for x in b],[900,901]);self.assertAlmostEqual(b[0]['stop_s'],52.318105,places=5)
        self.assertAlmostEqual(b[1]['stop_s'],104.266655,places=5)

    def test_ambiguous_missing_and_geometry_mismatch_block(self):
        for current in (self.current[:1],self.current+[self.current[0]]):
            with self.assertRaises(ValueError):bind_geometry(self.doc,self.ref,current)
        cur=copy.deepcopy(self.current);cur[0]['lamp_boxes'][0][0][0]+=.001
        with self.assertRaises(ValueError):bind_geometry(self.doc,self.ref,cur)

    def test_whole_body_corner_outside_not_center_only(self):
        doc=small_doc();route=route_from(doc)
        vertices=[[2+x,y,z] for x in (-1,1) for y in (-.9,.9) for z in (0,1)]
        self.assertGreater(corner_margin(doc,route,vertices),0)
        vertices[0][1]=2.1;self.assertLess(corner_margin(doc,route,vertices),0)

    def test_actual_adapter_constructor_and_default_follow(self):
        with tempfile.TemporaryDirectory() as td:
            a=UrbanEgoAdapter(Path(td),self.doc,self.ref,load('config/m3_signal_hsv_temporary.json'))
            self.assertIs(a.apply_control.__func__,CarlaAdapter.apply_control)
            self.assertIs(a.follow_view.__func__,CarlaAdapter.follow_view)
            self.assertIsInstance(a.samples,dict);self.assertTrue(callable(a.samples_writer))
            a.finish_observer()

    def test_registration_uses_fresh_actor_geometry_no_mutation(self):
        class Light:
            def __init__(self,ref,ident):self.ref=ref;self.id=ident
            def get_opendrive_id(self):return self.ref['xodr_id']
            def get_group_traffic_lights(self):return [self]
            def get_stop_waypoints(self):
                return [NS(road_id=w['road'],lane_id=w['lane'],s=w['s'],transform=NS(location=NS(x=w['xyz'][0],y=-w['xyz'][1],z=w['xyz'][2]))) for w in self.ref['stop_waypoints']]
            def get_light_boxes(self):
                class Box:
                    def __init__(self,points):self.points=points
                    def get_world_vertices(self,transform):return [NS(x=x,y=-y,z=z) for x,y,z in self.points]
                return [Box(points) for points in self.ref['lamp_boxes']]
        lights=[Light(r,900+i) for i,r in enumerate(self.ref)]
        class Actors:
            def filter(self,pattern):return lights
        class World:
            def get_actors(self):return Actors()
        with tempfile.TemporaryDirectory() as td:
            a=UrbanEgoAdapter(Path(td),self.doc,self.ref,load('config/m3_signal_hsv_temporary.json'))
            a._world=World();a._carla=NS(Transform=lambda:None)
            result=a.register_static_target();self.assertEqual(result['signal_mutations'],0)
            self.assertEqual(json.loads((Path(td)/'registered-targets.json').read_text())['bindings'][1]['actor_id'],901)
            a.finish_observer()

    def test_real_rgb_drain_same_frame_and_target_switch(self):
        from autonomy.m3_raw import FrontRgbPacket
        with tempfile.TemporaryDirectory() as td:
            a=UrbanEgoAdapter(Path(td),self.doc,self.ref,load('config/m3_signal_hsv_temporary.json'))
            a.bindings=bind_geometry(self.doc,self.ref,self.current);a.front_bumper=2.4399018288
            stamp=Stamp(Source.SENSOR,5.,100,True);p=self.doc['route'][0]
            ego=EgoState(Point(p['x_m'],p['y_m'],p['z_m']),0,p['yaw_rad'],stamp)
            packet=FrontRgbPacket('camera','cfg',stamp,1.,1280,720,90.,'BGRA8',bytes(1280*720*4))
            a.frames[100]=dict(timestamp_s=5.,ego=ego)
            a.pending_rgb.put_nowait(packet);a.drain_observer()
            self.assertEqual(a.samples['467'].observation.stamp.frame,100)
            self.assertEqual(a.samples['467'].observation.state,Signal.UNKNOWN)
            a.active_index=1;a.pending_rgb.put_nowait(packet);a.drain_observer()
            self.assertIn('461',a.samples) # B pre-observation; never an A fallback.
            self.assertEqual(a.samples['461'].target_identity,'461')
            rows=[json.loads(s) for s in (Path(td)/'signal-frames.jsonl').read_text().splitlines()]
            self.assertEqual(len(rows),2);self.assertEqual(rows[0]['signal_id'],'467')
            a.finish_observer()

    @unittest.skipUnless(os.environ.get('URBAN_XODR'),'explicit installed local map dependency')
    def test_live_prepare_validator_and_junction_whole_body(self):
        import carla
        road_map=carla.Map('Town02-local',Path(os.environ['URBAN_XODR']).read_text())
        with tempfile.TemporaryDirectory() as td:
            a=UrbanEgoAdapter(Path(td),self.doc,self.ref,load('config/m3_signal_hsv_temporary.json'))
            a.bindings=bind_geometry(self.doc,self.ref,self.current);a._road_map=road_map;a._carla=carla
            gate=a.validate_prepared_route(road_map,self.doc['route'],carla.Location,[])
            self.assertEqual(gate['points'],213)
            class Box:
                def __init__(self):self.vertices=[]
                def get_world_vertices(self,t):return self.vertices
            class Vehicle:
                def __init__(self):self.bounding_box=Box()
                def get_transform(self):return None
            a._vehicle=Vehicle();margins=[]
            for p in self.doc['route']:
                vertices=[]
                for x in (-2.4524798393,2.4399018288):
                    for y in (-.9183651805,.9183651805):
                        for z in (0.,1.):
                            wx=p['x_m']+x*math.cos(p['yaw_rad'])-y*math.sin(p['yaw_rad'])
                            wy=p['y_m']+x*math.sin(p['yaw_rad'])+y*math.cos(p['yaw_rad'])
                            vertices.append(carla.Location(x=wx,y=-wy,z=z))
                a._vehicle.bounding_box.vertices=vertices;margins.append(a.lane_margin())
            self.assertGreater(min(margins),0.)
            # Same center cannot hide a corner outside the approved strip.
            a._vehicle.bounding_box.vertices[0].x+=8
            self.assertLess(a.lane_margin(),0.)
            a.finish_observer()


class RunnerTests(unittest.TestCase):
    def run_case(self,fail=False,bad_display=False):
        class Actor:
            def __init__(self):self.calls=[]
            def apply_control(self,cmd):
                if fail and len(self.calls)==4:raise RuntimeError('INJECTED_ACTUATOR_FAILURE')
                self.calls.append(cmd)
        class Adapter(UrbanEgoAdapter):
            instance=None
            def __init__(self,folder,document,reference,policy):
                Adapter.instance=self;self._vehicle=Actor();self._carla=NS(VehicleControl=lambda **kw:NS(**kw))
                self.frame=100;self.samples={};self.bindings=bindings();self.front_bumper=.4
                self.callback_counts={};self.worker_error=None;self.tick_requests=[];self.body_checks=[]
                self.first_writer=NS(ledger=[]);self.closed=False
                self._snapshot=NS(frame=100,timestamp=NS(elapsed_seconds=5.))
            def connect(self):pass
            def register_static_target(self):return dict(bindings=self.bindings)
            def prepare(self,config):return dict(wheelbase_m=2.85,max_steer_rad=.7)
            def clock(self):return SimulationClock(self.frame*.05,self.frame)
            def control_sensor_step(self):
                self.frame+=1;n=self.frame-101;x=0 if n<4 else 1.8 if n==4 else 3.6
                self._snapshot=NS(frame=self.frame,timestamp=NS(elapsed_seconds=self.frame*.05))
                self.ego=EgoState(Point(x,0),0,0,Stamp(Source.SENSOR,self.frame*.05,self.frame,True))
                self.samples={'467':sample(self.frame),'461':sample(self.frame,Signal.RED,'461')}
                return self.clock(),self.ego
            def evaluation_ego(self):return self.ego
            def lane_margin(self):return 1.
            def close(self):self.closed=True;return dict(ok=True)
            def finish_observer(self):pass
        class Observer:
            def snapshot(self,host,*,prepare_town02=False):
                return dict(client_version='0.9.16',server_version='0.9.16',map='Town02',actors={'vehicle.*':[],'walker.*':[],'sensor.*':[]},
                    settings=dict(synchronous_mode=False,no_rendering_mode=False,fixed_delta_seconds=None),weather={k:0 for k in WEATHER},
                    view=dict(location=dict(x=0,y=0,z=0),rotation=dict(pitch=0,yaw=0,roll=0)))
        def display(s):
            if bad_display:raise OSError('DISPLAY_ERROR')
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);doc=p/'route.json';doc.write_text(json.dumps(small_doc()))
            plan=load('config/m3_urban_ego_only.json');plan.update(route_file=str(doc),signal_reference=str(ROOT/plan['signal_reference']),policy_file=str(ROOT/plan['policy_file']),max_ticks=40)
            cfg=p/'cfg.json';cfg.write_text(json.dumps(plan));out=p/'out'
            r=runner.execute(out,cfg,adapter_factory=Adapter,observer_factory=Observer,display=display)
            rows=[json.loads(x) for x in (out/'control.jsonl').read_text().splitlines()]
            self.assertEqual(json.loads(json.dumps(r,allow_nan=False)),json.loads((out/'result.json').read_text()))
        self.assertTrue(Adapter.instance.closed)
        return r,rows,Adapter.instance

    def test_actual_runner_start_normal_apply_json_cleanup(self):
        r,rows,a=self.run_case();self.assertEqual(r['status'],'PASS_PENDING_SERVER_EXIT')
        self.assertEqual(rows[0]['mode'],'STARTUP');self.assertEqual(r['b_red_stop'],'OBSERVED_NORMAL_STOP_SIGNAL')
        self.assertIs(a.apply_control.__func__,CarlaAdapter.apply_control)
        for row,cmd in zip(rows,a._vehicle.calls):
            self.assertEqual(cmd.steer,-row['command']['steer']);self.assertEqual(cmd.brake,row['command']['brake'])
            self.assertEqual(cmd.throttle,row['command']['throttle']);self.assertTrue(row['cycle_completed'])

    def test_failure_records_primary_and_attempts_cleanup(self):
        r,rows,a=self.run_case(fail=True);self.assertEqual(r['status'],'FAIL')
        self.assertIn('INJECTED_ACTUATOR_FAILURE',r['errors'][0]);self.assertEqual(r['completed_cycles'],4)
        self.assertTrue(rows[-1]['attempted']);self.assertFalse(rows[-1]['returned'])

    def test_display_independent(self):
        r,rows,_=self.run_case();other,new,_=self.run_case(bad_display=True)
        self.assertEqual(r['status'],other['status']);
        for group in (rows,new):
            for row in group:
                for key in ('control_consume_monotonic','cache_inserted_monotonic'):row.pop(key,None)
        self.assertEqual(rows,new)


if __name__=='__main__':unittest.main()

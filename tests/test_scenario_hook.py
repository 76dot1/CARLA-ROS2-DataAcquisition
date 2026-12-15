"""One OSC hook path with explicit CARLA/model doubles; never a Client."""
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace as NS
import tempfile
import unittest

from autonomy.adapters.scenario_session import ScenarioSession
from autonomy.adapters.scenario_sensors import BorrowedSensorLease
from autonomy.m3_vehicle_detection import DetectorMetadata, DetectionBatch, RawDetection
from autonomy.types import Point, Source, Stamp
from autonomy.scenario_evaluation import StopSample, StationaryLeadEvaluation
from test_m2_localization import measurements

ROOT=Path(__file__).resolve().parents[1]


class Backend:
    metadata=DetectorMetadata('test','explicit-synthetic','cpu','test','0'*64)
    def detect(self,image):
        return DetectionBatch('SUCCESS',image.origin,self.metadata,
            (RawDetection((0.,0.,1280.,720.),'car',.99,2),),True)
    def close(self):self.closed=True


class Sensor:
    def __init__(self,sid,bp,parent):
        self.id,self.type_id,self.parent=sid,bp.name,parent
        self.attributes=dict(bp.attributes);self.is_alive=True;self.stopped=False
    def listen(self,callback):self.callback=callback
    def stop(self):self.stopped=True
    def destroy(self):self.is_alive=False;return True


class Blueprint:
    def __init__(self,name):self.name=name;self.attributes={}
    def has_attribute(self,key):return True
    def set_attribute(self,key,value):self.attributes[key]=value


class Ego:
    id=17;type_id='vehicle.lincoln.mkz_2020';is_alive=True
    attributes={'role_name':'hero'}
    def __init__(self,world):
        self.world=world
        self.bounding_box=NS(get_local_vertices=lambda:[NS(x=x,y=y,z=z) for x in [-2.45,2.44] for y in [-.92,.92] for z in [0.,1.49]])
    def get_world(self):return self.world
    def apply_control(self,*a):raise AssertionError('NO_ACTUATION')
    def destroy(self):raise AssertionError('BORROWED_EGO_NEVER_DESTROYED')


class World:
    id=3
    def __init__(self):
        self.frame=0;self.sensors=[];self.ego=Ego(self);self.fail_spawn=None
    def get_map(self):
        return NS(name='Town02',to_opendrive=lambda:'<OpenDRIVE><header><geoReference>+proj=tmerc +lat_0=0 +lon_0=0 +k=0.9996 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs</geoReference></header></OpenDRIVE>')
    def get_settings(self):return NS(synchronous_mode=True,fixed_delta_seconds=.05)
    def get_actor(self,sid):return self.ego if sid==self.ego.id else None
    def get_snapshot(self):return NS(frame=self.frame,timestamp=NS(elapsed_seconds=self.frame*.05),find=lambda sid:self.ego if sid==self.ego.id and self.ego.is_alive else None)
    def get_blueprint_library(self):return NS(find=Blueprint)
    def spawn_actor(self,bp,mount,attach_to):
        assert bp.name.startswith('sensor.') and attach_to is self.ego
        if bp.name==self.fail_spawn:raise RuntimeError('SPAWN_FAILURE')
        s=Sensor(100+len(self.sensors),bp,attach_to);self.sensors.append(s);return s
    def tick(self):raise AssertionError('NO_PROJECT_TICK')
    def emit(self,*,invalid_time=False):
        self.frame+=1;t=self.frame*.05
        g,i=measurements(self.frame,t,Point(136.50137329101562-self.frame*.05,-105.44943237304688),3.140912482247387)
        radar=[NS(depth=10.+n*.01,azimuth=0.,altitude=0.,velocity=-1.) for n in range(8)]
        class Radar(list):pass
        data=Radar(radar);data.frame=self.frame;data.timestamp=t
        for sensor in self.sensors:
            if not sensor.is_alive:continue
            if sensor.type_id.endswith('gnss'):value=NS(frame=self.frame,timestamp=t,latitude=g.latitude_deg,longitude=g.longitude_deg,altitude=g.altitude_m)
            elif sensor.type_id.endswith('imu'):value=NS(frame=self.frame,timestamp=t,compass=i.compass_rad,accelerometer=NS(x=0.,y=0.,z=0.),gyroscope=NS(x=0.,y=0.,z=0.))
            elif sensor.type_id.endswith('rgb'):value=NS(frame=self.frame,timestamp=t+(.01 if invalid_time else 0.),width=1280,height=720,fov=90.,raw_data=b'\0'*(1280*720*4))
            else:value=data
            sensor.callback(value)


API=NS(Transform=lambda location=None:NS(location=location),Location=lambda **kw:NS(**kw))


class HookTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.folder=Path(self.tmp.name)
        self.world=World();self.current=self.world
        self.session=ScenarioSession('test-'+self.tmp.name,self.world,lambda:self.current,ROOT,self.folder/'run',
            lambda w,e,p:BorrowedSensorLease(w,e,p,carla_api=API,project_root=ROOT,session_id='test',backend=Backend()))
        self.loop=None
    def tearDown(self):
        if self.loop:self.loop.close()
        self.session.close();self.tmp.cleanup()
    def test_sensor_callback_doubles_provider_core_and_owned_cleanup(self):
        self.loop=self.session.claim(self.world.ego)
        self.assertEqual(1.,self.loop.step().brake)
        self.world.emit();self.assertEqual(1.,self.loop.step().brake)
        self.world.emit();command=self.loop.step()
        self.assertEqual('READY',self.loop.gate.state)
        from autonomy.controller import Controller
        from autonomy.m3_follow import SensorFollowControl
        from autonomy.sensor_contract import SimulationClock
        direct=SensorFollowControl(self.loop.bridge.follow.route,Controller(*self.loop.bridge._geometry))
        expected,detail=direct.step(self.loop.bridge.follow.world.ego,self.loop.lease.front.latest,SimulationClock(.1,2))
        self.assertTrue(self.loop.bridge.follow.world.lead.exists)
        self.assertEqual('FOLLOW',detail['behavior']);self.assertEqual(expected,command)
        self.assertEqual(2,command.stamp.frame)
        result=self.loop.close();self.assertEqual([],result['sensors']['errors'])
        self.assertTrue(self.world.ego.is_alive);self.assertTrue(all(not s.is_alive for s in self.world.sensors))
    def test_source_chain_four_origins_retained(self):
        self.loop=self.session.claim(self.world.ego);self.world.emit();self.loop.step();self.world.emit();self.loop.step()
        import json
        row=json.loads((self.session.output/'commands.jsonl').read_text().splitlines()[-1])
        self.assertEqual(4,len(row['detail']['ego_estimate']['origins']))
        self.assertFalse(row['applied'])
    def test_sensor_time_error_aborts_and_cleans(self):
        self.loop=self.session.claim(self.world.ego);self.world.emit(invalid_time=True)
        with self.assertRaisesRegex(RuntimeError,'FRAME_TIME'):self.loop.step()
        self.assertTrue(self.loop.closed);self.assertEqual(1.,self.loop.last_command.brake)
    def test_duplicate_tick_and_controller_blocked(self):
        self.loop=self.session.claim(self.world.ego)
        with self.assertRaisesRegex(RuntimeError,'DUPLICATE_EGO'):self.session.claim(self.world.ego)
        self.loop.step()
        with self.assertRaisesRegex(RuntimeError,'DUPLICATE_OR_MISSING_TICK'):self.loop.step()
    def test_world_reload_or_actor_loss(self):
        for kind in ('world','actor','role'):
            with self.subTest(kind=kind):
                if kind=='world':self.current=NS(id=900)
                if kind=='actor':self.world.ego.is_alive=False
                if kind=='role':self.world.ego.attributes={'role_name':'lead'}
                with self.assertRaises(RuntimeError):self.session.validate(self.world.ego)
                self.current=self.world;self.world.ego.is_alive=True;self.world.ego.attributes={'role_name':'hero'}
    def test_partial_sensor_spawn_failure_cleans_only_owned(self):
        self.world.fail_spawn='sensor.camera.rgb'
        with self.assertRaisesRegex(RuntimeError,'SPAWN_FAILURE'):self.session.claim(self.world.ego)
        self.assertEqual(2,len(self.world.sensors));self.assertTrue(all(not s.is_alive for s in self.world.sensors))
        self.assertTrue(self.world.ego.is_alive)

    def test_stop_failure_still_destroys_all_owned_sensors(self):
        self.loop=self.session.claim(self.world.ego)
        def fail():raise RuntimeError('CALLBACK_STOP_FAILURE')
        self.world.sensors[-1].stop=fail
        result=self.loop.close()
        self.assertEqual(1,len(result['sensors']['errors']))
        self.assertIn('STOP:CALLBACK_STOP_FAILURE',result['sensors']['errors'][0])
        self.assertTrue(all(not s.is_alive for s in self.world.sensors))

    def test_interrupt_or_record_failure_still_closes_owned_resources(self):
        self.loop=self.session.claim(self.world.ego)
        def fail(*a):raise OSError('DISK_WRITE_FAILURE')
        self.loop.record=fail
        with self.assertRaisesRegex(OSError,'DISK_WRITE_FAILURE'):self.loop.step()
        self.assertTrue(self.loop.closed)
        self.assertTrue(all(not s.is_alive for s in self.world.sensors))

    def test_invalid_detector_result_never_reaches_acceleration(self):
        self.loop=self.session.claim(self.world.ego)
        self.world.emit();self.loop.step()
        def invalid(image):return DetectionBatch('SUCCESS',replace(image.origin,
            stamp=replace(image.origin.stamp,source=Source.GROUND_TRUTH)),Backend.metadata,(),True)
        self.loop.lease.backend.detect=invalid
        self.world.emit()
        with self.assertRaisesRegex(RuntimeError,'DETECTOR'):self.loop.step()
        self.assertEqual(0.,self.loop.last_command.throttle)
        self.assertEqual(1.,self.loop.last_command.brake)
        self.assertTrue(self.loop.closed)


class EvaluationTests(unittest.TestCase):
    def samples(self,applied=True):
        for frame in range(1,44):
            moving=frame<20;progress=min(frame*.1,2.)
            yield StopSample(Stamp(Source.GROUND_TRUTH,frame*.05,frame,True),
                1. if moving else .1,1. if moving else .1,0.,progress,progress,
                10.-progress,1.,0.,90.,0,True,applied,True,True)
    def finish(self,e):return e.finish(owned_sensors_clean=True,scenario_actors_clean=True,world_restored=True,runner_exit_ok=True,server_exit_ok=True,ports_released=True)
    def test_only_complete_approved_synthetic_evidence_passes(self):
        e=StationaryLeadEvaluation(criteria_approved=True)
        for s in self.samples():e.observe(s)
        self.assertEqual('PASS',self.finish(e)['status'])
        self.assertEqual('NOT_PASSED',e.finish(owned_sensors_clean=False,scenario_actors_clean=True,world_restored=True,runner_exit_ok=True,server_exit_ok=True,ports_released=True)['status'])
    def test_no_start_no_actuation_or_no_approval_never_pass(self):
        for mode in ('no_start','proposal','unapproved','collision','finalization'):
            e=StationaryLeadEvaluation(criteria_approved=mode!='unapproved')
            for s in self.samples(applied=mode!='proposal'):
                if mode=='no_start':s=replace(s,sensor_speed_mps=0.,gt_speed_mps=0.,sensor_progress_m=0.,gt_progress_m=0.,gap_m=10.)
                if mode=='collision' and s.stamp.frame==10:s=replace(s,collisions=1)
                if mode=='finalization' and s.stamp.frame>=20:s=replace(s,normal_control=False)
                e.observe(s)
            self.assertEqual('NOT_PASSED',self.finish(e)['status'],mode)


if __name__=='__main__':unittest.main()

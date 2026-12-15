"""Only the two resume07 boundaries. Explicit doubles, no CARLA/RPC imports."""
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace as NS
import tempfile
import unittest

from autonomy.adapters.scenario_actuation import ScenarioActuation
from autonomy.adapters.scenario_preparation import ActorPreparation
from autonomy.adapters.scenario_session import ScenarioSession
from autonomy.adapters.scenario_lifecycle import LifecycleJournal, restore_world
from autonomy.adapters.scenario_runtime import runner_type
from autonomy.m2_readiness import brake_candidate
from autonomy.route import Route
from autonomy.sensor_contract import EgoEstimate, SimulationClock
from autonomy.types import Point
from test_scenario_actuation import World, API, APPROVED_SYNTHETIC, transform
from test_scenario_runtime import approved
import test_scenario_bridge as bridge_fixtures

ROOT=Path(__file__).resolve().parents[1]


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=Path(self.temp.name)
        self.world=World();self.world.ego.z=.38;self.world.lead.z=.58
        for actor in (self.world.ego,self.world.lead):
            actor.vz=0.
            def pose(a=actor):
                p=transform(a.x,a.y);p.location.z=a.z;return p
            actor.get_transform=pose
            actor.get_velocity=lambda a=actor:NS(x=a.speed,y=0.,z=a.vz)
        cfg=json.loads((ROOT/'config/scenarios/m4_town02_stationary_lead.json').read_text())
        for role,x in (('hero',0.),('lead',14.)):
            cfg['actors'][role].update(carla_x_m=x,carla_y_m=0.)
        self.prep=ActorPreparation(cfg,0.)
        self.b=ScenarioActuation(self.world,self.world.ego,self.world.lead,Route([Point(0,0),Point(90,0)]),self.folder,
            carla_api=API,session_id='prep',validate_session=lambda a:None,exclusive_writer_check=lambda:True,
            criteria=APPROVED_SYNTHETIC,enabled=True,preparation=self.prep)
        self.b.arm('prep')
    def tearDown(self):self.b.close();self.temp.cleanup()
    def step(self,frame):
        self.world.frame=frame;c=SimulationClock(1.+(frame-20)*.05,frame)
        return self.b.step(brake_candidate(c),None,None,c,{'state':'PHYSICS_SETTLING'},ready=False)

    def test_recorded_fall_brakes_without_normal_stationary_lead_abort(self):
        self.world.ego.vz=-2.4500002861;self.world.lead.vz=-1.4700001478
        row=self.step(20)
        self.assertIsNone(row['abort_reason']);self.assertFalse(self.prep.ready)
        self.assertFalse(row['normal_sensor_control']);self.assertEqual(0,self.b.evaluation.samples)
        self.assertEqual((0.,1.),(row['final_command']['throttle'],row['final_command']['brake']))

    def test_continuous_one_second_both_actors_and_normal_guard_returns(self):
        for frame in range(20,30):self.step(frame)
        self.world.lead.vz=-.3;self.step(30);self.world.lead.vz=0.
        for frame in range(31,51):self.step(frame);self.assertFalse(self.prep.ready)
        self.step(51);self.assertTrue(self.prep.ready)
        self.world.lead.vz=.3
        self.assertIn('STATIONARY_LEAD_MOVED',self.step(52)['abort_reason'])

    def test_timeout_horizontal_drift_invalid_height_and_nonfinite_fail_closed(self):
        for frame in range(20,61):
            self.world.lead.vz=-.3;self.assertIsNone(self.step(frame)['abort_reason'])
        row=self.step(61);self.assertIn('PHYSICS_SETTLING_TIMEOUT',row['abort_reason'])
        self.assertFalse(self.b.evaluation.hold.passed());self.assertEqual(0,self.b.evaluation.samples)
        for change,expected in (({'speed':.21},'HORIZONTAL'),({'x':14.51},'POSITION'),
                                ({'z':-.01},'POSITION'),({'vz':float('nan')},'NONFINITE')):
            p=ActorPreparation({'actors':self.prep.actors,'initial_gap_tolerance_m':.5,
                'evaluation_contract':{'normal_sensor_and_gt_stop_mps':.2,'continuous_hold_s':1.}},0.)
            self.world.lead.x=14.;self.world.lead.z=.2;self.world.lead.speed=0.;self.world.lead.vz=0.
            from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
            gap=M3DetectorAdapter.gap_gt_record(NS(_vehicle=self.world.ego,lead=self.world.lead),self.world.ego,self.world.lead)
            # Invalid input reaches the pure guard directly; the actual extractor
            # already rejects NaN velocity before a GT record can be constructed.
            for k,v in change.items():
                if k in ('x','z'):
                    position=list(gap['lead_transform']['location_m']);position[0 if k=='x' else 2]=v
                    gap['lead_transform']['location_m']=position
                else:
                    velocity=list(gap['lead_gt_velocity_world_mps']);velocity[0 if k=='speed' else 2]=v
                    gap['lead_gt_velocity_world_mps']=velocity
            self.assertIn(expected,p.observe(SimulationClock(0.,0),gap,{'ego':True,'lead':True})[0])

    def test_ready_proposal_cannot_bypass_settling(self):
        self.world.frame=21;c=SimulationClock(1.05,21)
        with self.assertRaisesRegex(RuntimeError,'SETTLING_NOT_COMPLETE'):
            self.b.step(brake_candidate(c),None,None,c,{},ready=True)
        self.assertFalse(any(cmd.throttle for cmd in self.world.ego.commands))

    def test_session_defers_sensors_and_returns_each_tick_then_uses_existing_gate(self):
        base_map=self.world.get_map
        self.world.get_map=lambda:NS(name='Carla/Maps/Town02',get_waypoint=base_map().get_waypoint)
        self.world.get_actor=lambda identity:self.world.ego if identity==3 else self.world.lead
        events=[];leases=[]
        class Lease:
            def __init__(lease):
                lease.start_clock=SimulationClock(1.+(self.world.frame-20)*.05,self.world.frame)
                lease.reads=0;lease.closed=False
            def read(lease,c):
                lease.reads+=1;events.append(('read',c.frame))
                if lease.reads==1:return EgoEstimate(status='INITIALIZING',ego=None),None,{}
                e,s,_=bridge_fixtures.ScenarioBridgeTests().inputs(c.frame,0.,10.)
                e=replace(e,ego=replace(e.ego,position=loop.bridge.follow.route.points[0],yaw_rad=3.140912482247387))
                return e,s,{}
            def close(lease):lease.closed=True;return {'errors':[]}
        def sensors(*args):
            events.append(('create',self.world.frame));lease=Lease();leases.append(lease);return lease
        session=ScenarioSession('passive',self.world,lambda:self.world,ROOT,self.folder/'session',sensors,
            expected_ego_id=3,live_boundary_factory=lambda *args:self.b,actuation_approved=True,requested_speed_mps=10/3.6,
            follow_complete=lambda:None)
        loop=session.claim(self.world.ego)
        try:
            for frame in range(20,40):
                self.world.frame=frame;self.assertEqual(1.,loop.step().brake)
                self.assertEqual([],events);self.assertEqual('CREATED',loop.bridge.state)
            self.world.frame=40;loop.step();self.assertEqual([('create',40)],events)
            self.world.frame=41;loop.step();self.assertEqual('INITIALIZING',loop.gate.state)
            self.world.frame=42;loop.step();self.assertEqual('READY',loop.gate.state)
            self.assertEqual('RUNNING',loop.bridge.state)
        finally:loop.close()
        self.assertTrue(leases[0].closed)
        self.assertTrue(self.world.ego.is_alive and self.world.lead.is_alive)


class LifecycleTests(unittest.TestCase):
    @staticmethod
    def readback_world(town='Scenario',identity=17,remaining=False):
        class Actors(list):
            def filter(self,pattern):return self if pattern=='vehicle.*' else []
        return NS(id=identity,get_map=lambda:NS(name=town),
            get_snapshot=lambda:NS(frame=10,timestamp=NS(elapsed_seconds=.5)),
            get_actors=lambda:Actors([NS(id=135,type_id='vehicle.test')] if remaining else []))
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=Path(self.temp.name)
        self.journal=LifecycleJournal(self.folder);self.writes={};self.calls=[]
    def tearDown(self):self.temp.cleanup()
    def restore(self,client,**kw):
        return restore_world(client,{'map':'Initial'},('settings','weather','view'),
            lambda name,data:self.writes.update({name:json.loads(json.dumps(data))}),self.journal,
            lambda:{'map':'Initial'},lambda a,b:{'ok':a==b},**kw)
    def test_response_loss_and_previous_timeout_never_retry_or_verify(self):
        def lost():self.calls.append('get_world');raise TimeoutError('server timed out')
        client=NS(get_world=lost)
        receipt=self.restore(client)
        self.assertEqual('RESTORE_NOT_VERIFIED_SERVER_UNAVAILABLE',receipt['status'])
        self.assertFalse(receipt['ok']);self.assertEqual(['get_world'],self.calls)
        receipt=self.restore(client,unavailable_reason='time-out in cleanup')
        self.assertFalse(receipt['ok']);self.assertEqual(['get_world'],self.calls)
    def test_restore_reacquires_world_and_requires_readback(self):
        old=self.readback_world()
        new=self.readback_world('Initial',18)
        new.apply_settings=lambda x:self.calls.append(x)
        new.set_weather=lambda x:self.calls.append(x)
        new.get_spectator=lambda:NS(set_transform=lambda x:self.calls.append(x))
        current=[old]
        def load(name):self.calls.append('load:'+name);current[0]=new;return old # returned stale proxy must not be used
        receipt=self.restore(NS(get_world=lambda:current[0],load_world=load))
        self.assertEqual('RESTORE_VERIFIED',receipt['status'])
        self.assertEqual(['load:Initial','settings','weather','view'],self.calls)
        rows=[json.loads(l) for l in self.journal.path.read_text().splitlines()]
        self.assertTrue(all(r['pid']>0 and r['thread_id']>0 and r['utc'] for r in rows))
        self.assertIn('RESTORE_REACQUIRE_WORLD',[r['stage'] for r in rows])
    def test_remaining_actor_prevents_map_change(self):
        world=self.readback_world(remaining=True)
        receipt=self.restore(NS(get_world=lambda:world,load_world=lambda _:self.fail('reload forbidden')))
        self.assertFalse(receipt['ok']);self.assertIn('ACTORS_REMAIN',receipt['error'])
    def test_native_abort_leaves_started_stage_without_fabricated_return(self):
        # Simulate evidence found by external supervisor after non-Python termination.
        self.journal.record('RESTORE_LOAD_INITIAL_MAP','STARTED')
        rows=[json.loads(l) for l in self.journal.path.read_text().splitlines()]
        self.assertEqual(['STARTED'],[r['state'] for r in rows])
        self.assertNotIn('world-after.json',self.writes)
    def test_manager_provider_and_runner_cleanup_are_once_and_skip_absent_ego(self):
        events=[]
        world=self.readback_world()
        class Base:
            def __init__(base,args):
                base.world=world;base.client=NS(get_world=lambda:world)
                base.manager=NS(cleanup=lambda:events.append('provider_destroy'))
            def _cleanup(base):
                self.assertEqual([],base.ego_vehicles);events.append('runner_settings')
        for normal,remaining in ((False,False),(True,False),(False,True)):
            with self.subTest(normal=normal,remaining=remaining):
                world.get_actors=self.readback_world(remaining=remaining).get_actors
                events.clear();r=runner_type(Base,None,None,API)(NS(),ROOT,self.folder,approved(),None)
                r.ego_vehicles=[NS(id=135,is_alive=True)]
                if normal:r.manager.cleanup() # official normal path before override
                r._cleanup();r._cleanup();r.manager.cleanup()
                self.assertEqual(['provider_destroy','runner_settings'],events)
                self.assertEqual([],r.cleanup_errors)
                self.assertEqual('PENDING_FINAL_READBACK' if remaining else 'EMPTY_AT_INTERMEDIATE_READBACK',r.cleanup_progress['status'])

    def test_cleanup_timeout_does_not_retry_manager_or_use_stale_world(self):
        events=[]
        def lost():events.append('manager');raise TimeoutError('server timed out')
        class Base:
            def __init__(base,args):
                base.manager=NS(cleanup=lost)
                base.client=NS(get_world=lambda:self.fail('RPC after timeout'))
            def _cleanup(base):self.fail('Second cleanup owner after timeout')
        r=runner_type(Base,None,None,API)(NS(),ROOT,self.folder,approved(),None)
        r.ego_vehicles=[NS(id=135)];r._cleanup();r._cleanup()
        self.assertEqual(['manager'],events);self.assertTrue(r.cleanup_errors)


if __name__=='__main__':unittest.main()

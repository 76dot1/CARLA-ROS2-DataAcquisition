"""Explicit CARLA doubles; these tests do not establish actual driving safety."""
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace as NS
import tempfile
import unittest

from autonomy.adapters.scenario_actuation import ActuationCriteria, ScenarioActuation
from autonomy.m2_readiness import brake_candidate
from autonomy.route import Route
from autonomy.sensor_contract import SimulationClock
from autonomy.types import ControlCommand, Point, Source


def transform(x,y=0.):
    return NS(location=NS(x=x,y=y,z=0.),rotation=NS(pitch=0.,yaw=0.,roll=0.),
              get_forward_vector=lambda:NS(x=1.,y=0.,z=0.))


class Vehicle:
    type_id='vehicle.lincoln.mkz_2020'
    def __init__(self,world,identity,x,role):
        self.world,self.id,self.x,self.y=world,identity,x,0.
        self.speed=0.;self.is_alive=True;self.attributes={'role_name':role};self.commands=[];self.fail_apply=False
        self.control_history=[]
        self.bounding_box=NS(get_world_vertices=lambda pose:[NS(x=pose.location.x+dx,y=pose.location.y+dy,z=z)
            for dx in (-2.,2.) for dy in (-.8,.8) for z in (0.,1.)])
    def get_transform(self):return transform(self.x,self.y)
    def get_velocity(self):return NS(x=self.speed,y=0.,z=0.)
    def get_world(self):return self.world
    def is_at_traffic_light(self):return False
    def apply_control(self,command):
        if self.fail_apply:
            self.fail_apply=False;raise RuntimeError('APPLY_FAILURE')
        self.commands.append(command)
        self.control_history.append((self.world.frame,command))
    def get_control(self):
        # Explicit episode-cache double: same-frame apply is NOT observable.
        prior=[c for frame,c in self.control_history if frame<self.world.frame]
        return prior[-1] if prior else API.VehicleControl(throttle=0.,brake=0.,steer=0.)
    def destroy(self):raise AssertionError('BORROWED_VEHICLE_DESTRUCTION_FORBIDDEN')


class CollisionSensor:
    is_alive=True;is_listening=False
    def __init__(self,identity,parent):self.id,self.parent=identity,parent
    def listen(self,callback):self.callback=callback;self.is_listening=True
    def stop(self):self.is_listening=False
    def destroy(self):self.is_alive=False;return True


class Actors(list):
    def filter(self,pattern):return list(self) if pattern=='vehicle.*' else []


class World:
    id=17
    def __init__(self):
        self.frame=20;self.ego=Vehicle(self,3,0.,'hero');self.lead=Vehicle(self,4,14.,'lead');self.sensors=[]
    def get_snapshot(self):return NS(frame=self.frame,timestamp=NS(elapsed_seconds=1.+(self.frame-20)*.05),
        find=lambda identity:{3:self.ego,4:self.lead}.get(identity))
    def get_map(self):return NS(get_waypoint=lambda vertex,**kw:NS(is_junction=False,road_id=12,lane_id=-1,
        lane_width=3.5,transform=transform(vertex.x)))
    def get_settings(self):return NS(synchronous_mode=True,fixed_delta_seconds=.05)
    def get_actors(self):return Actors([self.ego,self.lead])
    def get_blueprint_library(self):return NS(find=lambda name:NS(id=name))
    def spawn_actor(self,bp,mount,attach_to):
        assert bp.id=='sensor.other.collision' and attach_to in (self.ego,self.lead)
        sensor=CollisionSensor(100+len(self.sensors),attach_to);self.sensors.append(sensor);return sensor
    def tick(self):raise AssertionError('PROJECT_TICK_FORBIDDEN')


API=NS(VehicleControl=lambda **kw:NS(**dict(dict(hand_brake=False,reverse=False,manual_gear_shift=False,gear=0),**kw)),
       Transform=lambda:NS(),LaneType=NS(Driving='Driving'))
APPROVED_SYNTHETIC=ActuationCriteria(1.,1.5,4.5,1.5,True,9.5,10.5)


class ScenarioActuationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.world=World();self.route=Route([Point(0,0),Point(90,0)])
        self.world.frame=19  # arm before first normal frame20
        self.boundary=None;self.writer_ok=True
    def tearDown(self):
        if self.boundary:self.boundary.close()
        self.tmp.cleanup()
    def create(self,*,criteria=APPROVED_SYNTHETIC,enabled=True):
        def validate(actor):
            if actor is not self.world.ego or not actor.is_alive:raise RuntimeError('SESSION_LOST')
        self.boundary=ScenarioActuation(self.world,self.world.ego,self.world.lead,self.route,Path(self.tmp.name),
            carla_api=API,session_id='explicit-test',validate_session=validate,
            exclusive_writer_check=lambda:self.writer_ok,criteria=criteria,enabled=enabled)
        return self.boundary
    def inputs(self,*,speed=1.,gap=8.,frame=None):
        from test_scenario_bridge import ScenarioBridgeTests
        if frame is not None:self.world.frame=frame
        elif self.world.frame==19:self.world.frame=20
        estimate,selection,clock=ScenarioBridgeTests().inputs(self.world.frame,speed,gap)
        estimate=replace(estimate,ego=replace(estimate.ego,position=Point(self.world.ego.x,-self.world.ego.y)))
        command=ControlCommand(.1,.2,0.,estimate.ego.stamp)
        detail={'state':'RUNNING','behavior':'FOLLOW','observation_status':'VALID_LEAD',
                'controller_input_origin':'SENSOR_ONLY','target':{'speed_mps':1.,'reasons':['lead_gap_limit']}}
        return command,estimate,selection,clock,detail
    def finish(self):return self.boundary.finish(owned_sensors_clean=True,scenario_actors_clean=True,
        world_restored=True,runner_exit_ok=True,server_exit_ok=True,ports_released=True)

    def test_default_and_unapproved_settings_cannot_open_actuation(self):
        b=self.create(enabled=False)
        with self.assertRaisesRegex(RuntimeError,'NOT_AUTHORIZED'):b.arm('explicit-test')
        self.assertEqual([],self.world.ego.commands);self.assertEqual([],self.world.sensors)
        b.enabled=True;b.criteria=ActuationCriteria()
        with self.assertRaisesRegex(ValueError,'APPROVED'):b.arm('explicit-test')
        self.assertEqual([],self.world.ego.commands)

    def test_arm_brakes_before_sensors_then_proposal_supervisor_apply_and_response(self):
        b=self.create();b.arm('explicit-test')
        self.assertEqual(1.,self.world.ego.commands[0].brake);self.assertEqual(2,len(self.world.sensors))
        self.world.ego.speed=1.
        row=b.step(*self.inputs(),ready=True)
        self.assertTrue(row['applied']);self.assertEqual(.2,row['final_command']['throttle'])
        self.assertEqual(-.1,self.world.ego.commands[-1].steer)
        self.assertEqual(19,row['prior_command_response']['prior_application_frame'])
        self.world.ego.speed=1.1;self.world.ego.x=.05
        row=b.step(*self.inputs(frame=21),ready=True)
        self.assertEqual(20,row['prior_command_response']['prior_application_frame'])
        self.assertAlmostEqual(2.,row['prior_command_response']['gt_acceleration_mps2'])
        self.assertFalse(row['prior_command_response']['desired_response_confirmed'])
        self.assertEqual(Source.GROUND_TRUTH,row['evaluation']['stamp']['source'])

    def test_preparation_never_uses_throttle_or_counts_initial_stop(self):
        b=self.create();b.arm('explicit-test')
        for frame in range(20,43):
            self.world.frame=frame;clock=SimulationClock(1.+(frame-20)*.05,frame)
            row=b.step(brake_candidate(clock),None,None,clock,{},ready=False)
            self.assertEqual(1.,row['final_command']['brake'])
        self.assertEqual(0,b.evaluation.samples);self.assertFalse(b.evaluation.hold.passed())

    def test_invalid_sensor_or_missing_lead_stops_and_latches(self):
        b=self.create();b.arm('explicit-test');command,e,s,c,d=self.inputs()
        e=replace(e,ego=replace(e.ego,stamp=replace(e.ego.stamp,source=Source.GROUND_TRUTH)))
        with self.assertRaisesRegex(RuntimeError,'SENSOR_FOLLOW'):b.step(command,e,s,c,d,ready=True)
        self.assertEqual(1.,self.world.ego.commands[-1].brake)
        row=b.step(*self.inputs(frame=21),ready=True)
        self.assertEqual(0.,row['final_command']['throttle']);self.assertTrue(row['abort_reason'])

    def test_duplicate_frame_never_reapplies_normal_throttle(self):
        b=self.create();b.arm('explicit-test');b.step(*self.inputs(),ready=True)
        with self.assertRaisesRegex(RuntimeError,'DUPLICATE'):b.step(*self.inputs(),ready=True)
        self.assertEqual(1,sum(c.throttle>0 for c in self.world.ego.commands))
        self.assertEqual(1.,self.world.ego.commands[-1].brake)

    def test_gt_supervisor_only_vetoes_sensor_command(self):
        b=self.create();b.arm('explicit-test');b.step(*self.inputs(),ready=True)
        self.world.ego.x=8.6 # GT gap1.4m despite sensor gap8m.
        row=b.step(*self.inputs(gap=8.,frame=21),ready=True)
        self.assertIn('GT_SUPERVISOR',row['abort_reason']);self.assertFalse(row['normal_sensor_follow'])
        self.assertEqual(0.,row['final_command']['throttle']);self.assertEqual(1.,row['final_command']['brake'])
        self.assertTrue(b.supervisor_interventions)

    def test_collision_callback_or_body_departure_blocks_normal_motion(self):
        b=self.create();b.arm('explicit-test')
        self.world.sensors[0].callback(NS(frame=20,timestamp=1.,other_actor=NS(id=4)))
        row=b.step(*self.inputs(),ready=True)
        self.assertIn('COLLISION',row['abort_reason']);self.assertEqual(1.,row['final_command']['brake'])

    def test_apply_exception_brakes_same_boundary_without_physical_stop_claim(self):
        b=self.create();b.arm('explicit-test');self.world.ego.fail_apply=True
        with self.assertRaisesRegex(RuntimeError,'APPLY_FAILURE'):b.step(*self.inputs(),ready=True)
        self.assertEqual(1.,self.world.ego.commands[-1].brake);self.assertTrue(b.application_errors)
        self.assertEqual('NEXT_SNAPSHOT_REQUIRED',b.last_application['physical_response'])

    def test_evidence_write_failure_still_attempts_brake(self):
        b=self.create();b.arm('explicit-test')
        original=b._record
        def fail(row):raise OSError('DISK_FULL')
        b._record=fail
        result=b.emergency_stop('WORKER_TIMEOUT',SimulationClock(1.,20))
        self.assertTrue(result['api_returned']);self.assertEqual(1.,self.world.ego.commands[-1].brake)
        self.assertEqual('NOT_CONFIRMED',result['physical_response']);b._record=original

    def test_movement_stop_and_finalization_keep_normal_hold_separate(self):
        b=self.create();b.arm('explicit-test')
        for frame in range(20,55):
            self.world.ego.x=min((frame-20)*.7,7.)
            moving=frame<31;self.world.ego.speed=1. if moving else .1
            command,e,s,c,d=self.inputs(frame=frame,speed=self.world.ego.speed,gap=3. if not moving else 8.)
            if moving:d['behavior']='CRUISE' # Lower trial cruise cap wins initially; valid lead remains tracked.
            if not moving:command=brake_candidate(c);d['target']['speed_mps']=0.
            row=b.step(command,e,s,c,d,ready=True)
            self.assertEqual(not moving,row['normal_sensor_follow'])
            self.assertTrue(row['normal_sensor_control'])
        self.assertTrue(b.evaluation.hold.passed())
        self.world.frame=55;b.confirm_previous(SimulationClock(2.75,55))
        b.emergency_stop('FINALIZATION:SCENARIO_ENDED',SimulationClock(2.75,55))
        self.world.frame=56;b.confirm_previous(SimulationClock(2.8,56));b.close()
        self.assertEqual('PASS',self.finish()['status'])
        self.assertIsNone(b.abort_reason)
        self.assertTrue(all(not s.is_alive for s in self.world.sensors))
        self.assertTrue(self.world.ego.is_alive and self.world.lead.is_alive)

    def test_stop_cleanup_failure_still_destroys_both_owned_sensors(self):
        b=self.create();b.arm('explicit-test')
        def fail():raise RuntimeError('STOP_FAILED')
        self.world.sensors[0].stop=fail
        result=b.close();self.assertTrue(result['errors'])
        self.assertTrue(all(not s.is_alive for s in self.world.sensors))
        self.assertTrue(self.world.ego.is_alive and self.world.lead.is_alive)

    def test_stale_selection_and_wrong_origin_frames_never_accelerate(self):
        b=self.create();b.arm('explicit-test');command,e,s,c,d=self.inputs()
        s=replace(s,observation=replace(s.observation,stamp=replace(s.observation.stamp,timestamp_s=.1,frame=2)))
        with self.assertRaisesRegex(RuntimeError,'SENSOR_FOLLOW'):b.step(command,e,s,c,d,ready=True)
        self.assertFalse(any(v.throttle>0 for v in self.world.ego.commands))
        command,e,s,c,d=self.inputs(frame=21)
        e=replace(e,origins=tuple(replace(o,stamp=replace(o.stamp,frame=21)) for o in e.origins))
        with self.assertRaisesRegex(RuntimeError,'SENSOR_FOLLOW'):b.step(command,e,s,c,d,ready=True)
        self.assertFalse(any(v.throttle>0 for v in self.world.ego.commands))

    def test_other_writer_or_subscription_loss_fails_closed(self):
        b=self.create();b.arm('explicit-test');self.writer_ok=False
        with self.assertRaisesRegex(RuntimeError,'EXCLUSIVE'):b.step(*self.inputs(),ready=True)
        self.assertEqual(1.,self.world.ego.commands[-1].brake)
        self.writer_ok=True;self.world.sensors[0].is_listening=False
        with self.assertRaisesRegex(RuntimeError,'SUBSCRIPTION'):b.step(*self.inputs(frame=21),ready=True)
        self.assertFalse(any(v.throttle>0 for v in self.world.ego.commands))

    def test_initial_partial_sensor_failure_cleans_collision_sensors_and_brakes(self):
        b=self.create();spawn=self.world.spawn_actor
        def partial(*args,**kw):
            if self.world.sensors:raise RuntimeError('SECOND_SUBSCRIPTION_SPAWN_FAILURE')
            return spawn(*args,**kw)
        self.world.spawn_actor=partial
        with self.assertRaisesRegex(RuntimeError,'SECOND_SUBSCRIPTION'):b.arm('explicit-test')
        self.assertTrue(b.closed);self.assertTrue(all(not s.is_alive for s in self.world.sensors))
        self.assertEqual(1.,self.world.ego.commands[-1].brake)
        self.assertTrue(self.world.ego.is_alive and self.world.lead.is_alive)

    def test_initial_gap_range_required_and_misplaced_lead_brakes_before_arm(self):
        b=self.create(criteria=replace(APPROVED_SYNTHETIC,initial_gap_min_m=None))
        with self.assertRaisesRegex(ValueError,'APPROVED_TRIAL_CRITERIA'):b.arm('explicit-test')
        self.assertEqual([],self.world.ego.commands)
        b.criteria=APPROVED_SYNTHETIC;self.world.lead.x=15. # Actual11m: safe but outside approvedplacement.
        with self.assertRaisesRegex(RuntimeError,'INITIAL_GT_GAP'):b.arm('explicit-test')
        self.assertTrue(b.closed);self.assertEqual([],self.world.sensors)
        self.assertFalse(any(c.throttle>0 for c in self.world.ego.commands))
        self.assertEqual(11.,b.initial_gap_records[-1]['gt_gap_m'])
        self.assertFalse(b.initial_gap_records[-1]['passed'])

    def test_first_preparation_and_start_recheck_initial_gap_without_gt_fallback(self):
        b=self.create();b.arm('explicit-test')
        c=SimulationClock(1.,20)
        self.world.frame=20
        b.step(brake_candidate(c),None,None,c,{},ready=False)
        self.assertEqual(2,len(b.initial_gap_records))
        self.world.lead.x=15.
        with self.assertRaisesRegex(RuntimeError,'INITIAL_GT_GAP'):
            b.step(*self.inputs(frame=21,gap=10.),ready=True)
        self.assertFalse(any(command.throttle>0 for command in self.world.ego.commands))
        self.assertEqual('FIRST_NORMAL_START',b.initial_gap_records[-1]['phase'])
        self.assertFalse(b.initial_gap_records[-1]['passed'])

    def test_tracked_lead_cruise_never_counts_as_final_follow_stop(self):
        b=self.create();b.arm('explicit-test')
        for frame in range(20,55):
            self.world.ego.x=min((frame-20)*.7,7.)
            moving=frame<31;self.world.ego.speed=1. if moving else .1
            command,e,s,c,d=self.inputs(frame=frame,speed=self.world.ego.speed,gap=3. if not moving else 8.)
            d['behavior']='CRUISE'
            if not moving:command=brake_candidate(c);d['target']['speed_mps']=0.
            row=b.step(command,e,s,c,d,ready=True)
            self.assertFalse(row['normal_sensor_follow'])
        self.assertTrue(b.evaluation.approached);self.assertFalse(b.evaluation.hold.passed())
        b.emergency_stop('FINALIZATION:SCENARIO_ENDED',c);b.close()
        self.assertEqual('NOT_PASSED',self.finish()['status'])


if __name__=='__main__':unittest.main()

"""Resume52: production session/transport/core/actuator; only external ports are doubles."""
from dataclasses import asdict,replace
import json,math,tempfile,unittest,uuid
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

from autonomy.adapters.scenario_diagnostic import PROFILE
from autonomy.adapters.scenario_phase_runtime import OfflinePhaseRuntime,InitializationClient,InitializationTicks
from autonomy.adapters.scenario_ros2_node import assemble_phase_child
from autonomy.adapters.scenario_runtime import PacedWorld,validate_approval,execute
from autonomy.adapters.scenario_session import ScenarioSession
from autonomy.adapters.scenario_actuation import ScenarioActuation
from autonomy.adapters.scenario_bridge import load_stationary_lead_layout
from autonomy.adapters.scenario_worker import WorkerHandle
from autonomy.sensor_contract import EgoEstimate,SimulationClock
from autonomy.types import Source
from autonomy.m2_readiness import brake_candidate
from test_scenario_dds import Bus,manual_start
from test_scenario_backend import SteadyDouble
from test_scenario_actuation import World,API,APPROVED_SYNTHETIC
from test_ros2_scenario_contract import request as synthetic_request

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=[]


class Rig:
    def __init__(self,*,runtime_factory=None,profile=PROFILE,core_assembler=None,session_id=None,read_hook=None):
        self.tmp=tempfile.TemporaryDirectory();self.out=Path(self.tmp.name)
        self.clock=SteadyDouble();self.clock.value=0.
        self.bus=Bus();self.api=self.bus.api();self.core=None
        base_executor=self.api.SingleThreadedExecutor
        class ImmediateExecutor(base_executor):
            def spin_once(self,timeout_sec):
                if self.node.pending:
                    callback,msg=self.node.pending.pop(0);self.before_callback();callback(msg)
        self.api.SingleThreadedExecutor=ImmediateExecutor
        self.process=NS(exit=None,starts=0,stops=0,close_code=0)
        self.raw=World();self.raw.id=910001;self.raw.frame=198
        self.raw.evidence_source='TEST_DOUBLE_NOT_CARLA'
        self.raw.get_map=lambda:NS(name='Town02')
        self.raw.ego.id=501;self.raw.lead.id=502
        self.raw.get_actor=lambda i:{501:self.raw.ego,502:self.raw.lead}.get(i)
        self.raw.get_snapshot=lambda:NS(frame=self.raw.frame,timestamp=NS(elapsed_seconds=self.time()),find=self.raw.get_actor)
        spawn=self.raw.spawn_actor
        def spawn_sensor(*a,**k):
            s=spawn(*a,**k);s.type_id='sensor.other.collision';return s
        self.raw.spawn_actor=spawn_sensor
        self.tick_count=0;self.tick_cost=.005
        def tick(**kwargs):
            self.tick_count+=1;self.clock.advance(self.tick_cost);self.raw.frame+=1;return self.raw.frame
        self.raw.tick=tick
        self.world=PacedWorld(self.raw,self.out,NS(request=lambda f:(f(),{'external_double':True})))
        def child_factory(binding,session,worker,token,**owner_contract):
            self.process.starts+=1
            if core_assembler:
                self.core=core_assembler(binding,self.clock,self.api,owner_contract)
            else:
                self.core=assemble_phase_child(ROOT,binding,'core',requested_speed_mps=10/3.6,
                    monotonic=self.clock,_test_api=self.api)
            for obj in (self.core.guard,self.core.io):manual_start(obj)
            self.core.service.start()
            def stop():self.process.stops+=1;self.core.close()
            def wait(seconds):self.process.exit=self.process.close_code;return self.process.exit
            return WorkerHandle(session,worker,token,lambda:True,lambda:self.process.exit,stop,wait)
        self.runtime=(runtime_factory or OfflinePhaseRuntime)(ROOT,profile=profile,ros_api=self.api,
            monotonic=self.clock,child_factory=child_factory)
        self.child=self.runtime.bind(session_id or 'offline52-'+uuid.uuid4().hex,self.world,self.raw.ego,requested_speed_mps=10/3.6)
        self.peer=self.child.service;self.phase=self.child.phase
        for obj in (self.child.guard,self.child.io):manual_start(obj)
        def pump(seconds):
            self.child.io.pump_once();self.core.io.pump_once()
            if not self.core.guard.fault.is_set():self.core.service.process_once()
            self.core.io.pump_once();self.child.io.pump_once();self.clock.advance(.001)
        self.child.io.wait=pump
        self.route=load_stationary_lead_layout(ROOT)[1]
        self.reads=[];self.stops=[];self.lease_closed=0;self.boundary=None
        rig=self
        class Lease:
            start_clock=SimulationClock(rig.time(),rig.raw.frame)
            def read(_,clock,*,phase_wait=None):
                assert phase_wait is not None
                phase_wait.check();rig.reads.append(clock.frame)
                if read_hook:read_hook(rig,clock,phase_wait)
                if clock.frame<200:return EgoEstimate('INITIALIZING',None),None,{}
                request=synthetic_request(clock.frame,0.)
                e,s,c=request.estimate,request.selection,request.clock
                s=replace(s,observation=replace(s.observation,gap_m=10.))
                a,b=rig.route.points[:2]
                e=replace(e,ego=replace(e.ego,position=a,yaw_rad=math.atan2(b.y_m-a.y_m,b.x_m-a.x_m)))
                assert c==clock
                return e,s,{'evidence_source':'FRESH_SYNTHETIC_EXTERNAL_SENSOR','live_inference':
                    {'status':'SUCCESS','frame':clock.frame,'timestamp_s':clock.timestamp_s}}
            def close(_):rig.lease_closed+=1;return {'errors':[],'actual':'NOT_RUN'}
        self.lease=Lease()
        def boundary(world,ego,folder,validate):
            b=ScenarioActuation(world,ego,self.raw.lead,self.route,folder/'actuation',carla_api=API,
                session_id=self.peer.binding.session_id,validate_session=lambda a:validate(),
                exclusive_writer_check=lambda:True,criteria=APPROVED_SYNTHETIC,enabled=True,
                phase_contract=self.phase,phase_brake_profile=profile)
            def collect(clock):
                e=synthetic_request(clock.frame,0.).estimate
                truth=replace(e.ego,stamp=replace(e.ego.stamp,source=Source.GROUND_TRUTH))
                return truth,dict(sample=dict(lane_margin_m=.8,cross_track_m=0.,progress_m=0.),
                    gap=dict(longitudinal_gt_gap_m=10.,ego_gt_speed_mps=0.,lead_gt_speed_mps=0.),
                    traffic=dict(other_vehicles=[],walkers=[],relevant_signal=False),collisions=[],prior_command_response=None)
            b._collect=collect;b.arm(self.peer.binding.session_id);self.boundary=b
            self.runtime.initial_ticks.phase=self.phase
            return b
        session_factory=getattr(self.runtime,'create_session',ScenarioSession)
        self.session=session_factory(self.peer.binding.session_id,self.world,lambda:self.world,ROOT,self.out/'session',
            lambda *a:self.lease,expected_ego_id=501,live_boundary_factory=boundary,actuation_approved=True,
            follow_complete=lambda:self.stops.append(True),requested_speed_mps=10/3.6,**self.runtime.session_options())
        self.loop=self.session.claim(self.raw.ego)
        self.loop.step();self.world.tick();self.loop.step();self.world.tick()
        self.loop.step();self.world.tick()  # readiness frame cannot be first request
    def time(self):return 1.+(self.raw.frame-20)*.05
    def now(self):return SimulationClock(self.time(),self.raw.frame)
    def finish_brake(self):
        if not self.loop.termination.request:self.loop.step()
        state=self.phase.confirmation()
        if state and state['status']=='BRAKE_APPLIED':self.world.tick();self.loop.step()
        return self.loop.termination.result
    def close(self):
        result=self.loop.close();self.runtime.close();self.world.close();self.tmp.cleanup();return result


class PhaseBrakeTests(unittest.TestCase):
    def setUp(self):self.r=Rig()
    def tearDown(self):
        r=self.r;cleanup=r.close()
        EVIDENCE.append(dict(case=self.id(),actual='NOT_RUN',terminal=r.loop.termination.result,
            confirmation=r.phase.confirmation(),cleanup=cleanup,
            child_starts=r.process.starts,child_stops=r.process.stops,child_exit=r.process.exit,
            tick_count=r.tick_count,positive_api_commands=sum(c.throttle>0 for c in r.raw.ego.commands),
            step_counts=r.core.service.endpoint.step_counts,consumed=r.peer.tracker.consumed,
            stop_events=[e for e in r.phase.events if any(x in e['event'] for x in ('BRAKE','ABORT','TERMINAL','FAIL'))]))
    def test_three_fresh_cycles_proposal_final_readback_terminal(self):
        r=self.r;rows=[]
        controller=r.core.service.endpoint.core.follow.controller
        with patch.object(controller,'step',wraps=controller.step) as step:
            for index in range(3):
                proposal=r.loop.step()
                self.assertIsNone(r.loop.termination.request)
                self.assertGreater(proposal.throttle,0.)
                self.assertEqual('APPLIED',r.phase.stage)
                deadline=r.child.guard.deadline;r.world.tick()
                confirmed=r.boundary.confirm_previous(r.now())
                self.assertEqual('COMPLETE',r.phase.stage)
                self.assertEqual(deadline,r.child.guard.deadline)
                rows.append(dict(proposal=asdict(proposal),final=r.boundary.last_application,
                    readback=confirmed,request=r.phase.request_id,epoch=r.phase.epoch,
                    core_controller_state=__import__('check_m4_scenario_dds').controller_state(r.core.service.endpoint.core),
                    stored_session_row=json.loads((r.session.output/'commands.jsonl').read_text().splitlines()[-1])))
            self.assertEqual(3,step.call_count)
        result=r.finish_brake()
        self.assertEqual('DIAGNOSTIC_COMPLETE_OFFLINE',result['status'],result)
        self.assertFalse(r.child.guard.fault.is_set())
        self.assertEqual('TERMINAL',r.phase.confirmation()['kind'])
        self.assertIsNone(r.phase.confirmation()['abort_s'])
        self.assertEqual(3,r.boundary.diagnostic_requests);self.assertEqual(3,r.boundary.diagnostic_confirmations)
        self.assertEqual(0,r.boundary.normal_requests)
        self.assertEqual({'request-1':1,'request-2':1,'request-3':1},r.peer.tracker.consumed)
        self.assertEqual(r.peer.tracker.consumed,r.core.service.endpoint.step_counts)
        self.assertEqual(9,len(r.phase.link.records));self.assertEqual(1,len(r.stops))
        self.assertTrue(all(c.throttle==0 and c.brake==1 for c in r.raw.ego.commands))
        EVIDENCE.append({'case':'NORMAL3','actual':'NOT_RUN','rows':rows,'terminal':result,
            'phase_events':r.phase.events,'step_counts':r.core.service.endpoint.step_counts,
            'process_starts':r.process.starts})
    def test_prepare_budget_not_renewed(self):
        r=self.r;d=r.phase.startup_deadline
        r.boundary.confirm_previous(r.now());r.phase.prepare(r.now())
        self.assertEqual(d,r.child.guard.deadline)
    def test_prepare_timeout_zero_steps(self):
        r=self.r;r.clock.advance(2.1);r.loop.step();result=r.finish_brake()
        self.assertEqual({},r.core.service.endpoint.step_counts)
        self.assertEqual('NOT_PASSED',result['status'])
    def test_apply_deadline_expires_after_consume(self):
        r=self.r;original=r.boundary.step
        def late(*a,**kw):
            if kw.get('ready'):r.clock.advance(.201)
            return original(*a,**kw)
        r.boundary.step=late;r.loop.step();self.assertEqual(0,r.boundary.diagnostic_requests)
        self.assertEqual('NOT_PASSED',r.finish_brake()['status'])
    def test_deadline_before_tick(self):
        r=self.r;r.loop.step();r.clock.advance(.201)
        with self.assertRaises(RuntimeError):r.world.tick()
        self.assertEqual(3,r.tick_count)
        self.assertIsNotNone(r.loop.termination.result)
    def test_tick_timeout_no_retry(self):
        r=self.r;r.loop.step()
        def unknown(**kw):r.clock.advance(.21);raise TimeoutError('native progress unknown')
        r.raw.tick=unknown
        with self.assertRaises(TimeoutError):r.world.tick()
        self.assertIsNotNone(r.phase.inflight)
        self.assertEqual('NOT_VERIFIED',r.phase.confirmation()['status'])
        with self.assertRaises(RuntimeError):r.world.tick()
    def test_late_readback(self):
        r=self.r;r.loop.step();r.world.tick();r.clock.advance(.201);r.loop.step()
        self.assertEqual(0,sum(e['event']=='CYCLE_COMPLETE' for e in r.phase.events))
        self.assertEqual('NOT_PASSED',r.finish_brake()['status'])
    def test_duplicate_tick_and_apply(self):
        r=self.r;p=r.loop.step()
        with self.assertRaises(RuntimeError):r.boundary._apply(p,r.now(),'PHASE_DIAGNOSTIC:FORGED')
        self.assertEqual(1,r.boundary.diagnostic_requests)
    def test_foreign_world(self):
        r=self.r;r.raw.id+=1;r.loop.step()
        self.assertEqual({},r.core.service.endpoint.step_counts)
        self.assertTrue(r.child.guard.fault.is_set())
    def test_old_frame_readback(self):
        r=self.r;r.loop.step()
        with self.assertRaises(RuntimeError):r.boundary.confirm_previous(r.now())
        self.assertTrue(r.child.guard.fault.is_set())
    def test_readback_value_mismatch(self):
        r=self.r;r.loop.step();r.world.tick()
        r.raw.ego.get_control=lambda:API.VehicleControl(throttle=.5,brake=0,steer=0)
        r.loop.step();self.assertEqual(0,r.boundary.diagnostic_confirmations)
    def test_park_ack_lost_local_brake(self):
        r=self.r;r.bus.filter=lambda topic,w:[] if topic=='phase_ack' else [w]
        r.loop.step();self.assertEqual({},r.core.service.endpoint.step_counts)
        self.assertTrue(r.finish_brake()['brake_confirmed'])
    def test_control_reply_lost_no_ack_needed_to_brake(self):
        r=self.r;r.bus.filter=lambda topic,w:[] if topic=='reply' else [w]
        r.loop.step();self.assertEqual({},r.peer.tracker.consumed)
        r.bus.filter=lambda topic,w:[]
        self.assertTrue(r.finish_brake()['brake_confirmed'])
    def test_core_exit_no_fallback(self):
        r=self.r;r.process.exit=7;r.loop.step()
        self.assertEqual({},r.core.service.endpoint.step_counts)
        self.assertTrue(r.child.guard.fault.is_set())
    def test_unknown_worker_exit_not_closed(self):
        r=self.r;r.process.close_code=None;r.loop.step();r.finish_brake()
        result=r.loop.close()
        self.assertIn('DDS_CLEANUP_NOT_CONFIRMED',result['core']['errors'])
    def test_actual_dispatch_rejected_before_environment(self):
        for approval in ({'scope':'PHASE_BRAKE_ONLY'},{'phase_brake_profile':PROFILE}):
            with self.assertRaisesRegex(ValueError,'ACTUAL_DISABLED'):execute(ROOT,'unused',approval)
    def test_profile_and_proof_not_interchangeable(self):
        from autonomy.adapters.scenario_diagnostic import require_offline_profile
        r=self.r
        with self.assertRaises(ValueError):require_offline_profile('BRAKE_ONLY',r.world,r.phase)
        r.raw.evidence_source='CARLA'
        with self.assertRaises(ValueError):require_offline_profile(PROFILE,r.world,r.phase)
    def test_late_reply_callback_cannot_consume_after_abort(self):
        r=self.r;held=[]
        def delay(topic,wire):
            if topic=='reply':held.append(wire);return []
            return [wire]
        r.bus.filter=delay;r.loop.step()
        self.assertEqual(1,len(held));self.assertEqual({},r.peer.tracker.consumed)
        r.child.io.receive(NS(data=held[0]))
        self.assertEqual({},r.peer.tracker.consumed)
        self.assertTrue(r.child.guard.fault.is_set())
        self.assertTrue(r.finish_brake()['brake_confirmed'])
    def test_end_ack_loss_no_completed_cycle(self):
        r=self.r
        def lose(topic,wire):
            if topic=='phase_ack' and json.loads(wire)['record']['stage']=='ACK_END':return []
            return [wire]
        r.bus.filter=lose;r.loop.step();r.world.tick();r.loop.step()
        self.assertEqual(0,sum(e['event']=='CYCLE_COMPLETE' for e in r.phase.events))
        self.assertTrue(r.finish_brake()['brake_confirmed'])
    def test_normal_terminal_reentry_no_renewal_or_duplicate_tick(self):
        r=self.r
        for _ in range(3):r.loop.step();r.world.tick();r.boundary.confirm_previous(r.now())
        r.loop.step();deadline=r.phase.brake['deadline'];n=len(r.raw.ego.commands)
        r.clock.advance(.02);r.phase.terminal_stop()
        r.boundary.emergency_stop('FINALIZATION:DIAGNOSTIC_COMPLETE',r.now())
        self.assertEqual(n,len(r.raw.ego.commands));self.assertEqual(deadline,r.phase.brake['deadline'])
        r.world.tick();r.loop.step();count=r.tick_count
        with self.assertRaises(RuntimeError):r.world.tick()
        self.assertEqual(count,r.tick_count)
    def test_terminal_timeout_not_normal_success(self):
        r=self.r
        for _ in range(3):r.loop.step();r.world.tick();r.boundary.confirm_previous(r.now())
        r.loop.step();r.clock.advance(.201)
        with self.assertRaises(RuntimeError):r.world.tick()
        self.assertFalse(r.loop.termination.result['brake_confirmed'])
    def test_sensor_gt_source_is_blocked(self):
        r=self.r;old=r.lease.read
        def invalid(clock,**kw):
            e,s,d=old(clock,**kw)
            return replace(e,ego=replace(e.ego,stamp=replace(e.ego.stamp,source=Source.GROUND_TRUTH))),s,d
        r.lease.read=invalid;r.loop.step()
        self.assertEqual({},r.core.service.endpoint.step_counts)
        self.assertTrue(r.child.guard.fault.is_set())
    def test_foreign_ego_before_core(self):
        r=self.r;r.raw.ego.id=503;r.loop.step()
        self.assertEqual({},r.core.service.endpoint.step_counts)
    def test_readback_flags_mismatch(self):
        r=self.r;r.loop.step();r.world.tick()
        r.raw.ego.get_control=lambda:API.VehicleControl(throttle=0.,brake=1.,steer=0.,reverse=True)
        r.loop.step();self.assertEqual(0,r.boundary.diagnostic_confirmations)
    def test_no_local_bridge_created_and_owned_close_once(self):
        r=self.r
        self.assertIs(r.loop.bridge,r.peer)
        self.assertIsNot(r.loop.bridge,r.core.service.endpoint.core)
        r.loop.step();r.finish_brake();r.loop.close();r.runtime.close();r.runtime.close()
        self.assertEqual(1,r.process.starts);self.assertEqual(1,r.process.stops);self.assertEqual(1,r.lease_closed)
    def test_readiness_requires_separate_fresh_frame(self):
        r=self.r
        self.assertEqual(200,r.loop.phase_ready_clock.frame)
        self.assertEqual({},r.core.service.endpoint.step_counts)
        r.loop.step()
        self.assertEqual(201,r.phase.frame)
        self.assertEqual(201,r.reads[-1])
    def test_sensor_invalid_is_blocked_before_core(self):
        r=self.r;read=r.lease.read
        def invalid(clock,**kw):
            e,s,d=read(clock,**kw)
            return replace(e,ego=replace(e.ego,stamp=replace(e.ego.stamp,valid=False))),s,d
        r.lease.read=invalid;r.loop.step()
        self.assertEqual({},r.core.service.endpoint.step_counts)
        self.assertTrue(r.child.guard.fault.is_set())
    def test_stale_lead_is_blocked(self):
        r=self.r;read=r.lease.read
        def stale(clock,**kw):
            e,s,d=read(clock,**kw)
            stamp=replace(s.observation.stamp,timestamp_s=clock.timestamp_s-1.,frame=clock.frame-20)
            return e,replace(s,observation=replace(s.observation,stamp=stamp)),d
        r.lease.read=stale;r.loop.step()
        self.assertEqual(0,r.boundary.diagnostic_requests)
        self.assertTrue(r.child.guard.fault.is_set())
    def test_weather_failure_prevents_request(self):
        r=self.r
        r.session.weather_gate=NS(applied=True,check=lambda stage:(_ for _ in ()).throw(RuntimeError('WEATHER_NOT_VERIFIED')))
        r.loop.step()
        self.assertEqual({},r.core.service.endpoint.step_counts)
        self.assertTrue(r.child.guard.fault.is_set())
    def test_bootstrap_limit_cannot_be_used_for_extra_tick(self):
        r=self.r
        # No time/profile relaxation: next bootstrap permit is refused at cap.
        r.boundary.confirm_previous(r.now())
        r.phase.diagnostic_bootstrap_ticks['SENSOR_PREPARATION']=40
        r.boundary._apply(brake_candidate(r.now()),r.now(),'PREPARATION_BRAKE')
        n=r.tick_count
        with self.assertRaisesRegex(RuntimeError,'BOOTSTRAP_TICK_BUDGET'):r.world.tick()
        self.assertEqual(n,r.tick_count)


class RuntimeAssemblyTests(unittest.TestCase):
    def test_integrated_runner_constructs_real_session_phase_actuator_without_local_core(self):
        self.run_runtime_fixture()

    def run_runtime_fixture(self,*,runtime_factory=None,profile=PROFILE):
        import test_scenario_runtime as fixtures
        from autonomy.adapters.scenario_runtime import runner_type
        from autonomy.controller import Controller
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);raw=World();raw.id=920001;raw.evidence_source='TEST_DOUBLE_NOT_CARLA'
            raw.get_map=lambda:NS(name='Town02')
            raw.get_actor=lambda i:{raw.ego.id:raw.ego,raw.lead.id:raw.lead}.get(i)
            spawn=raw.spawn_actor
            def sensor(*a,**kw):
                result=spawn(*a,**kw);result.type_id='sensor.other.collision';return result
            raw.spawn_actor=sensor
            raw.get_spectator=lambda:NS(set_transform=lambda t:None)
            pose=raw.ego.get_transform()
            pose.location=fixtures.Vector(**vars(pose.location));raw.ego.get_transform=lambda:pose
            provider=NS(current=raw,get_actors=lambda:[],request_new_actors=lambda *a:[])
            provider.get_world=lambda:provider.current
            provider.set_world=lambda w:setattr(provider,'current',w)
            board=NS(ActorsWithController={});trees=NS(blackboard=NS(Blackboard=lambda:board))
            api=NS(**{**vars(API),**vars(fixtures.API)})
            weather_type,gate,apply_weather=fixtures.weather_fixture(raw,provider,board,out,'offline52-assembly')
            class Base:
                def __init__(self,args):
                    self.world=raw;self.client=NS(get_world=lambda:raw)
                    self.manager=NS(cleanup=lambda:None,stop_scenario=lambda:None)
                def _load_and_wait_for_world(self,*a):return True
                def _prepare_ego_vehicles(self,*a):self.ego_vehicles=[raw.ego]
                def _cleanup(self):pass
            bus=Bus();clock=SteadyDouble()
            runtime=(runtime_factory or OfflinePhaseRuntime)(ROOT,profile=profile,ros_api=bus.api(),monotonic=clock,
                child_factory=lambda *a:(_ for _ in ()).throw(AssertionError('NOT_STARTED_DURING_CONSTRUCTION')))
            approval={**fixtures.approved(),'scope':'PHASE_BRAKE_ONLY','phase_brake_profile':profile,
                'run_id':'offline52-assembly'}
            runner=runner_type(Base,provider,trees,api,weather_behavior_type=weather_type,
                offline_phase_runtime=runtime)(NS(),ROOT,out,approval,None)
            runner.weather_gate=gate
            try:
                with patch('autonomy.adapters.scenario_runtime.record_session_phase'),patch.object(Controller,'__init__',side_effect=AssertionError('SECOND_LOCAL_CONTROLLER')):
                    runner._load_and_wait_for_world('Town02');apply_weather()
                    runner._prepare_ego_vehicles([NS()])
                    loop=runner.project_session.claim(raw.ego)
                board.ActorsWithController[raw.ego.id]=NS(control_instance=NS(loop=loop))
                self.assertIsInstance(runner.project_session,ScenarioSession)
                self.assertIsInstance(runner.boundary,ScenarioActuation)
                self.assertIs(loop.bridge,runtime.child.service)
                self.assertIs(runner.boundary.phase_contract,runtime.child.phase)
                self.assertIs(runner.paced_world.phase_contract,runtime.child.phase)
                self.assertIs(runtime.initial_ticks.phase,runtime.child.phase)
                self.assertEqual(raw.id,runtime.binding.world_id)
                self.assertEqual(raw.ego.id,runtime.binding.ego_id)
                self.assertTrue(all(c.throttle==0 and c.brake==1 for c in raw.ego.commands))
            finally:
                runner._cleanup()
                if runner.paced_world:runner.paced_world.close()
            self.assertTrue(loop.closed)
            self.assertTrue(all(not s.is_alive for s in raw.sensors))
    def test_bind_failure_closes_only_constructed_child(self):
        closed=[]
        child=NS(phase=object(),close=lambda reason:closed.append(reason))
        raw=World();raw.evidence_source='TEST_DOUBLE_NOT_CARLA'
        raw.get_actor=lambda i:raw.ego
        raw.bind_diagnostic_phase=lambda *a:(_ for _ in ()).throw(ValueError('BIND_REJECTED'))
        runtime=OfflinePhaseRuntime(ROOT,profile=PROFILE,ros_api=Bus().api(),monotonic=SteadyDouble(),child_factory=lambda *a:None)
        with patch('autonomy.adapters.scenario_phase_runtime.assemble_phase_child',return_value=child):
            with self.assertRaisesRegex(ValueError,'BIND_REJECTED'):
                runtime.bind('offline52-rejected',raw,raw.ego,requested_speed_mps=10/3.6)
        self.assertEqual(['RUNTIME_BIND_FAILURE'],closed)


class InitializationTests(unittest.TestCase):
    def test_batch_and_world_ticks_single_owner_and_handoff(self):
        ledger=InitializationTicks();raw=NS(tick=lambda:9)
        c=InitializationClient(NS(get_world=lambda:raw,apply_batch_sync=lambda a,b:['ok']),ledger)
        self.assertEqual(9,c.get_world().tick());self.assertEqual(['ok'],c.apply_batch_sync([],True))
        self.assertEqual(2,ledger.count)
        calls=[];ledger.phase=NS(inflight=None,guard=NS(abort=lambda x:calls.append(x)))
        with self.assertRaisesRegex(RuntimeError,'OUT_OF_PHASE'):c.apply_batch_sync([],True)
        self.assertEqual(1,len(calls))
    def test_initial_limit_and_unknown_progress(self):
        l=InitializationTicks()
        for _ in range(8):l.call('WORLD_TICK',lambda:1)
        with self.assertRaisesRegex(RuntimeError,'BUDGET'):l.call('WORLD_TICK',lambda:1)
        l=InitializationTicks()
        with self.assertRaises(TimeoutError):l.call('BATCH_TICK_CUE',lambda:(_ for _ in ()).throw(TimeoutError()))
        with self.assertRaisesRegex(RuntimeError,'INFLIGHT'):l.call('WORLD_TICK',lambda:1)


if __name__=='__main__':unittest.main()

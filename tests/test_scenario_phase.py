"""Resume46: actual project boundaries, external World/ROS/worker doubles only.

Synthetic request14ms/tick5ms, ACK0ms. Replay gaps are the original validation
intervals, not pure inference time. No live DDS, physics, or model execution.
"""
from dataclasses import asdict, replace
import json
from pathlib import Path
from queue import Queue, Empty
from threading import Event, Thread
from types import SimpleNamespace as NS
import tempfile
import unittest
from unittest.mock import patch
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import check_m4_scenario_dds as d
from autonomy.adapters.scenario_phase import (CONTRACT, PhaseContract, PhaseGuard,
    RemotePhase, OfflinePhaseLink, PhaseRecord, phase_wire)
from autonomy.adapters.scenario_dds import ScenarioDdsPeer,ScenarioDdsCore
from autonomy.adapters.scenario_ros2_node import create_scenario_io
from autonomy.adapters.scenario_runtime import PacedWorld
from autonomy.adapters.scenario_session import ScenarioSession
from autonomy.adapters.scenario_actuation import ScenarioActuation
from autonomy.adapters.scenario_worker import OwnedScenarioWorker,WorkerHandle
from autonomy.m2_readiness import brake_candidate
from autonomy.sensor_contract import SimulationClock,EgoEstimate
from autonomy.types import EgoState,Source,Stamp
from test_scenario_dds import Bus,manual_start
from test_scenario_backend import SteadyDouble
from test_scenario_actuation import World,API,APPROVED_SYNTHETIC,transform

EVIDENCE=[]


class Harness:
    def __init__(self,assembly=None):
        self.tmp=tempfile.TemporaryDirectory();self.out=Path(self.tmp.name)
        self.samples,self.identity=d.load_samples(163,profile='a163')
        self.expected=d.direct_expected(self.samples)
        self.binding=d.codec.ScenarioBinding('offline46','offline46',**self.identity)
        self.clock=SteadyDouble();self.clock.value=0.
        self.bus=Bus();api=self.bus.api()
        if assembly is None:
            self.pg=PhaseGuard(self.clock,offline_only=True);self.cg=PhaseGuard(self.clock,offline_only=True)
            from autonomy.adapters.scenario_phase_test_authority import LIMITS
            self.cg.bind_session_deadline(self.clock()+LIMITS['case_seconds'])
            self.remote=RemotePhase(self.binding,self.cg);self.link=OfflinePhaseLink(self.remote)
            self.phase=PhaseContract(self.binding,self.pg,self.link,offline_only=True)
            self.pio=create_scenario_io(self.binding,'peer',self.pg,_test_api=api)
            self.cio=create_scenario_io(self.binding,'core',self.cg,_test_api=api)
            self.core=ScenarioDdsCore(self.binding,d.load_stationary_lead_bridge(ROOT,requested_speed_mps=d.SPEED),
                self.cio,time_contract=CONTRACT)
        else:assembly(self,'core',api,None)
        self.process=NS(exit_code=None,stops=0)
        def stop():self.process.stops+=1;self.core.close()
        def wait(t):self.process.exit_code=0;return 0
        def factory(session,worker,token):
            self.core.start()
            return WorkerHandle(session,worker,token,lambda:True,lambda:self.process.exit_code,stop,wait)
        worker=OwnedScenarioWorker(self.binding.session_id,'offline46-core',factory,close_timeout_s=.2)
        if assembly is None:self.peer=ScenarioDdsPeer(self.binding,self.pio,worker,time_contract=CONTRACT)
        else:assembly(self,'peer',api,worker)
        for obj in (self.pg,self.cg,self.pio,self.cio):manual_start(obj)
        self.response_s=.014;self.tick_s=.005;self.no_reply=False
        def pump(seconds):
            self.pio.pump_once();self.cio.pump_once()
            if not self.cg.fault.is_set():self.core.process_once()
            self.clock.advance(self.response_s)
            if not self.no_reply:self.cio.pump_once();self.pio.pump_once()
        self.pio.wait=pump
        self.raw=World();self.raw.id=self.binding.world_id
        spawn=self.raw.spawn_actor
        def typed_spawn(*args,**kwargs):
            actor=spawn(*args,**kwargs);actor.type_id='sensor.other.collision';return actor
        self.raw.spawn_actor=typed_spawn
        self.raw.ego.id=self.binding.ego_id;self.raw.lead.id=self.binding.ego_id+100
        self.first=self.samples[0]['clock']['frame'];self.base=self.samples[0]['clock']['timestamp_s']
        self.raw.frame=self.first-2
        self.raw.get_map=lambda:NS(name='Town02')
        self.raw.get_actor=lambda identity:{self.raw.ego.id:self.raw.ego,self.raw.lead.id:self.raw.lead}.get(identity)
        self.raw.get_snapshot=lambda:NS(frame=self.raw.frame,
            timestamp=NS(elapsed_seconds=self.stamp(self.raw.frame)),
            find=lambda identity:self.raw.get_actor(identity))
        self.ticks=0
        def tick(*,seconds=None):
            self.ticks+=1;self.clock.advance(self.tick_s);self.raw.frame+=1;return self.raw.frame
        self.raw.tick=tick
        class Pacer:
            def request(_,fn):return fn(),{'offline_external_pacer':True}
        self.world=PacedWorld(self.raw,self.out,Pacer(),phase_contract=self.phase)
        api_apply=self.raw.ego.apply_control
        def timed_apply(command):
            if self.phase.stage=='APPLY_IN_FLIGHT':self.clock.advance(.001)
            api_apply(command)
        self.raw.ego.apply_control=timed_apply
        self.route=d.load_stationary_lead_bridge(ROOT).follow.route
        self.boundary=ScenarioActuation(self.world,self.raw.ego,self.raw.lead,self.route,self.out/'boundary',
            carla_api=API,session_id=self.binding.session_id,validate_session=lambda actor:None,
            exclusive_writer_check=lambda:True,criteria=APPROVED_SYNTHETIC,enabled=True,phase_contract=self.phase)
        # GT supervisor input is an explicit external fixture, never fed to core.
        # Keep a stationary test location and valid ten-metre gap; no dynamics prediction.
        def collect(clock):
            estimate=d.values(self.samples[max(0,min(162,clock.frame-self.first))])[0]
            truth=EgoState(estimate.ego.position,1.,estimate.ego.yaw_rad,
                Stamp(Source.GROUND_TRUTH,clock.timestamp_s,clock.frame,True))
            return truth,dict(sample=dict(lane_margin_m=.8,cross_track_m=0.,progress_m=2.),
                gap=dict(longitudinal_gt_gap_m=10.,ego_gt_speed_mps=1.,lead_gt_speed_mps=0.),
                traffic=dict(other_vehicles=[],walkers=[],relevant_signal=False),collisions=[],prior_command_response=None)
        self.boundary._collect=collect
        self.boundary.arm(self.binding.session_id)
        self.offsets=[0.]
        for g in d.original_timing_plan()['intervals']:self.offsets.append(self.offsets[-1]+g['interval_s'])
        self.zero=None;self.reads=[];self.lease_closed=False
        harness=self
        class Lease:
            start_clock=SimulationClock(harness.base-.1,harness.first-2)
            def read(_,clock,*,phase_wait=None):
                harness.reads.append(clock.frame)
                if clock.frame<harness.first:return EgoEstimate('INITIALIZING',None),None,{}
                if phase_wait is None:raise AssertionError('MISSING_COOPERATIVE_PREPARE')
                if harness.zero is None:harness.zero=harness.clock()
                due=harness.zero+harness.offsets[clock.frame-harness.first]
                if harness.clock()>due+1e-9:raise AssertionError('ORIGINAL_SCHEDULE_COMPRESSED')
                while harness.clock()<due:
                    harness.clock.advance(min(.005,due-harness.clock()));phase_wait.check()
                e,s,c=d.values(harness.samples[clock.frame-harness.first]);assert c==clock
                return e,s,{'source':'EXACT_STORED_SENSOR_INPUT_NO_NEW_INFERENCE'}
            def close(_):harness.lease_closed=True;return {'errors':[]}
        self.lease=Lease();self.stops=[]
        self.session=ScenarioSession(self.binding.session_id,self.world,lambda:self.world,ROOT,self.out/'session',
            lambda *args:self.lease,expected_ego_id=self.binding.ego_id,
            live_boundary_factory=lambda *args:self.boundary,actuation_approved=True,
            follow_complete=lambda:self.stops.append(True),requested_speed_mps=d.SPEED,
            backend='offline_remote',offline_backend_factory=lambda *args:self.peer,
            time_contract=CONTRACT,phase_contract=self.phase)
        self.loop=self.session.claim(self.raw.ego)
        # Real ProposalLoop startup, brake API, SR wrapper tick, readiness initializing.
        self.loop.step();self.world.tick();self.loop.step();self.world.tick()

    def first_request(self):
        command=self.loop.step()
        if self.loop.termination.request:raise AssertionError(self.loop.termination.request)
        return command

    def prepare_only(self):
        self.boundary.confirm_previous(self.current())
        self.peer.start();self.phase.prepare(self.current())

    def stamp(self,frame):
        i=frame-self.first
        if 0<=i<163:return self.samples[i]['clock']['timestamp_s']
        return self.base+i*.05 if i<0 else self.samples[-1]['clock']['timestamp_s']+(i-162)*.05

    def current(self):return SimulationClock(self.stamp(self.raw.frame),self.raw.frame)

    def close(self):
        self.loop.close();self.world.close();self.tmp.cleanup()


class PhaseTests(unittest.TestCase):
    def setUp(self):self.h=Harness()
    def tearDown(self):self.h.close()

    def test_163_existing_session_actuation_tick_readback(self):
        h=self.h;rows=[]
        for i,s in enumerate(h.samples):
            command=h.loop.step()
            self.assertIsNone(h.loop.termination.request,str(h.loop.termination.request))
            actual=dict(command=d.codec._scenario_plain(command),state=d.controller_state(h.core.endpoint.core))
            reply=json.loads(h.bus.sent[-1][1])['payload'];self.assertEqual(s['target'],reply['detail']['target'])
            self.assertEqual(h.expected[i]['state'],actual['state']);self.assertEqual(s['command'],actual['command'])
            self.assertEqual('APPLIED',h.phase.stage)
            deadline=h.pg.deadline;h.world.tick();self.assertEqual('READBACK',h.phase.stage)
            h.boundary.confirm_previous(h.current())
            self.assertEqual('COMPLETE',h.phase.stage);self.assertEqual(deadline,h.pg.deadline)
            rows.append(dict(frame=s['clock']['frame'],state_match=True,command_match=True,target_match=True,
                request_s=h.peer.tracker.sent_wall,readback_s=h.clock(),deadline=deadline,
                selection_frame=s['selection']['observation']['stamp']['frame']))
        self.assertEqual(163,h.boundary.normal_requests);self.assertEqual(163,h.boundary.normal_confirmations)
        self.assertEqual({f'request-{i}':1 for i in range(1,164)},h.peer.tracker.consumed)
        self.assertEqual(h.peer.tracker.consumed,h.core.endpoint.step_counts)
        self.assertEqual(81,sum(r['frame']!=r['selection_frame'] for r in rows))
        EVIDENCE.append(dict(case='CONNECTED_163_OFFLINE',rows=rows,phase_events=h.phase.events,
            phase_messages=len(h.link.records),normal_ticks=h.ticks-2,
            assumptions=dict(request_s=.014,apply_s=.001,tick_s=.005,readback_s=0,ack_s=0),
            actual='NOT_RUN'))

    def test_prepare_requires_returned_tick_and_readback(self):
        h=self.h;h.peer.start()
        with self.assertRaisesRegex(RuntimeError,'EVIDENCE'):h.phase.prepare(h.current())

    def test_prepare_reentry_does_not_extend(self):
        h=self.h;h.prepare_only();deadline=h.pg.deadline;h.clock.advance(.1)
        with self.assertRaisesRegex(RuntimeError,'REENTRY'):h.phase.prepare(h.current())
        self.assertEqual(deadline,h.pg.deadline)

    def test_duplicate_ack_latches_without_extension(self):
        h=self.h;h.prepare_only();deadline=h.pg.deadline
        with self.assertRaisesRegex(RuntimeError,'ACK'):h.phase.accept_ack(h.link.records[-1][1])
        self.assertEqual(deadline,h.pg.deadline);self.assertTrue(h.pg.fault.is_set())

    def test_prepare_timeout_cancels_queue_wait(self):
        h=self.h;h.prepare_only()
        class Missing:
            def get(_,timeout):h.clock.advance(timeout);raise Empty
        with self.assertRaisesRegex(RuntimeError,'PREPARE_DEADLINE'):
            h.phase.wait.get(Missing(),99.,h.clock)
        self.assertEqual(0,len(h.core.endpoint.step_counts));self.assertLess(h.clock(),h.pg.deadline+.051)

    def test_missing_ack_uses_same_prepare_budget(self):
        h=self.h;h.boundary.confirm_previous(h.current());h.peer.start()
        def lost(wire,wait):
            h.clock.advance(2.001);wait.check()
        h.link.exchange=lost
        with self.assertRaisesRegex(RuntimeError,'PREPARE_DEADLINE'):h.phase.prepare(h.current())

    def test_foreign_ack_rejected(self):
        h=self.h;h.boundary.confirm_previous(h.current());h.peer.start();original=h.link.exchange
        def wrong(wire,wait):
            r=json.loads(original(wire,wait));r['binding']['world_id']+=1;return json.dumps(r)
        h.link.exchange=wrong
        with self.assertRaisesRegex(RuntimeError,'BINDING'):h.phase.prepare(h.current())

    def test_expired_before_apply_no_normal_call(self):
        h=self.h;original=h.boundary._apply
        def delayed(command,clock,reason):
            if reason.startswith('NORMAL_SENSOR'):h.clock.advance(.201)
            return original(command,clock,reason)
        h.boundary._apply=delayed
        h.loop.step()
        self.assertTrue(h.pg.fault.is_set());self.assertEqual(0,h.boundary.normal_requests)
        self.assertFalse(any(c.throttle>0 for c in h.raw.ego.commands))
        # Resume47 explicitly defines a separate abort-anchored .2s budget.
        self.assertEqual('BRAKE_APPLIED',h.phase.recovery)
        h.world.tick();h.loop.step()
        self.assertEqual('CONFIRMED',h.phase.recovery)
        self.assertEqual(0,h.boundary.normal_confirmations)

    def test_expired_after_apply_before_tick(self):
        h=self.h;h.first_request();h.clock.advance(.201);count=h.ticks
        with self.assertRaisesRegex(RuntimeError,'CYCLE_DEADLINE'):h.world.tick()
        self.assertEqual(count,h.ticks)

    def test_tick_return_after_deadline_not_readback(self):
        h=self.h;h.first_request();h.tick_s=.201
        h.world.tick()
        self.assertEqual('ABORT_RETURNED',h.phase.stage);self.assertEqual('CYCLE_DEADLINE',h.pg.reason)
        self.assertIsNone(h.phase.inflight);self.assertEqual(0,h.boundary.normal_confirmations)

    def test_rpc_exception_keeps_unknown_inflight_no_retry(self):
        h=self.h;h.first_request()
        def fail():raise TimeoutError('RPC_TEST_TIMEOUT')
        h.raw.tick=fail
        with self.assertRaises(TimeoutError):h.world.tick()
        self.assertIsNotNone(h.phase.inflight)
        with self.assertRaises(RuntimeError):h.world.tick()
        self.assertIn('NOT_VERIFIED_TICK_PROGRESS',h.phase.confirmation()['error'])

    def test_readback_late_and_before_sensor_wait(self):
        h=self.h;h.first_request();h.world.tick();before=len(h.reads);h.clock.advance(.201)
        h.loop.step()
        self.assertEqual(before,len(h.reads));self.assertTrue(h.pg.fault.is_set())
        self.assertIsNotNone(h.loop.termination.request)

    def test_readback_value_mismatch(self):
        h=self.h;h.first_request();h.world.tick();original=h.raw.ego.get_control
        h.raw.ego.get_control=lambda:NS(**{**vars(original()),'throttle':.99})
        h.loop.step();self.assertTrue(h.boundary.readback_errors);self.assertTrue(h.pg.fault.is_set())

    def test_no_permit_and_duplicate_tick(self):
        h=self.h;h.prepare_only()
        with self.assertRaisesRegex(RuntimeError,'PERMIT'):h.world.tick()

    def test_inflight_cannot_prepare(self):
        h=self.h;h.first_request();h.phase.before_tick(h.world)
        with self.assertRaisesRegex(RuntimeError,'EVIDENCE'):h.phase.prepare(h.current())

    def test_worker_exit_prepare(self):
        h=self.h;h.prepare_only();h.process.exit_code=7
        with self.assertRaisesRegex(RuntimeError,'WORKER_EXIT'):h.phase.wait.check()
        self.assertTrue(h.pg.fault.is_set())

    def test_response_loss_clock_frozen_late_rejected(self):
        h=self.h;h.bus.filter=lambda topic,wire:[] if topic=='reply' else [wire];h.loop.step()
        self.assertTrue(h.pg.fault.is_set());self.assertEqual({},h.peer.tracker.consumed)
        self.assertEqual(1,len(h.core.endpoint.step_counts))
        with self.assertRaises(RuntimeError):h.peer.observe(*d.values(h.samples[1]))

    def test_actual_factory_blocked_before_ros_import(self):
        h=self.h
        with self.assertRaisesRegex(ValueError,'ACTUAL_PHASE'):create_scenario_io(h.binding,'peer',h.pg)
        with self.assertRaisesRegex(ValueError,'CONTRACT'):ScenarioDdsPeer(h.binding,h.pio,h.peer.worker)

    def test_current_world_change_during_wait(self):
        h=self.h;h.prepare_only();h.raw.id+=1
        with self.assertRaises(RuntimeError):h.phase.wait.check()
        self.assertTrue(h.pg.fault.is_set())

    def test_duplicate_normal_tick_cannot_progress(self):
        h=self.h;h.first_request();h.world.tick();n=h.ticks
        with self.assertRaisesRegex(RuntimeError,'PERMIT'):h.world.tick()
        self.assertEqual(n,h.ticks);self.assertTrue(h.pg.fault.is_set())

    def test_old_epoch_ack_and_sender_rejected(self):
        h=self.h;h.prepare_only();ack=json.loads(h.link.records[-1][1]);ack['epoch']=0
        with self.assertRaises((ValueError,RuntimeError)):h.phase.accept_ack(json.dumps(ack))
        self.assertTrue(h.pg.fault.is_set())

    def test_ack_time_is_inside_shared_prepare_budget(self):
        h=self.h;original=h.link.exchange
        def delayed(wire,wait):
            h.clock.advance(1.7);return original(wire,wait)
        h.link.exchange=delayed;h.prepare_only();remaining=h.phase.wait.remaining()
        self.assertAlmostEqual(.3,remaining)
        h.clock.advance(.301)
        with self.assertRaisesRegex(RuntimeError,'PREPARE_DEADLINE'):h.phase.wait.check()

    def test_begin_ack_time_is_inside_original_cycle_deadline(self):
        h=self.h;original=h.link.exchange
        def delayed(wire,wait):
            if json.loads(wire)['stage']=='BEGIN':h.clock.advance(.201)
            return original(wire,wait)
        h.link.exchange=delayed;h.loop.step()
        self.assertEqual({},h.core.endpoint.step_counts);self.assertEqual({},h.peer.tracker.consumed)
        self.assertIn('CYCLE_DEADLINE',h.pg.reason)

    def test_core_admission_after_begin_deadline_does_not_step_C12(self):
        h=self.h;original=h.core.endpoint.handle
        def delayed(wire):h.clock.advance(.201);return original(wire)
        h.core.endpoint.handle=delayed;h.loop.step()
        self.assertEqual({},h.core.endpoint.step_counts);self.assertEqual({},h.peer.tracker.consumed)

    def test_callback_delay_C11_does_not_consume(self):
        h=self.h;h.pio.executor.before_callback=lambda:h.clock.advance(.201)
        h.loop.step();self.assertEqual({},h.peer.tracker.consumed)
        self.assertEqual(1,len(h.core.endpoint.step_counts));self.assertTrue(h.pg.fault.is_set())

    def test_worker_exit_after_consume_blocks_apply_C09(self):
        h=self.h;original=h.pg.commit_consume
        def commit(*args):
            result=original(*args);h.process.exit_code=7;return result
        h.pg.commit_consume=commit;h.loop.step()
        self.assertEqual(1,len(h.peer.tracker.consumed));self.assertEqual(0,h.boundary.normal_requests)
        self.assertTrue(h.pg.fault.is_set())

    def test_abort_between_consume_check_and_commit(self):
        h=self.h;arrived=Event();release=Event();original=h.pg.commit_consume
        def aborter():
            if arrived.wait(2):h.pg.abort('INJECTED_ABORT');release.set()
        t=Thread(target=aborter);t.start()
        def before(*args):
            arrived.set();self.assertTrue(release.wait(2));return original(*args)
        h.pg.commit_consume=before
        try:h.loop.step()
        finally:arrived.set();t.join(2)
        self.assertFalse(t.is_alive());self.assertEqual({},h.peer.tracker.consumed)
        self.assertEqual(0,h.boundary.normal_requests)

    def test_abort_inside_apply_is_not_rpc_cancellation(self):
        h=self.h;native=h.raw.ego.apply_control
        def applying(command):
            native(command)
            if command.throttle>0:h.pg.abort('AFTER_API_ENTRY')
        h.raw.ego.apply_control=applying;h.loop.step()
        self.assertTrue(any(c.throttle>0 for c in h.raw.ego.commands))
        self.assertEqual(0.,h.raw.ego.commands[-1].throttle);self.assertEqual(1.,h.raw.ego.commands[-1].brake)
        h.world.tick();h.loop.step()  # one BRAKE tick, never a normal tick
        self.assertEqual('CONFIRMED',h.phase.recovery)
        self.assertEqual(0,h.boundary.normal_confirmations)

    def test_core_close_busy_keeps_not_closed(self):
        h=self.h;h.prepare_only();h.core.busy.acquire()
        try:
            result=h.core.close();self.assertEqual('NOT_CLOSED',result['core']['state'])
        finally:h.core.busy.release()

    def test_abort_reply_arrival_rejected_C05(self):
        h=self.h;h.first_request();wire=h.bus.sent[-1][1];h.pg.abort('TEST_ABORT')
        before=dict(h.peer.tracker.consumed);h.pio.receive(NS(data=wire))
        self.assertEqual(before,h.peer.tracker.consumed);self.assertTrue(h.pio.rx.empty())

    def test_sensor_wait_checks_real_ControlTap_and_front_lease(self):
        from autonomy.adapters.m2_control_adapter import ControlTap
        from autonomy.adapters.scenario_sensors import BorrowedSensorLease
        h=self.h;h.prepare_only()
        class Missing:
            def get(_,timeout):h.clock.advance(timeout);raise Empty
        tap=ControlTap.__new__(ControlTap);tap.wait_s=2.;tap.pending={};tap.queue=Missing()
        with self.assertRaisesRegex(RuntimeError,'PREPARE_DEADLINE'):
            tap.collect(h.current(),0.,phase_wait=h.phase.wait)
        lease=BorrowedSensorLease.__new__(BorrowedSensorLease)
        with self.assertRaisesRegex(RuntimeError,'PREPARE_DEADLINE'):
            lease.read(h.current(),phase_wait=h.phase.wait)

    def test_detector_response_wait_cancels_and_rejects_late_result(self):
        from autonomy.adapters.scenario_detector_process import ScenarioDetectorProcess
        h=self.h;h.prepare_only()
        detector=ScenarioDetectorProcess.__new__(ScenarioDetectorProcess)
        class Missing:
            def get(_,timeout):h.clock.advance(timeout);raise Empty
        detector.responses=Missing()
        with self.assertRaisesRegex(RuntimeError,'PREPARE_DEADLINE'):
            detector._receive(float('inf'),phase_wait=h.phase.wait)
        detector.responses=Queue();detector.responses.put({'kind':'RESULT'})
        with self.assertRaisesRegex(RuntimeError,'PREPARE_DEADLINE'):
            detector._receive(float('inf'),phase_wait=h.phase.wait)
        self.assertEqual(1,detector.responses.qsize())

    def test_final_readback_expiration_cannot_open_prepare(self):
        h=self.h;h.first_request();h.world.tick();h.clock.value=h.pg.deadline+.000001
        with self.assertRaisesRegex(RuntimeError,'CYCLE_DEADLINE'):h.boundary.confirm_previous(h.current())
        with self.assertRaises(RuntimeError):h.phase.prepare(h.current())

    def test_deadline_exact_equal_allowed_then_excess_rejected(self):
        h=self.h;h.prepare_only();h.clock.value=h.pg.deadline
        h.pg.check();h.clock.advance(.000001)
        with self.assertRaisesRegex(RuntimeError,'PREPARE_DEADLINE'):h.pg.check()

    def test_remote_clock_offset_not_compared_as_network_latency(self):
        h=self.h;h.cg.monotonic=lambda:h.clock()+100000.
        # Shift the whole external core clock coordinate, including its fixed
        # session bound; this is not a runtime deadline renewal API.
        h.cg.session_deadline+=100000.
        h.first_request();remote_deadline=h.cg.deadline
        self.assertGreater(remote_deadline-h.pg.deadline,99999.)
        h.world.tick();h.boundary.confirm_previous(h.current())
        self.assertEqual('COMPLETE',h.phase.stage)
        self.assertIsNone(h.cg.deadline)
        self.assertEqual(1,len(h.peer.tracker.consumed))

    def test_same_frame_is_not_a_prepare_receipt(self):
        h=self.h;h.boundary.confirm_previous(h.current());h.peer.start();h.phase.tick_receipt=None
        with self.assertRaisesRegex(RuntimeError,'EVIDENCE'):h.phase.prepare(h.current())
        self.assertEqual('ABORT',h.phase.state)

    def test_prepare_cannot_wait_for_future_frame(self):
        h=self.h;h.prepare_only();h.raw.frame+=1
        with self.assertRaisesRegex(RuntimeError,'SNAPSHOT'):h.phase.wait.check()
        self.assertEqual('ABORT',h.phase.state)

    def test_phase_ack_cannot_clear_abort_C13(self):
        h=self.h;h.prepare_only();ack=h.link.records[-1][1]
        h.phase.guard.abort('MALFORMED_PHASE')
        with self.assertRaisesRegex(RuntimeError,'MALFORMED'):h.phase.accept_ack(ack)
        self.assertEqual('ABORT',h.phase.state);self.assertEqual(0,len(h.peer.tracker.consumed))

    def test_wrong_proposal_not_replaced_by_last_command(self):
        h=self.h;h.prepare_only()
        command,detail=h.peer.observe(*d.values(h.samples[0]))
        with self.assertRaisesRegex(RuntimeError,'APPLY_PERMIT'):
            h.phase.before_apply(replace(command,throttle=command.throttle-.01),h.current(),True)
        self.assertEqual('ABORT',h.phase.state)

    def test_prepare_independent_guard_without_ros_clock_C10(self):
        clock=SteadyDouble();clock.value=0.
        guard=PhaseGuard(clock,offline_only=True);guard.deadline=2.;guard.deadline_kind='PREPARE'
        periods=[]
        class MonitorEvent:
            def wait(_,seconds):periods.append(seconds);clock.advance(2.001);return False
            def set(_):pass
        guard.stop=MonitorEvent();guard.start();guard.thread.join(2)
        self.assertFalse(guard.thread.is_alive());self.assertEqual([.05],periods)
        self.assertEqual('PREPARE_DEADLINE',guard.reason);guard.close()


class PhaseCodecTests(unittest.TestCase):
    def test_strict_binding_reuses_scenario_identity_contract(self):
        samples,identity=d.load_samples(1)
        binding=d.codec.ScenarioBinding('offline-codec','offline-codec',**identity)
        record=PhaseRecord(CONTRACT,asdict(binding),1,112727,'','PARK','sr_owner')
        self.assertIsInstance(phase_wire(record),str)
        for key,value in [('world_id',True),('ego_id',1.0),('run_id',''),('core_config_sha256','not-hash')]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                phase_wire(replace(record,binding={**record.binding,key:value}))


if __name__=='__main__':unittest.main()

"""Scenario backend doubles only: no ROS/DDS/CARLA/process launch or real apply."""
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from autonomy.adapters.scenario_backend import (RequestTracker, ScenarioCoreEndpoint,
    OfflineScenarioBackend)
from autonomy.adapters.scenario_bridge import ScenarioCoreBridge
from autonomy.adapters.scenario_session import ScenarioSession
from autonomy.adapters.scenario_worker import OwnedScenarioWorker, WorkerHandle
from autonomy.m2_readiness import brake_candidate
from autonomy.ros2_contract import (encode_scenario_request, scenario_reply_from_core,
                                    encode_scenario_reply)
from autonomy.sensor_contract import EgoEstimate, SimulationClock
from autonomy.route import Route
from autonomy.types import Point
from test_ros2_scenario_contract import request
import test_scenario_actuation as actuation_fixture

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = []


class SteadyDouble:
    def __init__(self): self.value = 100.
    def __call__(self): return self.value
    def advance(self, seconds): self.value += max(seconds, .000001)


def new_core():
    return ScenarioCoreBridge(Route([Point(0., 0.), Point(90., 0.)]),
        wheelbase_m=2.86046875, max_steer_rad=1.2217303432379762, requested_speed_mps=10/3.6)


class WorkerDouble:
    def __init__(self, endpoint):
        self.endpoint = endpoint
        self.exit_code = None
        self.ready = True
        self.close_code = 0
        self.creations = self.stops = self.waits = 0
        self.foreign = False
    def create(self, session, worker, token):
        self.creations += 1
        self.endpoint.start()
        return WorkerHandle('foreign' if self.foreign else session, worker, token,
                            lambda: self.ready, lambda: self.exit_code, self.stop, self.wait)
    def stop(self): self.stops += 1
    def wait(self, timeout):
        assert timeout == .2
        self.waits += 1
        if self.close_code is not None:
            self.endpoint.close()
        self.exit_code = self.close_code
        return self.exit_code


class WireDouble:
    offline_only = True
    def __init__(self, endpoint, steady, process):
        self.endpoint, self.steady, self.process = endpoint, steady, process
        self.queue = []
        self.mode = 'normal'
        self.closed = 0
        self.last_reply = None
        self.waits = 0
    def send(self, wire):
        if self.mode == 'publish_failure': return False
        if self.mode == 'worker_exit':
            self.process.exit_code = 7
            return True
        if self.mode == 'no_reply': return True
        if self.mode == 'publish_exception': raise OSError('PUBLISH_EXCEPTION')
        value = self.endpoint.handle(wire)
        self.last_reply = value
        if self.mode == 'stale': value = self.previous_reply
        elif self.mode == 'malformed': value = '{'
        elif self.mode == 'aborted':
            from autonomy.ros2_contract import decode_scenario_request
            r = decode_scenario_request(wire, self.endpoint.binding)
            value = encode_scenario_reply(scenario_reply_from_core(r, brake_candidate(r.clock),
                dict(state='ABORTED', reason='REMOTE_TEST_ABORT', applied=False,
                     actuation_enabled=False, command_is_proposal=True)), r)
        elif self.mode in ('session_id', 'world_id', 'ego_id', 'run_id', 'request_id', 'command'):
            d = json.loads(value)
            # Wire payload shape is fixed by resume30, not a mock codec.
            p = d['payload']
            if self.mode == 'command': p['command']['throttle'] = 2.
            elif self.mode == 'request_id': p['request_id'] = 'wrong'
            else:
                old = p['binding'][self.mode]
                p['binding'][self.mode] = old + 1 if type(old) is int else old + '-wrong'
            value = json.dumps(d)
        self.previous_reply = self.last_reply
        self.queue.append(value)
        if self.mode == 'duplicate': self.queue.append(value)
        if self.mode == 'delayed': self.steady.advance(.200001)
        return True
    def receive_nowait(self): return self.queue.pop(0) if self.queue else None
    def wait(self, seconds): self.waits += 1; self.steady.advance(seconds)
    def close(self): self.closed += 1


def system(binding=None, core=None):
    binding = binding or request().binding
    steady = SteadyDouble()
    endpoint = ScenarioCoreEndpoint(binding, core or new_core())
    process = WorkerDouble(endpoint)
    worker = OwnedScenarioWorker(binding.session_id, 'offline-owned-worker', process.create, close_timeout_s=.2)
    wire = WireDouble(endpoint, steady, process)
    backend = OfflineScenarioBackend(binding, wire, worker, monotonic=steady)
    return NS(backend=backend, wire=wire, worker=worker, endpoint=endpoint, process=process, steady=steady)


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.s = system(); self.s.backend.start()
    def tearDown(self): self.s.backend.close()
    def observe(self, frame=20):
        r = request(frame)
        return self.s.backend.observe(r.estimate, r.selection, r.clock)
    def assert_latched(self):
        self.assertEqual('ABORTED', self.s.backend.state)
        before = dict(self.s.endpoint.step_counts)
        with self.assertRaises(Exception): self.observe(22)
        self.assertEqual(before, self.s.endpoint.step_counts)
    def test_one_core_one_step_one_consumption(self):
        controller = self.s.endpoint.core.follow.controller
        with patch.object(controller, 'step', wraps=controller.step) as step:
            self.observe(); self.s.steady.advance(.05); self.observe(21)
            self.assertEqual(2, step.call_count)
        self.assertEqual({'request-1': 1, 'request-2': 1}, self.s.endpoint.step_counts)
        self.assertEqual(self.s.endpoint.step_counts, self.s.backend.tracker.consumed)
        self.assertIs(controller, self.s.endpoint.core.follow.controller)
        with self.assertRaises(ValueError): ScenarioCoreEndpoint(request().binding, self.s.endpoint.core)
    def test_duplicate_request_never_steps_twice(self):
        wire = encode_scenario_request(request())
        self.s.endpoint.handle(wire)
        with self.assertRaisesRegex(RuntimeError, 'DUPLICATE'): self.s.endpoint.handle(wire)
        self.assertEqual({'request-20': 1}, self.s.endpoint.step_counts)
        with self.assertRaises(RuntimeError): self.s.endpoint.handle(encode_scenario_request(request(21)))
    def test_reentrant_core_call_cannot_step_again_or_emit_normal_reply(self):
        endpoint=self.s.endpoint;wire=encode_scenario_request(request())
        original=endpoint.core.observe
        def nested(*args):
            with self.assertRaisesRegex(RuntimeError,'REENTRANT'):endpoint.handle(wire)
            return original(*args)
        with patch.object(endpoint.core,'observe',side_effect=nested):
            with self.assertRaisesRegex(RuntimeError,'REENTRANT'):endpoint.handle(wire)
        self.assertEqual({'request-20':1},endpoint.step_counts)
        self.assertEqual('ABORTED',endpoint.state)
    def test_out_of_order_and_time_gap_rejected_before_core(self):
        for later in (request(19), request(22), replace(request(21), clock=SimulationClock(1.1,21))):
            with self.subTest(frame=later.clock.frame):
                s = system(); s.backend.start()
                s.endpoint.handle(encode_scenario_request(request()))
                with self.assertRaises(Exception): s.endpoint.handle(encode_scenario_request(later))
                self.assertEqual(1, len(s.endpoint.step_counts)); s.backend.close()
    def test_tracker_outstanding_duplicate_and_consumed(self):
        p = self.s.backend.tracker; r = request()
        p.submit(r)
        with self.assertRaisesRegex(RuntimeError, 'OUTSTANDING'): p.submit(r)
        self.assertEqual(0, len(self.s.endpoint.step_counts))
    def test_tracker_replayed_request_after_consumption(self):
        p = self.s.backend.tracker; r = request()
        wire = p.submit(r); p.receive(self.s.endpoint.handle(wire)); p.consume()
        with self.assertRaisesRegex(RuntimeError, 'DUPLICATE_REQUEST'): p.submit(r)
    def test_consumed_response_cannot_be_consumed_twice(self):
        self.observe()
        with self.assertRaises(RuntimeError): self.s.backend.tracker.consume()
        self.assert_latched()
    def test_duplicate_reply_before_consumption(self):
        self.s.wire.mode = 'duplicate'
        with self.assertRaisesRegex(RuntimeError, 'DUPLICATE_REPLY'): self.observe()
        self.assertEqual({}, self.s.backend.tracker.consumed); self.assert_latched()
    def test_duplicate_reply_after_consumption(self):
        self.observe()
        with self.assertRaisesRegex(RuntimeError, 'DUPLICATE_OR_UNSOLICITED'):
            self.s.backend.tracker.receive(self.s.wire.last_reply)
        self.assert_latched()
    def test_independent_invalid_reply_and_publish_cases(self):
        for mode in ('session_id','world_id','ego_id','run_id','request_id','command',
                     'malformed','aborted','publish_failure','publish_exception','worker_exit','delayed'):
            with self.subTest(mode=mode):
                s = system(); s.backend.start(); s.wire.mode = mode; r = request()
                with self.assertRaises(Exception) as error: s.backend.observe(r.estimate,r.selection,r.clock)
                self.assertNotIsInstance(error.exception,(KeyError,AttributeError,AssertionError))
                if mode in ('session_id','world_id','ego_id','run_id','request_id'):
                    self.assertIn('correlation mismatch',str(error.exception))
                elif mode=='aborted':self.assertIn('REMOTE_ABORTED',str(error.exception))
                elif mode=='worker_exit':self.assertIn('WORKER_EXIT:7',str(error.exception))
                elif mode=='delayed':self.assertIn('REPLY_TIMEOUT',str(error.exception))
                EVIDENCE.append(dict(case=mode,reason=str(error.exception),state=s.backend.state,
                    core_calls=dict(s.endpoint.step_counts),consumed=dict(s.backend.tracker.consumed)))
                self.assertEqual('ABORTED',s.backend.state)
                self.assertEqual({},s.backend.tracker.consumed)
                s.wire.mode='normal'
                with self.assertRaises(Exception): s.backend.observe(r.estimate,r.selection,r.clock)
                s.backend.close()
    def test_stale_previous_reply(self):
        self.observe(); self.s.wire.mode = 'stale'
        with self.assertRaises(Exception): self.observe(21)
        self.assert_latched()
    def test_no_reply_simulation_stopped_wall_timeout(self):
        self.s.wire.mode = 'no_reply'; c = request().clock
        with self.assertRaisesRegex(RuntimeError, 'REPLY_TIMEOUT'): self.observe()
        self.assertEqual(c, self.s.backend.tracker.pending.clock)
        self.assertLessEqual(self.s.wire.waits, 42)
        self.assertGreater(self.s.steady.value, 100.2)
        self.assertLess(self.s.steady.value, 100.206)
        EVIDENCE.append(dict(case='fixed_simulation_wall_timeout',clock=dict(frame=c.frame,timestamp_s=c.timestamp_s),
            elapsed_wall_s=self.s.steady.value-100.,poll_waits=self.s.wire.waits,reason=self.s.backend.tracker.reason))
        self.assert_latched()
    def test_late_reply_after_timeout_and_abort(self):
        p = self.s.backend.tracker; r = request()
        wire=p.submit(r); reply=self.s.endpoint.handle(wire)
        self.s.steady.advance(.200001)
        with self.assertRaisesRegex(RuntimeError,'TIMEOUT'):p.poll()
        with self.assertRaises(RuntimeError):p.receive(reply)
        self.assertEqual({},p.consumed); self.assert_latched()
    def test_stream_watchdog_and_heartbeat_not_extension(self):
        self.observe();self.s.steady.advance(.234596751)
        with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT'):self.s.backend.poll()
        self.assert_latched()
    def test_queued_late_response_blocks_new_request(self):
        self.observe();self.s.wire.queue.append(self.s.wire.last_reply)
        with self.assertRaisesRegex(RuntimeError,'LATE_OR_UNSOLICITED'):self.observe(21)
        self.assertEqual(1,len(self.s.endpoint.step_counts));self.assert_latched()
    def test_invalid_monotonic_and_frozen_clock_bounded(self):
        self.observe();self.s.steady.value=99.
        with self.assertRaisesRegex(RuntimeError,'MONOTONIC'):self.s.backend.poll()
        s=system();s.backend.start();s.wire.mode='no_reply';s.wire.wait=lambda t:None
        r=request()
        with self.assertRaisesRegex(RuntimeError,'BOUNDED_WAIT'):s.backend.observe(r.estimate,r.selection,r.clock)
        s.backend.close()
    def test_invalid_sensor_is_not_fabricated_or_sent(self):
        r=request();e=replace(r.estimate,status='INITIALIZING')
        with self.assertRaises(Exception):self.s.backend.observe(e,r.selection,r.clock)
        self.assertEqual({},self.s.endpoint.step_counts);self.assert_latched()
    def test_no_post_close_command_or_fallback(self):
        self.observe();self.s.backend.close()
        with self.assertRaises(Exception):self.observe(21)
        self.assertEqual(1,len(self.s.endpoint.step_counts))


class WorkerTests(unittest.TestCase):
    def test_normal_once_and_duplicate_start(self):
        s=system();s.backend.start()
        with self.assertRaisesRegex(RuntimeError,'ALREADY'):s.worker.start()
        result=s.backend.close();self.assertIs(result,s.backend.close())
        self.assertEqual('PASS',result['worker']['status'])
        self.assertEqual((1,1,1),(s.process.creations,s.process.stops,s.process.waits))
    def test_nonzero_and_timeout_distinct(self):
        for code,status in ((3,'EXIT_FAILED'),(None,'EXIT_TIMEOUT')):
            with self.subTest(code=code):
                s=system();s.backend.start();s.process.close_code=code
                self.assertEqual(status,s.backend.close()['worker']['status'])
                s.backend.close();self.assertEqual(1,s.process.waits)
    def test_foreign_not_closed(self):
        s=system();s.process.foreign=True
        with self.assertRaisesRegex(RuntimeError,'OWNERSHIP'):s.backend.start()
        s.backend.close();self.assertEqual((0,0),(s.process.stops,s.process.waits))
    def test_not_ready_owned_still_closed(self):
        s=system();s.process.ready=False
        with self.assertRaisesRegex(RuntimeError,'NOT_READY'):s.backend.start()
        self.assertEqual('PASS',s.backend.close()['worker']['status'])
    def test_creation_exception_and_no_retry(self):
        s=system()
        def fail(*args):raise OSError('CREATE_FAILED')
        s.worker.factory=fail
        with self.assertRaises(OSError):s.backend.start()
        with self.assertRaises(RuntimeError):s.backend.start()
        self.assertEqual('NOT_CREATED_OR_NOT_OWNED',s.backend.close()['worker']['status'])
    def test_stop_exception_wait_still_attempted(self):
        s=system();s.backend.start()
        def fail():raise OSError('STOP_FAILED')
        s.worker.handle=replace(s.worker.handle,request_stop=fail)
        self.assertEqual('EXIT_FAILED',s.backend.close()['worker']['status'])
        self.assertEqual(1,s.process.waits)
    def test_wait_exception_no_repeat(self):
        s=system();s.backend.start()
        def fail(t):raise TimeoutError('OWNED_WAIT_TIMEOUT')
        s.worker.handle=replace(s.worker.handle,wait=fail)
        self.assertEqual('EXIT_TIMEOUT',s.backend.close()['worker']['status'])
        s.backend.close();self.assertEqual(1,s.process.stops)
    def test_poll_failure_still_attempts_owned_stop(self):
        s=system();s.backend.start()
        def fail():raise OSError('POLL_FAILED')
        s.worker.handle=replace(s.worker.handle,poll=fail)
        self.assertEqual('EXIT_FAILED',s.backend.close()['worker']['status'])
        self.assertEqual((1,1),(s.process.stops,s.process.waits))
    def test_identity_changed_handle_not_stopped(self):
        s=system();s.backend.start()
        s.worker.handle=replace(s.worker.handle,session_id='not-owned')
        self.assertEqual('OWNERSHIP_LOST',s.backend.close()['worker']['status'])
        self.assertEqual((0,0),(s.process.stops,s.process.waits))


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.f=actuation_fixture.ScenarioActuationTests();self.f.setUp()
        self.w=self.f.world;self.b=self.f.create();self.b.arm('explicit-test')
        self.loop=None
    def tearDown(self):
        if self.loop:self.loop.close()
        self.f.tearDown()
    def clock(self,frame):
        self.w.frame=frame
        return SimulationClock(1.+(frame-20)*.05,frame)
    def build(self):
        self.w.get_map=lambda:NS(name='Town02',get_waypoint=lambda vertex,**kw:NS(
            is_junction=False,road_id=12,lane_id=-1,lane_width=3.5,
            transform=actuation_fixture.transform(vertex.x)))
        self.w.get_actor=lambda identity:{3:self.w.ego,4:self.w.lead}.get(identity)
        class Lease:
            start_clock=SimulationClock(1.3,26)
            closed=False
            def read(lease,clock):
                if clock.frame==27:return EgoEstimate('INITIALIZING',None),None,{}
                r=request(clock.frame,speed=0.)
                return r.estimate,r.selection,{}
            def close(lease):lease.closed=True;return {'errors':[]}
        self.lease=Lease();self.stops=[]
        for frame in range(20,26):self.b.step(brake_candidate(self.clock(frame)),None,None,self.clock(frame),{},ready=False)
        self.clock(26)
        binding=replace(request().binding,session_id='resume31-offline',world_id=self.w.id,ego_id=self.w.ego.id)
        self.s=system(binding)
        session=ScenarioSession(binding.session_id,self.w,lambda:self.w,ROOT,Path(self.f.tmp.name)/'session',
            lambda *args:self.lease,live_boundary_factory=lambda *args:self.b,
            actuation_approved=True,requested_speed_mps=10/3.6,follow_complete=lambda:self.stops.append('SR_STOP'),
            backend='offline_remote',offline_backend_factory=lambda *args:self.s.backend)
        with patch('autonomy.adapters.scenario_session.load_stationary_lead_bridge',
                   side_effect=AssertionError('DUPLICATE_LOCAL_CORE_FORBIDDEN')):
            self.loop=session.claim(self.w.ego)
        for frame in range(26,29):self.clock(frame);self.loop.step()
        self.assertIsNotNone(self.loop.normal_start)
        self.assertEqual(1,self.b.normal_requests)
        return self.loop
    def verify_fault(self,mode):
        loop=self.build();self.s.wire.mode=mode
        normal=sum(c.throttle>0 for c in self.w.ego.commands)
        self.clock(29);loop.step()
        self.assertIn('SAFETY_ABORT',loop.termination.request['reason'])
        self.assertEqual((0.,1.),(self.w.ego.commands[-1].throttle,self.w.ego.commands[-1].brake))
        self.assertIsNone(loop.termination.result)  # API return is NOT readback.
        self.assertEqual(normal,sum(c.throttle>0 for c in self.w.ego.commands))
        self.clock(30);loop.step()
        self.assertTrue(loop.termination.result['brake_confirmed'])
        self.assertEqual('NOT_PASSED',loop.termination.result['status'])
        self.assertEqual(['SR_STOP'],self.stops)
        EVIDENCE.append(dict(case='local_brake_'+mode,request=loop.termination.request,
            result=loop.termination.result,normal_requests=self.b.normal_requests,
            core_calls=dict(self.s.endpoint.step_counts),consumed=dict(self.s.backend.tracker.consumed),
            normal_confirmations=self.b.normal_confirmations,source='OFFLINE_API_AND_NEXT_FRAME_DOUBLES'))
        self.s.wire.mode='normal';self.clock(31);loop.step()
        self.assertEqual(normal,sum(c.throttle>0 for c in self.w.ego.commands))
        loop.close();self.assertTrue(self.lease.closed)
    def test_timeout_brake_and_next_frame_readback(self):self.verify_fault('no_reply')
    def test_duplicate_brake_and_next_frame_readback(self):self.verify_fault('duplicate')
    def test_wrong_identity_brake_and_next_frame_readback(self):self.verify_fault('ego_id')
    def test_aborted_brake_and_next_frame_readback(self):self.verify_fault('aborted')
    def test_worker_exit_brake_and_next_frame_readback(self):self.verify_fault('worker_exit')
    def test_malformed_brake_and_next_frame_readback(self):self.verify_fault('malformed')
    def test_publish_failure_brake_and_next_frame_readback(self):self.verify_fault('publish_failure')
    def test_stale_reply_brake_and_next_frame_readback(self):self.verify_fault('stale')
    def test_wrong_request_brake_and_next_frame_readback(self):self.verify_fault('request_id')
    def test_invalid_command_brake_and_next_frame_readback(self):self.verify_fault('command')
    def test_delayed_reply_brake_and_next_frame_readback(self):self.verify_fault('delayed')
    def test_readback_mismatch_no_next_acceleration(self):
        loop=self.build();old=self.w.ego.get_control
        self.w.ego.get_control=lambda:NS(**{**vars(old()),'throttle':.99})
        self.clock(29);loop.step()
        self.assertIn('READBACK',loop.termination.request['reason'])
        self.assertEqual('ABORTED',self.s.backend.state)
        self.assertEqual(1,sum(self.s.endpoint.step_counts.values()))
        self.clock(30);loop.step();self.assertFalse(loop.termination.result['brake_confirmed'])
    def test_double_apply_attempt_rejected(self):
        loop=self.build();before=self.b.normal_requests
        self.loop.step()  # Same SR frame; never consume/apply again.
        self.assertEqual(before,self.b.normal_requests)
        self.assertEqual(1,sum(self.s.endpoint.step_counts.values()))
        self.assertEqual('ABORTED',self.s.backend.state)
    def test_actuation_boundary_direct_duplicate_rejected(self):
        self.build();before=self.b.normal_requests
        with self.assertRaisesRegex(RuntimeError,'DUPLICATE_COMMAND_FRAME'):
            self.b.step(*self.f.inputs(frame=28),ready=True)
        self.assertEqual(before,self.b.normal_requests)
        self.assertEqual((0.,1.),(self.w.ego.commands[-1].throttle,self.w.ego.commands[-1].brake))
    def test_worker_close_failure_does_not_skip_sensor_cleanup(self):
        self.build();self.s.process.close_code=None
        result=self.loop.close();self.assertTrue(self.lease.closed)
        self.assertEqual('EXIT_TIMEOUT',result['core']['worker']['status'])
        self.loop.close();self.assertEqual(1,self.s.process.waits)
    def test_unknown_backend_has_no_fallback(self):
        with self.assertRaisesRegex(ValueError,'UNREGISTERED_SCENARIO_BACKEND'):
            ScenarioSession('bad',self.w,lambda:self.w,ROOT,Path(self.f.tmp.name)/'bad',lambda *a:None,backend='thin')


if __name__=='__main__':unittest.main()

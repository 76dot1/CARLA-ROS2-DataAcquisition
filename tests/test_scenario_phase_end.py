"""Resume54 deterministic END/publication ownership. External clocks/API only."""
from dataclasses import asdict,replace
from types import SimpleNamespace as NS
import unittest

from autonomy.adapters.scenario_phase import PhaseGuard,RemotePhase,PhaseRecord,CONTRACT,phase_wire
from autonomy.adapters.scenario_phase_dds import encode,decode
from autonomy.adapters.scenario_ros2_node import create_scenario_io
from autonomy.adapters.scenario_phase_test_authority import LIMITS
from autonomy.ros2_contract import ScenarioBinding
from test_scenario_backend import SteadyDouble
from test_scenario_dds import Bus


class EndOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.clock=SteadyDouble();self.clock.value=0.
        self.binding=ScenarioBinding('offline54','offline54',1,2,'a'*64)
        self.g=PhaseGuard(self.clock,offline_only=True)
        self.g.bind_session_deadline(self.clock()+LIMITS['case_seconds'])
        self.remote=RemotePhase(self.binding,self.g)
        self.bus=Bus();self.io=create_scenario_io(self.binding,'core',self.g,_test_api=self.bus.api())
        self.ch=self.io.phase
        self.message('PARK','',epoch=1,frame=10)
        self.message('BEGIN','r1',epoch=1,frame=10)
        self.ch.completed=(1,10,'r1')  # explicit core-completion fixture
        self.end=PhaseRecord(CONTRACT,asdict(self.binding),1,10,'r1','END','sr_owner')
    def tearDown(self):self.io.close();self.g.close()
    def message(self,stage,rid,epoch,frame):
        self.ch.receive(NS(data=encode(PhaseRecord(CONTRACT,asdict(self.binding),epoch,frame,rid,stage,'sr_owner'))))
        self.ch.handle_remote();self.ch.publish_once()
    def enqueue_end(self,record=None):
        self.ch.receive(NS(data=encode(record or self.end)));return self.ch.handle_remote()
    def completed(self):
        old=self.g.deadline;self.enqueue_end();self.ch.publish_once()
        self.assertEqual('COMPLETE',self.remote.stage);self.assertIsNone(self.g.deadline)
        return old
    def test_next_park_after_previous_deadline_with_fixed_session_bound(self):
        limit=self.g.session_deadline;old=self.completed();self.clock.value=old+.01
        self.message('PARK','',2,11)
        self.assertEqual('PREPARE',self.remote.stage);self.assertEqual(limit,self.g.session_deadline)
        self.assertEqual(self.clock()+2,self.g.deadline)
    def test_end_ack_before_deadline(self):
        self.clock.value=self.g.deadline-.000001;self.completed()
    def test_end_ack_exact_deadline(self):
        self.clock.value=self.g.deadline;self.completed()
    def test_end_after_deadline_rejected(self):
        self.clock.value=self.g.deadline+.000001
        with self.assertRaisesRegex(RuntimeError,'CYCLE_DEADLINE'):self.enqueue_end()
        self.assertNotEqual('COMPLETE',self.remote.stage)
    def test_enqueue_keeps_cycle_responsibility(self):
        old=self.g.deadline;self.enqueue_end()
        self.assertEqual('END_ACK_PENDING',self.remote.stage);self.assertEqual(old,self.g.deadline)
        self.clock.value=old+.000001
        with self.assertRaisesRegex(RuntimeError,'CYCLE_DEADLINE'):self.ch.publish_once()
    def test_encoding_delay_keeps_cycle_responsibility(self):
        from unittest.mock import patch
        from autonomy.adapters import scenario_phase_dds as transport
        old=transport.encode
        def slow(r,**kw):
            wire=old(r,**kw)
            if r.stage=='ACK_END':self.clock.value=self.g.deadline+.000001
            return wire
        with patch.object(transport,'encode',side_effect=slow):
            with self.assertRaisesRegex(RuntimeError,'CYCLE_DEADLINE'):self.enqueue_end()
        self.assertNotEqual('COMPLETE',self.remote.stage)
    def test_native_publish_return_after_deadline_not_complete(self):
        self.enqueue_end()
        def slow(msg):
            self.assertFalse(self.g.lock.locked());self.clock.value=self.g.deadline+.000001
        self.ch.publisher.publish=slow
        self.io.pump_once()
        self.assertEqual('CYCLE_DEADLINE',self.g.reason);self.assertEqual('END_ACK_PENDING',self.remote.stage)
    def test_publish_failure_latches_and_never_completes(self):
        self.enqueue_end()
        def fail(msg):raise RuntimeError('PUBLICATION_FAILED')
        self.ch.publisher.publish=fail;self.io.pump_once()
        self.assertIn('PUBLICATION_FAILED',self.g.reason);self.assertEqual('END_ACK_PENDING',self.remote.stage)
    def test_next_park_during_publish_is_deferred_then_validated(self):
        self.enqueue_end();old=self.g.deadline
        def race(msg):
            self.assertFalse(self.g.lock.locked())
            park=replace(self.end,stage='PARK',request_id='',epoch=2,frame=11)
            self.ch.receive(NS(data=encode(park)))
            self.assertFalse(self.ch.handle_remote())
            self.assertEqual(1,self.ch.rx.qsize());self.assertEqual(old,self.g.deadline)
        self.ch.publisher.publish=race;self.ch.publish_once()
        self.assertEqual('COMPLETE',self.remote.stage)
        self.clock.value=old+.01;self.ch.handle_remote()
        self.assertEqual('PREPARE',self.remote.stage)
    def test_wrong_end_epoch(self):
        with self.assertRaises(RuntimeError):self.enqueue_end(replace(self.end,epoch=2))
        self.assertTrue(self.g.fault.is_set())
    def test_previous_epoch_end_rejected_in_next_cycle(self):
        self.completed();self.message('PARK','',2,11);self.message('BEGIN','r2',2,11)
        self.ch.completed=(2,11,'r2')
        with self.assertRaisesRegex(RuntimeError,'BEFORE_CORE_COMPLETION'):self.enqueue_end()
    def test_wrong_end_frame(self):
        with self.assertRaises(RuntimeError):self.enqueue_end(replace(self.end,frame=11))
    def test_wrong_end_request(self):
        with self.assertRaises(RuntimeError):self.enqueue_end(replace(self.end,request_id='other'))
    def test_wrong_end_binding(self):
        bad={**self.end.binding,'session_id':'other'}
        with self.assertRaises(RuntimeError):self.enqueue_end(replace(self.end,binding=bad))
    def test_end_before_core_reply_completion(self):
        self.ch.completed=None
        with self.assertRaisesRegex(RuntimeError,'BEFORE_CORE_COMPLETION'):self.enqueue_end()
    def test_end_while_request_pending_cannot_complete(self):
        self.g.arm(self.clock());self.g.begin(self.clock())
        with self.assertRaisesRegex(RuntimeError,'PENDING'):self.enqueue_end()
    def test_duplicate_end_cannot_renew_authority(self):
        self.completed()
        with self.assertRaisesRegex(RuntimeError,'PHASE_END_ORDER'):self.enqueue_end()
    def test_complete_to_begin_without_park_rejected(self):
        self.completed()
        with self.assertRaisesRegex(RuntimeError,'PHASE_BEGIN_ORDER'):self.message('BEGIN','r2',2,11)
    def test_complete_control_rejected(self):
        self.completed()
        with self.g.lock:
            with self.assertRaisesRegex(RuntimeError,'REQUEST_MISMATCH'):
                self.remote.validate_request_locked(NS(binding=self.binding,clock=NS(frame=10),request_id='r1'))
    def test_no_next_park_finite_session_termination(self):
        self.completed();self.clock.value=self.g.session_deadline;self.g.check()
        self.clock.advance(.000001)
        with self.assertRaisesRegex(RuntimeError,'SESSION_DEADLINE'):self.g.check()
        with self.assertRaises(RuntimeError):self.message('PARK','',2,11)
    def test_missing_session_bound_refuses_retirement(self):
        # Explicit invalid assembly fixture. Production has no unbind method.
        self.g.session_deadline=None;self.enqueue_end()
        with self.assertRaisesRegex(RuntimeError,'CORE_SESSION_BOUND_REQUIRED'):self.ch.publish_once()
        self.assertEqual('END_ACK_PENDING',self.remote.stage);self.assertIsNotNone(self.g.deadline)
    def test_bound_cannot_be_renewed(self):
        with self.assertRaises(ValueError):self.g.bind_session_deadline(self.clock()+100)
    def test_peer_loss_after_complete_still_latches(self):
        self.completed();self.g.arm(self.clock())
        # No peer exists in this explicit external graph fixture.
        self.io.pump_once()
        self.assertIn('DDS_PEER_GRAPH_CHANGED',self.g.reason)
        with self.assertRaises(RuntimeError):self.message('PARK','',2,11)
    def test_abort_during_publish_does_not_revive(self):
        self.enqueue_end();self.ch.publisher.publish=lambda msg:self.g.abort('INJECTED_ABORT')
        self.io.pump_once();self.assertEqual('INJECTED_ABORT',self.g.reason)
        self.assertEqual('END_ACK_PENDING',self.remote.stage)
    def test_close_during_publish_does_not_revive(self):
        self.enqueue_end();self.ch.publisher.publish=lambda msg:self.ch.close()
        self.io.pump_once();self.assertTrue(self.g.fault.is_set())
        self.assertEqual('END_ACK_PENDING',self.remote.stage)
    def test_close_between_publish_check_and_commit_is_atomic(self):
        self.enqueue_end();original=self.remote.end_ack_published
        def race(record):self.ch.close();return original(record)
        self.remote.end_ack_published=race
        self.io.pump_once();self.assertEqual('PHASE_IO_CLOSED',self.g.reason)
        self.assertEqual('END_ACK_PENDING',self.remote.stage)
    def test_unfinished_control_tx_cannot_retire_ack(self):
        self.enqueue_end();self.io.tx.put_nowait('unfinished_control')
        with self.assertRaisesRegex(RuntimeError,'END_ACK_IO_NOT_COMPLETE'):self.ch.publish_once()
        self.assertEqual('END_ACK_PENDING',self.remote.stage)

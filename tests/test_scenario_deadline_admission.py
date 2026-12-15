"""Resume38: deterministic local clocks/events; no real DDS, WSL or CARLA."""
import copy
from dataclasses import asdict
from threading import Barrier, Event, Thread
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from test_scenario_dds import system
from test_scenario_dds_smoke import smoke, ROOT
from test_ros2_scenario_contract import request
from autonomy.adapters import scenario_backend as backend
from autonomy.adapters.scenario_dds import SteadyGuard, _CoreAdmission
from autonomy import m3_follow

EVIDENCE=[]


def snapshot(core):
    return copy.deepcopy(dict(state=core.state,reason=core.reason,last_clock=core.last_clock,
        follow={k:v for k,v in vars(core.follow).items() if k not in ('route','controller')},
        controller=smoke.controller_state(core)))


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.s=system();self.s.steady.value=0.;self.s.peer.start()
        self.g=self.s.service.guard;self.g.arm()
    def tearDown(self):self.s.close()

    def queue(self,at=.199):
        self.s.steady.value=at
        self.s.cio.receive(NS(data=smoke.codec.encode_scenario_request(request())))

    def assert_blocked(self,calls=0):
        s=self.s
        self.assertEqual(calls,len(s.endpoint.step_counts))
        self.assertEqual(0,s.cio.tx.qsize());self.assertEqual({},s.peer.tracker.consumed)
        self.assertEqual('ABORTED',s.endpoint.state)
        counts=dict(s.endpoint.step_counts)
        with self.assertRaises(RuntimeError):s.service.process_once()
        self.assertEqual(counts,s.endpoint.step_counts)
        self.assertFalse(any(t.endswith('/reply') for t,w in s.bus.sent))

    def test_exact_existing_greater_than_boundary(self):
        # Anchor=0 avoids replacing the existing floating subtraction semantics.
        for at,ok in ((.199999,True),(.2,True),(.200001,False)):
            s=system();s.steady.value=0.;s.peer.start();s.service.guard.arm()
            try:
                s.cio.receive(NS(data=smoke.codec.encode_scenario_request(request())))
                s.steady.value=at
                if ok:
                    self.assertTrue(s.service.process_once());self.assertEqual(1,len(s.endpoint.step_counts))
                else:
                    with self.assertRaisesRegex(RuntimeError,'TIMEOUT'):s.service.process_once()
                    self.assertEqual({},s.endpoint.step_counts)
                EVIDENCE.append(dict(case='boundary',local_s=at,allowed=ok,comparison='elapsed > .2'))
            finally:s.close()

    def test_decode_expiry_preserves_all_core_and_controller_state(self):
        self.queue();s=self.s;before=snapshot(s.endpoint.core)
        decode=backend.decode_scenario_request
        def delayed(*a,**kw):
            r=decode(*a,**kw);s.steady.value=.201;return r
        with patch.object(backend,'decode_scenario_request',side_effect=delayed):
            with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT'):s.service.process_once()
        self.assertEqual(before,snapshot(s.endpoint.core));self.assert_blocked()
        self.assertEqual(.2,self.g.fault_deadline)  # Stream anchor, not later arrival.
        EVIDENCE.append(dict(case='decode_expiry',core_unchanged=True,step_calls=0,
                             fault=self.g.reason,deadline=self.g.fault_deadline,detected=self.g.fault_wall))

    def test_expiry_at_core_entry_preserves_state(self):
        self.queue();s=self.s;core=s.endpoint.core;before=snapshot(core);observe=core.observe
        def delayed(*a,**kw):s.steady.value=.201;return observe(*a,**kw)
        with patch.object(core,'observe',side_effect=delayed):
            with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT'):s.service.process_once()
        self.assertEqual(before,snapshot(core));self.assert_blocked()

    def test_observe_to_step_expiry_preserves_controller_but_discloses_partial_core(self):
        self.queue();s=self.s;core=s.endpoint.core;before=snapshot(core);target=m3_follow.endpoint_target
        def delayed(*a,**kw):
            result=target(*a,**kw);s.steady.value=.201;return result
        with patch.object(m3_follow,'endpoint_target',side_effect=delayed):
            with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT'):s.service.process_once()
        after=snapshot(core)
        self.assertEqual(before['controller'],after['controller'])
        self.assertNotEqual(before['last_clock'],after['last_clock'])
        self.assertIsNotNone(after['follow']['world']);self.assert_blocked()
        EVIDENCE.append(dict(case='observe_to_step_expiry',controller_unchanged=True,
            core_started_before_expiry=True,partial_core_state_retained=True,step_calls=0,
            core_admitted_s=self.g._admission.core_at,step_admitted_s=self.g._admission.step_at))

    def test_started_controller_overrun_guard_does_not_wait_and_reply_is_blocked(self):
        self.queue();s=self.s;core=s.endpoint.core;before=smoke.controller_state(core)
        entered,release,checked=Event(),Event(),Event();errors=[];step=core.follow.controller.step
        def blocked(*a,**kw):
            entered.set()
            if not release.wait(2.):raise AssertionError('TEST_RELEASE_TIMEOUT')
            return step(*a,**kw)
        def run():
            try:s.service.process_once()
            except RuntimeError as exc:errors.append(str(exc))
        def monitor():
            try:self.g.check()
            except RuntimeError:pass
            checked.set()
        with patch.object(core.follow.controller,'step',side_effect=blocked) as count:
            t=Thread(target=run,daemon=True);t.start()
            try:
                self.assertTrue(entered.wait(1.));s.steady.value=.201
                guard_thread=Thread(target=monitor,daemon=True);guard_thread.start()
                self.assertTrue(checked.wait(1.));guard_thread.join(1.)
                self.assertFalse(guard_thread.is_alive());self.assertFalse(release.is_set())
            finally:release.set();t.join(2.)
            self.assertFalse(t.is_alive());self.assertEqual(1,count.call_count)
        self.assertEqual(['STREAM_TIMEOUT'],errors);self.assert_blocked(1)
        self.assertNotEqual(before,smoke.controller_state(core))
        EVIDENCE.append(dict(case='legally_started_overrun',step_admitted_s=self.g._admission.step_at,
            fault_s=self.g.fault_wall,step_calls=1,state_mutation_retained=True,reply_count=0,
            guard_completed_while_step_blocked=True))

    def test_abort_before_admission_events_no_deadlock(self):
        self.queue();s=self.s;entered,release=Event(),Event();errors=[];original=_CoreAdmission.enter_step
        def paused(token):
            entered.set()
            if not release.wait(2.):raise AssertionError('TEST_RELEASE_TIMEOUT')
            return original(token)
        def run():
            try:s.service.process_once()
            except RuntimeError as exc:errors.append(str(exc))
        with patch.object(_CoreAdmission,'enter_step',paused):
            t=Thread(target=run,daemon=True);t.start()
            try:
                self.assertTrue(entered.wait(1.));self.g.abort('EXPLICIT_ABORT')
                self.assertEqual('ABORTED',s.endpoint.state)
            finally:release.set();t.join(2.)
            self.assertFalse(t.is_alive())
        self.assertEqual(['EXPLICIT_ABORT'],errors);self.assert_blocked()

    def test_simultaneous_abort_and_step_admission_have_one_order(self):
        self.g.begin();token=self.g.admission(request(),self.s.endpoint.step_counts);token.enter_core()
        barrier=Barrier(3);results=[]
        def enter():
            barrier.wait(timeout=1.)
            try:token.enter_step();results.append('ADMITTED')
            except RuntimeError:results.append('REJECTED')
        def abort():barrier.wait(timeout=1.);self.g.abort('RACING_ABORT')
        threads=[Thread(target=enter,daemon=True),Thread(target=abort,daemon=True)]
        for t in threads:t.start()
        barrier.wait(timeout=1.)
        for t in threads:t.join(2.);self.assertFalse(t.is_alive())
        self.assertEqual(1,len(results));self.assertEqual('RACING_ABORT',self.g.reason)
        self.assertEqual(results==['ADMITTED'],token.step_at is not None)
        self.assertEqual(1 if token.step_at is not None else 0,len(self.s.endpoint.step_counts))
        with self.assertRaisesRegex(RuntimeError,'RACING_ABORT'):token.enter_step()
        EVIDENCE.append(dict(case='barrier_abort_admission',winner=results[0],
            one_order=True,readmission_rejected=True,deadlock=False))

    def test_shutdown_during_decode_denies_core_and_avoids_concurrent_disposal(self):
        self.queue();s=self.s;before=snapshot(s.endpoint.core);entered,release=Event(),Event()
        errors=[];decode=backend.decode_scenario_request
        def paused(*a,**kw):
            result=decode(*a,**kw);entered.set()
            if not release.wait(2.):raise AssertionError('TEST_RELEASE_TIMEOUT')
            return result
        def run():
            try:s.service.process_once()
            except RuntimeError as exc:errors.append(str(exc))
        with patch.object(backend,'decode_scenario_request',side_effect=paused):
            t=Thread(target=run,daemon=True);t.start()
            try:
                self.assertTrue(entered.wait(1.));cleanup=s.service.close()
                self.assertEqual('NOT_CLOSED',cleanup['core']['state'])
            finally:release.set();t.join(2.)
            self.assertFalse(t.is_alive())
        self.assertEqual(['SESSION_CLOSED'],errors);self.assertEqual(before,snapshot(s.endpoint.core))
        self.assert_blocked();self.assertIs(cleanup,s.service.close())
        EVIDENCE.append(dict(case='shutdown_during_decode',new_steps=0,deadlock=False,
            core_cleanup=cleanup['core'],note='existing busy-close limitation retained, not cleanup PASS'))

    def test_token_is_single_use_and_invalid_after_completion(self):
        self.g.begin();token=self.g.admission(request(),self.s.endpoint.step_counts)
        token.enter_core();token.enter_step();self.g.complete()
        with self.assertRaisesRegex(RuntimeError,'ADMISSION_NOT_OUTSTANDING'):token.enter_step()
        self.assertEqual(1,len(self.s.endpoint.step_counts))

    def test_abort_keeps_first_reason_and_rejects_late_request(self):
        self.queue();self.g.abort('FIRST_ABORT');self.g.abort('SECOND_ABORT')
        self.assertEqual('FIRST_ABORT',self.s.endpoint.reason)
        with self.assertRaises(RuntimeError):self.s.service.process_once()
        self.s.cio.receive(NS(data=smoke.codec.encode_scenario_request(request(21))))
        self.assertEqual('FIRST_ABORT',self.g.reason);self.assert_blocked()


class SavedRegressionTests(unittest.TestCase):
    def test_163_dds_double_matches_recorded_and_direct_full_state(self):
        samples,identity=smoke.load_samples(163,profile='a163');expected=smoke.direct_expected(samples)
        binding=smoke.codec.ScenarioBinding('OFFLINE-38','OFFLINE-38-SESSION',**identity)
        s=system(binding,smoke.load_stationary_lead_bridge(ROOT,requested_speed_mps=smoke.SPEED));s.peer.start()
        rows=[];controller=s.endpoint.core.follow.controller;real=controller.step;counts={}
        def counted(*a,**kw):
            key=next(reversed(s.endpoint.step_counts));counts[key]=counts.get(key,0)+1
            return real(*a,**kw)
        try:
            with patch.object(controller,'step',side_effect=counted):
                for i,(sample,expected_row) in enumerate(zip(samples,expected)):
                    if i:s.steady.advance(.049)
                    command,detail=s.peer.observe(*smoke.values(sample))
                    self.assertEqual(expected_row['command'],smoke.codec._scenario_plain(asdict(command)))
                    self.assertEqual(expected_row['target'],detail['target'])
                    self.assertEqual(expected_row['state'],smoke.controller_state(s.endpoint.core))
                    key='request-'+str(i+1)
                    self.assertEqual((1,1,1),(counts[key],s.endpoint.step_counts[key],s.peer.tracker.consumed[key]))
                    rows.append(dict(frame=sample['clock']['frame'],request_id=key,command_target_state='PASS',step=1,consume=1))
            self.assertEqual(163,len(rows));self.assertEqual([],s.close()['errors'])
            EVIDENCE.append(dict(case='A163_dds_API_double',actual_dds='NOT_RUN',requests=rows,
                smoke10_prefix='PASS',controller_state_reference='direct recalculation, not historical measurement'))
        finally:s.close()


if __name__=='__main__':unittest.main()

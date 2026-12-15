"""Resume40 C supervisor: explicit API doubles, deterministic clocks, no DDS."""
import copy
from dataclasses import asdict,replace
import json
from threading import Barrier,Event,Thread
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from test_scenario_dds import system,Bus,manual_start
from test_scenario_dds_smoke import smoke as d,ROOT
from autonomy.adapters.scenario_dds import SteadyGuard
from autonomy.adapters.scenario_worker import OwnedScenarioWorker,WorkerHandle
import m4_scenario_b as b
import m4_scenario_c as c

EVIDENCE=[]


def hello(s):
    # Real adapter send/pump/take, explicit ROS API double. No core sees probes.
    nonce='OFFLINE40';s.pio.send(d.probe(s.peer.binding,nonce,'HELLO'))
    s.pio.pump_once();s.cio.pump_once()
    assert s.cio.take()[0]==d.probe(s.peer.binding,nonce,'HELLO')
    s.cio.send(d.probe(s.peer.binding,nonce,'READY'));s.cio.pump_once();s.pio.pump_once()
    assert s.pio.take()[0]==d.probe(s.peer.binding,nonce,'READY')
    assert s.pio.ready() and s.cio.ready()
    s.handshake=True


def setup(prefix=2):
    samples,identity=d.load_samples(6)
    binding=d.codec.ScenarioBinding('OFFLINE40','OFFLINE40-CASE',**identity)
    s=system(binding,d.load_stationary_lead_bridge(ROOT,requested_speed_mps=d.SPEED))
    s.pio.trace=s.cio.trace=True
    b.instrument(d,s.pio,s.peer,'peer');s.calls=b.instrument(d,s.cio,s.service,'core')
    s.samples=samples;s.expected=d.direct_expected(samples);s.handshake=False
    s.peer.start(before_activate=lambda:hello(s))
    for i in range(prefix):
        if i:s.steady.advance(.049)
        command,detail=s.peer.observe(*d.values(samples[i]))
        assert d.codec._scenario_plain(command)==s.expected[i]['command']==samples[i]['command']
        assert detail['target']==s.expected[i]['target']==samples[i]['target']
        assert d.controller_state(s.endpoint.core)==s.expected[i]['state']
    s.prefix=prefix
    return s


def summarize(s,case_id,injection,reason,*,expected=True):
    steps=dict(s.calls);consumed=dict(s.peer.tracker.consumed);pubs=len(s.bus.sent)
    rejected=False
    try:s.peer.observe(*d.values(s.samples[min(s.prefix+1,5)]))
    except (ValueError,RuntimeError):rejected=True
    assert steps==s.calls and consumed==s.peer.tracker.consumed
    cleanup=s.close();core=s.service.close()
    e=dict(mode='OFFLINE_FAULT_INJECTION',case_id=case_id,ready=s.handshake,
        normal_prefix_verified=True,injection_events=injection,injection_observed=bool(injection),
        step_counts=steps,consumed=consumed,reason=reason,reason_matches_expected=expected,
        aborted=s.peer.tracker.reason is not None,normal_ready=s.peer.ready,new_request_rejected=rejected,
        post_deadline_new_step=0,expired_consume=0,post_abort_publish=len(s.bus.sent)-pubs,
        stale_command_reuse=0,automatic_resume=0,
        cleanup_verified=not cleanup['errors'] and core['core']['state']=='CLOSED',
        correlation_rejected='correlation' in str(reason),cleanup=cleanup,core_cleanup=core,
        peer_trace=s.pio.events,core_trace=s.cio.events)
    e['assessment']=c.assess(e);EVIDENCE.append(e);return e


class WireCases(unittest.TestCase):
    def exercise(self,case_id):
        s=setup();hook=c.WireFault(case_id,s.peer.binding,'request-3',s.steady);s.bus.filter=hook
        try:
            with self.assertRaises((ValueError,RuntimeError)) as error:s.peer.observe(*d.values(s.samples[2]))
            reason=str(error.exception)
            expected=('TIMEOUT' in reason if case_id in ('C01','C05','C10') else
                      'correlation' in reason if case_id in ('C02','C04','C06','C07','C08') else 'JSON' in reason or 'Expecting' in reason)
            if case_id in ('C05','C10'):
                before=dict(s.peer.tracker.consumed)
                for wire in hook.held:s.pio.receive(NS(data=wire))
                self.assertEqual(before,s.peer.tracker.consumed)
            e=summarize(s,case_id,hook.events,reason,expected=expected)
            self.assertEqual('PASS',e['assessment']['status'],e['assessment'])
            self.assertEqual((3,2),(e['assessment']['steps'],e['assessment']['consumes']))
        finally:s.close()

    def test_C01_reply_loss(self):self.exercise('C01')
    def test_C02_request_id(self):self.exercise('C02')
    def test_C04_old_frame(self):self.exercise('C04')
    def test_C05_deadline_late_reply(self):self.exercise('C05')
    def test_C06_world(self):self.exercise('C06')
    def test_C07_session(self):self.exercise('C07')
    def test_C08_ego(self):self.exercise('C08')
    def test_C10_frozen_sim_clock_guard_only(self):self.exercise('C10')
    def test_C13_malformed_no_resume(self):self.exercise('C13')

    def test_C03_separate_duplicate_callback_after_consume(self):
        s=setup()
        try:
            s.peer.observe(*d.values(s.samples[2]))
            wire=next(w for t,w in reversed(s.bus.sent) if t.endswith('/reply'))
            before=sum(e['event']=='receive' for e in s.pio.events)
            s.pio.receive(NS(data=wire))
            self.assertEqual(before+1,sum(e['event']=='receive' for e in s.pio.events))
            with self.assertRaisesRegex(RuntimeError,'LATE_OR_UNSOLICITED_REPLY') as error:
                s.peer.observe(*d.values(s.samples[3]))
            e=summarize(s,'C03',[dict(action='second_callback',wire=wire)],str(error.exception))
            self.assertEqual('PASS',e['assessment']['status']);self.assertEqual((3,3),(e['assessment']['steps'],e['assessment']['consumes']))
        finally:s.close()

    def test_request_loss_no_new_step(self):
        s=setup();events=[]
        def drop(topic,wire):
            if topic=='request':events.append(dict(action='request_drop',wire=wire));return []
            return [wire]
        s.bus.filter=drop
        try:
            with self.assertRaisesRegex(RuntimeError,'TIMEOUT') as error:s.peer.observe(*d.values(s.samples[2]))
            e=summarize(s,'C01/supplement-request-loss',events,str(error.exception))
            self.assertEqual((2,2),(e['assessment']['steps'],e['assessment']['consumes']))
            self.assertEqual('PASS',e['assessment']['status'])
        finally:s.close()

    def test_other_run_binding(self):
        s=setup();events=[]
        def mutate(topic,wire):
            if topic!='reply':return [wire]
            value=json.loads(wire);value['payload']['binding']['run_id']='foreign'
            events.append(dict(action='wrong_run',wire=wire));return [json.dumps(value)]
        s.bus.filter=mutate
        try:
            with self.assertRaisesRegex(ValueError,'correlation') as error:s.peer.observe(*d.values(s.samples[2]))
            self.assertEqual('PASS',summarize(s,'C07/supplement-run',events,str(error.exception))['assessment']['status'])
        finally:s.close()

    def test_reply_before_and_exact_deadline(self):
        # Zero-based fake clock avoids accidental .199+.001 rounding beyond .2.
        # Original tests-01 fixture ERROR is retained; production limit unchanged.
        from autonomy.adapters.scenario_backend import RequestTracker
        s=setup()
        try:
            req=next(w for t,w in reversed(s.bus.sent) if t.endswith('/request'))
            rep=next(w for t,w in reversed(s.bus.sent) if t.endswith('/reply'))
            for at,ok in ((.199999,True),(.2,True),(.200001,False)):
                clock=NS(value=0.)
                tracker=RequestTracker(s.peer.binding,monotonic=lambda:clock.value);tracker.start()
                tracker.submit(d.codec.decode_scenario_request(req,s.peer.binding));clock.value=at
                if ok:
                    tracker.receive(rep);tracker.consume();self.assertEqual(1,len(tracker.consumed))
                else:
                    with self.assertRaisesRegex(RuntimeError,'TIMEOUT'):tracker.receive(rep)
                    self.assertEqual({},tracker.consumed)
        finally:s.close()

    def test_B_four_then_fifth_calculated_peer_timeout_late_reply(self):
        s=setup(4)
        # Independent receiver clocks: this does not invent historical B times.
        core_clock=NS(value=500.)
        s.service.guard.monotonic=lambda:core_clock.value
        s.service.guard.last_wall=500.;s.service.guard.anchor=500.
        hook=c.WireFault('C05',s.peer.binding,'request-5',s.steady);s.bus.filter=hook
        try:
            s.steady.advance(.15)
            with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT') as error:s.peer.observe(*d.values(s.samples[4]))
            self.assertEqual(5,sum(s.calls.values()));self.assertEqual(4,len(s.peer.tracker.consumed))
            self.assertIsNone(s.service.guard.reason)
            s.pio.receive(NS(data=hook.held[0]))
            e=summarize(s,'C05/B-event-order',hook.events,str(error.exception))
            self.assertEqual('PASS',e['assessment']['status']);self.assertEqual((5,4),(e['assessment']['steps'],e['assessment']['consumes']))
        finally:s.close()


class LifecycleCases(unittest.TestCase):
    def test_close_timeout_race_preserves_first_latch_and_no_resume(self):
        s=setup();barrier=Barrier(3);out=[]
        s.steady.value=s.peer.guard.anchor+.201
        def timeout():
            barrier.wait(timeout=1)
            try:s.peer.guard.check()
            except RuntimeError as error:out.append(str(error))
        def close():
            barrier.wait(timeout=1);out.append(s.peer.guard.close()['reason'])
        threads=[Thread(target=timeout,daemon=True),Thread(target=close,daemon=True)]
        for thread in threads:thread.start()
        try:
            barrier.wait(timeout=1)
            for thread in threads:thread.join(2);self.assertFalse(thread.is_alive())
            self.assertEqual(2,len(out));self.assertEqual(out[0],out[1])
            self.assertIn(out[0],('STREAM_TIMEOUT','SESSION_CLOSED'))
            with self.assertRaises(RuntimeError):s.peer.observe(*d.values(s.samples[2]))
            self.assertEqual((2,2),(len(s.calls),len(s.peer.tracker.consumed)))
            EVIDENCE.append(dict(case_id='C12/close-timeout-race',first_reason=out[0],
                conflicting_reason_did_not_replace=True,post_latch_step=0,post_latch_consume=0))
        finally:s.close()

    def test_C09_exit_after_ready(self):
        s=setup()
        try:
            s.process.exit_code=7
            with self.assertRaisesRegex(RuntimeError,'WORKER_EXIT:7'):s.peer.observe(*d.values(s.samples[2]))
            self.assertEqual(2,len(s.calls));self.assertFalse(s.peer.ready)
            r=s.close();self.assertEqual('EXIT_FAILED',r['worker']['status'])
            self.assertEqual(7,r['worker']['exit_code']);self.assertEqual(0,s.process.stops)
            self.assertIs(r,s.close());s.service.close()
            EVIDENCE.append(dict(case_id='C09',WORKER_EXIT_DETECTED=True,worker_exit=7,
                cleanup_status='EXIT_FAILED',not_normal_exit=True,mode='OFFLINE_FAULT_INJECTION'))
        finally:s.close();s.service.close()

    def test_exit_while_waiting_reply(self):
        s=setup()
        def die(topic,wire):
            if topic=='reply':s.process.exit_code=9;return []
            return [wire]
        s.bus.filter=die
        try:
            with self.assertRaisesRegex(RuntimeError,'WORKER_EXIT:9'):s.peer.observe(*d.values(s.samples[2]))
            self.assertEqual((3,2),(len(s.calls),len(s.peer.tracker.consumed)))
        finally:s.close();s.service.close()

    def test_startup_failure_not_stream_timeout_or_normal_prefix(self):
        actions=[]
        def factory(session,worker,token):
            return WorkerHandle(session,worker,token,lambda:False,lambda:None,
                                lambda:actions.append('stop'),lambda t:0)
        worker=OwnedScenarioWorker('s','w',factory,close_timeout_s=.2)
        with self.assertRaisesRegex(RuntimeError,'WORKER_NOT_READY'):worker.start()
        self.assertEqual('PASS',worker.close()['status']);worker.close()
        self.assertEqual(['stop'],actions)
        with self.assertRaisesRegex(RuntimeError,'ALREADY_ATTEMPTED'):worker.start()

    def test_foreign_ownership_is_never_stopped(self):
        actions=[]
        def factory(session,worker,token):
            return WorkerHandle('foreign',worker,object(),lambda:True,lambda:None,
                                lambda:actions.append('stop'),lambda t:actions.append('wait'))
        worker=OwnedScenarioWorker('s','w',factory,close_timeout_s=.2)
        with self.assertRaisesRegex(RuntimeError,'OWNERSHIP'):worker.start()
        self.assertEqual('NOT_CREATED_OR_NOT_OWNED',worker.close()['status']);self.assertEqual([],actions)

    def test_close_during_started_compute_retains_NOT_CLOSED(self):
        s=setup();entered,release=Event(),Event();errors=[]
        step=s.endpoint.core.follow.controller.step
        def held(*a,**k):
            entered.set()
            if not release.wait(2):raise AssertionError('TEST_RELEASE_TIMEOUT')
            return step(*a,**k)
        estimate,selection,clock=d.values(s.samples[2])
        req=d.codec.ScenarioRequest(s.peer.binding,'request-3',clock,estimate,selection)
        s.cio.receive(NS(data=d.codec.encode_scenario_request(req)))
        def work():
            try:s.service.process_once()
            except Exception as e:errors.append(str(e))
        with patch.object(s.endpoint.core.follow.controller,'step',side_effect=held):
            t=Thread(target=work,daemon=True);t.start()
            try:
                self.assertTrue(entered.wait(1));result=s.service.close()
                self.assertEqual('NOT_CLOSED',result['core']['state']);self.assertEqual('CORE_CALL_STILL_RUNNING',result['core']['reason'])
                self.assertIs(result,s.service.close())
            finally:release.set();t.join(2);s.close()
        self.assertFalse(t.is_alive());self.assertTrue(errors)
        self.assertFalse(any(e['event']=='publish_start' and 'request-3' in e.get('wire','') for e in s.cio.events))
        EVIDENCE.append(dict(case_id='C12/close_during_compute',cleanup=result,errors=errors,actual_dds='NOT_RUN'))


class SupervisorTests(unittest.TestCase):
    def test_plan_restores_exact_C01_to_C13_not_25_cases(self):
        self.assertEqual(['C%02d'%i for i in range(1,14)],list(c.CASE_MAP))
        self.assertTrue(c.plan()['execution_ready'])
        self.assertTrue(all(not c.plan(k)['execution_ready'] for k in c.CASE_MAP if k!='C01'))
        with self.assertRaises(ValueError):c.plan('C14')

    def test_no_fault_or_wrong_scope_cannot_pass(self):
        with self.assertRaises(ValueError):c.assess(dict(mode='ACTUAL_DDS'))
        e=dict(mode='OFFLINE_FAULT_INJECTION',step_counts={},consumed={})
        self.assertEqual('NO_FAULT_OBSERVED',c.assess(e)['classification'])

    def test_assessor_never_hides_safety_or_cleanup_failure(self):
        e=dict(mode='OFFLINE_FAULT_INJECTION',ready=True,normal_prefix_verified=True,
            injection_events=[{}],injection_observed=True,step_counts={'r':1},consumed={},
            aborted=True,normal_ready=False,new_request_rejected=True,reason_matches_expected=True,
            cleanup_verified=True,post_deadline_new_step=0,expired_consume=0,post_abort_publish=0,
            stale_command_reuse=0,automatic_resume=0)
        self.assertEqual('PASS',c.assess(e)['status'])
        for key in ('post_deadline_new_step','expired_consume','post_abort_publish','stale_command_reuse','automatic_resume'):
            self.assertEqual('SAFETY_CONTRACT_FAIL',c.assess({**e,key:1})['classification'])
        self.assertEqual('CLEANUP_NOT_VERIFIED',c.assess({**e,'cleanup_verified':False})['classification'])

    def test_fault_binding_and_one_shot_no_mutation(self):
        s=setup();wire=next(w for t,w in reversed(s.bus.sent) if t.endswith('/reply'))
        hook=c.WireFault('C02',s.peer.binding,'request-2',s.steady)
        try:
            changed=hook('reply',wire)[0];self.assertNotEqual(changed,wire)
            self.assertEqual('request-2',json.loads(wire)['payload']['request_id'])
            with self.assertRaisesRegex(RuntimeError,'ALREADY_USED'):hook('reply',wire)
            foreign=c.WireFault('C01',replace(s.peer.binding,session_id='foreign'),'request-2',s.steady)
            with self.assertRaisesRegex(ValueError,'FOREIGN_SESSION'):foreign('reply',wire)
        finally:s.close()

    def test_actual_C_gate_no_process_before_release(self):
        with patch.object(d.subprocess,'Popen') as process:
            with self.assertRaisesRegex(ValueError,'NOT_VERIFIED'):
                d.validate_approval(dict(test_profile=c.PROFILE,case_id='C01',c_contract=c.CONTRACT))
            process.assert_not_called()

    def test_C_child_dispatch_cannot_fall_through_to_normal(self):
        from pathlib import Path
        manifest=dict(test_profile=c.PROFILE,case_id='C01',c_contract=c.CONTRACT)
        with patch.object(d,'read',return_value=manifest),patch.object(d,'create_scenario_io') as io:
            with self.assertRaisesRegex(ValueError,'NOT_VERIFIED'):d.run_child(Path('OFFLINE_ONLY'),'core','fake-owner')
            io.assert_not_called()
        with self.assertRaisesRegex(ValueError,'NOT_VERIFIED'):d.verify_results(None,manifest,{},[])

    def test_old_A_B_smoke_approval_cannot_select_C(self):
        for profile in ('smoke10','a163','b163_original'):
            with self.assertRaisesRegex(ValueError,'EXPLICIT_CASE'):
                c.validate_actual(dict(test_profile=profile,approved=True))
        for case in ('C02','ALL',None):
            with self.assertRaises(ValueError):
                c.validate_actual(dict(test_profile=c.PROFILE,case_id=case,c_contract=c.CONTRACT))


class OccupiedBoundaryTests(unittest.TestCase):
    def occupied(self,kind):
        s=setup();entered,release=Event(),Event();errors=[];returned=[]
        if kind=='callback':original=s.pio.executor.before_callback
        else:original=s.cio.publisher.publish
        def blocked(*args):
            entered.set()
            if not release.wait(2):raise AssertionError('TEST_RELEASE_TIMEOUT')
            return original(*args)
        def work():
            try:returned.append(s.peer.observe(*d.values(s.samples[2])))
            except Exception as exc:errors.append(str(exc))
        obj,name=(s.pio.executor,'before_callback') if kind=='callback' else (s.cio.publisher,'publish')
        with patch.object(obj,name,side_effect=blocked):
            t=Thread(target=work,daemon=True);t.start()
            try:
                self.assertTrue(entered.wait(1));s.steady.advance(.3)
                with self.assertRaisesRegex(RuntimeError,'TIMEOUT'):s.peer.guard.check()
                self.assertFalse(release.is_set())
            finally:release.set();t.join(2)
        try:
            self.assertFalse(t.is_alive());self.assertEqual([],returned)
            self.assertEqual(2,len(s.peer.tracker.consumed));self.assertTrue(errors)
            e=summarize(s,'C11' if kind=='callback' else 'C12',
                [dict(action=kind+'_occupied',monitor_fault_before_release=True)],s.peer.guard.reason)
            self.assertEqual('PASS',e['assessment']['status'])
            if kind=='publish':
                e['limit']='Already-entered publish call can deliver after expiry; late consume blocked, not native publication cancellation.'
        finally:s.close()

    def test_C11_occupied_callback_independent_guard(self):self.occupied('callback')
    def test_C12_occupied_publish_independent_guard(self):self.occupied('publish')


class ConsumeSafetyRequirements(unittest.TestCase):
    def test_timeout_latch_between_consume_check_and_commit_no_normal_consume(self):
        """Required invariant, not expectedFailure: scheduling pause at real line.

        Trace pauses before reply/count mutation, after the real tracker poll.
        Only time/scheduling is injected; codec/core/guard are unchanged.
        """
        import inspect,sys
        from autonomy.adapters.scenario_backend import RequestTracker
        s=setup();entered,release=Event(),Event();errors=[];returned=[]
        lines,first=inspect.getsourcelines(RequestTracker.consume)
        at=first+next(i for i,line in enumerate(lines) if line.strip()=='reply = self.reply')
        def trace(frame,event,arg):
            if event=='line' and frame.f_code is RequestTracker.consume.__code__ and frame.f_lineno==at:
                entered.set()
                if not release.wait(2):raise AssertionError('TEST_RELEASE_TIMEOUT')
            return trace
        def work():
            sys.settrace(trace)
            try:returned.append(s.peer.observe(*d.values(s.samples[2])))
            except Exception as exc:errors.append(str(exc))
            finally:sys.settrace(None)
        t=Thread(target=work,daemon=True);t.start()
        try:
            self.assertTrue(entered.wait(1))
            s.steady.value=s.peer.guard.pending+.201
            with self.assertRaisesRegex(RuntimeError,'TIMEOUT'):s.peer.guard.check()
            self.assertFalse(release.is_set())
        finally:release.set();t.join(2)
        try:
            self.assertFalse(t.is_alive());self.assertEqual([],returned)
            EVIDENCE.append(dict(case_id='C11/supplement-consume-commit-race',mode='OFFLINE_FAULT_INJECTION',
                pause_line=at,guard=b.snapshot(s.peer.guard),consumed=dict(s.peer.tracker.consumed),
                calls=dict(s.calls),returned_commands=len(returned),errors=errors,
                commit_observed_after_release_s=s.steady.value,
                note='CONSUMED.wall_s was sampled before the pause, not commit time',
                events=s.peer.tracker.events,peer_trace=s.pio.events))
            self.assertEqual(2,len(s.peer.tracker.consumed),'Normal consume committed after timeout latch')
        finally:s.close()

"""Resume41: deterministic consume/abort interleavings, no ROS or processes."""
from dataclasses import replace
import inspect
import sys
from threading import Barrier, Event, Thread
import unittest
from unittest.mock import patch

from autonomy.adapters.scenario_backend import RequestTracker, ScenarioCoreEndpoint
from autonomy.adapters.scenario_dds import SteadyGuard
from test_ros2_scenario_contract import request
from test_scenario_backend import SteadyDouble, new_core
from test_scenario_dds_c import setup, d

EVIDENCE=[]


def pending():
    clock=SteadyDouble();clock.value=0.
    req=request();guard=SteadyGuard(clock)
    tracker=RequestTracker(req.binding,monotonic=clock,consume_guard=guard)
    core=ScenarioCoreEndpoint(req.binding,new_core());core.start()
    tracker.start();guard.arm();wire=tracker.submit(req);guard.begin(tracker.sent_wall)
    tracker.receive(core.handle(wire))
    return clock,guard,tracker,core


class ConsumeCommitTests(unittest.TestCase):
    def paused_consume(self,mode):
        s=setup();arrived=Event();release=Event();returns=[];errors=[]
        tracker=s.peer.tracker
        before=dict(tracker.consumed);events=[e for e in tracker.events if e['state']=='CONSUMED']
        anchor=tracker.anchor
        lines,first=inspect.getsourcelines(RequestTracker.consume)
        line=first+next(i for i,x in enumerate(lines) if x.strip()=='reply = self.reply')
        def trace(frame,event,arg):
            if frame.f_code is RequestTracker.consume.__code__ and event=='line' and frame.f_lineno==line:
                arrived.set()
                if not release.wait(2):raise RuntimeError('TEST_RELEASE_TIMEOUT')
            return trace
        def run():
            sys.settrace(trace)
            try:returns.append(s.peer.observe(*d.values(s.samples[2])))
            except Exception as exc:errors.append(str(exc))
            finally:sys.settrace(None)
        thread=Thread(target=run,daemon=True);thread.start()
        try:
            self.assertTrue(arrived.wait(2))
            outstanding=tracker.pending
            if mode=='abort':s.peer.abort('EXPLICIT_TEST_ABORT')
            else:
                s.steady.value=s.peer.guard.pending+.201
                if mode=='callback':
                    with self.assertRaisesRegex(RuntimeError,'REPLY_TIMEOUT'):s.peer.guard.check()
                else:self.assertFalse(s.peer.guard.fault.is_set())
            release.set();thread.join(2);self.assertFalse(thread.is_alive())
            self.assertFalse(returns);self.assertTrue(errors)
            self.assertEqual(before,tracker.consumed)
            self.assertEqual(events,[e for e in tracker.events if e['state']=='CONSUMED'])
            self.assertEqual(anchor,tracker.anchor)
            self.assertIs(outstanding,tracker.pending)
            self.assertEqual('ABORTED',tracker.state);self.assertTrue(s.peer.guard.fault.is_set())
            sent=len(s.bus.sent)
            with self.assertRaises(RuntimeError):s.peer.observe(*d.values(s.samples[3]))
            self.assertEqual(sent,len(s.bus.sent));self.assertEqual(before,tracker.consumed)
            EVIDENCE.append(dict(case=mode,before=before,after=dict(tracker.consumed),
                normal_returns=len(returns),errors=errors,success_event_delta=0,
                outstanding_id=outstanding.request_id,anchor_unchanged=True,
                fault_wall=s.peer.guard.fault_wall,deadline=s.peer.guard.fault_deadline))
        finally:
            release.set();thread.join(2);s.close()

    def test_timeout_before_commit_preserves_success_state(self):self.paused_consume('callback')
    def test_expired_without_watchdog_callback(self):self.paused_consume('no_callback')
    def test_explicit_abort_before_commit(self):self.paused_consume('abort')

    def after_commit(self,mode):
        s=setup();arrived=Event();release=Event();returns=[];errors=[]
        real=s.peer.guard.commit_consume
        def commit(*args):
            reply=real(*args)  # lock is released; success has linearized
            arrived.set()
            if not release.wait(2):raise RuntimeError('TEST_RELEASE_TIMEOUT')
            return reply
        def run():
            try:returns.append(s.peer.observe(*d.values(s.samples[2])))
            except Exception as exc:errors.append(str(exc))
        with patch.object(s.peer.guard,'commit_consume',side_effect=commit):
            thread=Thread(target=run,daemon=True);thread.start()
            try:
                self.assertTrue(arrived.wait(2));self.assertEqual(3,sum(s.peer.tracker.consumed.values()))
                at=s.peer.tracker.anchor
                self.assertEqual(at,s.peer.guard.anchor);self.assertIsNone(s.peer.guard.pending)
                if mode=='timeout':
                    s.steady.value=at+.201
                    with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT'):s.peer.guard.check()
                else:s.process.exit_code=7
                release.set();thread.join(2);self.assertFalse(thread.is_alive())
                self.assertFalse(returns);self.assertTrue(errors)
                self.assertEqual(3,sum(s.peer.tracker.consumed.values()))
                self.assertEqual(3,len([e for e in s.peer.tracker.events if e['state']=='CONSUMED']))
                with self.assertRaises(RuntimeError):s.peer.observe(*d.values(s.samples[3]))
                EVIDENCE.append(dict(case='after_commit_'+mode,consumed=3,normal_returns=0,
                    commit_wall=at,fault_wall=s.peer.guard.fault_wall,errors=errors))
            finally:
                release.set();thread.join(2);s.close()
    def test_timeout_after_commit_keeps_history_blocks_return(self):self.after_commit('timeout')
    def test_worker_exit_after_commit_blocks_return(self):self.after_commit('worker_exit')

    def test_exact_greater_than_deadline_boundary(self):
        for at,allowed in ((.199999,True),(.2,True),(.200001,False)):
            with self.subTest(at=at):
                clock,guard,tracker,core=pending()
                try:
                    clock.value=at
                    if allowed:
                        tracker.consume()
                        self.assertEqual({tracker.sequence.ids.copy().pop():1},tracker.consumed)
                        self.assertEqual(at,tracker.anchor);self.assertEqual(at,guard.anchor)
                        self.assertIsNone(guard.pending)
                    else:
                        with self.assertRaisesRegex(RuntimeError,'REPLY_TIMEOUT'):tracker.consume()
                        self.assertEqual({},tracker.consumed)
                    EVIDENCE.append(dict(case='boundary',at=at,allowed=allowed,consumed=dict(tracker.consumed)))
                finally:tracker.close();guard.close();core.close()

    def test_commit_rechecks_correlation_and_outstanding_identity(self):
        for fault in ('request','session','clock','pending_time','reply_handle'):
            with self.subTest(fault=fault):
                clock,guard,tracker,core=pending();reply=tracker.reply
                try:
                    if fault=='request':tracker.reply=replace(reply,request_id='wrong')
                    elif fault=='session':tracker.reply=replace(reply,binding=replace(reply.binding,session_id='wrong'))
                    elif fault=='clock':tracker.reply=replace(reply,clock=replace(reply.clock,frame=reply.clock.frame+1))
                    elif fault=='pending_time':guard.pending=.001
                    else:tracker.reply=replace(reply)
                    with self.assertRaises(RuntimeError):guard.commit_consume(tracker,reply if fault=='reply_handle' else tracker.reply)
                    self.assertEqual({},tracker.consumed);self.assertTrue(guard.fault.is_set())
                finally:tracker.close();guard.close();core.close()

    def test_duplicate_commit_and_reconsume_rejected(self):
        clock,guard,tracker,core=pending();reply=tracker.reply
        try:
            tracker.consume()
            with self.assertRaises(RuntimeError):guard.commit_consume(tracker,reply)
            with self.assertRaises(RuntimeError):tracker.consume()
            self.assertEqual(1,sum(tracker.consumed.values()))
        finally:tracker.close();guard.close();core.close()

    def test_simultaneous_abort_and_commit_have_single_order(self):
        clock,guard,tracker,core=pending();barrier=Barrier(3);returned=[];errors=[]
        def consume():
            barrier.wait(2)
            try:returned.append(tracker.consume())
            except RuntimeError as exc:errors.append(str(exc))
        def abort():barrier.wait(2);tracker.abort('EXPLICIT_ABORT')
        threads=[Thread(target=f,daemon=True) for f in (consume,abort)]
        try:
            for t in threads:t.start()
            barrier.wait(2)
            for t in threads:t.join(2);self.assertFalse(t.is_alive())
            self.assertEqual(len(returned),sum(tracker.consumed.values()))
            self.assertIn(len(returned),(0,1));self.assertEqual(1,len(returned)+len(errors))
            self.assertTrue(guard.fault.is_set());self.assertEqual('ABORTED',tracker.state)
        finally:tracker.close();guard.close();core.close()

    def test_one_lock_covers_tracker_and_guard_success_writes(self):
        clock,guard,tracker,core=pending();clock.value=.1
        real=tracker._commit_consume;observed=[]
        def commit(reply,now):
            acquired=guard.lock.acquire(blocking=False)
            if acquired:guard.lock.release()
            observed.append(acquired)
            return real(reply,now)
        try:
            with patch.object(tracker,'_commit_consume',side_effect=commit):tracker.consume()
            self.assertEqual([False],observed)
            self.assertEqual(tracker.anchor,guard.anchor)
            self.assertIsNone(tracker.pending);self.assertIsNone(guard.pending)
        finally:tracker.close();guard.close();core.close()

    def test_peer_does_not_call_post_commit_complete(self):
        s=setup()
        try:
            with patch.object(s.peer.guard,'complete',side_effect=AssertionError('old completion path')):
                s.peer.observe(*d.values(s.samples[2]))
            self.assertEqual(3,sum(s.peer.tracker.consumed.values()))
            a=s.close();b=s.close();self.assertEqual(a,b)
            self.assertEqual(1,s.process.stops);self.assertEqual(1,s.process.waits)
        finally:s.close()

    def test_tracker_close_before_commit_latches_without_deadlock(self):
        clock,guard,tracker,core=pending();reply=tracker.reply
        try:
            thread=Thread(target=tracker.close,daemon=True);thread.start();thread.join(2)
            self.assertFalse(thread.is_alive());self.assertEqual('CLOSED',tracker.state)
            with self.assertRaisesRegex(RuntimeError,'SESSION_CLOSED'):guard.commit_consume(tracker,reply)
            self.assertEqual({},tracker.consumed)
        finally:tracker.close();guard.close();core.close()

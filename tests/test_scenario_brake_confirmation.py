"""Resume47: real session/actuation/termination/tick boundaries, external doubles.
No DDS, CARLA, model or new tick owner. Synthetic vehicle keeps speed=1m/s.
"""
from dataclasses import replace
from threading import Event,Thread
from types import SimpleNamespace as NS
import unittest
from test_scenario_phase import Harness
from autonomy.adapters.scenario_phase import BRAKE_CONFIRMATION_BUDGET_S,PhaseGuard,PhaseContract,OfflinePhaseLink
from autonomy.m2_readiness import brake_candidate

EVIDENCE=[]

class BrakeConfirmationTests(unittest.TestCase):
    def setUp(self):self.h=Harness()
    def tearDown(self):self.h.close()

    def abort(self):
        h=self.h;h.first_request();h.pg.abort('OFFLINE47_ABORT');h.loop.step()
        self.assertEqual('BRAKE_APPLIED',h.phase.confirmation()['status'])

    def finish(self):
        h=self.h;h.world.tick();h.loop.step()
        return h.loop.termination.result

    def test_single_brake_tick_readback_cleanup_not_physical_stop(self):
        h=self.h;self.abort();n=h.ticks
        result=self.finish()
        self.assertTrue(result['brake_confirmed']);self.assertEqual('NOT_PASSED',result['status'])
        self.assertEqual(1,h.ticks-n);self.assertEqual([True],h.stops)
        self.assertEqual(1.,h.boundary._collect(h.current())[0].speed_mps)
        self.assertEqual(0,h.boundary.normal_confirmations)
        self.assertFalse(h.boundary.normal_stop_candidate())
        count=len(h.raw.ego.commands);clean=h.loop.close();h.loop.close()
        self.assertEqual(count,len(h.raw.ego.commands));self.assertTrue(h.lease_closed)
        self.assertEqual('CONFIRMED',clean['brake_confirmation']['status'])
        EVIDENCE.append(dict(case='ABORT_TO_CLEANUP',confirmation=result,cleanup=clean,events=h.phase.events))

    def test_first_abort_anchor_includes_owner_delay_no_extension(self):
        h=self.h;h.first_request();t=h.clock();h.pg.abort('FIRST')
        h.clock.advance(.15);h.pg.abort('SECOND');h.loop.step()
        b=h.phase.confirmation();self.assertEqual(t,b['abort_s'])
        self.assertEqual(t+BRAKE_CONFIRMATION_BUDGET_S,b['deadline'])
        n=len(h.raw.ego.commands);h.boundary.emergency_stop('REENTER',h.current())
        self.assertEqual(n,len(h.raw.ego.commands));self.assertTrue(self.finish()['brake_confirmed'])

    def test_owner_returns_after_budget_no_tick_terminal(self):
        h=self.h;h.first_request();h.pg.abort('OWNER_DELAY');h.clock.advance(.200001)
        n=h.ticks;h.loop.step()
        self.assertFalse(h.loop.termination.result['brake_confirmed']);self.assertEqual(n,h.ticks)
        self.assertIn('TIMEOUT',h.phase.confirmation()['error']);self.assertEqual([True],h.stops)

    def check_readback_boundary(self,offset,expected):
        h=self.h;self.abort();h.world.tick();h.clock.value=h.phase.brake['deadline']+offset
        h.loop.step();self.assertEqual(expected,h.loop.termination.result['brake_confirmed'])
        self.assertEqual([True],h.stops)

    def test_deadline_just_before(self):self.check_readback_boundary(-.000001,True)
    def test_deadline_equal(self):self.check_readback_boundary(0.,True)
    def test_deadline_just_after(self):self.check_readback_boundary(.000001,False)

    def test_apply_return_after_budget_is_late_observation(self):
        h=self.h;h.first_request();old=h.raw.ego.apply_control
        def late(command):old(command);h.clock.advance(.201)
        h.raw.ego.apply_control=late;h.pg.abort('LATE_APPLY');h.loop.step()
        b=h.phase.confirmation();self.assertTrue(b['api_returned']);self.assertEqual('NOT_VERIFIED',b['status'])
        self.assertIsNone(h.phase.apply_inflight);self.assertFalse(h.loop.termination.result['brake_confirmed'])

    def test_expire_after_apply_before_tick(self):
        h=self.h;self.abort();n=h.ticks;h.clock.value=h.phase.brake['deadline']+.000001
        with self.assertRaisesRegex(RuntimeError,'TIMEOUT'):h.world.tick()
        self.assertEqual(n,h.ticks);self.assertFalse(h.loop.termination.result['brake_confirmed'])

    def test_tick_returns_after_budget_no_retroactive_success(self):
        h=self.h;self.abort();h.tick_s=.201;n=h.ticks
        with self.assertRaisesRegex(RuntimeError,'TIMEOUT'):h.world.tick()
        self.assertEqual(n+1,h.ticks);self.assertIsNone(h.phase.inflight)
        h.loop.step();self.assertFalse(h.loop.termination.result['brake_confirmed'])
        with self.assertRaises(RuntimeError):h.world.tick()
        self.assertEqual(n+1,h.ticks)
        self.assertTrue(any(e['event']=='BRAKE_TICK_RETURN_OBSERVED' for e in h.phase.events))

    def test_readback_operation_overruns_fixed_budget(self):
        h=self.h;self.abort();h.world.tick();old=h.raw.ego.get_control
        def late():h.clock.value=h.phase.brake['deadline']+.000001;return old()
        h.raw.ego.get_control=late;h.loop.step()
        self.assertFalse(h.loop.termination.result['brake_confirmed'])
        self.assertEqual('NOT_VERIFIED',h.phase.confirmation()['status'])
        self.assertTrue(any(e['event']=='ABORT_READBACK_OBSERVED' for e in h.phase.events))

    def test_old_frame_cached_full_brake_cannot_confirm(self):
        h=self.h;self.abort();n=h.ticks;h.loop.step()
        self.assertFalse(h.loop.termination.result['brake_confirmed']);self.assertEqual(n,h.ticks)

    def test_wrong_readback_flags_fail_without_resend(self):
        h=self.h;self.abort();h.world.tick();old=h.raw.ego.get_control;n=len(h.raw.ego.commands)
        h.raw.ego.get_control=lambda:NS(**{**vars(old()),'hand_brake':True})
        h.loop.step();self.assertFalse(h.loop.termination.result['brake_confirmed'])
        self.assertEqual(n,len(h.raw.ego.commands));self.assertIn('FLAGS',h.phase.confirmation()['error'])

    def test_wrong_readback_value_fails_cleanup_succeeds(self):
        h=self.h;self.abort();h.world.tick();old=h.raw.ego.get_control
        h.raw.ego.get_control=lambda:NS(**{**vars(old()),'brake':.5})
        h.loop.step();clean=h.loop.close()
        self.assertFalse(clean['follow_termination']['brake_confirmed'])
        self.assertTrue(clean['boundary']['owned_collision_sensors_clean']);self.assertTrue(h.lease_closed)

    def test_confirmation_success_cleanup_failure_remain_separate(self):
        h=self.h;self.abort();self.finish()
        h.lease.close=lambda:{'errors':['OFFLINE_SENSOR_CLOSE_FAILURE']}
        clean=h.loop.close();self.assertTrue(clean['follow_termination']['brake_confirmed'])
        self.assertEqual(['OFFLINE_SENSOR_CLOSE_FAILURE'],clean['sensors']['errors'])

    def test_brake_tick_duplicate_never_native_retry(self):
        h=self.h;self.abort();h.world.tick();n=h.ticks
        with self.assertRaises(RuntimeError):h.world.tick()
        self.assertEqual(n,h.ticks);self.assertFalse(h.loop.termination.result['brake_confirmed'])

    def test_brake_tick_inflight_nested_tick_blocked(self):
        h=self.h;self.abort();old=h.raw.tick;n=h.ticks
        def nested(**kw):
            with self.assertRaisesRegex(RuntimeError,'IN_FLIGHT'):h.world.tick()
            return old(**kw)
        h.raw.tick=nested
        with self.assertRaises(RuntimeError):h.world.tick()
        self.assertEqual(n+1,h.ticks);self.assertFalse(h.loop.termination.result['brake_confirmed'])

    def test_normal_tick_inflight_abort_no_overlap_or_reclassification(self):
        h=self.h;h.first_request();old=h.raw.tick;entered=Event();aborted=Event()
        def monitor():
            if entered.wait(2):h.pg.abort('DURING_NORMAL_TICK');aborted.set()
        t=Thread(target=monitor);t.start()
        def active(**kw):
            entered.set();self.assertTrue(aborted.wait(2))
            before=len(h.raw.ego.commands);h.boundary.emergency_stop('INFLIGHT',h.current())
            self.assertEqual(before,len(h.raw.ego.commands))
            return old(**kw)
        h.raw.tick=active;n=h.ticks
        try:
            h.world.tick()
        finally:entered.set();t.join(2)
        self.assertFalse(t.is_alive());self.assertEqual(n+1,h.ticks)
        self.assertEqual('NORMAL',h.phase.tick_receipt['kind'])
        self.assertIsNone(h.loop.termination.result)
        h.raw.tick=old;h.loop.step();self.assertTrue(self.finish()['brake_confirmed'])
        self.assertEqual(n+2,h.ticks);self.assertEqual(0,h.boundary.normal_confirmations)

    def test_known_normal_return_can_precede_one_distinct_brake_tick(self):
        h=self.h;h.first_request();h.world.tick();h.pg.abort('AFTER_RETURN');h.loop.step()
        self.assertEqual('NORMAL',h.phase.tick_receipt['kind']);n=h.ticks
        self.assertTrue(self.finish()['brake_confirmed']);self.assertEqual(n+1,h.ticks)
        self.assertEqual('BRAKE',h.phase.tick_receipt['kind'])

    def test_unknown_tick_progress_preserved_no_second_call(self):
        h=self.h;self.abort();calls=[]
        def lost(**kw):calls.append(kw);raise TimeoutError('UNKNOWN_NATIVE_PROGRESS')
        h.raw.tick=lost
        with self.assertRaises(TimeoutError):h.world.tick()
        with self.assertRaises(RuntimeError):h.world.tick()
        clean=h.loop.close();self.assertEqual(1,len(calls));self.assertEqual('NOT_VERIFIED',clean['native_progress'])
        self.assertFalse(clean['follow_termination']['brake_confirmed'])

    def test_unknown_command_progress_no_resend(self):
        h=self.h;h.first_request();calls=[]
        def lost(command):calls.append(command);raise TimeoutError('UNKNOWN_SEND')
        h.raw.ego.apply_control=lost;h.pg.abort('SEND_FAULT');h.loop.step();h.loop.step()
        self.assertEqual(1,len(calls));self.assertIsNotNone(h.phase.apply_inflight)
        self.assertFalse(h.loop.termination.result['brake_confirmed'])
        self.assertEqual('NOT_VERIFIED',h.loop.close()['native_progress'])

    def test_world_mismatch_no_tick_or_brake_bypass(self):
        h=self.h;self.abort();h.raw.id+=1;n=h.ticks
        with self.assertRaises(RuntimeError):h.world.tick()
        self.assertEqual(n,h.ticks);self.assertFalse(h.loop.termination.result['brake_confirmed'])

    def test_ego_mismatch_no_tick(self):
        h=self.h;self.abort();h.raw.ego.id+=1;n=h.ticks
        with self.assertRaises(RuntimeError):h.world.tick()
        self.assertEqual(n,h.ticks)

    def test_epoch_binding_tamper_rejected(self):
        h=self.h;self.abort();h.phase.epoch+=1
        with self.assertRaisesRegex(RuntimeError,'BINDING'):h.world.tick()
        self.assertEqual('NOT_VERIFIED',h.phase.confirmation()['status'])

    def test_foreign_session_binding_rejected(self):
        h=self.h;self.abort();h.phase.binding=replace(h.phase.binding,session_id='foreign')
        with self.assertRaisesRegex(RuntimeError,'BINDING'):h.world.tick()

    def test_worker_death_does_not_require_remote_ready_to_brake(self):
        h=self.h;h.first_request();h.process.exit_code=7;h.pg.abort('WORKER_EXIT:7');h.loop.step()
        self.assertTrue(self.finish()['brake_confirmed']);self.assertEqual('ABORT',h.phase.state)

    def test_sensor_wait_cancellation_then_owner_brake(self):
        from autonomy.adapters.m2_control_adapter import ControlTap
        from queue import Empty
        h=self.h;h.prepare_only()
        class Missing:
            def get(_,timeout):h.clock.advance(timeout);raise Empty
        tap=ControlTap.__new__(ControlTap);tap.wait_s=2.;tap.pending={};tap.queue=Missing()
        with self.assertRaises(RuntimeError):tap.collect(h.current(),0.,phase_wait=h.phase.wait)
        h.loop.step();self.assertTrue(self.finish()['brake_confirmed'])

    def test_followup_reply_apply_prepare_rejected_after_abort(self):
        h=self.h;command=h.first_request();h.pg.abort('NO_RESUME');h.loop.step();self.finish()
        with self.assertRaises(RuntimeError):h.phase.before_apply(command,h.current(),True)
        with self.assertRaises(RuntimeError):h.phase.prepare(h.current())
        self.assertEqual(1,len(h.peer.tracker.consumed));self.assertEqual([True],h.stops)

    def test_per_call_frame_wait_is_remaining_not_global_rpc_timeout(self):
        h=self.h;self.abort();h.clock.advance(.1);old=h.raw.tick;seen=[]
        def capture(**kw):seen.append(kw);return old(**kw)
        h.raw.tick=capture;h.world.tick(seconds=10.);h.loop.step()
        self.assertAlmostEqual(.1,seen[0]['seconds']);self.assertTrue(h.loop.termination.result['brake_confirmed'])

    def test_cleanup_before_confirmation_terminal_no_new_tick(self):
        h=self.h;self.abort();n=h.ticks;calls=len(h.raw.ego.commands)
        a=h.loop.close();b=h.loop.close()
        self.assertIs(a,b);self.assertEqual(n,h.ticks);self.assertEqual(calls,len(h.raw.ego.commands))
        self.assertFalse(a['follow_termination']['brake_confirmed']);self.assertEqual([True],h.stops)

    def test_existing_guard_monitors_recovery_with_owner_and_ros_clock_frozen(self):
        h=self.h;g=PhaseGuard(h.clock,offline_only=True)
        p=PhaseContract(h.binding,g,OfflinePhaseLink(h.remote),offline_only=True)
        periods=[];g.deadline=h.clock();g.deadline_kind='CYCLE'
        class Ticks:
            def wait(_,seconds):periods.append(seconds);h.clock.advance(.051);return False
            def set(_):pass
        g.stop=Ticks();g.start();g.thread.join(2)
        self.assertFalse(g.thread.is_alive());self.assertEqual([.05]*5,periods)
        self.assertEqual('BRAKE_CONFIRMATION_TIMEOUT',p.confirmation()['error'])
        self.assertEqual(0,len([e for e in p.events if e['event']=='BRAKE_AUTHORIZED']))
        self.assertEqual(2,h.ticks);g.close()

    def test_deadline_equal_cannot_select_carla_zero_timeout_fallback(self):
        h=self.h;self.abort();h.clock.value=h.phase.brake['deadline'];n=h.ticks
        with self.assertRaisesRegex(RuntimeError,'TIMEOUT_RESOLUTION'):h.world.tick()
        self.assertEqual(n,h.ticks);self.assertIsNone(h.phase.inflight)
        self.assertFalse(h.loop.termination.result['brake_confirmed'])

    def test_sub_millisecond_remaining_cannot_select_global_timeout(self):
        h=self.h;self.abort();h.clock.value=h.phase.brake['deadline']-.0005;n=h.ticks
        with self.assertRaisesRegex(RuntimeError,'TIMEOUT_RESOLUTION'):h.world.tick()
        self.assertEqual(n,h.ticks);self.assertIsNone(h.phase.inflight)

    def test_invalid_clock_fail_closed(self):
        h=self.h;self.abort();h.clock.value=float('nan')
        self.assertEqual('NOT_VERIFIED',h.phase.confirmation()['status'])
        h.clock.value=.1;h.loop.step();self.assertFalse(h.loop.termination.result['brake_confirmed'])

    def test_already_confirmed_same_abort_is_reused_without_resend(self):
        h=self.h;self.abort();h.world.tick();h.boundary.confirm_previous(h.current())
        calls=len(h.raw.ego.commands);ticks=h.ticks;h.loop.step();h.loop.step()
        self.assertTrue(h.loop.termination.result['brake_confirmed']);self.assertEqual([True],h.stops)
        self.assertEqual(calls,len(h.raw.ego.commands));self.assertEqual(ticks,h.ticks)

    def test_post_readback_safety_error_does_not_erase_command_evidence(self):
        h=self.h;self.abort();h.world.tick()
        def fail(*a,**k):raise RuntimeError('TERMINAL_EVALUATION_FAILED')
        h.boundary.check_terminal_safety=fail;h.loop.step()
        r=h.loop.termination.result
        self.assertTrue(r['brake_confirmed']);self.assertEqual('NOT_PASSED',r['status'])
        self.assertIn('TERMINAL_EVALUATION_FAILED',r['error']);self.assertEqual([True],h.stops)

    def test_unissued_tick_cannot_forge_return_receipt(self):
        h=self.h;self.abort();h.phase.before_tick(h.world);h.raw.frame+=1
        with self.assertRaisesRegex(RuntimeError,'TICK_RETURN_MISMATCH'):
            h.phase.tick_returned(h.world,h.raw.frame)
        self.assertNotEqual('CONFIRMED',h.phase.confirmation()['status'])

if __name__=='__main__':unittest.main()

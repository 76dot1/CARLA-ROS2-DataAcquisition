"""R75 real project factories and protocol; external ROS/CARLA remain doubles."""
import unittest
from unittest.mock import patch
from dataclasses import replace
import test_scenario_live3_execution as existing
from autonomy.adapters import scenario_live3_authority as auth
from autonomy.adapters.scenario_runtime import validate_approval,prepare_xosc
from autonomy.types import Source
from pathlib import Path
import tempfile


class RemoteFollowTests(unittest.TestCase):
    def setUp(self):
        original=existing.approval
        def remote():
            a=original();a.update(auth.scope_for(auth.REMOTE_FOLLOW_PROFILE));return a
        with patch.object(existing,'approval',side_effect=remote):
            existing.LivePathTests.setUp(self)
    tearDown=existing.LivePathTests.tearDown

    def cycle(self):
        r=self.r;p=r.loop.step();r.world.tick();r.boundary.confirm_previous(r.now());return p

    def test_remote_proposal_next_frame_single_core_no_three_cycle_stop(self):
        r=self.r
        for _ in range(4):
            p=self.cycle();c=r.raw.ego.commands[-1]
            self.assertGreater(c.throttle,0);self.assertEqual((p.throttle,p.brake,-p.steer),(c.throttle,c.brake,c.steer))
        self.assertEqual((4,4,12),(r.boundary.normal_requests,r.boundary.normal_confirmations,len(r.phase.link.records)))
        self.assertIsNone(r.loop.termination.request)
        self.assertEqual(r.peer.tracker.consumed,r.core.service.endpoint.step_counts)
        self.assertEqual([1]*4,list(r.peer.tracker.consumed.values()))
        self.assertEqual((.2,.2),(r.child.guard.cycle_budget_s,r.core.guard.cycle_budget_s))

    def test_explicit_authority_only_and_brake_scope_unchanged(self):
        validate_approval(self.a);auth.validate(self.a,existing.ROOT)
        for key,value in [('scope','PHASE_BRAKE_ONLY'),('normal_driving_authorized',False),('max_driving_attempts',0),('normal_cycles',362)]:
            with self.assertRaises(ValueError):auth.validate(dict(self.a,**{key:value}))
        a=existing.approval();a['max_positive_throttle_applications']=1
        with self.assertRaises(ValueError):auth.validate(a)

    def test_reply_late_over_point_two_not_consumed_and_brakes(self):
        r=self.r;step=r.core.service.endpoint.core.follow.controller.step
        def late(*a,**k):r.clock.advance(.201);return step(*a,**k)
        with patch.object(r.core.service.endpoint.core.follow.controller,'step',side_effect=late):r.loop.step()
        self.assertEqual({},r.peer.tracker.consumed);self.assertEqual(0,r.boundary.normal_requests)
        self.assertTrue(r.child.guard.fault.is_set());self.assertEqual((0,1),(r.raw.ego.commands[-1].throttle,r.raw.ego.commands[-1].brake))
        self.assertAlmostEqual(.2,r.phase.brake['deadline']-r.phase.brake['abort_s'])
        r.finish_brake();self.assertNotEqual('NORMAL_STOP_CANDIDATE',r.loop.termination.result['status'])

    def test_gt_speed_limit_blocks_and_brakes(self):
        r=self.r;collect=r.boundary._collect
        def speed(clock):
            truth,gt=collect(clock);gt['gap']['ego_gt_speed_mps']=10/3.6+.001;return truth,gt
        r.boundary._collect=speed;r.loop.step()
        self.assertIn('SPEED_LIMIT',r.boundary.abort_reason);self.assertEqual(0,r.boundary.normal_requests)
        self.assertEqual((0,1),(r.raw.ego.commands[-1].throttle,r.raw.ego.commands[-1].brake))

    def test_invalid_sensor_after_motion_never_continues(self):
        r=self.r;self.cycle();read=r.lease.read
        def invalid(*a,**k):
            e,s,d=read(*a,**k);return replace(e,ego=replace(e.ego,stamp=replace(e.ego.stamp,source=Source.GROUND_TRUTH))),s,d
        r.lease.read=invalid;r.loop.step()
        self.assertEqual(1,r.boundary.normal_requests);self.assertTrue(r.child.guard.fault.is_set())
        self.assertEqual((0,1),(r.raw.ego.commands[-1].throttle,r.raw.ego.commands[-1].brake))

    def test_readback_mismatch_latches(self):
        r=self.r;r.loop.step();r.world.tick()
        get=r.raw.ego.get_control
        def wrong():
            from types import SimpleNamespace
            c=get();return SimpleNamespace(**dict(vars(c),throttle=0.))
        r.raw.ego.get_control=wrong;r.loop.step()
        self.assertTrue(r.child.guard.fault.is_set());self.assertEqual(0,r.boundary.normal_confirmations)

    def test_normal_terminal_brake_does_not_fabricate_abort(self):
        r=self.r;self.cycle();collect=r.boundary._collect
        def stopped(clock):
            truth,gt=collect(clock);gt['gap']['longitudinal_gt_gap_m']=3.;return truth,gt
        r.boundary._collect=stopped
        r.loop._begin_stop('NORMAL_STOP_CANDIDATE',r.now());r.world.tick();r.loop.step()
        self.assertEqual('NORMAL_STOP_CANDIDATE',r.loop.termination.result['status'])
        self.assertEqual('TERMINAL',r.phase.confirmation()['kind']);self.assertFalse(r.child.guard.fault.is_set())
        self.assertIsNone(r.boundary.abort_reason);self.assertEqual(1,len(r.stops))

    def test_window_and_runtime_xosc_use_follow_active(self):
        import xml.etree.ElementTree as ET
        from autonomy.sensor_contract import SimulationClock
        t=self.r.loop.termination;c=self.r.now();t.activate(c)
        self.assertIsNone(t.decision(SimulationClock(c.timestamp_s+17.95,c.frame+359)))
        self.assertEqual('TIME_WINDOW_EXPIRED',t.decision(SimulationClock(c.timestamp_s+18,c.frame+360)))
        with tempfile.TemporaryDirectory() as folder:
            p=prepare_xosc(existing.ROOT,folder,'offline-r75',follow_window=True)
            self.assertEqual([],ET.parse(p).findall('.//SimulationTimeCondition[@value="18"]'))

    def test_wrong_reply_binding_before_apply(self):
        existing.LivePathTests.test_wrong_reply_binding(self)
        self.assertEqual(0,self.r.boundary.normal_requests)


if __name__=='__main__':unittest.main()

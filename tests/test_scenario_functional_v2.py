"""R72 finite functional diagnostic. External ROS/CARLA are doubles only."""
import unittest
import uuid
from unittest.mock import patch
from test_scenario_phase_brake import Rig, PhaseBrakeTests
from test_scenario_live3_runtime import runtime_factory, hashes, ROOT
from test_scenario_live3_execution import approval
from autonomy.adapters.scenario_live3_runtime import assemble_live3_double_child
from autonomy.adapters.scenario_live3_authority import FUNCTIONAL_V2_PROFILE as V2, validate
from autonomy.adapters.scenario_phase import PhaseGuard


def rig():
    session='offline72-'+uuid.uuid4().hex
    def core(binding,clock,api,contract):
        assert dict(contract['source_manifest'])==hashes(ROOT)
        return assemble_live3_double_child(ROOT,binding,'core',requested_speed_mps=10/3.6,
            monotonic=clock,session_deadline=contract['session_deadline'],ros_api=api,diagnostic_profile=V2)
    return Rig(runtime_factory=runtime_factory(session),core_assembler=core,profile=V2,session_id=session)


class V2Tests(unittest.TestCase):
    def setUp(self):self.r=rig()
    tearDown=PhaseBrakeTests.tearDown
    test_three_cycles=PhaseBrakeTests.test_three_fresh_cycles_proposal_final_readback_terminal
    test_invalid_sensor=PhaseBrakeTests.test_sensor_invalid_is_blocked_before_core
    test_wrong_world=PhaseBrakeTests.test_foreign_world
    test_bad_readback=PhaseBrakeTests.test_readback_value_mismatch

    def test_slow_calculation_consumes_and_end_acks_with_original_proposal(self):
        r=self.r;step=r.core.service.endpoint.core.follow.controller.step
        def slow(*a,**k):r.clock.advance(.31);return step(*a,**k)
        with patch.object(r.core.service.endpoint.core.follow.controller,'step',side_effect=slow) as call:
            r.loop.step();r.world.tick();r.boundary.confirm_previous(r.now())
            self.assertEqual(1,call.call_count)
        self.assertEqual({'request-1':1},r.peer.tracker.consumed)
        self.assertEqual(1,r.boundary.diagnostic_confirmations)
        self.assertEqual(3,len(r.phase.link.records))
        self.assertGreater(r.peer.roundtrips[0]['request_to_consume_s'],.2)
        self.assertFalse(r.child.guard.fault.is_set())
        self.assertEqual((10.,10.),(r.child.guard.cycle_budget_s,r.core.guard.cycle_budget_s))
        self.assertTrue(all(c.throttle==0 and c.brake==1 for c in r.raw.ego.commands))

    def test_late_after_ten_seconds_cannot_consume_or_apply(self):
        r=self.r;step=r.core.service.endpoint.core.follow.controller.step
        def late(*a,**k):r.clock.advance(10.001);return step(*a,**k)
        with patch.object(r.core.service.endpoint.core.follow.controller,'step',side_effect=late):r.loop.step()
        self.assertTrue(r.child.guard.fault.is_set())
        self.assertEqual({},r.peer.tracker.consumed)
        self.assertEqual(0,r.boundary.diagnostic_requests)
        self.assertEqual('CYCLE_DEADLINE',r.child.guard.reason)

    def test_abort_confirmation_still_point_two(self):
        r=self.r;r.phase.guard.abort('EXPLICIT_ABORT')
        self.assertAlmostEqual(.2,r.phase.brake['deadline']-r.phase.brake['abort_s'])
        r.clock.advance(.201)
        self.assertEqual('NOT_VERIFIED',r.phase.confirmation()['status'])

    def test_strict_equality_and_original_default(self):
        for profile,budget in ((None,.2),(V2,10.)):
            now=[0.];g=PhaseGuard(lambda:now[0],offline_only=True,diagnostic_profile=profile)
            g.deadline=budget;g.deadline_kind='CYCLE';g.pending=0.
            now[0]=budget;g.check();now[0]+=.000001
            with self.assertRaisesRegex(RuntimeError,'CYCLE_DEADLINE'):g.check()

    def test_authority_accepts_only_explicit_v2_scope(self):
        a=approval();a['phase_brake_profile']=V2;validate(a,ROOT)
        a['max_positive_throttle_applications']=1
        with self.assertRaises(ValueError):validate(a,ROOT)

    def test_production_authority_both_process_factories(self):
        import test_scenario_live3_execution as fixture
        original=fixture.approval
        def selected():
            a=original();a['phase_brake_profile']=V2;return a
        case=fixture.LivePathTests('test_normal3_actual_runtime_factory')
        with patch.object(fixture,'approval',side_effect=selected):case.setUp()
        try:
            self.assertEqual((10.,10.),(case.r.child.guard.cycle_budget_s,case.r.core.guard.cycle_budget_s))
            case.test_normal3_actual_runtime_factory()
        finally:case.tearDown()


if __name__=='__main__':unittest.main()

"""Resume57: live3 runtime ports, actual project pipeline, external doubles only."""
import hashlib
import json
import unittest
import uuid
from dataclasses import replace
from types import SimpleNamespace as NS
from unittest.mock import patch

import test_scenario_phase_brake as existing
from autonomy.adapters.scenario_live3_runtime import (
    LIVE3_PROFILE, Live3PhaseRuntime, assemble_live3_double_child, live3_source_paths)
from autonomy.adapters.scenario_runtime import execute
from autonomy.adapters.scenario_diagnostic import require_offline_profile

ROOT=existing.ROOT
EVIDENCE=existing.EVIDENCE


def hashes(root):
    return {name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in live3_source_paths(root)}


def runtime_factory(run_id,**overrides):
    def create(root,**ports):
        # These are explicit fake-clock test inputs, NOT production time budgets.
        values=dict(run_id=run_id,source_manifest=hashes(root),
                    session_deadline=ports['monotonic']()+17.,worker_close_timeout_s=.7)
        values.update(overrides)
        return Live3PhaseRuntime(root,**ports,**values)
    return create


def core_factory(binding,clock,api,contract):
    assert dict(contract['source_manifest'])==hashes(ROOT)
    assert contract['close_timeout_s']==.7
    return assemble_live3_double_child(ROOT,binding,'core',requested_speed_mps=10/3.6,
        monotonic=clock,session_deadline=contract['session_deadline'],ros_api=api)


class Live3Tests(unittest.TestCase):
    def setUp(self):
        session='offline57-'+uuid.uuid4().hex
        self.r=existing.Rig(runtime_factory=runtime_factory(session),profile=LIVE3_PROFILE,
            core_assembler=core_factory,session_id=session)

    tearDown=existing.PhaseBrakeTests.tearDown
    test_three_fresh_cycles=existing.PhaseBrakeTests.test_three_fresh_cycles_proposal_final_readback_terminal
    test_lost_reply=existing.PhaseBrakeTests.test_control_reply_lost_no_ack_needed_to_brake
    test_lost_end_ack=existing.PhaseBrakeTests.test_end_ack_loss_no_completed_cycle
    test_core_exit_no_fallback=existing.PhaseBrakeTests.test_core_exit_no_fallback
    test_unknown_cleanup=existing.PhaseBrakeTests.test_unknown_worker_exit_not_closed
    test_invalid_sensor=existing.PhaseBrakeTests.test_sensor_invalid_is_blocked_before_core
    test_stale_lead=existing.PhaseBrakeTests.test_stale_lead_is_blocked
    test_gt_source=existing.PhaseBrakeTests.test_sensor_gt_source_is_blocked
    test_foreign_world=existing.PhaseBrakeTests.test_foreign_world
    test_foreign_ego=existing.PhaseBrakeTests.test_foreign_ego_before_core
    test_duplicate_apply=existing.PhaseBrakeTests.test_duplicate_tick_and_apply
    test_tick_progress_unknown=existing.PhaseBrakeTests.test_tick_timeout_no_retry
    test_terminal_one_tick=existing.PhaseBrakeTests.test_normal_terminal_reentry_no_renewal_or_duplicate_tick
    test_owned_close_once=existing.PhaseBrakeTests.test_no_local_bridge_created_and_owned_close_once
    test_weather_failure=existing.PhaseBrakeTests.test_weather_failure_prevents_request

    def test_fixed_owner_deadline_not_c7_or_renewable(self):
        r=self.r
        r.loop.step();r.world.tick();r.boundary.confirm_previous(r.now())
        self.assertEqual(17.,r.child.guard.session_deadline)
        self.assertEqual(17.,r.core.guard.session_deadline)
        self.assertEqual(.7,r.peer.worker.close_timeout_s)
        # Core has released the completed cycle; its fixed owner bound remains.
        r.clock.value=17.
        r.core.guard.check()
        r.clock.advance(.000001)
        with self.assertRaisesRegex(RuntimeError,'SESSION_DEADLINE'):r.core.guard.check()
        self.assertEqual(17.,r.core.guard.session_deadline)

    def test_source_hash_and_single_bind_rejected(self):
        r=self.r
        with self.assertRaisesRegex(RuntimeError,'ALREADY_BOUND'):
            r.runtime.bind(r.runtime.run_id,r.world,r.raw.ego,requested_speed_mps=10/3.6)
        changed=dict(r.runtime.source_manifest);key=next(iter(changed));changed[key]='0'*64
        with self.assertRaisesRegex(ValueError,'SOURCE_HASH_MISMATCH'):
            runtime_factory('offline57-rejected',source_manifest=changed)(ROOT,profile=LIVE3_PROFILE,
                ros_api=r.api,monotonic=r.clock,child_factory=lambda *a:None)
        with self.assertRaisesRegex(ValueError,'RUN_PROFILE_BINDING'):
            r.runtime.validate_selection(dict(scope='PHASE_BRAKE_ONLY',phase_brake_profile=LIVE3_PROFILE,run_id='other'))
        with self.assertRaisesRegex(ValueError,'BACKEND_OVERRIDE'):
            r.runtime.create_session(r.runtime.run_id,r.world,offline_backend_factory=lambda *a:None)

    def test_no_live_approval_or_testworld_authority_reuse(self):
        r=self.r
        with self.assertRaisesRegex(ValueError,'ACTUAL_DISABLED'):
            execute(ROOT,'never-created',dict(scope='PHASE_BRAKE_ONLY',phase_brake_profile=LIVE3_PROFILE))
        with self.assertRaisesRegex(ValueError,'ACTUAL_DISABLED'):
            assemble_live3_double_child(ROOT,r.peer.binding,'core',requested_speed_mps=10/3.6,
                monotonic=r.clock,session_deadline=17.,ros_api=None)
        r.raw.evidence_source='CARLA'
        with self.assertRaisesRegex(ValueError,'WORLD_OR_RUNTIME_BINDING'):
            require_offline_profile(LIVE3_PROFILE,r.world,r.phase)
        r.raw.evidence_source='TEST_DOUBLE_NOT_CARLA'
        with self.assertRaisesRegex(ValueError,'C7_TEST_WORLD_ONLY'):
            require_offline_profile('phase_brake_only_c7_v1',r.world,r.phase)

    def test_response_world_ego_binding_rejected(self):
        r=self.r
        def corrupt(topic,wire):
            if topic=='reply':
                row=json.loads(wire);row['payload']['binding']['world_id']+=1
                row['payload']['binding']['ego_id']+=1
                return [json.dumps(row)]
            return [wire]
        r.bus.filter=corrupt;r.loop.step()
        self.assertEqual({},r.peer.tracker.consumed)
        self.assertEqual(0,r.boundary.diagnostic_requests)
        self.assertTrue(r.child.guard.fault.is_set())
        r.bus.filter=lambda t,w:[w]
        r.finish_brake();self.assertEqual({},r.peer.tracker.consumed)

    def test_duplicate_request_cannot_compute_twice(self):
        r=self.r;r.loop.step()
        wire=next(w for t,w in r.bus.sent if t.endswith('/request'))
        r.core.io.receive(NS(data=wire))
        with self.assertRaises((RuntimeError,ValueError)):r.core.service.process_once()
        self.assertEqual({'request-1':1},r.core.service.endpoint.step_counts)

    def test_duplicate_reply_cannot_consume(self):
        r=self.r;r.bus.filter=lambda t,w:[w,w] if t=='reply' else [w]
        r.loop.step()
        # This executor delivers one callback at a time: the first valid reply
        # may be consumed before the duplicate arrives. It must never be used
        # twice or permit the next request. Drain it via the SR/END path.
        r.world.tick();r.boundary.confirm_previous(r.now());r.loop.step()
        self.assertEqual({'request-1':1},r.peer.tracker.consumed)
        self.assertEqual({'request-1':1},r.core.service.endpoint.step_counts)
        self.assertEqual(1,r.boundary.diagnostic_requests)
        self.assertTrue(r.child.guard.fault.is_set())

    def test_sensor_frame_mixture_rejected(self):
        r=self.r;read=r.lease.read
        def mixed(clock,**kw):
            e,s,d=read(clock,**kw)
            return replace(e,origins=tuple(replace(o,stamp=replace(o.stamp,frame=o.stamp.frame-1))
                                          for o in e.origins)),s,d
        r.lease.read=mixed;r.loop.step()
        self.assertEqual({},r.core.service.endpoint.step_counts)
        self.assertTrue(r.child.guard.fault.is_set())


class Live3RunnerTests(unittest.TestCase):
    def test_integrated_runner_session_factory_no_local_controller(self):
        existing.RuntimeAssemblyTests.run_runtime_fixture(self,
            runtime_factory=runtime_factory('offline52-assembly'),profile=LIVE3_PROFILE)


if __name__=='__main__':unittest.main()

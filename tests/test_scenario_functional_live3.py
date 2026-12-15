"""Resume65: real session/detector/phase code, explicit external doubles only."""
import importlib.util
import io
import json
import queue
import unittest
import uuid
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch
from test_scenario_phase_brake import Rig,PhaseBrakeTests
from test_scenario_live3_runtime import runtime_factory,core_factory
from test_scenario_detector_process import sample
from test_scenario_live3_execution import approval
from autonomy.adapters.scenario_live3_authority import FUNCTIONAL_PROFILE,PROFILE,validate
from autonomy.adapters.scenario_diagnostic import require_offline_profile
from autonomy.adapters.scenario_phase import PhaseContract

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('resume63_double',ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-63/reproduce_order.py')
doubles=importlib.util.module_from_spec(spec);spec.loader.exec_module(doubles)
EVIDENCE=[]

def functional(hook=None):
    session='offline65-'+uuid.uuid4().hex
    return Rig(runtime_factory=runtime_factory(session),core_assembler=core_factory,
               profile=FUNCTIONAL_PROFILE,session_id=session,read_hook=hook)

def exchange(r,cost,success=False,cleanup=.3):
    obj,trace=doubles.detector_double(r,cleanup);image=sample(r.raw.frame,r.time())
    if success:
        class Response:
            def qsize(self):return 0
            def get(self,timeout):
                # One synthetic response becomes available after a measured virtual delay.
                if not hasattr(self,'remaining'):self.remaining=cost
                amount=min(timeout,self.remaining);r.clock.advance(amount);self.remaining-=amount
                if self.remaining>0:raise queue.Empty
                from autonomy.adapters.scenario_detector_process import image_request,METADATA
                h=image_request(image,obj.session_id,obj.request_id,'detect',1)
                return dict(kind='RESULT',session_id=obj.session_id,request_id=obj.request_id,
                    operation='detect',origin=h['origin'],payload_sha256=h['payload_sha256'],
                    metadata=asdict(METADATA),source='derived',status='SUCCESS',coverage_valid=True,detections=[])
        obj.responses=Response()
    with patch('autonomy.adapters.scenario_detector_process.time.monotonic',r.clock), \
         patch('autonomy.adapters.scenario_detector_process.threading.Thread',doubles.InlineWriter):
        try:result=obj.detect(image,phase_wait=r.phase.wait)
        except Exception as exc:result=exc
    return obj,trace,result

class FunctionalTests(unittest.TestCase):
    def setUp(self):self.r=None
    def tearDown(self):
        if self.r:
            r=self.r;cleanup=r.close()
            EVIDENCE.append(dict(case=self.id(),cleanup=cleanup,phase=r.phase.events,
                startup=r.phase.startup_metrics,first_response=r.phase.first_response,
                steps=r.core.service.endpoint.step_counts,consumed=r.peer.tracker.consumed,
                positive=sum(c.throttle>0 for c in r.raw.ego.commands)))

    def test_slow_worker_and_log_after_brake_verdict(self):
        r=self.r=Rig();r.clock.advance(.3)
        obj,trace,result=exchange(r,0)
        self.assertIsInstance(result,RuntimeError);self.assertFalse(obj.closed)
        self.assertFalse(any(x['stage']=='WORKER_KILL' for x in trace))
        class SlowLog(io.StringIO):
            def write(self,value):r.clock.advance(.3);return super().write(value)
        old=r.boundary.stream;r.boundary.stream=SlowLog()
        oldterm=r.loop.stream;r.loop.stream=SlowLog()
        try:
            r.loop.step();self.assertEqual('BRAKE_APPLIED',r.phase.confirmation()['status'])
            r.world.tick();r.loop.step()
            self.assertEqual('CONFIRMED',r.phase.confirmation()['status'])
            self.assertFalse(obj.closed)
            r.loop.close();self.assertTrue(obj.closed);self.assertEqual(-9,obj.cleanup['exit_code'])
            self.assertEqual({},r.core.service.endpoint.step_counts)
        finally:old.close();oldterm.close()

    def test_functional_first_three_seconds_then_three_cycles(self):
        seen=[]
        def hook(r,clock,wait):
            if clock.frame==200:
                obj,trace,result=exchange(r,3.,True);seen.append((obj,trace,result))
                self.assertNotIsInstance(result,Exception);self.assertFalse(r.child.guard.fault.is_set())
        self.r=functional(hook);r=self.r
        self.assertFalse(r.phase.startup_metrics['legacy_startup_prepare_2s_met'])
        self.assertFalse(r.phase.first_response['legacy_first_request_2s_met'])
        self.assertTrue(r.phase.startup_finished)
        PhaseBrakeTests.test_three_fresh_cycles_proposal_final_readback_terminal(self)
        seen[0][0].close()

    def test_legacy_first_three_seconds_still_aborts(self):
        def hook(r,clock,wait):
            if clock.frame==200:
                obj,trace,result=exchange(r,3.,True)
                self.assertIsInstance(result,RuntimeError);raise result
        self.r=Rig(read_hook=hook)
        self.assertEqual('PREPARE_DEADLINE',self.r.child.guard.reason)
        self.assertFalse(self.r.phase.functional_startup)
        self.assertEqual({},self.r.core.service.endpoint.step_counts)

    def test_functional_owner_deadline_remains_fixed(self):
        def hook(r,clock,wait):
            if clock.frame==200:
                obj,trace,result=exchange(r,18.,True)
                self.assertIsInstance(result,RuntimeError)
                self.assertEqual(17.,r.child.guard.session_deadline);raise result
        self.r=functional(hook)
        self.assertTrue(self.r.child.guard.fault.is_set())
        self.assertEqual({},self.r.peer.tracker.consumed)

    def test_post_ready_prepare_and_response_strict_again(self):
        self.r=functional();r=self.r
        self.assertEqual(r.clock()+2.,r.phase.response_deadline(r.clock(),2.))
        deadline=r.phase.startup_deadline;r.clock.value=deadline
        r.phase.wait.check();r.clock.advance(.000001)
        with self.assertRaisesRegex(RuntimeError,'PREPARE_DEADLINE'):r.phase.wait.check()

    def test_no_owner_keeps_immediate_detector_cleanup(self):
        self.r=Rig();r=self.r;r.phase.failure_owner=None;r.clock.advance(.3)
        obj,trace,result=exchange(r,0)
        self.assertIsInstance(result,RuntimeError);self.assertTrue(obj.closed)

    def test_missing_brake_proof_rejects_long_wait(self):
        def hook(r,clock,wait):
            if clock.frame==200:
                r.boundary.confirmed_control=None
                obj,trace,result=exchange(r,3.,True)
                self.assertIsInstance(result,RuntimeError);raise result
        self.r=functional(hook)
        self.assertEqual('FUNCTIONAL_STARTUP_BRAKE_PROOF_REQUIRED',self.r.child.guard.reason)

    def test_verdict_record_failure_still_closes_owned_detector(self):
        self.r=Rig();r=self.r;r.clock.advance(.3);obj,_,_=exchange(r,0)
        class Broken(io.StringIO):
            def write(self,value):raise OSError('synthetic evidence unavailable')
        old=r.loop.stream;r.loop.stream=Broken()
        try:
            cleanup=r.loop.close();self.assertTrue(obj.closed)
            self.assertTrue(cleanup['phase_errors'])
            self.assertNotEqual('CONFIRMED',r.phase.confirmation()['status'])
        finally:old.close()

    def test_profile_authority_and_manifest_binding(self):
        a=approval();a['phase_brake_profile']=FUNCTIONAL_PROFILE;validate(a,ROOT)
        a['phase_brake_profile']='unknown'
        with self.assertRaisesRegex(ValueError,'EXACT_SCOPE'):validate(a,ROOT)
        a['phase_brake_profile']=FUNCTIONAL_PROFILE;a['source_manifest'][next(iter(a['source_manifest']))]='0'*64
        with self.assertRaisesRegex(ValueError,'SOURCE_CHANGED'):validate(a,ROOT)
        a=approval();a['phase_brake_profile']=FUNCTIONAL_PROFILE;a['session_id']='old'
        with self.assertRaisesRegex(ValueError,'RUN_SESSION'):validate(a,ROOT)

    def test_invalid_sensor_and_core_exit_remain_blocked(self):
        self.r=functional();r=self.r;r.process.exit=7;r.loop.step()
        self.assertTrue(r.child.guard.fault.is_set());self.assertEqual({},r.core.service.endpoint.step_counts)

    def test_policy_not_mutable_after_start(self):
        self.r=functional()
        with self.assertRaisesRegex(ValueError,'ALREADY_FIXED'):self.r.phase.configure_startup(FUNCTIONAL_PROFILE)

    def test_readback_missing(self):
        self.r=functional();PhaseBrakeTests.test_late_readback(self)
    def test_native_unknown(self):
        self.r=functional();PhaseBrakeTests.test_tick_timeout_no_retry(self)

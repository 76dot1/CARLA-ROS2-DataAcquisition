"""Cleanup action/absence contract; no CARLA or detector dependency."""
import copy
import hashlib
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from autonomy.m3_cleanup_audit import cleanup_audit, historical_cleanup, HISTORICAL_ADAPTER_SHA256
import test_m3_single_lead


def empty():return {'vehicle.*':[], 'walker.*':[], 'sensor.*':[]}


class CleanupAuditTests(unittest.TestCase):
    def audit(self, post=None, **kw):
        return cleanup_audit([1,2,3],[1,2,3],kw.pop('results',[
            dict(actor_id=i,result=True) for i in (1,2,3)]),empty() if post is None else post,**kw)
    def test_stale_handle_does_not_override_enumeration(self):
        self.assertEqual('PASS',self.audit(handle_level_diagnostics={'get_actor_returned_object':True})['cleanup_verdict'])
    def test_exact_lead_remaining_fails(self):
        r=self.audit(empty()|{'vehicle.*':[2]});self.assertEqual([2],r['owned_actor_ids_remaining']);self.assertEqual('FAIL',r['cleanup_verdict'])
    def test_ego_absent_lead_remaining(self):
        r=self.audit(empty()|{'vehicle.*':[2]});self.assertNotIn(1,r['owned_actor_ids_remaining']);self.assertEqual('FAIL',r['absence_verdict'])
    def test_lead_absent_sensor_remaining(self):
        self.assertEqual('FAIL',self.audit(empty()|{'sensor.*':[3]})['cleanup_verdict'])
    def test_all_owned_absent_actor_zero(self):
        r=self.audit();self.assertTrue(r['all_dynamic_actors_absent']);self.assertEqual('PASS',r['cleanup_verdict'])
    def test_unexpected_vehicle(self):
        r=self.audit(empty()|{'vehicle.*':[9]});self.assertEqual([],r['owned_actor_ids_remaining']);self.assertEqual([9],r['unexpected_actor_ids_remaining']);self.assertEqual('FAIL',r['cleanup_verdict'])
    def test_unexpected_walker(self):
        self.assertEqual('FAIL',self.audit(empty()|{'walker.*':[9]})['cleanup_verdict'])
    def test_destroy_failure_and_absence_kept_separate(self):
        r=self.audit(results=[dict(actor_id=i,result=i!=2) for i in (1,2,3)])
        self.assertEqual(('FAIL','PASS','FAIL'),(r['action_verdict'],r['absence_verdict'],r['cleanup_verdict']))
    def test_observer_exception_is_unverified(self):
        r=self.audit(verification_error='RPC unavailable');self.assertEqual('UNVERIFIED',r['cleanup_verdict']);self.assertIsNone(r['owned_actor_ids_remaining'])
    def test_missing_observation_is_not_actor_zero(self):
        r=cleanup_audit([1],[1],[dict(actor_id=1,result=True)],None)
        self.assertEqual('UNVERIFIED',r['absence_verdict'])
    def test_missing_category_not_verified(self):
        self.assertEqual('UNVERIFIED',self.audit({'vehicle.*':[]})['cleanup_verdict'])
    def test_missing_action_not_verified(self):
        self.assertEqual('UNVERIFIED',self.audit(results=[])['cleanup_verdict'])
    def test_duplicate_actor_ids_rejected(self):
        with self.assertRaises(ValueError):cleanup_audit([1,1],[],[],empty())
    def test_unowned_destroy_rejected(self):
        with self.assertRaises(ValueError):cleanup_audit([1],[2],[],empty())
    def test_malformed_observation_not_verified(self):
        for bad in ([True],['1'],[-1],[[1]],[1,1]):
            with self.subTest(bad=bad):self.assertEqual('UNVERIFIED',self.audit(empty()|{'vehicle.*':bad})['cleanup_verdict'])
    def test_duplicate_results_rejected(self):
        with self.assertRaises(ValueError):self.audit(results=[dict(actor_id=1,result=True)]*2)


class AdapterEnumerationTests(unittest.TestCase):
    def make(self,tmp):return test_m3_single_lead.AdapterLifecycleTests().make(tmp)
    def test_actual_adapter_ignores_stale_get_actor(self):
        with TemporaryDirectory() as tmp,patch('autonomy.adapters.m3_detector_adapter.M3FrontAdapter.close',return_value={'ok':True}):
            a=self.make(tmp);a._world.get_actor.return_value=object();r=a.close()
            self.assertTrue(r['ok']);a._world.get_actor.assert_not_called()
            self.assertEqual([7,8],r['scenario_cleanup']['requested_destroy_ids'])
    def test_adapter_enumeration_failure(self):
        with TemporaryDirectory() as tmp,patch('autonomy.adapters.m3_detector_adapter.M3FrontAdapter.close',return_value={'ok':True}):
            a=self.make(tmp);a._world.get_actors.side_effect=RuntimeError('observer');r=a.close()
            self.assertFalse(r['ok']);self.assertIsNone(r['lead_absent']);self.assertEqual('UNVERIFIED',r['scenario_cleanup']['absence_verdict'])
    def test_destroy_false_absent_remains_failure(self):
        with TemporaryDirectory() as tmp,patch('autonomy.adapters.m3_detector_adapter.M3FrontAdapter.close',return_value={'ok':True}):
            a=self.make(tmp);a.lead.destroy.return_value=False;r=a.close()
            self.assertFalse(r['ok']);self.assertEqual('PASS',r['scenario_cleanup']['absence_verdict']);self.assertEqual('FAIL',r['scenario_cleanup']['action_verdict'])
    def test_stop_exception_does_not_skip_destroy(self):
        with TemporaryDirectory() as tmp,patch('autonomy.adapters.m3_detector_adapter.M3FrontAdapter.close',return_value={'ok':True}):
            a=self.make(tmp);child=a.lead_collision;child.stop.side_effect=RuntimeError('stop');r=a.close()
            child.destroy.assert_called_once();self.assertFalse(r['ok']);self.assertEqual('PASS',r['scenario_cleanup']['action_verdict'])
    def test_base_owned_sensor_remaining(self):
        with TemporaryDirectory() as tmp,patch('autonomy.adapters.m3_detector_adapter.M3FrontAdapter.close',return_value={'ok':True,'destroy_9':True}):
            a=self.make(tmp);a._sensors.append(NS(id=9));a._world.get_actors.return_value.filter.side_effect=lambda k:[NS(id=9)] if k=='sensor.*' else []
            r=a.close();self.assertFalse(r['ok']);self.assertEqual([9],r['scenario_cleanup']['owned_actor_ids_remaining'])


class HistoricalAuditTests(unittest.TestCase):
    def record(self):
        return dict(cleanup=dict(destroy_1=True,detector_errors=[],errors=[],ok=False,lead_absent=False),
            lead_initial=dict(ego_id=1,lead_id=2),run=dict(environment=dict(sensor_ids=[3])),
            source_hashes={'src/autonomy/adapters/m3_detector_adapter.py':HISTORICAL_ADAPTER_SHA256})
    def test_inference_disclosed_original_unchanged(self):
        r=self.record();before=copy.deepcopy(r);a=historical_cleanup(r,dict(actors=empty()),HISTORICAL_ADAPTER_SHA256)
        self.assertEqual('PASS',a['cleanup_verdict']);self.assertTrue(a['historical_inference_used']);self.assertEqual(before,r)
        self.assertEqual('NOT_RECORDED',a['destroy_call_results'][1]['raw_destroy_return'])
    def test_unreviewed_source_not_inferred(self):
        a=historical_cleanup(self.record(),dict(actors=empty()),'other');self.assertEqual('UNVERIFIED',a['cleanup_verdict'])
    def test_recorded_destroy_error_not_inferred(self):
        r=self.record();r['cleanup']['detector_errors']=['lead destroy returned false']
        self.assertEqual('UNVERIFIED',historical_cleanup(r,dict(actors=empty()),HISTORICAL_ADAPTER_SHA256)['cleanup_verdict'])
    def test_historical_actor_remaining_fails(self):
        self.assertEqual('FAIL',historical_cleanup(self.record(),dict(actors=empty()|{'vehicle.*':[2]}),HISTORICAL_ADAPTER_SHA256)['cleanup_verdict'])
    def test_historical_missing_independent_observer(self):
        self.assertEqual('UNVERIFIED',historical_cleanup(self.record(),None,HISTORICAL_ADAPTER_SHA256)['cleanup_verdict'])


class ReauditIntegrityTests(unittest.TestCase):
    def verify(self, root, rows):
        path=Path(__file__).resolve().parents[1]/'scripts/reaudit_m3_cleanup.py'
        spec=importlib.util.spec_from_file_location('offline_cleanup_reaudit',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module.verify_manifest(root,rows)
    def row(self):return dict(path='result.json',bytes=2,sha256=hashlib.sha256(b'{}').hexdigest())
    def test_unchanged_manifest_pass(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'result.json').write_bytes(b'{}')
            self.assertTrue(self.verify(root,[self.row()])['passed'])
    def test_equal_size_changed_content_fail(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'result.json').write_bytes(b'[]')
            self.assertFalse(self.verify(root,[self.row()])['passed'])
    def test_missing_or_added_file_fail(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);self.assertFalse(self.verify(root,[self.row()])['passed'])
            (root/'result.json').write_bytes(b'{}');(root/'extra.json').write_bytes(b'{}')
            self.assertFalse(self.verify(root,[self.row()])['passed'])
    def test_path_escape_rejected(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):self.verify(Path(tmp),[self.row()|{'path':'../result.json'}])


if __name__=='__main__':unittest.main()

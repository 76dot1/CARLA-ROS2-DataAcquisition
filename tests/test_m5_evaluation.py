import json
from pathlib import Path
import tempfile
import unittest
from autonomy.evaluation import classify,load_record,summarize


class EvaluationTests(unittest.TestCase):
    def test_all_statuses(self):
        actual=dict(follow_attempts=1,control=dict(confirmed=3,positive_throttle=3))
        fixtures=[({**actual,'overall_result':'PASS','actual_follow_result':'PASS'},'ACTUAL_PASS'),
          ({**actual,'status':'NOT_PASSED'},'ACTUAL_FAIL'),
          ({**actual,'status':'NOT_PASSED','performance':dict(collision_events=0),'control':dict(confirmed=3,positive_throttle=3,terminal_brake=dict(reason='LATCHED_EMERGENCY:lost',matched=True))},'SAFE_ABORT'),
          ({'status':'LIVE3_PREFLIGHT_BLOCKED'},'PREFLIGHT_BLOCKED'),({'status':'NOT_RUN'},'NOT_RUN'),
          ({'status':'OFFLINE_PASS'},'OFFLINE_ONLY'),({'status':'PASS'},'NOT_VERIFIED')]
        for data,status in fixtures:self.assertEqual(classify(data)[0],status)
    def test_contradictory_pass_abort_not_success(self):
        data=dict(overall_result='PASS',follow_attempts=1,control=dict(confirmed=1,positive_throttle=1,
            terminal_brake=dict(reason='LATCHED_EMERGENCY:x',matched=True)))
        self.assertEqual(classify(data)[0],'NOT_VERIFIED')
    def test_real_originals_classified_without_inventing_odd(self):
        root=Path(__file__).resolve().parents[1];base='results/analysis/2026-10-12-m4-system-integration/'
        rows=[load_record(root,base+'resume-28/final-assessment.json',environment='A'),
              load_record(root,base+'resume-19/actual-assessment-final.json',environment='A'),
              load_record(root,base+'resume-69/assessment.json',environment='A'),
              load_record(root,base+'resume-69/m3-offline-assessment.json',environment='A'),
              load_record(root,'results/m3/m3lane-20261012-radar-static-01-checks/final-assessment.json',environment='B')]
        self.assertEqual([r['status'] for r in rows],['ACTUAL_PASS','SAFE_ABORT','PREFLIGHT_BLOCKED','OFFLINE_ONLY','PREFLIGHT_BLOCKED'])
        self.assertEqual(rows[1]['original_verdict'],'NOT_PASSED')
        self.assertIsNone(summarize(rows)['A']['success_rate']);self.assertIsNone(summarize(rows)['B']['success_rate'])
    def test_eligible_denominator_and_duplicate_protection(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'manifest.json').write_text('{}')
            rows=[]
            for i,status in enumerate(('PASS','FAIL')):
                data=dict(run_id=str(i),overall_result=status,actual_follow_result=status,follow_attempts=1,control=dict(confirmed=2,positive_throttle=2))
                binding=dict(scenario_id='m4_town02_stationary_lead',evaluation_unit='NORMAL_DRIVING')
                (p/f'{i}.json').write_text(json.dumps(data));(p/f'odd{i}.json').write_text(json.dumps(dict(run_id=str(i),environment='A',in_odd=True,**binding)))
                rows.append(load_record(p,f'{i}.json',environment='A',source_manifest='manifest.json',in_odd=True,odd_basis=f'odd{i}.json',**binding))
            self.assertEqual(summarize(rows)['A']['success_rate'],.5)
            with self.assertRaises(ValueError):summarize(rows+rows[:1])
    def test_no_silent_odd(self):
        with self.assertRaises(ValueError):load_record('.',__file__,environment='A',in_odd=True)
    def test_foreign_odd_proof_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'raw.json').write_text('{"run_id":"a","status":"NOT_RUN"}')
            (p/'odd.json').write_text('{"run_id":"b","environment":"A","in_odd":true}')
            with self.assertRaises(ValueError):load_record(p,'raw.json',environment='A',in_odd=True,odd_basis='odd.json')
    def test_preflight_and_brake_diagnostic_not_in_driving_denominator(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'manifest.json').write_text('{}');binding=dict(scenario_id='m4_town02_stationary_lead',evaluation_unit='BRAKE_ONLY_DIAGNOSTIC')
            (p/'raw.json').write_text(json.dumps(dict(run_id='diagnosis',status='LIVE3_PREFLIGHT_BLOCKED',functional=dict(normal_cycles=0))))
            (p/'odd.json').write_text(json.dumps(dict(run_id='diagnosis',environment='A',in_odd=True,**binding)))
            row=load_record(p,'raw.json',environment='A',source_manifest='manifest.json',in_odd=True,odd_basis='odd.json',**binding)
            self.assertFalse(row['eligible']);self.assertIsNone(summarize([row])['A']['success_rate'])
    def test_environment_scenario_mismatch_rejected(self):
        with self.assertRaises(ValueError):load_record('.',__file__,environment='B',scenario_id='m4_town02_stationary_lead',evaluation_unit='NORMAL_DRIVING')
    def test_legacy_without_unit_not_eligible(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'manifest.json').write_text('{}')
            (p/'raw.json').write_text(json.dumps(dict(run_id='legacy',overall_result='PASS',actual_follow_result='PASS',follow_attempts=1,control=dict(confirmed=3,positive_throttle=3))))
            (p/'odd.json').write_text(json.dumps(dict(run_id='legacy',environment='A',in_odd=True)))
            self.assertFalse(load_record(p,'raw.json',environment='A',source_manifest='manifest.json',in_odd=True,odd_basis='odd.json')['eligible'])

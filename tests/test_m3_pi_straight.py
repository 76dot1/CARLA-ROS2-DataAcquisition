"""New test-only integration; simulator boundaries are strict concrete doubles."""
import copy,json,math,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from autonomy.controller import Controller
from autonomy.m3_pi_straight import compare_plans,make_control,measurement_interference,MeasurementWindow,validate_sensor
from autonomy.pi_trial_io import TrialWriter,write_json_new
from autonomy.m3_pi_metrics import evaluate_folder
from autonomy.types import Source
from pi_straight_support import ROOT,load,runner,Adapter,Observer,metric_rows


class ContractTests(unittest.TestCase):
    def test_only_integral_policy_diff_and_unknown_keys_rejected(self):
        a=load('config/m3_pi_straight_baseline.json');b=load('config/m3_pi_straight_candidate.json')
        self.assertEqual(compare_plans(a,b)['only_difference'],'controller_integral_policy')
        for key,value in [('seed',42),('max_ticks',1500),('gain',.1),('renderer_override',False),('route_file','elsewhere')]:
            changed=dict(b,**{key:value})
            with self.assertRaises(ValueError):compare_plans(a,changed)

    def test_real_controller_option_reset_and_sensor_input(self):
        doc=load('config/m3_pi_straight_route.json');env=dict(wheelbase_m=2.86,max_steer_rad=.7,front_bumper_m=2.44)
        a=make_control(doc,env,load('config/m3_pi_straight_baseline.json'))
        b=make_control(doc,env,load('config/m3_pi_straight_candidate.json'))
        self.assertIs(type(a.controller),Controller);self.assertIs(type(b.controller),Controller)
        self.assertEqual(b.controller.integral_policy,'release_positive_on_target')
        a.controller.integral=1.;self.assertEqual(b.controller.integral,0.);self.assertIsNone(b.controller.previous_target)
        rows=metric_rows([0.,19.,21.]);self.assertEqual(rows[1]['sensor_speed_mps'],19/3.6)
        self.assertEqual(rows[1]['sensor_ego']['stamp']['source'],'derived')

    def test_measurement_and_endpoint_are_separate(self):
        rows=metric_rows([0.]+[20.]*310)
        w=MeasurementWindow()
        for r in rows:state=w.observe(r)
        self.assertTrue(state['complete']);self.assertGreater(rows[-1]['remaining_m'],50)
        self.assertTrue(all(r['mode']=='CRUISE' for r in rows))
        self.assertTrue(all(r['target']['speed_mps']==20/3.6 for r in rows))

    def test_relevant_signal_curve_endpoint_and_missing_absence_are_interference(self):
        row=metric_rows([0.])[0]
        for change in ('signal','curve','endpoint','invalid','lead'):
            r=copy.deepcopy(row)
            if change=='signal':r['signal']['relevant']=True
            if change=='invalid':r['signal']['stamp']['valid']=False
            if change=='curve':r['caps']['curvature']=4.
            if change=='endpoint':r['caps']['endpoint']=4.
            if change=='lead':r['lead']={}
            self.assertTrue(measurement_interference(r))

    def test_default_execute_is_denied_before_observer_or_client(self):
        with self.assertRaises(PermissionError):runner.execute('never-created','config/m3_pi_straight_baseline.json')

    def test_exclusive_json_and_partial_writer_not_success(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);write_json_new(p/'one.json',{'a':1})
            with self.assertRaises(FileExistsError):write_json_new(p/'one.json',{'a':2})
            w=TrialWriter(p);w.append({'x':1});receipt=w.close(False)
            self.assertFalse(receipt['complete']);self.assertTrue((p/'control.jsonl.partial').exists())


class RunnerTests(unittest.TestCase):
    def run_case(self,fault=None,policy='baseline',writer_factory=TrialWriter):
        class CaseAdapter(Adapter):pass
        CaseAdapter.fault=fault
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'trial'
            result=runner.execute(out,ROOT/f'config/m3_pi_straight_{"baseline" if policy=="baseline" else "candidate"}.json',
                adapter_factory=CaseAdapter,observer_factory=Observer,writer_factory=writer_factory,display=None)
            path=out/result.get('control_log',{}).get('path','control.jsonl.partial')
            rows=[json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
            saved=json.loads((out/'result.json').read_text())
            assessment=evaluate_folder(out,load('config/m3_pi_straight_criteria.json'))[0] if result.get('control_log') else None
            self.assertEqual(saved['status'],result['status'])
            return result,rows,CaseAdapter.last,assessment

    def test_real_runner_controller_conversion_writer_and_normal_endpoint(self):
        for policy in ('baseline','release_positive_on_target'):
            result,rows,a,assessment=self.run_case(policy=policy)
            self.assertEqual(result['status'],'OFFLINE_SYNTHETIC_COMPLETE',result['errors'])
            self.assertTrue(result['normal_endpoint']);self.assertTrue(a.closed)
            self.assertEqual(result['controller_initial']['integral'],0.)
            self.assertIsNone(result['controller_initial']['previous_target'])
            self.assertEqual(result['controller_initial']['policy'],policy)
            self.assertTrue(rows[-1]['endpoint_evaluation']['complete'])
            self.assertGreaterEqual(rows[-1]['endpoint_evaluation']['hold']['duration_s'],1.)
            self.assertEqual(assessment['conditions'],'VALID',assessment['validity_reasons'])
            first=next(i for i,r in enumerate(rows) if r['command']['throttle']>0)
            self.assertAlmostEqual(a._vehicle.commands[first].steer,-rows[first]['command']['steer'])
            self.assertEqual(a._vehicle.commands[first].throttle,rows[first]['command']['throttle'])
            self.assertEqual(result['command_attempts'],len(rows));self.assertEqual(result['automatic_retries'],0)
            self.assertTrue(any(r['mode']=='ENDPOINT' for r in rows))
            self.assertLess(assessment['windows']['spatial']['end_frame'],next(r['frame'] for r in rows if r['mode']=='ENDPOINT'))

    def test_sensor_body_command_traffic_signal_interrupt_and_timeout_fail_closed(self):
        for fault in ('sensor','clock','body','apply','traffic','signal','interrupt','timeout','prepare'):
            with self.subTest(fault=fault):
                r,rows,a,assessment=self.run_case(fault)
                self.assertEqual(r['status'],'FAIL');self.assertTrue(r['errors']);self.assertTrue(a.closed)
                self.assertFalse(r['normal_endpoint']);self.assertEqual(r['automatic_retries'],0)
                if assessment:self.assertNotEqual(assessment['conditions'],'VALID')

    def test_cleanup_failure_cannot_pass_after_normal_stop(self):
        r,rows,a,assessment=self.run_case('cleanup')
        self.assertTrue(r['normal_endpoint']);self.assertEqual(r['status'],'FAIL')
        self.assertEqual(assessment['driving'],'FAIL')

    def test_storage_failure_retains_partial_rows_and_cleanup(self):
        class BadWriter(TrialWriter):
            def append(self,row):
                if self.count==10:raise OSError('SYNTHETIC_DISK_WRITE_FAILURE')
                super().append(row)
        r,rows,a,_=self.run_case(writer_factory=BadWriter)
        self.assertEqual(r['status'],'FAIL');self.assertTrue(a.closed);self.assertEqual(len(rows),10)
        self.assertFalse(r['control_log']['complete']);self.assertIn('DISK_WRITE_FAILURE',r['errors'][0])

    def test_result_save_failure_never_passes(self):
        original=runner.write_json_new
        def fail_result(path,value):
            if path.name=='result.json':raise OSError('SYNTHETIC_RESULT_WRITE_FAILURE')
            return original(path,value)
        with tempfile.TemporaryDirectory() as td,patch.object(runner,'write_json_new',side_effect=fail_result):
            r=runner.execute(Path(td)/'trial',ROOT/'config/m3_pi_straight_baseline.json',adapter_factory=Adapter,observer_factory=Observer,display=None)
            self.assertEqual(r['status'],'FAIL');self.assertTrue((Path(td)/'trial/save-failure.json').exists())

    def test_same_output_refused_without_second_prepare(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'already';out.mkdir()
            with self.assertRaises(FileExistsError):runner.execute(out,ROOT/'config/m3_pi_straight_baseline.json',adapter_factory=Adapter,observer_factory=Observer)

if __name__=='__main__':unittest.main()

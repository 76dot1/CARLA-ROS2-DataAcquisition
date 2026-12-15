"""M2-C0 offline candidates and readiness. Never connects to any simulator."""
import ast
import copy
from dataclasses import replace
import inspect
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from autonomy.controller import Controller
from autonomy.ground_truth import GroundTruthObserver, GroundTruthSample
from autonomy.localization import SensorEgoProvider, TimingPolicy
from autonomy.m2_entry import assess_entry, load_frozen, FROZEN_SHA256
from autonomy.m2_readiness import ReadinessGate, SensorControlDryRun, brake_candidate
from autonomy.route import Route
from autonomy.sensor_contract import EgoEstimate, GnssMeasurement, ImuMeasurement, SimulationClock
from autonomy.sensor_coordinates import MapGeoReference, PlanarMount, PROFILE
from autonomy.types import Point, Source, Stamp
from test_m2_localization import measurements

ROOT=Path(__file__).resolve().parents[1]
FROZEN=ROOT/'config/m2_entry_gates_v1.json'


def provider():
    return SensorEgoProvider(MapGeoReference(0,0,'Town02',PROFILE),PlanarMount(),TimingPolicy(.1,.1))


def metric():
    evidence=json.loads((ROOT/'docs/M2_B2_EVIDENCE_2026-09-17.json').read_text(encoding='utf-8'))
    return next(r['metrics'] for r in evidence['records'] if r['dataset']=='holdout' and r['profile']=='N0')


def assessment(data=None,profile='N0'):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'metrics.json';p.write_text(json.dumps(metric() if data is None else data),encoding='utf-8')
        return assess_entry(FROZEN,p,profile=profile)


def harness():
    return SensorControlDryRun(provider(),Route([Point(0,0),Point(90,0)]),Controller(),
                               assessment(),FROZEN,SimulationClock(0.,0))


def feed(h,frame,x=None,y=.1,z=0.,yaw=0.):
    t=frame*.05
    return h.step(*measurements(frame,t,Point(frame*.1 if x is None else x,y,z),yaw),SimulationClock(t,frame))


class Speed2DTests(unittest.TestCase):
    def test_planar_displacement(self):
        p=provider();p.update(*measurements(),SimulationClock(.05,1))
        result=p.update(*measurements(2,.1,Point(.15,.2,9)),SimulationClock(.1,2))
        self.assertAlmostEqual(result.ego.speed_mps,5,places=5)
        self.assertEqual(result.ego.position.z_m,9)

    def test_altitude_only_and_stationary(self):
        for z in (0.,.02,20.,-20.):
            with self.subTest(z=z):
                p=provider();p.update(*measurements(),SimulationClock(.05,1))
                result=p.update(*measurements(2,.1,Point(0,0,z)),SimulationClock(.1,2))
                self.assertEqual(result.ego.speed_mps,0)

    def replay(self,profile):
        cases=json.loads((ROOT/'tests/fixtures/m2_c0_sensor_pairs.json').read_text())
        case=next(c for c in cases if c['profile']==profile);p=provider()
        for r in case['pairs']:
            g,i=r['gnss'],r['imu']
            gs=Stamp(Source.SENSOR,g['sensor_timestamp_s'],g['sensor_frame'],True)
            ims=Stamp(Source.SENSOR,i['sensor_timestamp_s'],i['sensor_frame'],True)
            result=p.update(GnssMeasurement(str(g['sensor_id']),g['latitude'],g['longitude'],g['altitude'],gs),
                ImuMeasurement(str(i['sensor_id']),i['compass'],tuple(i['accelerometer']),tuple(i['gyroscope']),ims),SimulationClock(r['time'],r['frame']))
            if r['expected_speed_2d'] is None:self.assertEqual(result.status,'INITIALIZING')
            else:self.assertAlmostEqual(result.ego.speed_mps,r['expected_speed_2d'],places=9)

    def test_recorded_n0_calibration_excerpt(self):self.replay('N0')
    def test_recorded_n1_calibration_excerpt(self):self.replay('N1')

    def test_new_summary_does_not_label_provider_speed_as_3d(self):
        import test_m2_shadow
        fixture=test_m2_shadow.MetricsTests()
        rows=fixture.rows();saved=copy.deepcopy(rows)
        summary,_=fixture.summary(rows)
        self.assertIn('speed_baseline_provider',summary)
        self.assertNotIn('speed_baseline_3d',summary)
        self.assertEqual(rows,saved)


class EntryTests(unittest.TestCase):
    def test_saved_n0_entry_accepted_not_completion(self):
        a=assessment();self.assertTrue(a.passed,a.reasons)
        self.assertIn('Completion NOT_RUN',a.scope)

    def test_no_n1_or_n2_automatic_extension(self):
        for profile in ('N1','N2'):
            self.assertFalse(assessment(profile=profile).passed)

    def test_every_numeric_entry_gate_blocks_excess(self):
        paths=[(('horizontal_position','rmse'),.01001),(('horizontal_position','p95'),.02001),
               (('horizontal_position','max'),.05001),(('speed','2D','all','mae'),.15001),
               (('speed','2D','all','bias'),-.10001),(('speed','2D','all','p95'),.30001),
               (('speed','2D','all','max_abs'),.80001),(('heading_abs_rad','mean'),.00501),
               (('heading_abs_rad','p95'),.01001),(('heading_abs_rad','max'),.02001),
               (('state_age_s','max'),.05001),(('state_frame_difference_max',),1),
               (('initialization_s',),.20001),(('ready_ratio',),.9899),
               (('steady_longest_invalid_s',),.05),(('raw_counts','missing'),1)]
        for keys,value in paths:
            with self.subTest(keys=keys):
                m=metric();part=m
                for key in keys[:-1]:part=part[key]
                part[keys[-1]]=value
                self.assertFalse(assessment(m).passed)

    def test_bad_or_missing_evidence_fails_closed(self):
        for change in ('nan','empty_counts','missing_stop','bad_hash','wrong_seed'):
            m=metric()
            if change=='nan':m['horizontal_position']['rmse']=float('nan')
            elif change=='empty_counts':m['raw_counts']={}
            elif change=='missing_stop':m['speed']['2D']['phases']={}
            elif change=='bad_hash':m['gate_sha256']='wrong'
            else:m['noise']['seed']=42
            with self.subTest(change=change):self.assertFalse(assessment(m).passed)

    def test_gate_file_modification_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'gates.json';p.write_bytes(FROZEN.read_bytes()+b'\n')
            with self.assertRaises(ValueError):load_frozen(p)

    def test_rejected_entry_cannot_arm(self):
        with self.assertRaises(ValueError):
            SensorControlDryRun(provider(),Route([Point(0,0),Point(90,0)]),Controller(),
                                assessment(profile='N1'),FROZEN,SimulationClock(0.,0))


class ReadinessTests(unittest.TestCase):
    def test_initializing_then_ready_then_ready(self):
        h=harness();one=feed(h,1)
        self.assertEqual(one.decision.state,'INITIALIZING');self.assertIsNone(one.cruise_command)
        self.assertIsNone(one.decision.ego);self.assertEqual(one.protective_command.brake,1)
        for f in (2,3):
            r=feed(h,f);self.assertEqual(r.decision.state,'READY')
            self.assertGreater(r.cruise_command.throttle,0);self.assertFalse(r.applied)
            self.assertLess(r.cruise_command.steer,0);self.assertIsNone(r.protective_command)

    def assert_fault(self,kind):
        h=harness();feed(h,1);good=feed(h,2);g,i=measurements(3,.15,Point(.3,.1))
        if kind=='missing_gnss':g=None
        elif kind=='missing_imu':i=None
        elif kind=='missing_both':g=i=None
        elif kind=='duplicate':g,i=measurements(2,.1)
        elif kind=='out_of_order':g,i=measurements(1,.05)
        elif kind=='stale':g=replace(g,stamp=replace(g.stamp,timestamp_s=.001));i=replace(i,stamp=g.stamp)
        elif kind=='future_time':g=replace(g,stamp=replace(g.stamp,timestamp_s=1.));i=replace(i,stamp=g.stamp)
        elif kind=='future_frame':g,i=measurements(4,.15)
        elif kind=='pair_frame':i=replace(i,stamp=replace(i.stamp,frame=2))
        elif kind=='pair_time':i=replace(i,stamp=replace(i.stamp,timestamp_s=.14))
        elif kind=='nan':g=replace(g,altitude_m=float('nan'))
        elif kind=='inf':i=replace(i,compass_rad=float('inf'))
        elif kind=='source':g=replace(g,stamp=replace(g.stamp,source=Source.GROUND_TRUTH))
        elif kind=='type':g=object()
        elif kind=='coordinate':g=replace(g,longitude_deg=120.)
        with patch.object(h.controller,'step',wraps=h.controller.step) as step:
            invalid=h.step(g,i,SimulationClock(.15,3))
            self.assertEqual(invalid.decision.events,('INVALID','ABORT'),kind)
            self.assertIsNone(invalid.decision.ego);self.assertIsNone(invalid.cruise_command)
            self.assertEqual(invalid.protective_command.brake,1)
            # Fresh pairs cannot restart a failed TRIAL, even if provider can reinit.
            for f in (4,5,6):
                result=feed(h,f)
                self.assertEqual(result.decision.state,'ABORT');self.assertIsNone(result.decision.ego)
                self.assertIsNone(result.cruise_command)
            step.assert_not_called()
        self.assertEqual(good.decision.ego.stamp.frame,2)  # no relabeling mutation

    def test_missing_gnss(self):self.assert_fault('missing_gnss')
    def test_missing_imu(self):self.assert_fault('missing_imu')
    def test_consecutive_missing(self):self.assert_fault('missing_both')
    def test_duplicate(self):self.assert_fault('duplicate')
    def test_out_of_order(self):self.assert_fault('out_of_order')
    def test_stale(self):self.assert_fault('stale')
    def test_future_timestamp(self):self.assert_fault('future_time')
    def test_future_frame(self):self.assert_fault('future_frame')
    def test_pair_frame_mismatch(self):self.assert_fault('pair_frame')
    def test_pair_time_mismatch(self):self.assert_fault('pair_time')
    def test_nan(self):self.assert_fault('nan')
    def test_inf(self):self.assert_fault('inf')
    def test_wrong_source(self):self.assert_fault('source')
    def test_wrong_type(self):self.assert_fault('type')
    def test_coordinate_failure(self):self.assert_fault('coordinate')

    def test_initialization_timeout(self):
        gate=ReadinessGate(FROZEN,SimulationClock(0,0))
        for f in range(1,5):self.assertEqual(gate.accept(EgoEstimate('INITIALIZING',None),SimulationClock(f*.05,f)).state,'INITIALIZING')
        result=gate.accept(EgoEstimate('INITIALIZING',None),SimulationClock(.25,5))
        self.assertEqual(result.reason,'INITIALIZATION_TIMEOUT');self.assertEqual(result.state,'ABORT')

    def test_initial_missing_is_also_conservatively_aborted(self):
        r=harness().step(None,None,SimulationClock(.05,1))
        self.assertEqual(r.decision.state,'ABORT');self.assertIsNone(r.cruise_command)

    def test_clock_gap_aborts_without_control(self):
        h=harness();feed(h,1);feed(h,2)
        self.assertEqual(feed(h,4).decision.reason,'CONTROL_CLOCK_GAP_OR_REGRESSION')

    def test_bad_clock_brake_stamp_not_disguised(self):
        h=harness();feed(h,1);feed(h,2)
        r=h.step(None,None,SimulationClock(float('nan'),3))
        self.assertEqual(r.decision.state,'ABORT');self.assertFalse(r.protective_command.stamp.valid)

    def test_gate_checks_forged_state_and_provenance(self):
        for fault in ('gt','old','future','numeric','no_ego','no_origins','gt_origin'):
            p=provider();p.update(*measurements(),SimulationClock(.05,1))
            ready=p.update(*measurements(2,.1),SimulationClock(.1,2))
            gate=ReadinessGate(FROZEN,SimulationClock(0,0));gate.accept(EgoEstimate('INITIALIZING',None),SimulationClock(.05,1))
            ego=ready.ego
            if fault=='gt':ready=replace(ready,ego=replace(ego,stamp=replace(ego.stamp,source=Source.GROUND_TRUTH)))
            elif fault=='old':ready=replace(ready,ego=replace(ego,stamp=replace(ego.stamp,timestamp_s=.01)))
            elif fault=='future':ready=replace(ready,ego=replace(ego,stamp=replace(ego.stamp,timestamp_s=.11)))
            elif fault=='numeric':ready=replace(ready,ego=replace(ego,speed_mps=float('inf')))
            elif fault=='no_ego':ready=replace(ready,ego=None)
            elif fault=='no_origins':ready=replace(ready,origins=())
            elif fault=='gt_origin':ready=replace(ready,origins=(replace(ready.origins[0],stamp=replace(ready.origins[0].stamp,source=Source.GROUND_TRUTH)),)+ready.origins[1:])
            with self.subTest(fault=fault):self.assertEqual(gate.accept(ready,SimulationClock(.1,2)).state,'ABORT')

    def test_ready_without_initializing_is_rejected(self):
        p=provider();p.update(*measurements(0,0),SimulationClock(0,0))
        ready=p.update(*measurements(),SimulationClock(.05,1))
        self.assertEqual(ReadinessGate(FROZEN,SimulationClock(0,0)).accept(ready,SimulationClock(.05,1)).reason,'READY_BEFORE_INITIALIZATION')

    def test_abort_candidate_matches_existing_m1_stop_values(self):
        command=brake_candidate(SimulationClock(.1,2))
        self.assertEqual((command.steer,command.throttle,command.brake),(0.,0.,1.))

    def test_component_exception_latches_abort(self):
        for component in ('provider','controller'):
            h=harness();feed(h,1)
            obj=h.provider if component=='provider' else h.controller
            method='update' if component=='provider' else 'step'
            with patch.object(obj,method,side_effect=RuntimeError('injected offline fault')):
                r=feed(h,2)
            self.assertEqual(r.decision.state,'ABORT');self.assertIsNone(r.cruise_command)
            self.assertIn('RuntimeError',r.decision.reason)
            self.assertEqual(feed(h,3).decision.state,'ABORT')

    def test_continuous_missing_never_reuses_state(self):
        h=harness();feed(h,1);feed(h,2)
        for f in (3,4,5):
            r=h.step(None,None,SimulationClock(f*.05,f))
            self.assertEqual(r.decision.state,'ABORT');self.assertIsNone(r.decision.ego)
            self.assertIsNone(r.cruise_command)

    def test_trial_restart_requires_new_objects(self):
        h=harness();feed(h,1);feed(h,2);h.step(None,None,SimulationClock(.15,3))
        self.assertEqual(feed(h,4).decision.state,'ABORT')
        fresh=harness()
        self.assertEqual(feed(fresh,1).decision.state,'INITIALIZING')
        self.assertEqual(feed(fresh,2).decision.state,'READY')

    def test_gt_changes_do_not_change_candidates(self):
        results=[]
        for value in (0,1000):
            h=harness();truth=GroundTruthObserver();out=[]
            for f in (1,2,3):
                truth.record_truth(GroundTruthSample(Point(value,value),value,0,Stamp(Source.GROUND_TRUTH,f*.05,f,True)))
                out.append(feed(h,f))
            results.append(out)
        self.assertEqual(results[0],results[1])

    def test_small_yaw_perturbation_keeps_return_direction_finite(self):
        for yaw in (-.01,0.,.01):
            h=harness();feed(h,1,y=.5,yaw=yaw);r=feed(h,2,y=.5,yaw=yaw)
            self.assertLess(r.cruise_command.steer,0)
            self.assertTrue(all(math.isfinite(v) for v in (r.cruise_command.steer,r.cruise_command.throttle,r.cruise_command.brake)))

    def test_import_and_actuation_boundary(self):
        for name in ('localization.py','m2_readiness.py'):
            tree=ast.parse((ROOT/'src/autonomy'/name).read_text())
            for node in ast.walk(tree):
                if isinstance(node,ast.ImportFrom):self.assertNotIn(node.module,('ground_truth','adapters.m1_adapter','carla'))
                if isinstance(node,ast.Attribute):self.assertNotIn(node.attr,('apply_control','get_transform','get_velocity'))
        code="import autonomy.m2_readiness, sys; assert 'carla' not in sys.modules; assert 'rclpy' not in sys.modules"
        completed=subprocess.run([sys.executable,'-B','-c',"import sys;sys.path.insert(0,'src');"+code],cwd=ROOT,capture_output=True)
        self.assertEqual(completed.returncode,0,completed.stderr)
        self.assertNotIn('truth',inspect.signature(SensorControlDryRun.step).parameters)


if __name__=='__main__':unittest.main()

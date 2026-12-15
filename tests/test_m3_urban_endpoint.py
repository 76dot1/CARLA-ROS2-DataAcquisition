"""Explicit synthetic sensor/GT sequences, real control and inherited actuator seam.

These are offline contracts, not a vehicle dynamics or CARLA validation.
"""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest

from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.adapters.m1_session_adapter import WEATHER
from autonomy.adapters.m3_urban_ego import UrbanEgoAdapter
from autonomy.m3_urban_completion import EndpointCompletion, termination_mode
from autonomy.m3_urban_ego import route_from
from autonomy.sensor_contract import SimulationClock
from autonomy.types import EgoState, Point, Signal, Source, Stamp
from test_m3_urban_ego import ROOT, bindings, load, sample, small_doc
import run_m3_urban_ego as runner


def state(frame, x=9.75, speed=0., source=Source.SENSOR, y=0.):
    return EgoState(Point(x, y), speed, 0., Stamp(source, frame*.05, frame, True))


class CompletionTests(unittest.TestCase):
    def setUp(self):
        self.completion = EndpointCompletion(route_from(small_doc()), .5, 2)

    def observe(self, frame, *, sensor=None, truth=None, row_changes=None, margin=1.):
        sensor = sensor or state(frame)
        truth = truth or state(frame, source=Source.GROUND_TRUTH)
        row = dict(remaining_m=10-sensor.position.x_m, retired_signals=2, abort=None,
                   mode='ENDPOINT', binding=['endpoint'], target=dict(stop_required=True, speed_mps=0.),
                   command=dict(brake=1., throttle=0.), attempted=True, returned=True, cycle_completed=True)
        row.update(row_changes or {})
        return self.completion.observe(sensor, truth, SimulationClock(frame*.05, frame), row, margin, startup=False)

    def test_exact_speed_and_elapsed_time_boundaries(self):
        for frame in range(100, 120):
            result = self.observe(frame, sensor=state(frame, speed=.2), truth=state(frame, speed=.2, source=Source.GROUND_TRUTH))
            self.assertFalse(result['complete']) # 20 samples span .95 s, not 1 s.
        result = self.observe(120)
        self.assertTrue(result['complete'])
        self.assertEqual(result['hold']['samples'], 21)
        self.assertAlmostEqual(result['hold']['duration_s'], 1.)

    def test_either_speed_excess_breaks_hold(self):
        for source in ('sensor', 'truth'):
            with self.subTest(source=source):
                self.setUp()
                for frame in range(100, 119):self.observe(frame)
                kwargs = {source:state(119, speed=.20001, source=Source.SENSOR if source=='sensor' else Source.GROUND_TRUTH)}
                self.assertFalse(self.observe(119, **kwargs)['both_speeds_ok'])
                self.assertFalse(self.observe(120)['complete'])
                self.assertEqual(self.completion.hold.samples, 1)

    def test_position_requires_both_origins_and_planar_distance(self):
        for x, y in ((9.49, 0.), (10.51, 0.), (9.75, .5)):
            for source in ('sensor', 'truth'):
                with self.subTest(x=x, y=y, source=source):
                    self.setUp()
                    kwargs = {source:state(100, x=x, y=y, source=Source.SENSOR if source=='sensor' else Source.GROUND_TRUTH)}
                    self.assertFalse(self.observe(100, **kwargs)['position_ok'])
        self.setUp()
        self.assertTrue(self.observe(100, sensor=state(100, 9.5), truth=state(100, 10.5, source=Source.GROUND_TRUTH))['position_ok'])

    def test_signal_retirement_safety_stop_and_applied_command_required(self):
        for change in (dict(retired_signals=1), dict(mode='SAFETY_STOP'), dict(abort='STALE'),
                       dict(returned=False), dict(cycle_completed=False),
                       dict(target=dict(stop_required=False, speed_mps=.1)),
                       dict(command=dict(brake=0., throttle=.1))):
            self.setUp()
            for frame in range(100, 123):result=self.observe(frame, row_changes=change)
            self.assertFalse(result['complete'], change)

    def test_missing_frame_or_time_gap_cannot_count_as_hold(self):
        for gap in (2, 20):
            self.setUp()
            for frame in range(100, 119):self.observe(frame)
            self.assertFalse(self.observe(118+gap)['complete'])
            self.assertEqual(self.completion.hold.samples, 1)
        self.setUp();self.observe(100)
        with self.assertRaises(ValueError):self.observe(100)

    def test_invalid_evaluation_is_not_success(self):
        for truth in (state(100, source=Source.SENSOR), state(99, source=Source.GROUND_TRUTH),
                      state(100, speed=float('nan'), source=Source.GROUND_TRUTH)):
            self.setUp()
            with self.assertRaisesRegex(ValueError, 'INVALID_GT'):self.observe(100, truth=truth)
        for margin in (-.01, float('nan')):
            self.setUp()
            with self.assertRaisesRegex(ValueError, 'INVALID_CORRIDOR'):self.observe(100, margin=margin)

    def test_configuration_keeps_base_and_rejects_weak_or_unknown_policy(self):
        base=load('config/m3_urban_ego_only.json');endpoint=load('config/m3_urban_ego_endpoint.json')
        self.assertEqual(termination_mode(base), 'b_stop')
        self.assertEqual(termination_mode(endpoint), 'endpoint')
        self.assertEqual({k:v for k,v in endpoint.items() if k not in ('termination_mode','endpoint_position_tolerance_m')},base)
        for change in (dict(termination_mode='typo'),dict(termination_mode=None),dict(endpoint_position_tolerance_m=1.),
                       dict(endpoint_position_tolerance_m=True),dict(stop_speed_mps=.3),dict(stop_hold_s=.5),
                       dict(stop_hold_s=True),dict(max_ticks=0),dict(max_ticks=2401),dict(startup_control_ticks=5)):
            with self.subTest(change=change),self.assertRaises(ValueError):termination_mode(dict(endpoint, **change))


class EndpointRunnerTests(unittest.TestCase):
    def run_case(self, case='normal', *, endpoint=True, ticks=95, fail_command=None,
                 close_error=False, cleanup_ok=True, collision=False, observer_error=False,
                 restoration_ok=True):
        class Actor:
            def __init__(self):self.commands=[]
            def apply_control(self, command):
                if fail_command is not None and len(self.commands)==fail_command:
                    raise RuntimeError('INJECTED_COMMAND_FAILURE')
                self.commands.append(command)

        class Adapter(UrbanEgoAdapter):
            instance=None
            def __init__(self, folder, document, reference, policy):
                Adapter.instance=self;self._vehicle=Actor();self._carla=NS(VehicleControl=lambda **kw:NS(**kw))
                self.frame=100;self.samples={};self.bindings=bindings();self.front_bumper=.4
                self.callback_counts={};self.worker_error=None;self.tick_requests=[];self.body_checks=[]
                self.first_writer=NS(ledger=[]);self.lifecycle=[]
                self._snapshot=NS(frame=100,timestamp=NS(elapsed_seconds=5.))
            def connect(self):pass
            def register_static_target(self):return dict(bindings=self.bindings)
            def prepare(self, config):return dict(wheelbase_m=2.85,max_steer_rad=.7)
            def clock(self):return SimulationClock(self.frame*.05,self.frame)
            def control_sensor_step(self):
                self.frame+=1;n=self.frame-101
                if case=='interrupt' and n==70:raise KeyboardInterrupt('INJECTED_USER_INTERRUPT')
                x=0. if n<28 else 1.8 if n==28 else 2.4 if n==29 else 3.6 if n<=58 else {59:4.2,60:5.,61:5.7,62:6.5,63:7.3,64:8.1,65:8.9}.get(n,9.75)
                color=Signal.RED if n<26 else Signal.GREEN
                bcolor=Signal.RED if n<=55 else Signal.UNKNOWN if n==56 else Signal.GREEN
                if case in ('red_forever','unknown_forever') and n>=30:
                    x=3.6;bcolor=Signal.RED if case=='red_forever' else Signal.UNKNOWN
                if case=='far_stop' and n>=66:x=8.9
                if case=='red_cross' and n==61:bcolor=Signal.RED
                speed=.21 if case=='sensor_fast' and n>=66 else 0.
                self.ego=state(self.frame,x,speed)
                self._snapshot=NS(frame=self.frame,timestamp=NS(elapsed_seconds=self.frame*.05))
                self.samples={'467':sample(self.frame,color),'461':sample(self.frame,bcolor,'461')}
                if n==56:
                    if case=='missing':self.samples.pop('461')
                    if case=='stale':self.samples['461']=sample(self.frame-6,Signal.GREEN,'461')
                    if case=='future':self.samples['461']=sample(self.frame+1,Signal.GREEN,'461')
                    if case=='identity':self.samples['461']=sample(self.frame,Signal.GREEN,'467')
                return self.clock(),self.ego
            def evaluation_ego(self):
                n=self.frame-101
                speed=.21 if case=='gt_fast' and n>=66 else 0.
                x=9.49 if case=='gt_far' and n>=66 else self.ego.position.x_m
                return state(self.frame,x,speed,Source.GROUND_TRUTH)
            def lane_margin(self):return -.01 if case=='corridor' and self.frame>=167 else 1.
            def emergency_brake(self):
                self.lifecycle.append('brake');return super().emergency_brake()
            def close(self):
                self.lifecycle.append('close')
                if close_error:raise RuntimeError('INJECTED_CLEANUP_FAILURE')
                return dict(ok=cleanup_ok,collisions=[{'event':'synthetic'}] if collision else [])
            def finish_observer(self):
                self.lifecycle.append('observer')
                if observer_error:raise RuntimeError('INJECTED_OBSERVER_FAILURE')

        class Observer:
            calls=0
            def snapshot(self, host, *, prepare_town02=False):
                Observer.calls+=1
                return dict(client_version='0.9.16',server_version='0.9.16',map='Town02',
                    actors={'vehicle.*':[],'walker.*':[],'sensor.*':[]},
                    settings=dict(synchronous_mode=False,no_rendering_mode=False,
                                  fixed_delta_seconds=.05 if not restoration_ok and Observer.calls>1 else None),
                    weather={k:0 for k in WEATHER},view=dict(location=dict(x=0,y=0,z=0),rotation=dict(pitch=0,yaw=0,roll=0)))

        with tempfile.TemporaryDirectory() as td:
            p=Path(td);doc=p/'route.json';doc.write_text(json.dumps(small_doc()))
            plan=load('config/m3_urban_ego_endpoint.json' if endpoint else 'config/m3_urban_ego_only.json')
            plan.update(route_file=str(doc),signal_reference=str(ROOT/plan['signal_reference']),policy_file=str(ROOT/plan['policy_file']),max_ticks=ticks)
            cfg=p/'cfg.json';cfg.write_text(json.dumps(plan));out=p/'out'
            result=runner.execute(out,cfg,adapter_factory=Adapter,observer_factory=Observer,display=None)
            rows=[json.loads(x) for x in (out/'control.jsonl').read_text().splitlines()]
            self.assertEqual(json.loads(json.dumps(result,allow_nan=False)),json.loads((out/'result.json').read_text()))
            self.assertEqual(plan,json.loads((out/'scenario.json').read_text()))
        self.assertEqual(Adapter.instance.lifecycle,['brake','close','observer'])
        self.assertIs(Adapter.instance.apply_control.__func__,CarlaAdapter.apply_control)
        return result,rows,Adapter.instance

    def test_default_b_stop_still_ends_at_red(self):
        result,rows,_=self.run_case(endpoint=False)
        self.assertEqual(result['status'],'PASS_PENDING_SERVER_EXIT')
        self.assertEqual(result['termination_mode'],'b_stop')
        self.assertFalse(result['endpoint_stop']);self.assertEqual(rows[-1]['mode'],'STOP_SIGNAL')
        self.assertEqual(result['retired_signals'],1)
        self.assertTrue(all('endpoint_evaluation' not in row for row in rows))

    def test_red_wait_green_two_then_endpoint_and_real_apply(self):
        result,rows,a=self.run_case()
        self.assertEqual(result['status'],'PASS_PENDING_SERVER_EXIT')
        self.assertEqual(result['b_red_stop'],'OBSERVED_NORMAL_STOP_SIGNAL')
        self.assertTrue(result['endpoint_stop']);self.assertEqual(result['retired_signals'],2)
        self.assertEqual(result['termination_reason'],'ENDPOINT_STOP_COMPLETED')
        self.assertTrue(result['endpoint_evaluation']['complete'])
        self.assertGreaterEqual(result['endpoint_evaluation']['hold']['duration_s'],1.)
        b=[r for r in rows if r['signal_id']=='461']
        self.assertTrue(any(r['raw_rgb_color']=='red' and r['mode']=='STOP_SIGNAL' for r in b))
        green=[r for r in b if r['raw_rgb_color']=='green']
        self.assertEqual(green[0]['green_count'],1);self.assertEqual(green[0]['mode'],'SAFETY_STOP')
        self.assertEqual(green[1]['green_count'],2);self.assertGreater(green[1]['target']['speed_mps'],0.)
        for row,command in zip(rows,a._vehicle.commands):
            self.assertTrue(row['cycle_completed']);self.assertEqual(command.steer,-row['command']['steer'])
            self.assertEqual(command.throttle,row['command']['throttle']);self.assertEqual(command.brake,row['command']['brake'])
        self.assertEqual(result['command_attempts'],result['command_returns'])
        self.assertEqual(result['completed_cycles'],len(rows))

    def test_forever_red_is_timeout_not_endpoint_success(self):
        result,_,_=self.run_case('red_forever')
        self.assertEqual(result['status'],'FAIL');self.assertFalse(result['endpoint_stop'])
        self.assertEqual(result['b_red_stop'],'OBSERVED_NORMAL_STOP_SIGNAL')
        self.assertEqual(result['termination_reason'],'ENDPOINT_TIMEOUT_WAITING_FOR_B_PASSAGE')

    def test_timeout_before_b_acquisition_is_distinct(self):
        result,_,_=self.run_case(ticks=10)
        self.assertEqual(result['status'],'FAIL')
        self.assertEqual(result['termination_reason'],'ENDPOINT_TIMEOUT_BEFORE_B_ACQUISITION')

    def test_unknown_is_safe_stop_not_abort_or_success(self):
        result,rows,_=self.run_case('unknown_forever')
        self.assertEqual(result['status'],'FAIL');self.assertEqual(rows[-1]['mode'],'SAFETY_STOP')
        self.assertIsNone(rows[-1]['abort']);self.assertEqual(rows[-1]['command']['brake'],1.)

    def test_missing_stale_future_and_identity_preserve_abort(self):
        for case in ('missing','stale','future','identity'):
            with self.subTest(case=case):
                result,rows,_=self.run_case(case)
                self.assertEqual(result['status'],'FAIL');self.assertEqual(rows[-1]['mode'],'ABORT')
                self.assertEqual(rows[-1]['command']['brake'],1.)
                self.assertIn('MISSING_OR_STALE_RELEVANT_SIGNAL',result['errors'][0])

    def test_red_boundary_crossing_is_not_retirement_success(self):
        result,rows,_=self.run_case('red_cross')
        self.assertEqual(result['status'],'FAIL');self.assertFalse(result['endpoint_stop'])
        self.assertIn('without fresh GREEN2',result['errors'][0]);self.assertEqual(rows[-1]['mode'],'ABORT')

    def test_position_speed_and_hold_timeout_reasons(self):
        for case,reason in (('far_stop','OUTSIDE_POSITION_TOLERANCE'),('gt_far','OUTSIDE_POSITION_TOLERANCE'),
                            ('sensor_fast','STOP_HOLD_NOT_MET'),('gt_fast','STOP_HOLD_NOT_MET')):
            with self.subTest(case=case):
                result,_,_=self.run_case(case)
                self.assertEqual(result['status'],'FAIL');self.assertFalse(result['endpoint_stop'])
                self.assertEqual(result['termination_reason'],'ENDPOINT_TIMEOUT_'+reason)
        result,_,_=self.run_case(ticks=85)
        self.assertEqual(result['termination_reason'],'ENDPOINT_TIMEOUT_STOP_HOLD_NOT_MET')

    def test_gt_evaluation_cannot_change_control_commands(self):
        _,rows,_=self.run_case();result,other,_=self.run_case('gt_far')
        self.assertEqual(result['status'],'FAIL')
        for a,b in zip(rows,other):
            self.assertEqual(a['command'],b['command']);self.assertEqual(a['target'],b['target'])

    def test_corridor_aborts_and_attempts_cleanup(self):
        result,_,_=self.run_case('corridor')
        self.assertEqual(result['status'],'FAIL');self.assertIn('URBAN_WHOLE_BODY_CORRIDOR_ABORT',result['errors'][0])

    def test_primary_command_error_and_secondary_cleanup_errors_preserved(self):
        result,rows,_=self.run_case(fail_command=70,close_error=True,observer_error=True)
        self.assertEqual(result['status'],'FAIL');self.assertFalse(result['endpoint_stop'])
        self.assertIn('INJECTED_COMMAND_FAILURE',result['errors'][0])
        self.assertTrue(any('INJECTED_CLEANUP_FAILURE' in s for s in result['secondary_errors']))
        self.assertTrue(any('INJECTED_OBSERVER_FAILURE' in s for s in result['secondary_errors']))
        self.assertFalse(rows[-1]['returned']);self.assertFalse(rows[-1]['cycle_completed'])

    def test_completed_stop_does_not_bypass_cleanup_or_collision(self):
        for kwargs in (dict(cleanup_ok=False),dict(collision=True),dict(close_error=True),dict(observer_error=True),dict(restoration_ok=False)):
            with self.subTest(kwargs=kwargs):
                result,_,_=self.run_case(**kwargs)
                self.assertTrue(result['endpoint_stop']);self.assertEqual(result['status'],'FAIL')
                self.assertEqual(result['termination_reason'],'ENDPOINT_STOP_COMPLETED_LIFECYCLE_FAILED')

    def test_interruption_keeps_cause_and_attempts_all_cleanup(self):
        result,_,_=self.run_case('interrupt')
        self.assertEqual(result['status'],'FAIL');self.assertFalse(result['endpoint_stop'])
        self.assertIn('INJECTED_USER_INTERRUPT',result['errors'][0])
        self.assertEqual(result['termination_reason'],'EXCEPTION_OR_ABORT')

    def test_unknown_config_fails_before_external_snapshot(self):
        class Observer:
            def snapshot(self,*a,**kw):raise AssertionError('MUST_NOT_QUERY_WORLD')
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);plan=load('config/m3_urban_ego_endpoint.json');plan['termination_mode']='typo'
            cfg=p/'cfg.json';cfg.write_text(json.dumps(plan))
            result=runner.execute(p/'out',cfg,observer_factory=Observer)
            self.assertEqual(result['status'],'FAIL')
            self.assertIn('INVALID_URBAN_TERMINATION_MODE',result['errors'][0])
            self.assertNotIn('MUST_NOT_QUERY_WORLD',result['errors'][0])

    def test_existing_output_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);sentinel=p/'result.json';sentinel.write_text('historical result')
            with self.assertRaises(FileExistsError):runner.execute(p)
            self.assertEqual(sentinel.read_text(),'historical result')


if __name__=='__main__':unittest.main()

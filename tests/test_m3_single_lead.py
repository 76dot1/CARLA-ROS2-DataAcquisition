"""Pure/mock B3B4; no simulator, ML imports, model weights or network."""
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch, MagicMock

from autonomy.m3_single_lead import (validate_environment,unexpected_actors,ObservationWindow,
    DetectorBridge,project_bbox,iou,evaluate_detection,json_line)
from autonomy.m3_detector_scheduler import DetectorScheduler,SchedulingPolicy
from autonomy.m3_detector_run import drive_shadow
from autonomy.m2_readiness import brake_candidate
from autonomy.sensor_contract import SimulationClock
from autonomy.types import EgoState,Point,Source,Stamp
from test_m3_shadow_collector import configs,rgb,radar
from test_m3_detector_scheduler import Backend,CANDIDATE,clock


IDENTITY=((1,0,0,0),(0,1,0,0),(0,0,1,0),(0,0,0,1))


def box(x0=10,x1=12,y0=-1,y1=1,z0=-1,z1=1):
    return [(x0 if i&1==0 else x1,y0 if i&2==0 else y1,z0 if i&4==0 else z1) for i in range(8)]


class GeometryTests(unittest.TestCase):
    def project(self,vertices):return project_bbox(vertices,IDENTITY,100,100,90)

    def test_visible_center(self):
        r=self.project(box());self.assertEqual('VISIBLE',r['visibility'])
        for actual,expected in zip(r['bbox'],(45,45,55,55)):self.assertAlmostEqual(expected,actual)

    def test_behind(self):self.assertEqual('NOT_VISIBLE',self.project(box(-12,-10))['visibility'])
    def test_near_plane(self):self.assertEqual('PARTIALLY_VISIBLE',self.project(box(-1,1))['visibility'])
    def test_partial_horizontal(self):self.assertEqual('PARTIALLY_VISIBLE',self.project(box(y0=8,y1=20))['visibility'])
    def test_outside(self):self.assertEqual('NOT_VISIBLE',self.project(box(y0=30,y1=40))['visibility'])
    def test_ue_y_is_image_right(self):self.assertGreater(self.project(box(y0=1,y1=2))['bbox'][0],50)
    def test_ue_z_is_image_up(self):self.assertLess(self.project(box(z0=1,z1=2))['bbox'][3],50)
    def test_world_transform(self):
        matrix=((1,0,0,-100),(0,1,0,0),(0,0,1,0),(0,0,0,1))
        self.assertEqual(self.project(box()),project_bbox(box(110,112),matrix,100,100,90))
    def test_bad_vertices(self):
        with self.assertRaises(ValueError):self.project([(float('nan'),0,0)]*8)
    def test_invalid_matrix(self):
        with self.assertRaises(ValueError):project_bbox(box(),[],100,100,90)
    def test_iou_identical(self):self.assertEqual(1,iou((0,0,2,2),(0,0,2,2)))
    def test_iou_disjoint(self):self.assertEqual(0,iou((0,0,1,1),(1,1,2,2)))
    def test_iou_overlap(self):self.assertAlmostEqual(1/7,iou((0,0,2,2),(1,1,3,3)))
    def test_iou_invalid(self):
        with self.assertRaises(ValueError):iou((1,0,0,1),(0,0,2,2))


class BoundaryTests(unittest.TestCase):
    def test_environment_exact(self):
        v=dict(python='3.10.12',carla='0.9.16',torch='2.10.0+cu128',torchvision='0.25.0+cu128',rfdetr='1.10.1')
        self.assertTrue(validate_environment(v,True)['passed'])
        self.assertFalse(validate_environment(v,False)['passed'])
        self.assertFalse(validate_environment(v|{'carla':'0.9.15'},True)['passed'])
    def test_exact_allowlist(self):self.assertEqual(([7],[9]),unexpected_actors([5,7],[9],5))
    def test_no_allowlist_widening(self):self.assertEqual(([6],[]),unexpected_actors([6],[],5))
    def test_no_missing_lead_identity(self):
        with self.assertRaises(ValueError):unexpected_actors([],[],None)
    def test_window_not_whole_session(self):
        w=ObservationWindow(clock(1000));self.assertFalse(w.ended(clock(1159)));self.assertTrue(w.ended(clock(1160)))
    def test_window_preserves_boundary(self):
        w=ObservationWindow(clock(1000))
        self.assertFalse(w.admits(rgb(1000).stamp));self.assertTrue(w.admits(rgb(1159).stamp));self.assertFalse(w.admits(rgb(1160).stamp))
    def test_overlay_timeline_fixed(self):self.assertEqual((1002,1042,1082,1122,1158),ObservationWindow(clock(1000)).overlay_frames)
    def test_json_serialization(self):self.assertEqual({'box':[1,2,3,4],'status':'SUCCESS'},json.loads(json_line(dict(box=(1,2,3,4),status='SUCCESS'))))
    def test_json_invalid_numeric(self):
        with self.assertRaises(ValueError):json_line(dict(bad=float('nan')))


class BridgeTests(unittest.TestCase):
    def make(self,backend=None):
        b=backend or Backend()
        scheduler=DetectorScheduler(configs()[0],b,CANDIDATE,SchedulingPolicy(2,.05,1024,128,128))
        self.addCleanup(lambda:(b.release.set(),scheduler.finish(3)))
        bridge=DetectorBridge();bridge.publish_clock(clock(10));bridge.consume(rgb(10))
        scheduler.start_warmup(bridge.latest,clock=clock(10),iterations=10)
        self.assertTrue(scheduler.wait_warmed(3))
        return bridge,scheduler,b
    def test_warmup_excluded(self):
        bridge,s,b=self.make();self.assertEqual(10,s.summary()['warmup_completed'])
        self.assertEqual(0,s.summary()['counts']['processed']);self.assertEqual((),s.results())
    def test_same_actual_anchor_timestamp(self):
        bridge,s,b=self.make();start=SimulationClock(50.000000745,1000)
        bridge.start(s,start);self.assertEqual(start.timestamp_s,s.summary()['anchor']['timestamp_s'])
    def test_validated_rgb_bridge(self):
        bridge,s,b=self.make();bridge.start(s,clock(100));bridge.publish_clock(clock(102))
        self.assertEqual('QUEUED',bridge.consume(rgb(102)).status);self.assertTrue(s.wait_idle(3))
        self.assertEqual(1,len(s.results()));self.assertEqual({102},set(bridge.overlays))
    def test_radar_never_in_detector(self):
        bridge,s,b=self.make();bridge.start(s,clock(100));self.assertIsNone(bridge.consume(radar(102)))
        self.assertEqual(0,s.summary()['counts']['camera_frames'])
    def test_before_window_excluded(self):
        bridge,s,b=self.make();bridge.start(s,clock(100));self.assertIsNone(bridge.consume(rgb(99)))
    def test_no_scheduling_after_end(self):
        bridge,s,b=self.make();bridge.start(s,clock(100));bridge.stop();bridge.publish_clock(clock(102))
        self.assertIsNone(bridge.consume(rgb(102)));self.assertEqual(0,s.summary()['counts']['scheduled'])
    def test_nonblocking_stop_with_active_inference(self):
        bridge,s,b=self.make(Backend(block_frame=102));bridge.start(s,clock(100));bridge.publish_clock(clock(102))
        bridge.consume(rgb(102));self.assertTrue(b.started.wait(3));bridge.stop()
        self.assertTrue(s.summary()['worker_alive']);b.release.set()
        self.assertEqual('DETECTOR_FINISHED',s.finish(3)['phase'])
    def test_no_second_window(self):
        bridge,s,b=self.make();bridge.start(s,clock(100))
        with self.assertRaises(RuntimeError):bridge.start(s,clock(200))
    def test_same_frame_evaluation(self):
        bridge,s,b=self.make();bridge.start(s,clock(100));bridge.publish_clock(clock(102));bridge.consume(rgb(102));s.wait_idle(3)
        gt=dict(frame=102,timestamp_s=5.1,visibility='VISIBLE',bbox=(0,0,1,1))
        # Timestamp is copied from actual origin, not decimal rounding.
        gt['timestamp_s']=s.results()[0].detection.origin.stamp.timestamp_s
        self.assertFalse(evaluate_detection(s.results()[0],gt)['positive_observed'])
        with self.assertRaises(ValueError):evaluate_detection(s.results()[0],gt|{'frame':101})


class FakeAdapter:
    def __init__(self):
        self.frame=0;self.commands=[];self.braked=0;self.stopped=0;self.provider=None
        self.scheduler=NS(summary=lambda:dict(failure=None,failed_frames_total=0))
    def clock(self):return clock(self.frame)
    def prepare(self,*args):return dict(map='Town02',collision_listening=True,wheelbase_m=2.8,max_steer_rad=.6)
    def load_and_warm(self,*args):pass
    def advance_sensors(self):self.frame+=1;return self.clock(),None,None,dict(collector_violation=False)
    def start_observation(self,c):self.window=ObservationWindow(c);return self.window
    def stop_observation(self):self.stopped+=1
    def apply_control(self,c):self.commands.append(c)
    def emergency_brake(self):self.braked+=1
    def evaluation_snapshot(self):
        speed=0. if self.frame>=162 else 4.
        return EgoState(Point(10,0,0),speed,0,Stamp(Source.GROUND_TRUTH,self.frame*.05,self.frame,True)),2.,dict(other_vehicles=[],walkers=[],relevant_signal=False)
    def events(self):return []
    def gpu_sample(self,*args):pass


class FakeControl:
    hint=0
    fail_frame=None
    def __init__(self,*args):pass
    def step(self,g,i,c):
        ego=EgoState(Point(10,0,0),0 if c.frame>=162 else 4,0,Stamp(Source.DERIVED,c.timestamp_s,c.frame,True))
        from autonomy.m2_readiness import ReadinessDecision
        state='INITIALIZING' if c.frame==1 else 'ABORT' if c.frame==self.fail_frame else 'READY'
        d=ReadinessDecision(state,(state,),'fixture',ego if state=='READY' else None)
        return NS(decision=d,cruise_command=brake_candidate(c),protective_command=None)


class RunnerTests(unittest.TestCase):
    def run_fake(self,adapter=None,control=FakeControl):
        adapter=adapter or FakeAdapter()
        config=dict(route=[dict(x_m=0,y_m=0,z_m=0),dict(x_m=90,y_m=0,z_m=0)])
        with TemporaryDirectory() as tmp,patch('autonomy.m3_detector_run.SensorControlDryRun',control):
            r,rows=drive_shadow(adapter,config,Path(tmp)/'run',None,None,None,sleep=lambda _:None)
            if r['errors']:self.fail(str(r['errors']))
            return r,rows,adapter
    def test_intentional_stop_not_route_completion(self):
        r,rows,a=self.run_fake();self.assertEqual('COMPLETED_WINDOW',r['status'])
        self.assertEqual(8.,r['observation_duration_s']);self.assertEqual('PASS',r['gt_stop']['status'])
        self.assertGreater(rows[-1]['evaluation']['remaining_m'],70)
    def test_sensor_commands_before_gt(self):
        r,rows,a=self.run_fake();self.assertTrue(all(row['control']['input_origin']=='SENSOR' for row in rows[1:]))
    def test_end_applies_brake(self):
        r,rows,a=self.run_fake()
        self.assertTrue(all((row['control']['command']['throttle'],row['control']['command']['brake'])==(0,1) for row in rows if row['phase']=='STOPPING'))
    def test_abort_stops_without_retry(self):
        class AbortControl(FakeControl):fail_frame=30
        r,rows,a=self.run_fake(control=AbortControl);self.assertEqual('ABORTED',r['status']);self.assertEqual(30,len(rows));self.assertGreater(a.braked,0)
    def test_failure_still_brakes_and_stops_scenario(self):
        a=FakeAdapter();a.prepare=lambda *args:(_ for _ in ()).throw(RuntimeError('prepare fixture'))
        with TemporaryDirectory() as tmp:
            r,rows=drive_shadow(a,dict(route=[dict(x_m=0,y_m=0,z_m=0),dict(x_m=90,y_m=0,z_m=0)]),Path(tmp)/'run',None,None,None)
        self.assertEqual('FAIL',r['status']);self.assertGreater(a.braked,0);self.assertGreater(a.stopped,0)


class AdapterLifecycleTests(unittest.TestCase):
    def make(self,tmp):
        from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
        a=M3DetectorAdapter.__new__(M3DetectorAdapter)
        a.stop_observation=MagicMock();a.scheduler=MagicMock()
        a.scheduler.finish.return_value=dict(failure=None,worker_alive=False)
        a.front_folder=Path(tmp)/'front';a.front_folder.mkdir()
        a._vehicle=None
        a.lead_collision=MagicMock();a.lead_collision.id=8;a.lead_collision.destroy.return_value=True
        a._sensors=[a.lead_collision];a.lead=MagicMock();a.lead.id=7;a.lead.destroy.return_value=True
        a.lead_id=7;a._world=MagicMock();a._world.get_actor.return_value=None
        a._world.get_actors.return_value.filter.return_value=[]
        return a
    def test_owned_child_removed_before_parent_and_base_close(self):
        with TemporaryDirectory() as tmp,patch('autonomy.adapters.m3_detector_adapter.M3FrontAdapter.close',return_value={'ok':True}) as base:
            a=self.make(tmp);child=a.lead_collision;lead=a.lead
            report=a.close();self.assertTrue(report['ok']);self.assertEqual([],a._sensors)
            child.stop.assert_called_once();child.destroy.assert_called_once();lead.destroy.assert_called_once();base.assert_called_once()
    def test_detector_failure_does_not_skip_actor_cleanup(self):
        with TemporaryDirectory() as tmp,patch('autonomy.adapters.m3_detector_adapter.M3FrontAdapter.close',return_value={'ok':True}) as base:
            a=self.make(tmp);a.scheduler.finish.side_effect=RuntimeError('drain');lead=a.lead
            report=a.close();self.assertFalse(report['ok']);lead.destroy.assert_called_once();base.assert_called_once()
    def test_retained_lead_fails_cleanup(self):
        with TemporaryDirectory() as tmp,patch('autonomy.adapters.m3_detector_adapter.M3FrontAdapter.close',return_value={'ok':True}):
            a=self.make(tmp)
            a._world.get_actors.return_value.filter.side_effect=lambda kind:[NS(id=7)] if kind=='vehicle.*' else []
            self.assertFalse(a.close()['ok'])


if __name__=='__main__':unittest.main()

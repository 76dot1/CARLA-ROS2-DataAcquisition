"""Synthetic sensor output at saved 13918/13919 progress; real drain/control seam."""
import json, tempfile, unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from autonomy.adapters.m3_urban_ego import UrbanEgoAdapter
from autonomy.m3_urban_ego import UrbanEgoControl,cache_signal
from autonomy.m3_signal_control import SignalSample
from autonomy.controller import Controller
from autonomy.types import Point,EgoState,Stamp,Source,Signal,TrafficSignalObservation
from autonomy.sensor_contract import SimulationClock

class BoundaryTests(unittest.TestCase):
    def test_preobserve_saved_activation_boundary(self):
        doc=dict(route=[dict(x_m=i,y_m=0,z_m=0,yaw_rad=0,lane_width_m=4) for i in range(111)],analysis=dict(junction_route_s=[65.5,83.13999189207843]))
        bound=[dict(identity='467',actor_id=33,activate_s=0.,stop_s=52.318105,target={}),dict(identity='461',actor_id=44,activate_s=83.13999189207843,stop_s=104.266655,target={})]
        stamp=Stamp(Source.SENSOR,43.49766769632697,13918,True)
        ego=EgoState(Point(83.13783313414754,0),2.72,0.,stamp)
        sample=SignalSample(TrafficSignalObservation(True,Signal.YELLOW,21.128822,stamp),stamp,(1,1,2,2),{},1.,None)
        with tempfile.TemporaryDirectory() as td:
            a=UrbanEgoAdapter(Path(td),doc,[],{});a.bindings=bound;a.active_index=1;a.front_bumper=0
            a.frames[13918]=dict(timestamp_s=stamp.timestamp_s,ego=ego)
            a.pending_rgb.put_nowait(NS(stamp=stamp));a.observation_start=None
            with patch('autonomy.adapters.m3_urban_ego.signal_sample',return_value=sample):a.drain_observer()
            c=UrbanEgoControl(doc,bound,Controller(),0);c.manager.index=1;c.hint=80;c.front_hint=80
            _,before=c.step(ego,a.samples,SimulationClock(stamp.timestamp_s,13918))
            now=Stamp(Source.SENSOR,43.54766769707203,13919,True)
            ego2=EgoState(Point(83.27836474863055,0),2.72,0,now)
            _,after=c.step(ego2,a.samples,SimulationClock(now.timestamp_s,13919))
            a.finish_observer()
            self.assertFalse(before['signal']['relevant']);self.assertIsNone(before['caps']['signal'])
            self.assertIsNone(after['abort'],json.dumps(after))
            self.assertIn('signal_stop_limit',after['target']['reasons'])
            self.assertGreater(after['caps']['signal'],0)
            self.assertEqual(after['signal']['stamp']['frame'],13918)
            self.assertAlmostEqual(after['signal_age_s'],.05)
            self.assertEqual(after['cache_target_identity'],'461')
            self.assertEqual(after['cache_actor_id'],44)
            self.assertLessEqual(after['produced_monotonic'],after['cache_inserted_monotonic'])
            self.assertLessEqual(after['cache_inserted_monotonic'],after['control_consume_monotonic'])
            self.assertEqual(json.loads(json.dumps(after,allow_nan=False))['signal']['stamp']['frame'],13918)
            later=replace(ego2,position=Point(100,0))
            c.hint=98;c.front_hint=98
            _,near=c.step(later,a.samples,SimulationClock(now.timestamp_s,13919))
            self.assertEqual(near['mode'],'STOP_SIGNAL')

    def control(self):
        from test_m3_urban_ego import small_doc,bindings
        c=UrbanEgoControl(small_doc(),bindings(),Controller(),.4);c.manager.index=1
        return c

    def step(self,c,samples,x=3.):
        stamp=Stamp(Source.SENSOR,5.,100,True)
        return c.step(EgoState(Point(x,0),0.,0.,stamp),samples,SimulationClock(5.,100))[1]

    def test_reject_missing_identity_source_pose_roi_and_future(self):
        from test_m3_urban_ego import sample
        good=sample(99,Signal.YELLOW,'461')
        cases={'missing':{},'A_only':{'467':sample(99)},
            'static':{'461':replace(good,target_identity='467')},
            'actor':{'461':replace(good,actor_id=33)},
            'stale':{'461':sample(94,Signal.YELLOW,'461')},
            'future':{'461':sample(101,Signal.YELLOW,'461')},
            'roi':{'461':replace(good,roi=None,error='OUT_OF_VIEW_ROI')},
            'pose':{'461':replace(good,pose_stamp=replace(good.pose_stamp,frame=98))},
            'GT_source':{'461':replace(good,observation=replace(good.observation,stamp=replace(good.observation.stamp,source=Source.GROUND_TRUTH)))}}
        for name,inputs in cases.items():
            with self.subTest(name=name):
                r=self.step(self.control(),inputs)
                self.assertEqual(r['mode'],'ABORT');self.assertEqual(r['command']['brake'],1.)

    def test_unknown_green_confirmation_and_inclusive_boundary(self):
        from test_m3_urban_ego import sample
        r=self.step(self.control(),{'461':sample(99,Signal.UNKNOWN,'461')})
        self.assertEqual(r['mode'],'SAFETY_STOP');self.assertIsNone(r['abort'])
        c=self.control()
        r=self.step(c,{'461':sample(99,Signal.GREEN,'461')})
        self.assertEqual(r['green_count'],1);self.assertEqual(r['mode'],'SAFETY_STOP')
        r=self.step(c,{'461':sample(99,Signal.GREEN,'461')});self.assertEqual(r['green_count'],1)
        r=self.step(c,{'461':sample(100,Signal.GREEN,'461')});self.assertEqual(r['green_count'],2)
        self.assertIsNone(self.step(self.control(),{'461':sample(95,Signal.RED,'461')})['abort'])

    def test_preobserved_color_has_no_control_effect(self):
        from test_m3_urban_ego import sample
        results=[]
        for color in (Signal.RED,Signal.YELLOW,Signal.GREEN,Signal.UNKNOWN):
            r=self.step(self.control(),{'461':sample(99,color,'461')},x=2.4)
            self.assertFalse(r['signal']['relevant']);self.assertEqual(r['green_count'],0)
            results.append((r['command'],r['target'],r['caps']))
        self.assertTrue(all(r==results[0] for r in results))

    def test_pose_missing_records_invalid_instead_of_old_sample(self):
        from test_m3_urban_ego import load
        from autonomy.m3_urban_ego import bind_geometry
        from autonomy.m3_raw import FrontRgbPacket
        doc=load('config/m3_urban_town02_candidate.json');ref=load('config/m3_urban_signal_reference.json')['signals']
        with tempfile.TemporaryDirectory() as td:
            a=UrbanEgoAdapter(Path(td),doc,ref,load('config/m3_signal_hsv_temporary.json'))
            a.bindings=bind_geometry(doc,ref,[dict(r,actor_id=33+i,group_ids=[33+i]) for i,r in enumerate(ref)])
            a.active_index=1;a.front_bumper=2.4399;a.observation_start=None
            stamp=Stamp(Source.SENSOR,5.,100,True)
            a.pending_rgb.put_nowait(FrontRgbPacket('camera','cfg',stamp,1.,1280,720,90.,'BGRA8',bytes(1280*720*4)))
            a.drain_observer();a.finish_observer()
            s=a.samples['461'];self.assertFalse(s.observation.stamp.valid)
            self.assertEqual(s.error,'SOURCE_OR_POSE_MISMATCH')
            rows=[json.loads(l) for l in (Path(td)/'signal-frames.jsonl').read_text().splitlines()]
            self.assertEqual(rows[0]['actor_id'],34);self.assertEqual(rows[0]['observation_target'],'461')

if __name__=='__main__':unittest.main()

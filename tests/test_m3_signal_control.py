import json,unittest
from dataclasses import replace
from pathlib import Path
from autonomy.m3_signal_control import SignalControl,SignalSample,boundary_distance
from autonomy.controller import Controller
from autonomy.behavior import decide,BehaviorConfig
from autonomy.route import Route
from autonomy.types import *
from autonomy.sensor_contract import SimulationClock

class SignalControlTests(unittest.TestCase):
    def setUp(self):
        self.stamp=Stamp(Source.DERIVED,1.,20,True)
        self.ego=EgoState(Point(17.5,0),.1,0,self.stamp)
        self.geometry={'route':[{'yaw_rad':0.}], 'stop_world':[22.,0.,0.]}
        self.control=SignalControl(Route([Point(0,0),Point(19.06,0)]),Controller(),self.geometry,2.44)
        self.clock=SimulationClock(1.,20)
    def sample(self,color,stamp=None):
        s=stamp or self.stamp
        return SignalSample(TrafficSignalObservation(True,color,10.,s),s,(0,0,2,2),{},0,None)
    def test_red_yellow_unknown_and_endpoint_are_distinct(self):
        for color in (Signal.RED,Signal.YELLOW):
            _,r=self.control.step(self.ego,self.sample(color),self.clock)
            self.assertEqual('STOP_SIGNAL',r['target']['behavior']);self.assertNotIn('endpoint_limit',r['target']['reasons'])
        cmd,r=self.control.step(self.ego,self.sample(Signal.UNKNOWN),self.clock)
        self.assertEqual(1,cmd.brake);self.assertIsNone(r['abort'])
    def test_two_greens_must_have_distinct_frames(self):
        sample=self.sample(Signal.GREEN)
        for _ in range(2):
            cmd,r=self.control.step(self.ego,sample,self.clock);self.assertEqual(1,r['green_distinct_frames']);self.assertEqual(1,cmd.brake)
        s=replace(self.stamp,frame=21,timestamp_s=1.05)
        _,r=self.control.step(replace(self.ego,stamp=s),self.sample(Signal.GREEN,s),SimulationClock(1.05,21))
        self.assertEqual(2,r['green_distinct_frames']);self.assertGreater(r['target']['speed_mps'],0)
    def test_true_stale_future_missing_wrong_source_pose_abort(self):
        cases=[None,self.sample(Signal.GREEN,replace(self.stamp,frame=14,timestamp_s=.7)),self.sample(Signal.GREEN,replace(self.stamp,frame=21,timestamp_s=1.05)),self.sample(Signal.GREEN,replace(self.stamp,source=Source.GROUND_TRUTH)),replace(self.sample(Signal.RED),pose_stamp=replace(self.stamp,frame=19))]
        for sample in cases:
            self.setUp();cmd,r=self.control.step(self.ego,sample,self.clock)
            self.assertTrue(r['abort']);self.assertEqual(1,cmd.brake)
    def test_inclusive_float_boundary_only(self):
        from struct import pack,unpack
        dt=unpack('f',pack('f',.05))[0];s=replace(self.stamp,frame=15,timestamp_s=1.-5*dt)
        self.assertIsNone(self.control.validate(self.sample(Signal.RED,s),self.clock))
        self.assertIsNotNone(self.control.validate(self.sample(Signal.RED,replace(s,frame=14,timestamp_s=1.-6*dt)),self.clock))
    def test_current_distance_does_not_restamp_image_color(self):
        s=replace(self.stamp,frame=19,timestamp_s=.95);sample=self.sample(Signal.RED,s)
        _,r=self.control.step(self.ego,sample,self.clock)
        self.assertEqual(.95,r['signal']['stamp']['timestamp_s']);self.assertEqual(1.,r['current_distance_stamp']['timestamp_s'])
        self.assertEqual(10.,r['image_distance_m']);self.assertAlmostEqual(2.06,r['current_distance_m'])
    def test_disabled_lead_is_none_not_sensor_absence(self):
        route=RouteProgress(Point(19,0),.5,False,self.stamp)
        w=WorldState(self.ego,None,self.sample(Signal.RED).observation,route,self.stamp)
        self.assertIn('lead_scope_mismatch',decide(w).reasons)
        self.assertNotIn('lead_scope_mismatch',decide(w,BehaviorConfig(lead_enabled=False)).reasons)
    def test_fake_plant_red_stop_and_restart_not_actual_replay(self):
        c=SignalControl(self.control.route,Controller(),self.geometry,2.44)
        x=v=0.;hold=0.;redx=None;last=None
        for f in range(1,1000):
            s=Stamp(Source.DERIVED,f*.05,f,True);ego=EgoState(Point(x,0),v,0,s)
            cmd,row=c.step(ego,self.sample(Signal.RED if redx is None else Signal.GREEN,s),SimulationClock(f*.05,f))
            if redx is None and x>1 and v<=.2:hold+=.05
            else:hold=0.
            if hold>=1 and redx is None:redx=x;self.assertNotIn('endpoint_limit',row['target']['reasons'])
            v=max(0,v+(3*cmd.throttle-5*cmd.brake-.05*v)*.05);x+=v*.05;last=row
        self.assertIsNotNone(redx);self.assertGreater(x-redx,1.);self.assertGreater(22-x-2.44,0);self.assertIn('endpoint_limit',last['target']['reasons'])
    def test_evaluator_label_cannot_change_perception_or_command(self):
        import tempfile
        from unittest.mock import patch
        from autonomy.adapters.m3_signal_control_adapter import SignalControlAdapter
        from autonomy.m3_sensor_bridge import FrontCallbackBridge
        from test_m3_shadow_ingress import session,evidence,image
        from test_m3_shadow_collector import configs
        ingress=session(ep=evidence());ingress.publish_tick(SimulationClock(5.,100))
        FrontCallbackBridge(ingress,'rgb',configs()[0])(image());packet=ingress.consume_one().packet
        ego=replace(self.ego,stamp=replace(self.stamp,frame=100,timestamp_s=5.))
        policy=json.loads(Path('config/m3_signal_hsv_temporary.json').read_text())
        with tempfile.TemporaryDirectory() as d:
            a=SignalControlAdapter(Path(d),{**self.geometry,'lamp_world_points':[]},policy);a.front_bumper=2.44
            colors=[]
            with patch('autonomy.m3_signal_control.sensor_roi',return_value=(0,0,4,2)):
                for label in ('RED','GREEN'):
                    a.on_signal_frame(packet,dict(ego=ego,label=label),dict(phase='WAIT_CYCLE'))
                    colors.append((a.latest.observation,a.latest.support))
            self.assertEqual(colors[0],colors[1]);a.finish_observer()

if __name__=='__main__':unittest.main()

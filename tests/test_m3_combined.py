import json,tempfile,unittest,importlib.util,threading
from pathlib import Path
from dataclasses import replace
from unittest.mock import Mock,patch
from test_m3_follow import FollowTests
from autonomy.m3_signal_control import SignalControl,SignalSample
from autonomy.types import *
from autonomy.controller import Controller
from autonomy.route import Route
from autonomy.sensor_contract import SimulationClock
from autonomy.m3_combined import validate_lead

class CombinedTests(unittest.TestCase):
    def setUp(self):
        f=FollowTests();f.setUp();self.selection=f.selection;self.stamp=f.stamp
        self.ego=replace(f.ego,speed_mps=0.);self.clock=f.clock
        self.route=Route([Point(0,0),Point(19.06,0)])
        self.c=SignalControl(self.route,Controller(),{'stop_world':[22.,0,0],'route':[{'yaw_rad':0.}]},2.44,lead_enabled=True)
    def sample(self,state):return SignalSample(TrafficSignalObservation(True,state,19.56,self.stamp),self.stamp,(0,0,2,2),{},0,None)
    def step(self,state,selection=None):return self.c.step(self.ego,self.sample(state),self.clock,lead_selection=selection or self.selection)
    def greens(self):
        self.step(Signal.GREEN);self.stamp=replace(self.stamp,frame=21,timestamp_s=1.05);self.ego=replace(self.ego,stamp=self.stamp);self.clock=SimulationClock(1.05,21)
    def test_green_does_not_release_stopped_lead(self):
        self.selection=replace(self.selection,observation=replace(self.selection.observation,gap_m=3.,relative_speed_mps=0.));self.greens();cmd,r=self.step(Signal.GREEN)
        self.assertEqual('FOLLOW',r['target']['behavior']);self.assertEqual(0,r['target']['speed_mps']);self.assertEqual(1,cmd.brake);self.assertEqual(0,r['constraint_caps']['lead_effective_cap_mps'])
    def test_red_keeps_signal_limit_with_moving_lead(self):
        self.ego=replace(self.ego,position=Point(17.56,0));_,r=self.step(Signal.RED)
        self.assertEqual('STOP_SIGNAL',r['target']['behavior']);self.assertEqual(0,r['target']['speed_mps']);self.assertIn('lead_gap_limit',r['target']['reasons'])
    def test_green_space_releases_and_endpoint_stays_distinct(self):
        self.greens();_,r=self.step(Signal.GREEN);self.assertGreater(r['target']['speed_mps'],0);self.assertNotIn('signal_stop_limit',r['target']['reasons'])
        self.ego=replace(self.ego,position=Point(19.,0));_,r=self.step(Signal.GREEN);self.assertIn('endpoint_limit',r['target']['reasons']);self.assertEqual(0,r['target']['speed_mps'])
    def test_missing_stale_and_repeat_green(self):
        _,r=self.step(Signal.GREEN);_,r=self.step(Signal.GREEN);self.assertEqual(1,r['green_distinct_frames'])
        stale=replace(self.selection,observation=replace(self.selection.observation,stamp=replace(self.stamp,timestamp_s=.7,frame=14)))
        cmd,r=self.step(Signal.GREEN,stale);self.assertTrue(r['abort']);self.assertEqual(1,cmd.brake)
        self.assertEqual('MISSING_LEAD_OBSERVATION',validate_lead(None,self.clock))
    def test_valid_absence_not_missing_and_signal_failure_stops(self):
        s=replace(self.selection,observation=replace(self.selection.observation,exists=False,on_route=False,gap_m=None,relative_speed_mps=None))
        self.assertIsNone(validate_lead(s,self.clock));cmd,r=self.c.step(self.ego,None,self.clock,lead_selection=s);self.assertEqual(1,cmd.brake);self.assertEqual('MISSING_SIGNAL',r['abort'])
    def test_gt_not_control_argument(self):
        import inspect
        self.assertNotIn('gt',inspect.signature(self.c.step).parameters)
        for evaluator in ('RED','GREEN'):
            c=SignalControl(self.route,Controller(),self.c.geometry,2.44,lead_enabled=True)
            _,r=c.step(self.ego,self.sample(Signal.RED),self.clock,lead_selection=self.selection)
            if evaluator=='RED':first=r['command']
            else:self.assertEqual(first,r['command'])
    def test_inherits_single_sensor_lifecycle(self):
        from autonomy.adapters.m3_combined_adapter import CombinedAdapter
        from autonomy.adapters.m3_front_adapter import M3FrontAdapter
        for name in ('prepare','_callback','_consumer','follow_view'):
            self.assertIs(getattr(CombinedAdapter,name),getattr(M3FrontAdapter,name))
    def test_normal_close_keeps_both_owners_and_persists_audit(self):
        from autonomy.adapters.m3_combined_adapter import CombinedAdapter
        from autonomy.adapters.m3_signal_control_adapter import SignalControlAdapter
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as d:
            a=CombinedAdapter(Path(d),{}, {}, {})
            def actor(i):
                return SimpleNamespace(id=i,apply_control=Mock(),stop=Mock(),destroy=Mock(return_value=True))
            a._vehicle=actor(1);a.lead=actor(2);a.lead_collision=actor(3);a._sensors=[a.lead_collision,actor(4)]
            a._carla=Mock();a._world=Mock();a._world.get_actors.return_value.filter.return_value=[]
            a.scheduler=Mock();a.scheduler.finish.return_value={'failure':None,'worker_alive':False}
            with patch.object(SignalControlAdapter,'close',return_value={'ok':True,'destroy_1':True,'destroy_4':True}) as base:
                result=a.close()
            base.assert_called_once();a.lead.destroy.assert_called_once();a.lead_collision.destroy.assert_called_once()
            self.assertEqual('PASS',result['scenario_cleanup']['cleanup_verdict'])
            self.assertTrue(result['ok']);self.assertEqual([],json.loads((Path(d)/'sensor-lead-observations.json').read_text()))
            self.assertFalse(json.loads((Path(d)/'detector-shutdown.json').read_text())['worker_alive'])
            a.finish_observer()
    def test_actual_writer_failure_finalization(self):
        from autonomy.adapters.m3_combined_adapter import CombinedAdapter
        from autonomy.m3_raw_writer import RawWriter
        from autonomy.m3_sensor_bridge import FrontCallbackBridge
        from test_m3_shadow_ingress import session,evidence,image,Radar
        from test_m3_shadow_collector import configs
        from test_m1_session import snapshot
        root=Path(__file__).resolve().parents[1];spec=importlib.util.spec_from_file_location('combined_runner',root/'scripts/run_m3_combined.py');cli=importlib.util.module_from_spec(spec);spec.loader.exec_module(cli)
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'run'
            def factory(folder,target,policy,scenario):
                a=CombinedAdapter(folder,target,policy,scenario);a.connect=Mock();a.emergency_brake=Mock();a.register_static_target=Mock(return_value={})
                def prepare(cfg):
                    a.front=session(ep=evidence(windows=((110,111),)));a.writer=RawWriter(a.front_folder/'images');a.on_front_configs(configs());clock=SimulationClock(5.,100);a.front.publish_tick(clock);a.bridge.publish_clock(clock);a.clock=lambda:clock
                    a.worker=threading.Thread(target=a._consumer);a.worker.start()
                    a._callback('rgb',FrontCallbackBridge(a.front,'rgb',configs()[0]),image());a._callback('radar',FrontCallbackBridge(a.front,'radar',configs()[1]),Radar())
                    if not a.first_saved.wait(2):raise AssertionError(a.worker_error)
                    raise RuntimeError('forced after first actual RawWriter')
                def close():a.cancel.set();a.wake.set();a.worker.join(2);return {'ok':False}
                a.prepare=prepare;a.close=close;return a
            s=snapshot();s['settings']['fixed_delta_seconds']=None
            with patch.object(cli,'CombinedAdapter',side_effect=factory),patch.object(cli,'SessionObserver') as ob:
                ob.return_value.snapshot.return_value=s;r=cli.execute(out,'not-used','not-used',root/'config/m3_combined_road15_scenario.json')
            self.assertEqual('FAIL',r['status']);self.assertEqual(bytes(range(32)),(out/'first-image/00000100.bgra').read_bytes());self.assertEqual('FAIL',json.loads((out/'result.json').read_text())['status'])

if __name__=='__main__':unittest.main()

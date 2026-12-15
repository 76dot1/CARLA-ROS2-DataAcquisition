"""RED-only boundaries, production control and writers, scripted external sensors."""
import copy,json,math,tempfile,unittest,importlib.util
from pathlib import Path
from dataclasses import replace
from types import SimpleNamespace as NS
from unittest.mock import patch
from autonomy.m3_combined_red import load_red,RedPhases,require_observed_lead,constraint_winner
from autonomy.adapters.m3_combined_red_adapter import RedCombinedAdapter
from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.m3_sensor_lead import LeadSelection
from autonomy.m3_world import ObservationEvidence
from autonomy.sensor_contract import SimulationClock,MeasurementOrigin
from autonomy.m3_signal_control import SignalSample
from autonomy.types import *
from test_m3_combined_runner import Vehicle,ScriptedAdapter
from test_m1_session import snapshot
import test_m3_sensor_lead as sensor_tests
ROOT=Path(__file__).resolve().parents[1]

class RedScriptedAdapter(RedCombinedAdapter):
 fail_vehicle=False
 absence_cycle=None
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs);self.cycle=-1;self.safety=False;self.safety_count=0;self.closed=False;self.actions=[]
  self._vehicle=Vehicle(self);self._carla=NS(VehicleControl=lambda **kw:NS(**kw));self.red_begin=None
 connect=ScriptedAdapter.connect
 register_static_target=ScriptedAdapter.register_static_target
 prepare=ScriptedAdapter.prepare
 configure_sensor_lead=ScriptedAdapter.configure_sensor_lead
 load_and_warm=ScriptedAdapter.load_and_warm
 start_detector_window=ScriptedAdapter.start_detector_window
 def emergency_brake(self):
  self.safety=True;self.safety_count+=1
  try:return super().emergency_brake()
  finally:self.safety=False
 close=ScriptedAdapter.close
 lane_margin=ScriptedAdapter.lane_margin
 evaluation_ego=ScriptedAdapter.evaluation_ego
 def set_lead_phase(self,action,clock):
  self.actions.append(action)
  if action=='FAST':self.lead_move_start=clock.timestamp_s;self.lead_moving=True
  if action=='SLOW':self.red_begin=clock.timestamp_s
  if action=='STOP':self.lead_moving=False
 def control_sensor_step(self):
  self.cycle+=1;t=100.+(self.cycle+1)*.05;f=2001+self.cycle;stamp=Stamp(Source.SENSOR,t,f,True)
  self._snapshot=NS(frame=f,timestamp=NS(elapsed_seconds=t))
  color=Signal.RED if self.cycle<2 or self.cycle>=260 else Signal.YELLOW if self.cycle>=200 else Signal.GREEN
  if self.cycle<260:s=0.;v=0.
  elif self.cycle<264:s=16.6+(self.cycle-260)*.12;v=1.6-(self.cycle-260)*.2
  else:s=17.5657;v=0.
  self.ego=EgoState(self.test_route.at(s),v,self.target['route'][0]['yaw_rad']+.01,stamp)
  self.latest=SignalSample(TrafficSignalObservation(True,color,19.56-s,stamp),stamp,(1,1,2,2),{},0,None)
  exists=self.cycle!=self.absence_cycle
  obs=LeadVehicleObservation(exists,exists,8. if exists else None,.2-v if exists else None,stamp)
  self.latest_sensor_lead=LeadSelection(obs,ObservationEvidence((MeasurementOrigin('camera',stamp),MeasurementOrigin('radar',stamp)),True),1,(1,1,2,2),{})
  return SimulationClock(t,f),self.ego
 def check_initial_lead(self):pass # no external actor in scripted runner
 def evaluate_pair(self):return dict(ego_gt_speed_mps=self.ego.speed_mps,lead_gt_speed_mps=.2 if self.lead_moving else 0.,lead_route_longitudinal_mps=.2 if self.lead_moving else 0.,lead_body_audit=dict(front_m=self.cycle*.01),lead_stop_margin_m=-8. if self.cycle>=5 else 6.,longitudinal_gt_gap_m=8.)

class RedTests(unittest.TestCase):
 def module(self):
  spec=importlib.util.spec_from_file_location('red_run_test',ROOT/'scripts/run_m3_combined_red.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
 def run_case(self,fail=False,absence=None):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);out=Path(tmp.name)/'run';m=self.module();instances=[]
  def factory(*args,**kwargs):
   a=RedScriptedAdapter(*args,**kwargs);a.fail_vehicle=fail;a.absence_cycle=absence;instances.append(a);return a
  s=snapshot();s['settings']['fixed_delta_seconds']=None
  class Observer:
   def snapshot(self,host):return s
  with patch.object(m,'CombinedAdapter',factory),patch.object(m,'SessionObserver',Observer):r=m.execute(out,'offline','no-model',ROOT/'config/m3_combined_red_scenario.json')
  self.assertTrue((out/'control.jsonl').exists(),r['errors'])
  rows=[json.loads(x) for x in (out/'control.jsonl').read_text().splitlines()]
  self.assertEqual(json.loads(json.dumps(r,allow_nan=False)),json.loads((out/'result.json').read_text()));self.assertTrue(instances[0].closed)
  return r,rows,instances[0]
 def test_real_runner_startup_normal_command_writer_phase_and_stop(self):
  self.assertIs(RedScriptedAdapter.apply_control,CarlaAdapter.apply_control)
  r,rows,a=self.run_case();self.assertEqual('PASS_PENDING_SERVER_EXIT',r['status'],r['errors'])
  self.assertEqual(['FAST','SLOW','STOP'],a.actions)
  self.assertTrue(r['red_stop']);self.assertTrue(r['signal_dominant_moving']);self.assertTrue(r['normal_final_stop'])
  self.assertTrue(any(x['control_mode']=='STARTUP' for x in rows));self.assertTrue(any(x['control_mode']=='NORMAL' for x in rows))
  calls=[c for _,safe,c in a._vehicle.calls if not safe];self.assertEqual(len(rows),len(calls))
  for row,c in zip(rows,calls):
   self.assertEqual(-row['command']['steer'],c.steer);self.assertEqual(row['command']['throttle'],c.throttle);self.assertEqual(row['command']['brake'],c.brake)
 def test_lowest_vehicle_failure_persists_and_safety_cleanup(self):
  r,rows,a=self.run_case(fail=True);self.assertEqual('FAIL',r['status']);self.assertIn('INJECTED_VEHICLE_COMMAND_FAILURE',r['errors'][0])
  self.assertFalse(rows[-1]['cycle_completed']);self.assertEqual(2,r['completed_control_cycles']);self.assertGreaterEqual(a.safety_count,2)
 def test_valid_absence_after_green_is_fail_not_cruise(self):
  r,rows,a=self.run_case(absence=262);self.assertEqual('FAIL',r['status']);self.assertIn('RED_EXPERIMENT_LEAD_UNOBSERVED',r['errors'][0]);self.assertFalse(r['red_stop'])
 def test_phase_requires_green_edge_two_frames_and_bounded_next_red(self):
  cfg=load_red(ROOT/'config/m3_combined_red_scenario.json')
  def sample(color,t,f):
   stamp=Stamp(Source.SENSOR,t,f,True)
   return SignalSample(TrafficSignalObservation(True,color,20.,stamp),stamp,(1,1,2,2),{},0,None)
  for end,expected in [(1.,'EARLY'),(14.,'LATE'),(13.,None)]:
   p=RedPhases(cfg)
   self.assertIsNone(p.update(sample(Signal.RED,0,1),SimulationClock(0,1),None))
   self.assertIsNone(p.update(sample(Signal.GREEN,.05,2),SimulationClock(.05,2),None))
   self.assertIsNone(p.update(sample(Signal.GREEN,.05,2),SimulationClock(.05,2),None))
   self.assertEqual('FAST',p.update(sample(Signal.GREEN,.1,3),SimulationClock(.1,3),None))
   if expected:
    with self.assertRaisesRegex(RuntimeError,expected):p.update(sample(Signal.RED,end,100),SimulationClock(end,100),None)
   else:
    self.assertEqual('SLOW',p.update(sample(Signal.RED,end,100),SimulationClock(end,100),None))
    self.assertEqual('STOP',p.update(sample(Signal.RED,end+16,500),SimulationClock(end+16,500),None))
 def test_winner_strict_signal_lead_endpoint_and_tie(self):
  for values,expected in [((2,1,2),'SIGNAL'),((.5,1,2),'LEAD'),((2,1,.5),'ENDPOINT'),((0,0,2),'TIE'),((2,2,2),'TIE')]:
   row={'constraint_caps':dict(zip(['lead_effective_cap_mps','signal_effective_cap_mps','endpoint_effective_cap_mps'],values))}
   self.assertEqual(expected,constraint_winner(row))
 def test_extended_perception_does_not_extend_control_and_rejects_support_loss(self):
  f=sensor_tests.SensorLeadTests();f.setUp()
  from autonomy.route import Route
  short=Route([Point(0,0),Point(19,0)]);long=Route([Point(0,0),Point(19,0),Point(35,0)])
  frame=replace(f.frame,points=f.frame.points*3)
  self.assertFalse(f.choose(frame,route=short,minimum_support=6).observation.exists)
  selected=f.choose(frame,route=long,minimum_support=6);self.assertTrue(selected.observation.exists);self.assertEqual(19,short.length)
  bad=f.choose(replace(frame,points=frame.points[:5]),route=long,minimum_support=6)
  self.assertEqual('RED_EXPERIMENT_LEAD_UNOBSERVED',require_observed_lead(bad,SimulationClock(1,20)))
  for broken in [replace(frame,radar=None),replace(frame,failure='DETECTOR_FAILED')]:
   self.assertIsNotNone(require_observed_lead(f.choose(broken),SimulationClock(1,20)))
  self.assertIsNotNone(require_observed_lead(selected,SimulationClock(1.3,26)))
 def test_subclass_motion_action_uses_only_owned_lead_and_enforces_order(self):
  a=object.__new__(RedCombinedAdapter);a.scenario=load_red(ROOT/'config/m3_combined_red_scenario.json');calls=[]
  class Lead:
   id=7
   def apply_control(self,c):calls.append(('control',vars(c)))
   def enable_constant_velocity(self,v):calls.append(('speed',v.x))
   def disable_constant_velocity(self):calls.append(('disabled',))
  a.lead=Lead();a.lead_id=7;a.scenario_vehicle_ids=(7,);a.lead_commands=[];a._carla=NS(VehicleControl=lambda **kw:NS(**kw),Vector3D=lambda **kw:NS(**kw))
  for action in ['FAST','SLOW','STOP']:a.set_lead_phase(action,SimulationClock(1,20))
  self.assertIn(('speed',1.),calls);self.assertIn(('speed',.2),calls);self.assertFalse(a.lead_moving)
  with self.assertRaises(RuntimeError):a.set_lead_phase('FAST',SimulationClock(1,20))
 def test_moving_witness_requires_displacement_deceleration_and_multiple_samples(self):
  from autonomy.m3_combined_red import DecelerationWitness
  def sample(i,progress):return dict(frame=i,time=i*.05,lead_progress_m=progress,lead_longitudinal_mps=.19,
      ego_gt_speed_mps=1.-i*.1,ego_sensor_speed_mps=1.-i*.1,target_mps=1.-i*.1)
  for displacement,expected in [(0.,False),(.01,True)]:
   w=DecelerationWitness()
   self.assertFalse(w.update(True,sample(0,0)))
   self.assertFalse(w.update(True,sample(1,displacement)))
   self.assertEqual(expected,w.update(True,sample(2,2*displacement)))
   self.assertFalse(w.update(False,sample(3,.03)))
 def test_timeout_checked_without_red_arrival(self):
  p=RedPhases(load_red(ROOT/'config/m3_combined_red_scenario.json'));p.green_time=0.;p.phase='LEAD_GREEN'
  stamp=Stamp(Source.SENSOR,13.3,266,True)
  sample=SignalSample(TrafficSignalObservation(True,Signal.YELLOW,20.,stamp),stamp,(1,1,2,2),{},0,None)
  with self.assertRaisesRegex(RuntimeError,'LATE'):p.update(sample,SimulationClock(13.3,266),None)

class LocalMapTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  import carla
  cls.carla=carla;cls.m=carla.Map('Town02-local',Path('D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town02.xodr').read_text())
  cls.cfg=load_red(ROOT/'config/m3_combined_red_scenario.json')
  cls.ego=json.loads(Path(cls.cfg['route_file']).read_text())['route'];cls.target=json.loads(Path(cls.cfg['target_file']).read_text())
  cls.payload=json.loads(Path(cls.cfg['perception_route_file']).read_text())
  cls.stop=NS(road_id=15,lane_id=1,s=cls.target['stop_xodr_s'],transform=carla.Transform(carla.Location(*cls.target['stop_world'])))
 def test_actual_json_loader_full_gate_and_rejections(self):
  from autonomy.m3_combined_red import validate_perception_route
  gate=lambda p:validate_perception_route(self.m,self.carla.Location,p,self.ego,[self.stop],self.target)
  self.assertEqual('PASS',gate(self.payload)['status'])
  for key,value in [('road_id',14),('lane_id',-1),('is_junction',True),('section_id',1),('s',0),('x_m',180.)]:
   bad=copy.deepcopy(self.payload);bad['route'][-1][key]=value
   with self.subTest(key=key),self.assertRaises(RuntimeError):gate(bad)
  bad=copy.deepcopy(self.payload);bad['route'][-1],bad['route'][-2]=bad['route'][-2],bad['route'][-1]
  with self.assertRaises(RuntimeError):gate(bad)
 def test_all_body_corners_and_junction_boundary(self):
  from autonomy.m3_combined_red import body_audit
  initial=json.loads(Path('results/m3/m3combined-20260930-lead-signal-02/lead-initial.json').read_text())
  yaw=math.radians(initial['lead_transform']['rotation_deg'][1])
  def body(travel):return [[x+travel*math.cos(yaw),y+travel*math.sin(yaw),z] for x,y,z in initial['lead_world_corners']]
  audit=body_audit(self.m,self.carla.Location,body(16.7),self.target,self.cfg)
  self.assertGreater(audit['min_s'],1.5);self.assertGreater(audit['min_lane_margin_m'],1.)
  for corners in [body(18.5),[[x+4,y,z] for x,y,z in body(16.7)]]:
   with self.assertRaises(RuntimeError):body_audit(self.m,self.carla.Location,corners,self.target,self.cfg)
 def test_actual_adapter_route_seam_uses_extended_route_only_for_perception(self):
  from autonomy.adapters.m3_combined_adapter import CombinedAdapter
  from autonomy.route import Route
  with tempfile.TemporaryDirectory() as d:
   a=RedCombinedAdapter(Path(d),self.target,{},self.cfg,lead_diagnostics=False)
   a.signal=object()
   try:
    a.validate_prepared_route(self.m,self.ego,self.carla.Location,[self.stop])
    control=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in self.ego]);old_length=control.length
    received=[]
    with patch.object(CombinedAdapter,'configure_sensor_lead',lambda self,r:received.append(r)):
     a.configure_sensor_lead(control)
    self.assertEqual(old_length,control.length);self.assertGreater(received[0].length,old_length+10)
    self.assertEqual(control.points,received[0].points[:len(control.points)])
   finally:a.finish_observer()

if __name__=='__main__':unittest.main()

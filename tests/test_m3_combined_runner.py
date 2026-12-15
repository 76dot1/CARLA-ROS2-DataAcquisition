"""Real runner/Behavior/Controller/apply_control/writers; scripted sensors, no CARLA."""
import importlib.util
import json
import math
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from autonomy.adapters.m3_combined_adapter import CombinedAdapter
from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.m3_signal_control import SignalSample
from autonomy.m3_sensor_lead import LeadSelection
from autonomy.m3_world import ObservationEvidence
from autonomy.sensor_contract import MeasurementOrigin, SimulationClock
from autonomy.types import EgoState, Point, Stamp, Source, Signal, TrafficSignalObservation, LeadVehicleObservation
from test_m1_session import snapshot

ROOT=Path(__file__).resolve().parents[1]


class Vehicle:
    def __init__(self, owner):self.owner=owner;self.calls=[]
    def apply_control(self, command):
        if self.owner.fail_vehicle and self.owner.cycle==2 and not self.owner.safety:
            raise RuntimeError('INJECTED_VEHICLE_COMMAND_FAILURE')
        self.calls.append((self.owner.cycle,self.owner.safety,command))


class ScriptedAdapter(CombinedAdapter):
    """Only external operations overridden. Inherited apply_control is NOT mocked."""
    fail_vehicle=False
    def __init__(self,*args):
        super().__init__(*args);self.cycle=-1;self.safety=False;self.safety_count=0;self.closed=False
        self._vehicle=Vehicle(self);self._carla=NS(VehicleControl=lambda **kw:NS(**kw))
    def connect(self,host):pass
    def register_static_target(self):return {'mutation_calls':0}
    def prepare(self,cfg):
        self.front_bumper=2.439901828765869
        return {'wheelbase_m':2.8,'max_steer_rad':.6}
    def configure_sensor_lead(self,route):self.test_route=route
    def load_and_warm(self,weights):self.model_record={'scope':'SCRIPTED_OFFLINE_NO_MODEL'}
    def start_detector_window(self):return SimulationClock(100.,2000)
    def control_sensor_step(self):
        self.cycle+=1;t=100.+(self.cycle+1)*.05;f=2001+self.cycle
        self._snapshot=NS(frame=f,timestamp=NS(elapsed_seconds=t))
        stamp=Stamp(Source.SENSOR,t,f,True)
        s=0. if self.cycle<3 else 5. if self.lead_move_start is None else 6.2
        pos=self.test_route.at(s)
        yaw=self.target['route'][0]['yaw_rad']+(.03 if self.cycle==2 else 0.)
        self.ego=EgoState(pos,0.,yaw,stamp)
        self.latest=None if self.cycle==0 else SignalSample(TrafficSignalObservation(True,Signal.GREEN,19.,stamp),stamp,(1,1,2,2),{},0.,None)
        self.latest_sensor_lead=None if self.cycle==0 else LeadSelection(
            LeadVehicleObservation(True,True,8. if self.cycle<3 else 3.,0.,stamp),
            ObservationEvidence((MeasurementOrigin('camera',stamp),MeasurementOrigin('radar',stamp)),True),1,(0,0,10,10),{})
        return SimulationClock(t,f),self.ego
    def advance_scenario(self,clock,start=False):
        if start:self.lead_move_start=clock.timestamp_s;self.lead_moving=True
        if self.lead_move_start is not None and clock.timestamp_s-self.lead_move_start>=2.5:self.lead_moving=False
    def evaluate_pair(self):return {'ego_gt_speed_mps':0.,'lead_gt_speed_mps':1. if self.lead_moving else 0.,'lead_stop_margin_m':6.,'longitudinal_gt_gap_m':8.}
    def evaluation_ego(self):return self.ego
    def lane_margin(self):return 1.
    def emergency_brake(self):
        self.safety=True;self.safety_count+=1
        try:return super().emergency_brake()
        finally:self.safety=False
    def close(self):self.closed=True;return {'ok':True}


def runner(source=None):
    path=ROOT/'scripts/run_m3_combined.py'
    spec=importlib.util.spec_from_file_location('combined_cycle_test',path)
    module=importlib.util.module_from_spec(spec)
    if source is None:spec.loader.exec_module(module)
    else:exec(compile(source,str(path),'exec'),module.__dict__)
    return module


class RunnerBoundaryTests(unittest.TestCase):
    def run_case(self,*,source=None,fail=False):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);out=Path(tmp.name)/'run'
        module=runner(source);instances=[]
        def factory(*args):
            a=ScriptedAdapter(*args);a.fail_vehicle=fail;instances.append(a);return a
        s=snapshot();s['settings']['fixed_delta_seconds']=None
        class Observer:
            def snapshot(self,host):return s
        with patch.object(module,'CombinedAdapter',factory),patch.object(module,'SessionObserver',Observer):
            result=module.execute(out,'offline','no-model',ROOT/'config/m3_combined_road15_scenario.json')
        rows=[json.loads(x) for x in (out/'control.jsonl').read_text().splitlines()]
        self.assertEqual(json.loads(json.dumps(result,allow_nan=False)),json.loads((out/'result.json').read_text()))
        self.assertTrue(instances[0].closed)
        return result,rows,instances[0]

    def test_startup_normal_transform_jsonl_and_normal_result(self):
        self.assertIs(ScriptedAdapter.apply_control,CarlaAdapter.apply_control)
        result,rows,a=self.run_case()
        self.assertEqual('PASS_PENDING_SERVER_EXIT',result['status'],result['errors'])
        self.assertEqual(1.,rows[0]['command']['brake'])
        self.assertEqual('STARTUP',rows[0]['control_mode'])
        normal=[r for r in rows if r['control_mode']=='NORMAL'];self.assertTrue(normal)
        self.assertTrue(any(r['command']['throttle']>0 for r in normal))
        self.assertTrue(any(abs(r['command']['steer'])>0 for r in normal))
        calls=[c for _,safety,c in a._vehicle.calls if not safety]
        self.assertEqual(len(rows),len(calls));self.assertEqual(len(rows),result['completed_control_cycles'])
        for row,actual in zip(rows,calls):
            self.assertTrue(row['command_call']['returned']);self.assertTrue(row['cycle_completed'])
            self.assertEqual(-row['command']['steer'],actual.steer)
            self.assertEqual(row['command']['throttle'],actual.throttle)
            self.assertEqual(row['command']['brake'],actual.brake)

    def test_original_missing_apply_is_detected_by_same_runner(self):
        source=(ROOT/'scripts/run_m3_combined.py').read_text().replace('a.apply_control(command)','a.apply(command)')
        r,rows,a=self.run_case(source=source)
        self.assertEqual('FAIL',r['status']);self.assertIn("has no attribute 'apply'",r['errors'][0])
        self.assertFalse(any(not safety for _,safety,_ in a._vehicle.calls))

    def test_vehicle_exception_preserves_primary_and_failed_cycle(self):
        r,rows,a=self.run_case(fail=True)
        self.assertEqual('FAIL',r['status']);self.assertIn('INJECTED_VEHICLE_COMMAND_FAILURE',r['errors'][0])
        self.assertEqual(3,r['command_call_attempts']);self.assertEqual(2,r['command_call_returns'])
        self.assertEqual(2,r['completed_control_cycles']);self.assertEqual(3,len(rows))
        failed=rows[-1];self.assertEqual(2,failed['cycle']);self.assertTrue(failed['command_call']['attempted'])
        self.assertFalse(failed['command_call']['returned']);self.assertFalse(failed['cycle_completed'])
        self.assertIn('INJECTED_VEHICLE_COMMAND_FAILURE',failed['command_call']['exception'])
        self.assertIn('lead_age_s',failed);self.assertIn('command',failed);self.assertGreaterEqual(a.safety_count,2)

if __name__=='__main__':unittest.main()

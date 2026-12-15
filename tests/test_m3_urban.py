import json
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest

from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.controller import Controller
from autonomy.m3_sensor_lead import LeadSelection
from autonomy.m3_world import ObservationEvidence
from autonomy.m3_urban import (RouteSignals, SignalBoundary, curvature_profile,
                               constrained_target, panel, straight_lead_guard)
from autonomy.m3_urban_cycle import run_offline_cycles
from autonomy.route import Route
from autonomy.sensor_contract import SimulationClock, MeasurementOrigin
from autonomy.types import (Point,EgoState,Stamp,Source,Signal,TrafficSignalObservation,
                            LeadVehicleObservation,RouteProgress,WorldState)


def world(frame=100, state=Signal.RED):
    stamp=Stamp(Source.SENSOR,frame*.05,frame,True)
    lead=LeadVehicleObservation(True,True,20.,0.,stamp)
    w=WorldState(EgoState(Point(0,0),2.,0.,stamp),lead,
        TrafficSignalObservation(True,state,3.,stamp),RouteProgress(Point(5,0),0.,False,stamp),stamp)
    proof=ObservationEvidence((MeasurementOrigin('camera',stamp),MeasurementOrigin('radar',stamp)),True)
    return w,LeadSelection(lead,proof,0,(0,0,10,10),{})


class UrbanTests(unittest.TestCase):
    def test_signal_switch_resets_green_and_passed_roi_is_not_required(self):
        manager=RouteSignals([SignalBoundary('A',0,10),SignalBoundary('B',20,40)])
        for frame,s in [(100,9),(101,9.5),(102,11)]:
            w,_=world(frame,Signal.GREEN)
            obs=manager.observe(s,'A',w.signal,SimulationClock(frame*.05,frame))
        self.assertFalse(obs.relevant);self.assertEqual(manager.index,1)
        w,_=world(103,Signal.GREEN);clock=SimulationClock(5.15,103)
        missing=manager.observe(21,'A',w.signal,clock)
        self.assertFalse(missing.stamp.valid);self.assertEqual(missing.state,Signal.UNKNOWN)
        self.assertEqual(manager.observe(21,'B',w.signal,clock).state,Signal.UNKNOWN)
        self.assertEqual(manager.observe(21,'B',w.signal,clock).state,Signal.UNKNOWN)
        w,_=world(104,Signal.GREEN)
        self.assertEqual(manager.observe(21,'B',w.signal,SimulationClock(5.2,104)).state,Signal.GREEN)

    def test_crossing_red_rejected_and_discontinuity_rejected(self):
        manager=RouteSignals([SignalBoundary('A',0,10)])
        w,_=world()
        with self.assertRaises(ValueError):manager.observe(11,'A',w.signal,SimulationClock(5,100))
        with self.assertRaises(ValueError):manager.observe(0,None,None,SimulationClock(5,100))

    def test_stale_current_target_never_green(self):
        m=RouteSignals([SignalBoundary('A',0,10)]);w,_=world(100,Signal.GREEN)
        obs=m.observe(5,'A',w.signal,SimulationClock(5.3,106))
        self.assertFalse(obs.stamp.valid);self.assertEqual(Signal.UNKNOWN,obs.state)

    def test_profile_prebrakes_and_caps_combine(self):
        r=Route([Point(i,0) for i in range(20)])
        caps=curvature_profile(r,[0.]*10+[.1*i for i in range(10)])
        self.assertLess(caps[9],caps[0]);self.assertGreater(caps[0],caps[-1])
        w,_=world();t,c,b=constrained_target(w,2.,100)
        self.assertEqual(t.speed_mps,2.);self.assertIn('signal',b);self.assertIn('curvature',b)
        before=(w,t,c.copy(),b.copy());text=panel(w.ego,'A',w.signal,w.lead,t,c,b,'NORMAL')
        self.assertIn('signal,curvature',text);self.assertEqual(before,(w,t,c,b))
        t,_,b=constrained_target(w,4.,.25);self.assertEqual(t.speed_mps,0);self.assertEqual(b,['endpoint'])

    def test_curve_lead_and_missing_not_silent_absence(self):
        w,_=world()
        self.assertIsNone(straight_lead_guard(w.lead,0))
        self.assertEqual(straight_lead_guard(w.lead,.1),'CURVED_LEAD_METRICS_NOT_VALIDATED')
        from dataclasses import replace
        self.assertEqual(straight_lead_guard(replace(w.lead,exists=False),0),'EXPECTED_LEAD_NOT_OBSERVED')

    def test_unlimited_green_not_falsely_displayed_as_binding(self):
        w,_=world(state=Signal.GREEN)
        t,c,b=constrained_target(w,20/3.6,100)
        self.assertIsNone(c['signal']);self.assertNotIn('lead',b)
        self.assertEqual(set(b),{'request','curvature'})

    def execute(self, fail=False, stale=False, bad_display=False):
        class Actor:
            def __init__(self):self.commands=[]
            def apply_control(self,command):
                if fail and len(self.commands)==1:raise RuntimeError('vehicle command failure')
                self.commands.append(command)
        class Adapter(CarlaAdapter):
            def __init__(self):
                self._vehicle=Actor();self._carla=NS(VehicleControl=lambda **kw:NS(**kw));self.closed=False
                self._snapshot=NS(frame=100,timestamp=NS(elapsed_seconds=5.))
            def close(self):self.closed=True
        a=Adapter();w,selection=world(100,Signal.GREEN)
        self.assertIs(a.apply_control.__func__,CarlaAdapter.apply_control)
        def cases():
            yield w,None,4.,100.,0.,'STARTUP'
            w2,lead=world(101,Signal.GREEN)
            a._snapshot=NS(frame=101,timestamp=NS(elapsed_seconds=w2.stamp.timestamp_s))
            if stale:
                from dataclasses import replace
                lead=replace(lead,observation=replace(lead.observation,stamp=Stamp(Source.SENSOR,4.,80,True)))
                w2=replace(w2,lead=lead.observation)
            yield w2,lead,4.,100.,0.,'NORMAL'
        def display(text):
            if bad_display:raise OSError('display unavailable')
        with tempfile.TemporaryDirectory() as td:
            output=Path(td)/'run';result=run_offline_cycles(a,Controller(),cases(),output,display)
            rows=[json.loads(s) for s in (output/'control.jsonl').read_text().splitlines()]
            self.assertEqual(json.loads(json.dumps(result,allow_nan=False)),json.loads((output/'result.json').read_text()))
        self.assertTrue(a.closed)
        return result,rows,a

    def test_first_startup_normal_real_apply_json_and_finish(self):
        result,rows,a=self.execute()
        self.assertEqual(result['status'],'OFFLINE_PASS');self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['mode'],'STARTUP');self.assertEqual(rows[1]['mode'],'NORMAL')
        self.assertEqual(a._vehicle.commands[0].brake,1.)
        for row,cmd in zip(rows,a._vehicle.commands):
            self.assertEqual(cmd.steer,-row['command']['steer'])
            self.assertEqual(cmd.throttle,row['command']['throttle'])
            self.assertEqual(cmd.brake,row['command']['brake'])

    def test_command_exception_preserved_not_completed(self):
        result,rows,_=self.execute(fail=True)
        self.assertEqual(result['status'],'FAIL');self.assertEqual(result['completed_control_cycles'],1)
        self.assertFalse(rows[-1]['returned']);self.assertFalse(rows[-1]['cycle_completed'])
        self.assertIn('vehicle command failure',result['errors'][0])

    def test_meaningful_stale_safe_not_cruise(self):
        result,rows,_=self.execute(stale=True)
        self.assertEqual(result['status'],'FAIL');self.assertEqual(rows[-1]['mode'],'SAFETY')
        self.assertEqual(rows[-1]['command']['brake'],1.)

    def test_display_exception_does_not_change_commands(self):
        baseline,rows,_=self.execute();result,other,_=self.execute(bad_display=True)
        self.assertEqual(rows,other);self.assertEqual(result['status'],baseline['status'])

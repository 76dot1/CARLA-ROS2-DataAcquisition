"""Synthetic boundary tests; neither DDS roundtrip nor CARLA success evidence."""
from dataclasses import replace
import json
import sys
import types
import unittest
from unittest.mock import patch

from autonomy.behavior import decide
from autonomy.controller import Controller
from autonomy.ros2_contract import encode, decode
from autonomy.sensor_contract import SimulationClock
from autonomy.types import (Behavior, ControlCommand, EgoState, LeadVehicleObservation,
    MotionTarget, Point, RouteProgress, Signal, Source, Stamp, TrafficSignalObservation, WorldState)
from autonomy.adapters.ros2_thin import ThinCore, MessageBridge


def world(frame=20, t=1., speed=4., source=Source.MOCK):
    stamp = Stamp(source, t, frame, True)
    return WorldState(EgoState(Point(10., -2., .25), speed, .1, stamp),
        LeadVehicleObservation(False, False, None, None, stamp),
        TrafficSignalObservation(False, Signal.UNKNOWN, None, stamp),
        RouteProgress(Point(30., 0., .25), .25, False, stamp), stamp)


class CodecTests(unittest.TestCase):
    def test_existing_contracts_lossless(self):
        w = world(); target = decide(w); cmd = Controller().step(w.ego, target)
        for value in (w, w.ego, target, cmd, SimulationClock(1., 20)):
            with self.subTest(kind=type(value).__name__):
                self.assertEqual(decode(encode(value, 'test', synthetic=True), type(value),
                                        'test', synthetic=True), value)
        self.assertEqual(decode(encode(w,'s'), WorldState,'s').lead.gap_m, None)

    def test_strict_types_fields_and_finite(self):
        original = json.loads(encode(world(), 's'))
        changes = [lambda d: d['payload']['stamp'].update(frame=True),
                   lambda d: d['payload']['stamp'].update(valid=1),
                   lambda d: d['payload']['stamp'].update(source='invented'),
                   lambda d: d['payload']['ego'].update(speed_mps=float('nan')),
                   lambda d: d['payload']['ego'].update(extra=3),
                   lambda d: d['payload'].pop('signal'),
                   lambda d: d.update(kind=[]), lambda d: d.update(synthetic=1)]
        for change in changes:
            with self.subTest(change=change):
                data = json.loads(json.dumps(original)); change(data)
                with self.assertRaises(ValueError): decode(json.dumps(data), WorldState, 's')
        with self.assertRaises(ValueError): decode('{"a":1,"a":2}', WorldState, 's')

    def test_session_synthetic_and_coordinate_isolation(self):
        for session, synthetic in [('old', False), ('s', True)]:
            with self.assertRaises(ValueError):
                decode(encode(world(), session, synthetic=synthetic), WorldState, 's')
        value = json.loads(encode(world(), 's')); value['coordinates'] = 'carla_left_handed'
        with self.assertRaises(ValueError): decode(json.dumps(value), WorldState, 's')

    def test_control_bounds_and_validity_are_not_repaired(self):
        cmd = ControlCommand(.2, 0., 1., Stamp(Source.DERIVED, 4., 50, False))
        self.assertEqual(decode(encode(cmd, 's'), ControlCommand, 's'), cmd)
        data = json.loads(encode(cmd, 's')); data['payload']['throttle'] = .1
        with self.assertRaises(ValueError): decode(json.dumps(data), ControlCommand, 's')


class CoreTests(unittest.TestCase):
    def assert_stopped(self, result):
        self.assertEqual((result.command.throttle, result.command.brake), (0., 1.))
        self.assertFalse(result.command.stamp.valid)
        self.assertTrue(result.target.stop_required)

    def test_unchanged_baseline_sequence(self):
        direct = Controller(); core = ThinCore(synthetic=True)
        for index, speed in enumerate((0., 2., 4., 5.3, 5.7, 5.4)):
            w = world(20+index, 1.+index*.05, speed)
            dt = .05 if index == 0 else w.stamp.timestamp_s - previous
            previous = w.stamp.timestamp_s
            result = core.step(w, SimulationClock(previous, w.stamp.frame))
            target = decide(w)
            self.assertEqual(result.target, target)
            self.assertEqual(result.command, direct.step(w.ego, target, dt))
            self.assertEqual(core.controller.integral, direct.integral)
        self.assertEqual(core.controller.integral_policy, 'baseline')
        self.assertEqual(core.controller.output_policy, 'baseline')

    def test_source_gt_mock_and_sensor_boundary(self):
        for source in (Source.GROUND_TRUTH, Source.MOCK):
            self.assert_stopped(ThinCore().step(world(source=source), SimulationClock(1.,20)))
        self.assert_stopped(ThinCore(synthetic=True).step(world(source=Source.GROUND_TRUTH), SimulationClock(1.,20)))
        # Explicit synthetic SENSOR/DERIVED samples test acceptance, not sensor provenance.
        for source in (Source.SENSOR, Source.DERIVED):
            self.assertGreater(ThinCore().step(world(source=source), SimulationClock(1.,20)).command.throttle,0)

    def test_missing_invalid_stale_future_clock(self):
        w = world(); c = SimulationClock(1.,20)
        cases = [(None, c), (w, SimulationClock(float('nan'),20)),
                 (replace(w, ego=replace(w.ego, stamp=replace(w.ego.stamp, valid=False))),c),
                 (replace(w, signal=replace(w.signal, stamp=Stamp(Source.MOCK,.1,2,True))),c),
                 (w, SimulationClock(.9,19)), (w, SimulationClock(1.05,21)),
                 (replace(w, route=replace(w.route, progress=-1)), c)]
        for value, clock in cases:
            with self.subTest(value=value,clock=clock):
                self.assert_stopped(ThinCore(synthetic=True).step(value, clock))

    def test_core_signal_lead_stop_and_finished_preserved(self):
        w = world(); c = SimulationClock(1.,20)
        cases = [replace(w, signal=replace(w.signal,relevant=True,state=Signal.RED,stop_line_distance_m=1.)),
                 replace(w, signal=replace(w.signal,relevant=True)),
                 replace(w, lead=replace(w.lead,exists=True,on_route=True,gap_m=1.,relative_speed_mps=-4.)),
                 replace(w, route=replace(w.route,progress=1.,finished=True))]
        for value in cases:
            result = ThinCore(synthetic=True).step(value,c)
            self.assertEqual(result.command.throttle,0.)
            self.assertEqual(result.command.brake,1.)

    def test_replay_dt_fault_latch(self):
        for clock in (SimulationClock(1.,20), SimulationClock(1.05,22), SimulationClock(1.3,21)):
            core = ThinCore(synthetic=True); core.step(world(),SimulationClock(1.,20))
            self.assert_stopped(core.step(world(clock.frame,clock.timestamp_s),clock))
            self.assert_stopped(core.step(world(21,1.05),SimulationClock(1.05,21)))
            self.assertEqual(core.controller.integral,0.)

    def test_sensor_provider_output_enters_wire_and_core(self):
        from autonomy.localization import SensorEgoProvider, TimingPolicy
        from autonomy.sensor_coordinates import MapGeoReference, PlanarMount, PROFILE
        from autonomy.sensor_contract import GnssMeasurement, ImuMeasurement
        # Synthetic stationary sensor pairs, not a CARLA callback observation.
        provider = SensorEgoProvider(MapGeoReference(0,0,'synthetic',PROFILE),PlanarMount(),TimingPolicy(.1,.1))
        for frame,t in ((1,.05),(2,.1)):
            stamp=Stamp(Source.SENSOR,t,frame,True)
            estimate=provider.update(GnssMeasurement('g',0.,0.,0.,stamp),
                ImuMeasurement('i',1.5707963267948966,(0.,0.,9.81),(0.,0.,0.),stamp),SimulationClock(t,frame))
        self.assertEqual(estimate.status,'READY')
        w=replace(world(2,.1,source=Source.SENSOR),ego=estimate.ego)
        converted=decode(encode(w,'s'),WorldState,'s')
        self.assertEqual(converted.ego,estimate.ego)
        result=ThinCore().step(converted,SimulationClock(.1,2))
        self.assertGreater(result.command.throttle,0.)


class TransportTests(unittest.TestCase):
    def pair(self, bridge, frame=20, t=1., wall=0., reverse=False):
        values = [('world', world(frame,t)), ('clock', SimulationClock(t,frame))]
        if reverse: values.reverse()
        first = bridge.receive(values[0][0], encode(values[0][1],'s',synthetic=True),wall)
        self.assertIsNone(first)
        return bridge.receive(values[1][0], encode(values[1][1],'s',synthetic=True),wall+.001)

    def test_pair_order_and_output_serialization(self):
        for reverse in (False,True):
            b = MessageBridge('s',synthetic=True)
            result = self.pair(b,reverse=reverse)
            out = b.wire_result(result)
            self.assertEqual(decode(out['control_command'],ControlCommand,'s',synthetic=True), result.command)
            self.assertEqual(decode(out['motion_target'],MotionTarget,'s',synthetic=True), result.target)

    def test_missing_clock_wall_timeout_and_no_resume(self):
        b = MessageBridge('s',synthetic=True)
        self.assertIsNone(b.receive('world',encode(world(),'s',synthetic=True),0.))
        result = b.poll(.201)
        self.assertEqual(result.status,'MISSING_OR_TIMEOUT')
        self.assertFalse(result.command.stamp.valid)
        self.assertEqual(b.receive('clock',encode(SimulationClock(1.,20),'s',synthetic=True),.202).command.throttle,0.)

    def test_startup_discovery_wait_is_stopped_but_not_latched(self):
        b=MessageBridge('s',synthetic=True)
        for wall in (0.,1.,10.):
            waiting=b.poll(wall)
            self.assertEqual(waiting.status,'WAITING_INPUT')
            self.assertFalse(waiting.command.stamp.valid)
            self.assertEqual(waiting.command.brake,1.)
        self.assertGreater(self.pair(b,wall=10.1).command.throttle,0.)

    def test_frozen_stream_and_duplicate_not_retimestamped(self):
        b = MessageBridge('s',synthetic=True); self.pair(b)
        result = b.poll(.202)
        self.assertEqual(result.command.stamp.timestamp_s,1.)
        self.assertFalse(result.command.stamp.valid)
        b = MessageBridge('s',synthetic=True); self.pair(b)
        result = b.receive('world',encode(world(),'s',synthetic=True),.01)
        self.assertEqual(result.status,'REPLAY_OR_REORDER')

    def test_invalid_wire_and_temporal_mismatch_block(self):
        b = MessageBridge('s',synthetic=True)
        self.assertEqual(b.receive('world','{}',0.).status,'INVALID_MESSAGE')
        b = MessageBridge('s',synthetic=True)
        b.receive('world',encode(world(),'s',synthetic=True),0.)
        self.assertIsNone(b.receive('clock',encode(SimulationClock(1.05,21),'s',synthetic=True),.01))
        self.assertEqual(b.poll(.21).status,'MISSING_OR_TIMEOUT')

    def test_node_callbacks_with_ros_test_double(self):
        # Tests actual node factory wiring. No rclpy/DDS is installed or invoked.
        class String:
            def __init__(self, data): self.data=data
        class Node:
            def __init__(self,*a,**kw): self.subs={}; self.pubs={}; self.timers=[]
            def create_publisher(self,typ,name,qos):
                self.pubs[name]=[]
                return types.SimpleNamespace(publish=self.pubs[name].append)
            def create_subscription(self,typ,name,callback,qos): self.subs[name]=callback; return callback
            def create_timer(self,period,callback): self.timers.append(callback); return callback
        qos = types.SimpleNamespace(QoSProfile=lambda **kw:kw,
            ReliabilityPolicy=types.SimpleNamespace(RELIABLE=1),
            DurabilityPolicy=types.SimpleNamespace(VOLATILE=1), HistoryPolicy=types.SimpleNamespace(KEEP_LAST=1))
        modules={'rclpy':types.ModuleType('rclpy'), 'rclpy.node':types.SimpleNamespace(Node=Node),
                 'rclpy.qos':qos,'std_msgs':types.ModuleType('std_msgs'),'std_msgs.msg':types.SimpleNamespace(String=String)}
        from autonomy.adapters.ros2_node import create_node
        with patch.dict(sys.modules,modules), patch('autonomy.adapters.ros2_node.time.monotonic',return_value=0.):
            node=create_node('s',synthetic=True)
            node.subs['world_state'](String(encode(world(),'s',synthetic=True)))
            node.subs['simulation_clock'](String(encode(SimulationClock(1.,20),'s',synthetic=True)))
            cmd=decode(node.pubs['control_command'][-1].data,ControlCommand,'s',synthetic=True)
            self.assertGreater(cmd.throttle,0.)
            self.assertFalse(json.loads(node.pubs['status'][-1].data)['actuator_bound'])
            node.subs['world_state'](String('{}'))
            cmd=decode(node.pubs['control_command'][-1].data,ControlCommand,'s',synthetic=True)
            self.assertEqual(cmd.brake,1.); self.assertFalse(cmd.stamp.valid)


if __name__ == '__main__': unittest.main()

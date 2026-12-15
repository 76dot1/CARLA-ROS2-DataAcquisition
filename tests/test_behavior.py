from dataclasses import replace
import unittest

from autonomy.behavior import BehaviorConfig, decide
from autonomy.types import (Behavior, EgoState, LeadVehicleObservation, Point, RouteProgress,
                            Signal, Source, Stamp, TrafficSignalObservation, WorldState)


def sample_world():
    stamp = Stamp(Source.MOCK, 10.0, 200, True)
    return WorldState(EgoState(Point(0, 0), 5.0, 0.0, stamp),
                      LeadVehicleObservation(False, False, None, None, stamp),
                      TrafficSignalObservation(False, Signal.UNKNOWN, None, stamp),
                      RouteProgress(Point(10, 0), 0.2, False, stamp), stamp)


class BehaviorTests(unittest.TestCase):
    def test_cruise(self):
        result = decide(sample_world())
        self.assertEqual(result.behavior, Behavior.CRUISE)
        self.assertAlmostEqual(result.speed_mps, 20 / 3.6)
        self.assertFalse(result.stop_required)

    def test_follow(self):
        w = sample_world()
        w = replace(w, lead=LeadVehicleObservation(True, True, 6.0, -2.0, w.stamp))
        self.assertEqual(decide(w).behavior, Behavior.FOLLOW)
        self.assertAlmostEqual(decide(w).speed_mps, 2.0)

    def test_close_lead_stops(self):
        w = sample_world()
        w = replace(w, lead=LeadVehicleObservation(True, True, 2.0, 0.0, w.stamp))
        self.assertTrue(decide(w).stop_required)

    def test_off_route_lead_ignored(self):
        w = sample_world()
        w = replace(w, lead=LeadVehicleObservation(True, False, 1.0, -5.0, w.stamp))
        self.assertEqual(decide(w).behavior, Behavior.CRUISE)

    def test_red_and_green(self):
        w = sample_world()
        w = replace(w, signal=TrafficSignalObservation(True, Signal.RED, 1.0, w.stamp))
        self.assertEqual(decide(w).behavior, Behavior.STOP_SIGNAL)
        self.assertEqual(decide(w).speed_mps, 0)
        w = replace(w, signal=replace(w.signal, state=Signal.GREEN))
        self.assertEqual(decide(w).behavior, Behavior.CRUISE)

    def test_combined_constraints_in_both_orders(self):
        for gap, signal_distance in ((4.0, 20.0), (20.0, 2.0)):
            w = sample_world()
            lead = LeadVehicleObservation(True, True, gap, -2.0, w.stamp)
            signal = TrafficSignalObservation(True, Signal.RED, signal_distance, w.stamp)
            result = decide(replace(w, lead=lead, signal=signal))
            self.assertEqual(result.speed_mps, min(decide(replace(w, lead=lead)).speed_mps,
                                                  decide(replace(w, signal=signal)).speed_mps))
            self.assertIn("lead_gap_limit", result.reasons)
            self.assertIn("signal_stop_limit", result.reasons)

    def test_stale_invalid_future_inputs(self):
        for field in ("ego", "lead", "signal", "route"):
            for stamp in (Stamp(Source.MOCK, 9.0, 180, True), Stamp(Source.MOCK, 10, 200, False),
                          Stamp(Source.MOCK, 11, 220, True), Stamp(Source.MOCK, 10, 201, True)):
                with self.subTest(field=field, stamp=stamp):
                    w = sample_world()
                    w = replace(w, **{field: replace(getattr(w, field), stamp=stamp)})
                    self.assertEqual(decide(w).behavior, Behavior.EMERGENCY_STOP)

    def test_finished(self):
        w = sample_world()
        w = replace(w, route=replace(w.route, finished=True, progress=1.0, target=None))
        self.assertEqual(decide(w).behavior, Behavior.FINISHED)
        self.assertTrue(decide(w).stop_required)

    def test_unknown_relevant_signal(self):
        w = sample_world()
        self.assertEqual(decide(replace(w, signal=replace(w.signal, relevant=True))).behavior,
                         Behavior.EMERGENCY_STOP)

    def test_bad_numeric_and_missing_route(self):
        w = sample_world()
        for broken in (replace(w, ego=replace(w.ego, speed_mps=float("nan"))),
                       replace(w, route=replace(w.route, target=None)),
                       replace(w, lead=replace(w.lead, exists=True)),
                       replace(w, stamp=replace(w.stamp, timestamp_s=-1))):
            self.assertEqual(decide(broken).behavior, Behavior.EMERGENCY_STOP)

    def test_invalid_policy(self):
        with self.assertRaises(ValueError):
            BehaviorConfig(time_headway_s=0)

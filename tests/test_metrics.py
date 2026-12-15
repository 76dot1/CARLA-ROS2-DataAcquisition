import unittest
from autonomy.metrics import mean_absolute_error, root_mean_square_error, success_summary, time_to_collision
from autonomy.types import ControlCommand, LeadVehicleObservation, Source, Stamp, kmh_to_mps, mps_to_kmh


class MetricTests(unittest.TestCase):
    def test_units(self):
        self.assertEqual(kmh_to_mps(36), 10)
        self.assertEqual(mps_to_kmh(10), 36)
        with self.assertRaises(ValueError):
            kmh_to_mps(float("inf"))

    def test_known_errors(self):
        self.assertEqual(mean_absolute_error([-3, 4]), 3.5)
        self.assertAlmostEqual(root_mean_square_error([-3, 4]), (12.5) ** 0.5)

    def test_empty_data(self):
        self.assertIsNone(mean_absolute_error([]))
        self.assertIsNone(root_mean_square_error([]))
        self.assertIsNone(success_summary([])["rate"])
        self.assertEqual(success_summary([None]), {"successes": 0, "denominator": 0, "excluded": 1, "rate": None})

    def test_success_denominator(self):
        self.assertEqual(success_summary([True, False, None]),
                         {"successes": 1, "denominator": 2, "excluded": 1, "rate": 0.5})
        with self.assertRaises(ValueError):
            success_summary([1])

    def test_ttc(self):
        stamp = Stamp(Source.MOCK, 10, 200, True)
        self.assertEqual(time_to_collision(LeadVehicleObservation(True, True, 10, -2, stamp), 10, 200), 5)
        for exists, on_route, gap, rel in ((False, False, None, None), (True, False, 10, -2),
                                          (True, True, 10, 0), (True, True, 10, 2), (True, True, -1, -2)):
            self.assertIsNone(time_to_collision(LeadVehicleObservation(exists, on_route, gap, rel, stamp), 10, 200))
        self.assertIsNone(time_to_collision(LeadVehicleObservation(True, True, 10, -2, stamp), 11, 220))

    def test_nonfinite_errors(self):
        for function in (mean_absolute_error, root_mean_square_error):
            with self.assertRaises(ValueError):
                function([float("nan")])

    def test_bad_commands(self):
        stamp = Stamp(Source.MOCK, 10, 200, True)
        for steer, throttle, brake in ((2, 0, 0), (0, -1, 0), (0, 0.5, 0.5), (0, 0, float("nan"))):
            with self.assertRaises(ValueError):
                ControlCommand(steer, throttle, brake, stamp)

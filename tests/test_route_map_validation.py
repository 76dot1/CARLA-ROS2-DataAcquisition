"""Static-address validation, independent of a CARLA server or control loop."""
import copy
import math
from types import SimpleNamespace as NS
import unittest

from autonomy.adapters.route_map_validation import validate_route_map


class Location:
    def __init__(self, x=0., y=0., z=0.):
        self.x, self.y, self.z = x, y, z

    def distance(self, other):
        return math.dist((self.x, self.y, self.z), (other.x, other.y, other.z))


def points(curve=False):
    # A lane-centre arc with a separate map representation, not reverse lookup.
    return [dict(x_m=200*math.sin(i/100) if curve else float(i*2),
                 y_m=200*(1-math.cos(i/100)) if curve else 0., z_m=0.,
                 yaw_rad=i/100 if curve else 0., road_id=45, lane_id=-4,
                 lane_width_m=3.5, s=float(380+i*2)) for i in range(61)]


def waypoint(p):
    return NS(road_id=p['road_id'], lane_id=p['lane_id'], s=p['s'],
              lane_width=p['lane_width_m'], is_junction=False,
              transform=NS(location=Location(p['x_m'], -p['y_m'], p['z_m']),
                           rotation=NS(yaw=-math.degrees(p['yaw_rad']))))


class Map:
    def __init__(self, route, reverse_offset=0.):
        self.route = copy.deepcopy(route)
        self.offset = reverse_offset

    def get_waypoint(self, loc, project_to_road):
        assert project_to_road is False
        p = min(self.route, key=lambda p: math.hypot(loc.x-p['x_m'], loc.y+p['y_m']))
        w = waypoint(p)
        w.transform.location.x += self.offset*math.cos(p['yaw_rad'])
        w.transform.location.y -= self.offset*math.sin(p['yaw_rad'])
        return w

    def get_waypoint_xodr(self, road, lane, s):
        return next((waypoint(p) for p in self.route
                     if (p['road_id'], p['lane_id'], p['s']) == (road, lane, s)), None)


class RouteMapValidationTests(unittest.TestCase):
    def setUp(self):
        self.p = points(True)
        self.m = Map(self.p, .512542)

    def validate(self):
        return validate_route_map(self.m, self.p, Location)

    def test_straight_canonical(self):
        p = points()
        self.assertEqual(validate_route_map(Map(p), p, Location)['status'], 'PASS')

    def test_arc_canonical_and_reverse_sampling_diagnostic(self):
        r = self.validate()
        self.assertEqual(len(r['points']), 61)
        self.assertEqual(r['mode'], 'canonical_xodr')
        for p in r['points']:
            self.assertEqual(p['canonical_position_error_m'], 0)
            self.assertAlmostEqual(p['nearest_distance_m'], .512542)
            self.assertAlmostEqual(p['nearest_along_m'], .512542)
            self.assertAlmostEqual(p['nearest_cross_m'], 0)

    def test_wrong_road(self):
        self.p[10]['road_id'] = 46
        with self.assertRaisesRegex(RuntimeError, 'identity'): self.validate()

    def test_wrong_lane(self):
        self.p[10]['lane_id'] = -3
        with self.assertRaisesRegex(RuntimeError, 'identity'): self.validate()

    def test_cross_track_offset_rejected(self):
        self.p[10]['y_m'] += .2
        with self.assertRaisesRegex(RuntimeError, 'position'): self.validate()

    def test_height_offset_rejected(self):
        self.p[10]['z_m'] += .2
        with self.assertRaisesRegex(RuntimeError, 'position'): self.validate()

    def test_wrong_existing_s_rejected(self):
        self.p[10]['s'] += 2
        with self.assertRaisesRegex(RuntimeError, 'position'): self.validate()

    def test_nonexistent_s_rejected(self):
        self.p[10]['s'] = 900
        with self.assertRaisesRegex(RuntimeError, 'canonical lane/s'): self.validate()

    def test_absent_canonical_waypoint_no_fallback(self):
        self.m.get_waypoint_xodr = lambda *args: None
        with self.assertRaises(RuntimeError): self.validate()

    def test_absent_nearest_waypoint_rejected(self):
        self.m.get_waypoint = lambda *args, **kwargs: None
        with self.assertRaises(RuntimeError): self.validate()

    def test_heading_mismatch_rejected(self):
        # .001 rad is static serialized-pose agreement, not a tracking limit.
        self.p[10]['yaw_rad'] += .002
        with self.assertRaisesRegex(RuntimeError, 'heading'): self.validate()

    def test_heading_wrap(self):
        self.p[10]['yaw_rad'] += 2*math.pi
        self.assertEqual(self.validate()['status'], 'PASS')

    def test_partial_s_no_legacy_downgrade(self):
        del self.p[10]['s']
        with self.assertRaisesRegex(RuntimeError, 'partial'): self.validate()

    def test_invalid_numeric_metadata(self):
        for key in ('s', 'x_m', 'y_m', 'z_m', 'yaw_rad', 'lane_width_m'):
            for value in (None, float('nan'), float('inf'), '380'):
                with self.subTest(key=key, value=value):
                    p = copy.deepcopy(self.p); p[10][key] = value
                    with self.assertRaises(RuntimeError): validate_route_map(self.m, p, Location)

    def test_duplicate_address_rejected(self):
        self.p[10] = copy.deepcopy(self.p[9])
        with self.assertRaisesRegex(RuntimeError, 'order/direction'): self.validate()

    def test_reversed_order_rejected(self):
        self.p.reverse()
        with self.assertRaisesRegex(RuntimeError, 'order/direction'): self.validate()

    def test_returned_s_mismatch_rejected(self):
        original = self.m.get_waypoint_xodr
        def bad(*args):
            w = original(*args); w.s += .01; return w
        self.m.get_waypoint_xodr = bad
        with self.assertRaisesRegex(RuntimeError, 'canonical lane/s'): self.validate()

    def test_junction_rejected(self):
        original = self.m.get_waypoint_xodr
        def bad(*args):
            w = original(*args); w.is_junction = True; return w
        self.m.get_waypoint_xodr = bad
        with self.assertRaises(RuntimeError): self.validate()

    def test_lane_width_rejected(self):
        self.p[10]['lane_width_m'] += .1
        with self.assertRaisesRegex(RuntimeError, 'width'): self.validate()

    def test_legacy_nearest_compatibility(self):
        p = points()
        m = Map(p)
        for point in p: del point['s']
        self.assertEqual(validate_route_map(m, p, Location)['mode'], 'legacy_nearest')
        m.offset = .16
        with self.assertRaisesRegex(RuntimeError, 'legacy nearest position'):
            validate_route_map(m, p, Location)

    def test_signal_boundary_still_rejected(self):
        with self.assertRaisesRegex(RuntimeError, 'Signal boundary'):
            validate_route_map(self.m, self.p, Location, [waypoint(self.p[0])])

    def test_empty_rejected(self):
        with self.assertRaises(RuntimeError): validate_route_map(self.m, [], Location)

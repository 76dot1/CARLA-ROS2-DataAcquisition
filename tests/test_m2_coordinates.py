"""Offline coordinate contract; synthetic static metadata, not Town02 validation."""
import math
import unittest

from autonomy.sensor_coordinates import (MapGeoReference, PlanarMount, PROFILE,
                                         compass_to_yaw, wrap_yaw)
from autonomy.types import Point


class M2CoordinateTests(unittest.TestCase):
    def setUp(self):
        self.geo = MapGeoReference(0, 0, 'synthetic', PROFILE)

    def test_origin_and_altitude(self):
        self.assertEqual(self.geo.to_project(0, 0, 12), Point(0, 0, 12))
        geo = MapGeoReference(42, 2, 'static-origin', PROFILE)
        p = geo.to_project(42, 2, 3)
        self.assertAlmostEqual(p.x_m, 0)
        self.assertAlmostEqual(p.y_m, 0)
        self.assertEqual(p.z_m, 3)

    def test_north_axis_metre_scale_of_0916_profile(self):
        # Central meridian: spherical arc of one degree, R=6378137 and k=.9996.
        p = self.geo.to_project(1, 0, 0)
        self.assertEqual(p.x_m, 0)
        self.assertAlmostEqual(p.y_m, -111274.96299695626, places=6)
        self.assertAlmostEqual(self.geo.to_project(-1, 0, 0).y_m, -p.y_m)

    def test_east_west_axis_and_scale(self):
        east = self.geo.to_project(0, 1, 0)
        self.assertGreater(east.x_m, 111280)
        self.assertLess(east.x_m, 111282)
        self.assertEqual(east.y_m, 0)
        self.assertAlmostEqual(self.geo.to_project(0, -1, 0).x_m, -east.x_m)

    def test_static_opendrive_origin(self):
        xml = '<OpenDRIVE><header><geoReference><![CDATA[+proj=tmerc +lat_0=42 +lon_0=2]]></geoReference></header></OpenDRIVE>'
        self.assertEqual(MapGeoReference.from_opendrive(xml, map_id='static', projection=PROFILE),
                         MapGeoReference(42, 2, 'static', PROFILE))

    def test_no_missing_or_ambiguous_origin_fallback(self):
        for text in ('', '+lat_0=42', '+lat_0=42 +lon_0=2 +lat_0=43', '+lat_0=nan +lon_0=2'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                MapGeoReference.from_opendrive(f'<OpenDRIVE><header><geoReference>{text}</geoReference></header></OpenDRIVE>', map_id='x', projection=PROFILE)

    def test_reject_unsupported_profile_or_header_offset(self):
        with self.assertRaises(ValueError):
            MapGeoReference(42, 2, 'map', 'auto')
        with self.assertRaises(ValueError):
            MapGeoReference.from_opendrive('<OpenDRIVE><header><offset x="1"/></header></OpenDRIVE>', map_id='x', projection=PROFILE)

    def test_invalid_geodetic_coordinates(self):
        for point in ((90, 0, 0), (-90, 0, 0), (0, 181, 0), (0, 90, 0), (float('nan'), 0, 0), (0, 0, float('inf'))):
            with self.subTest(point=point), self.assertRaises(ValueError):
                self.geo.to_project(*point)

    def test_compass_cardinal_directions(self):
        # CARLA north=-Y -> internal +Y; east=+X; south=+Y -> internal -Y.
        for compass, yaw in ((0, math.pi/2), (math.pi/2, 0), (math.pi, -math.pi/2), (3*math.pi/2, -math.pi)):
            with self.subTest(compass=compass):
                self.assertAlmostEqual(compass_to_yaw(compass), yaw)

    def test_wrap_boundaries_and_full_turn(self):
        self.assertEqual(wrap_yaw(math.pi), -math.pi)
        self.assertEqual(wrap_yaw(-math.pi), -math.pi)
        self.assertAlmostEqual(compass_to_yaw(2*math.pi), compass_to_yaw(0))
        self.assertAlmostEqual(wrap_yaw(math.pi + .01), -math.pi + .01)
        self.assertAlmostEqual(wrap_yaw(-math.pi - .01), math.pi - .01)

    def test_static_imu_mount_yaw(self):
        self.assertAlmostEqual(compass_to_yaw(0, math.pi/2), 0)

    def test_antenna_mount_translation_rotates_with_vehicle(self):
        mount = PlanarMount(2, 1, 1.5)
        self.assertEqual(mount.vehicle_position(Point(12, 21, 4.5), 0), Point(10, 20, 3))
        p = mount.vehicle_position(Point(9, 22, 4.5), math.pi/2)
        self.assertAlmostEqual(p.x_m, 10)
        self.assertAlmostEqual(p.y_m, 20)
        self.assertEqual(p.z_m, 3)

    def test_nonfinite_angles_and_mount(self):
        for value in (float('nan'), float('inf'), float('-inf')):
            with self.subTest(value=value):
                with self.assertRaises(ValueError): compass_to_yaw(value)
                with self.assertRaises(ValueError): wrap_yaw(value)
                with self.assertRaises(ValueError): PlanarMount(gnss_x_m=value)

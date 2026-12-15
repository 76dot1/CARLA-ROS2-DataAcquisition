"""Opt-in installed local Map checks; never connects to a CARLA server."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(os.environ.get('URBAN_XODR'), 'Installed map dependency; set URBAN_XODR explicitly')
class UrbanMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import carla
        from autonomy.adapters.m3_urban_route import validate_urban_route
        cls.validate=staticmethod(validate_urban_route)
        cls.map=carla.Map('Town02-local',Path(os.environ['URBAN_XODR']).read_text())
        cls.doc=json.loads((ROOT/'config/m3_urban_town02_candidate.json').read_text())

    def test_json_roundtrip_and_two_successor_connections(self):
        gate=self.validate(self.map,json.loads(json.dumps(self.doc)))
        self.assertEqual(gate['transitions'],2);self.assertEqual(gate['max_canonical_error_m'],0.)

    def test_unapproved_junction_rejected(self):
        d=copy.deepcopy(self.doc);d['approved_corridor'][1][2]=999
        with self.assertRaises(ValueError):self.validate(self.map,d)

    def test_disconnected_sample_rejected(self):
        d=copy.deepcopy(self.doc);d['route'].pop(50)
        with self.assertRaises(ValueError):self.validate(self.map,d)

    def test_geometry_heading_endpoint_rejected(self):
        for change in ('x_m','yaw_rad','endpoint'):
            with self.subTest(change=change):
                d=copy.deepcopy(self.doc)
                if change=='endpoint':d['endpoint_address'][2]+=1
                else:d['route'][50][change]+=1
                with self.assertRaises(ValueError):self.validate(self.map,d)

    def test_legacy_gate_still_rejects_this_junction(self):
        import carla
        from autonomy.adapters.route_map_validation import validate_route_map
        with self.assertRaises((RuntimeError,ValueError)):
            validate_route_map(self.map,self.doc['route'],carla.Location,[])

    def test_generator_reproduces_saved_candidate_structure(self):
        spec=importlib.util.spec_from_file_location('prepare_urban',ROOT/'scripts/prepare_m3_urban.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        generated=module.build(self.map,Path(os.environ['URBAN_XODR']).read_text())
        self.assertEqual(json.loads(json.dumps(generated)),self.doc)

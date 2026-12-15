"""Installed local map only; a Client is never needed."""
import copy,os,unittest
from pathlib import Path
from autonomy.adapters.pi_straight_map import validate_geometry
from pi_straight_support import load

@unittest.skipUnless(os.environ.get('URBAN_XODR'),'Set URBAN_XODR for installed Map-only geometry')
class MapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import carla
        cls.carla=carla;cls.xodr=Path(os.environ['URBAN_XODR']).read_text()
        cls.map=carla.Map('Town02-local',cls.xodr);cls.doc=load('config/m3_pi_straight_route.json')

    def test_full_route_body_curvature_grade_and_separate_stop_room(self):
        r=validate_geometry(self.map,self.doc,self.carla.Location,self.xodr)
        self.assertGreater(r['length_m'],120);self.assertGreater(r['min_whole_body_margin_m'],1.)
        self.assertGreater(r['endpoint_cap_start_m'],109.)
        self.assertEqual(r['max_abs_grade'],0.)
        self.assertEqual(r['live_status'],'LIVE_PRECHECK_REQUIRED')

    def test_bad_map_body_and_route_are_rejected(self):
        for mutation in ('map','route','body','corridor'):
            d=copy.deepcopy(self.doc)
            if mutation=='map':d['xodr_sha256']='wrong'
            if mutation=='route':d['route'][10]['lane_id']=1
            if mutation=='body':d['body_corners_carla'][0][1]=4.
            if mutation=='corridor':d['approved_corridor']=[[12,1,0,-1]]
            with self.assertRaises((ValueError,RuntimeError)):validate_geometry(self.map,d,self.carla.Location,self.xodr)

    def test_live_stop_waypoint_near_route_blocks(self):
        stop=self.map.get_waypoint_xodr(12,-1,50.)
        with self.assertRaises(RuntimeError):validate_geometry(self.map,self.doc,self.carla.Location,self.xodr,[stop])

if __name__=='__main__':unittest.main()

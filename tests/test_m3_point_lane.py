from dataclasses import replace
from pathlib import Path
import math,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze_m3_point_lane import point_lane
from autonomy.types import EgoState,Point,Source,Stamp
from autonomy.route import Route
from autonomy.m3_raw import SensorMount


class PointLaneTests(unittest.TestCase):
    def setUp(self):
        self.ego=EgoState(Point(0,0),5,0,Stamp(Source.SENSOR,1,20,True))
        self.route=Route([Point(x,0) for x in range(101)])
        self.mount=SensorMount((2.5399018287658692,0.,.8),(0.,0.,0.))
    def test_actual_close_hit_is_inside_unchanged_four_metre_lane(self):
        p=point_lane((19.58969478571371,.7634116479039473,1.36285869191952),self.ego,self.route,self.mount,2.)
        self.assertAlmostEqual(22.12959661447958,p['ego_longitudinal_m'])
        self.assertAlmostEqual(-.7634116479039473,p['lane_center_offset_m'])
        self.assertTrue(p['keep'])  # Regression of limitation, NOT correction PASS.
    def test_outside_and_exact_boundary(self):
        self.assertFalse(point_lane((20,2.01,0),self.ego,self.route,self.mount,2)['keep'])
        self.assertTrue(point_lane((20,2,0),self.ego,self.route,self.mount,2)['keep'])
    def test_yaw_and_sensor_mount_transform(self):
        ego=replace(self.ego,yaw_rad=math.pi/2)
        route=Route([Point(0,y) for y in range(101)])
        p=point_lane((20,1,0),ego,route,self.mount,2)
        self.assertAlmostEqual(1,p['world_x_m']);self.assertAlmostEqual(-1,p['lane_center_offset_m'])
        self.assertTrue(p['keep'])
    def test_behind_or_past_route_not_forward_corridor(self):
        self.assertFalse(point_lane((-10,0,0),self.ego,self.route,self.mount,2)['keep'])
        self.assertFalse(point_lane((110,0,0),self.ego,self.route,self.mount,2)['keep'])
    def test_no_gt_input(self):
        with self.assertRaises(TypeError):point_lane((20,0,0),self.ego,self.route,self.mount,2,gt_gap=20)

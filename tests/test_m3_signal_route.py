import copy,math,unittest
from types import SimpleNamespace as NS
from unittest.mock import Mock
from autonomy.adapters.m3_signal_route import canonical_signal_target


class SignalRouteGenerationTests(unittest.TestCase):
 def test_all_metadata_comes_from_same_returned_waypoint(self):
  original={'route':[dict(road_id=15,lane_id=1,s=33.71586351993748)],'lamp_world_points':[[1,2,3]]}
  saved=copy.deepcopy(original)
  w=NS(road_id=15,lane_id=1,section_id=0,s=33.71586227416992,lane_width=4.,is_junction=False,
       transform=NS(location=NS(x=10.,y=20.,z=0.),rotation=NS(yaw=90.)))
  m=Mock();m.get_waypoint_xodr.return_value=w
  result=canonical_signal_target(m,original)
  m.get_waypoint_xodr.assert_called_once_with(15,1,33.71586351993748)
  self.assertEqual(original,saved);self.assertEqual(result['lamp_world_points'],original['lamp_world_points'])
  self.assertEqual(result['route'][0],dict(x_m=10.,y_m=-20.,z_m=0.,yaw_rad=-math.pi/2,
      road_id=15,lane_id=1,section_id=0,s=w.s,lane_width_m=4.,is_junction=False))
  self.assertEqual(result['route_generation'][0]['delta_s'],w.s-original['route'][0]['s'])
 def test_missing_address_is_not_fallback(self):
  m=Mock();m.get_waypoint_xodr.return_value=None
  with self.assertRaises(RuntimeError):canonical_signal_target(m,{'route':[dict(road_id=1,lane_id=1,s=2)]})

if __name__=='__main__':unittest.main()

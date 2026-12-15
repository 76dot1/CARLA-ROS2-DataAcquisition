import unittest,math
from autonomy.m3_signal_shadow import camera_points,sensor_roi,phase_at,roi_pixels
from autonomy.m3_raw import RgbSpec
from autonomy.types import EgoState,Point,Stamp,Source
class SignalShadowTests(unittest.TestCase):
 def ego(self,source=Source.DERIVED):return EgoState(Point(10,-20,0),0,0,Stamp(source,1.,20,True))
 def test_world_mount(self):self.assertEqual(camera_points([(21.5,20,2)],self.ego()),[(10.,0.,0.)])
 def test_projection(self):self.assertEqual(sensor_roi([(21.5,19,1),(21.5,21,3)],self.ego(),RgbSpec(100,100,90),20,1.),(45,45,55,55))
 def test_provenance(self):
  with self.assertRaises(ValueError):sensor_roi([],self.ego(),RgbSpec(100,100,90),21,1.)
 def test_gt_rejected(self):
  with self.assertRaises(ValueError):camera_points([],self.ego(Source.GROUND_TRUTH))
 def test_transition(self):
  self.assertTrue(phase_at(60)['transition']);self.assertFalse(phase_at(65)['transition']);self.assertEqual(phase_at(92)['subset'],'holdout')
 def test_fixed_schedule(self):self.assertEqual([phase_at(i)['command'] for i in [0,60,120,180]],['RED','YELLOW','GREEN','GREEN'])
 def test_missing(self):self.assertEqual(roi_pixels(b'',100,None),[])
 def test_clipped(self):self.assertIsNone(sensor_roi([(10,20,2),(11,20,3)],self.ego(),RgbSpec(100,100,90),20,1.))
 def test_pixels(self):self.assertEqual(roi_pixels(bytes([1,2,3,255]),1,(0,0,1,1)),[(3,2,1)])
if __name__=='__main__':unittest.main()

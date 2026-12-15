import json,unittest,tempfile
from pathlib import Path
import numpy as np
from autonomy.route import Route
from autonomy.types import Point
from autonomy.m3_urban_surface import fit,rebuild
from autonomy.m3_raw import SensorMount
from types import SimpleNamespace as NS

class SurfaceTests(unittest.TestCase):
 def setUp(self):
  self.route=Route([Point(0,0,0),Point(40,0,0)])
  self.identity=dict(valid=True,coordinate_frame='project_world_y_left',frame=1,time=.05)
 def runfit(self,xy,origin=(0,4,0),**kw):
  return fit([dict(id=i,world=[x,y,1]) for i,(x,y) in enumerate(xy)],origin,self.route,0,self.identity,**kw)
 def test_rear_line_independent(self):
  r=self.runfit([(10,y) for y in np.linspace(-.8,.8,12)],origin=(0,0,0))
  self.assertEqual(r['status'],'TEMPORARY_SURFACE_ESTIMATE');self.assertAlmostEqual(r['gap_m'],10,places=2)
 def test_l_shape_independent(self):
  r=self.runfit([(10,y) for y in np.linspace(-1,1,10)]+[(x,1) for x in np.linspace(10.3,14,12)])
  self.assertTrue(any(m['surface_kind']=='REAR_AND_SIDE' for m in r['models']))
  self.assertTrue(any(m['gap_m'] is not None and abs(m['gap_m']-10)<.1 for m in r['models']))
 def test_side_only_no_rear(self):
  r=self.runfit([(x,1) for x in np.linspace(10,14,14)])
  self.assertIsNone(r['gap_m'])
 def test_close_small_points_retained(self):
  r=self.runfit([(10,y) for y in np.linspace(-.8,.8,20)]+[(5,.4),(5,.6)],origin=(0,0,0))
  self.assertTrue(any(m['unexplained_nearer_ids'] for m in r['models']))
  self.assertIsNone(r['gap_m'])
 def test_degenerate(self):
  r=self.runfit([(10,0)]*8);self.assertEqual(r['reason'],'DEGENERATE_POINT_SPREAD')
 def test_identity(self):
  self.identity['valid']=False;r=self.runfit([(10,0)]*8);self.assertEqual(r['reason'],'INVALID_SOURCE_OR_COORDINATE')
 def test_optimization_stop_not_success(self):
  r=self.runfit([(10,y) for y in np.linspace(-.8,.8,12)],max_nfev=1)
  self.assertIsNone(r['gap_m']);self.assertTrue(all(m['reason']=='OPTIMIZATION_INCOMPLETE' for m in r['models']))
 def test_json_no_gt(self):
  r=self.runfit([(10,y) for y in np.linspace(-.8,.8,12)],origin=(0,0,0))
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'result.json'
   with p.open('x') as f:json.dump(r,f,allow_nan=False)
   data=json.loads(p.read_text());self.assertFalse(data['control_valid']);self.assertIsNone(data['relative_speed_mps'])

 def test_raw_ray_frame_and_y_right_conversion(self):
  raw=dict(depth_m=10.,azimuth_rad=0.,altitude_rad=0.,velocity_mps=0.)
  packet=dict(stamp=dict(frame=1,timestamp_s=.05),detections=[raw])
  support=[dict(index=0,raw=raw)]
  ego=NS(position=Point(1,2,0),yaw_rad=0.)
  points,origin=rebuild(support,packet,ego,SensorMount((0,0,1),(0,90,0)),self.identity)
  np.testing.assert_allclose(points[0]['world'],[1,-8,1],atol=1e-8)
  np.testing.assert_allclose(origin,[1,2,1])
  packet['stamp']['frame']=2
  with self.assertRaisesRegex(ValueError,'SOURCE_MISMATCH'):rebuild(support,packet,ego,SensorMount((0,0,1),(0,90,0)),self.identity)
  packet['stamp']['frame']=1;packet['sensor_id']='other'
  with self.assertRaisesRegex(ValueError,'SENSOR_ID_OR_SOURCE_MISMATCH'):rebuild(support,packet,ego,SensorMount((0,0,1),(0,90,0)),self.identity)

 def test_gt_source_rejected(self):
  self.identity['source']='ground_truth'
  self.assertEqual(self.runfit([(10,0)]*8)['reason'],'INVALID_SOURCE_OR_COORDINATE')

 def test_background_diagnostics_and_parameter_correlation(self):
  r=self.runfit([(10,y) for y in np.linspace(-.8,.8,12)]+[(30,8)],origin=(0,0,0))
  self.assertTrue(any(p['status']=='OUTSIDE_ROUTE_CORRIDOR' for p in r['point_diagnostics']))
  self.assertTrue(all('jacobian_singular_values' in m for m in r['models']))
  self.assertFalse(r['control_valid'])

 def test_branch_ambiguity(self):
  self.route=Route([Point(0,0,0),Point(20,0,0),Point(20,.02,0),Point(0,.02,0)])
  r=self.runfit([(10,y) for y in np.linspace(-.005,.005,8)])
  self.assertIsNone(r['gap_m'])
  self.assertTrue(any(p['status']=='AMBIGUOUS_ROUTE_BRANCH' for p in r['point_diagnostics']))

 def test_front_defaults_unchanged(self):
  from autonomy.adapters.m3_front_adapter import front_specs
  cfg=front_specs([(x,y,z) for x in (-2.,2.) for y in (-1.,1.) for z in (0.,1.5)])
  self.assertEqual(cfg['rgb'][1]['fov'],'90')
  self.assertEqual(cfg['radar'][1]['horizontal_fov'],'30')
  self.assertEqual(cfg['radar'][1]['points_per_second'],'1500')

if __name__=='__main__':unittest.main()

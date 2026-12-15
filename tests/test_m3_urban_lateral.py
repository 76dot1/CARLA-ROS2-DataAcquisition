import copy,json,tempfile,unittest
from pathlib import Path
import numpy as np
from autonomy.route import Route
from autonomy.types import Point
from autonomy.m3_urban_lateral import LateralTrack,initial_family,compatible,axes,observations

def obs(rear=True,side=True,a=10,b=1,heading=0,sensor='a'):
 return dict(identity=dict(sensor_id=sensor,frame=10,direction='front'),candidate=0,model=0,heading=heading,a=a if rear else None,b=b if side else None,
  sign=1,rear=rear,side=side,width_range=[1.,2.2],rear_v_range=[-.5,.5],anchor=[10.,.5],support_points=[],point_ids=list(range(6)),score=.01)
def route():return Route([Point(0,0,0),Point(100,0,0)])
class Tests(unittest.TestCase):
 def test_two_planes_rank_and_width_ambiguity(self):
  o=obs();f=initial_family(o);self.assertEqual(len(f),3)
  H=np.array([[1,0,0],[0,1,.5]]);self.assertEqual(np.linalg.matrix_rank(H),2)
  for p in f:self.assertAlmostEqual(p['xy'][0],10);self.assertAlmostEqual(p['xy'][1]+p['width']/2,1)
  self.assertGreater(max(p['xy'][1] for p in f)-min(p['xy'][1] for p in f),.5)
 def test_side_no_parallel_position_and_no_rear_restamp(self):
  t=LateralTrack(route());a=t.update(1,[[obs(False)]],0);self.assertIsNone(a['estimate']);self.assertEqual(a['state'],'SIDE_PARTIAL')
  t.update(1.1,[[obs()]],0);a=t.update(1.2,[[obs(False,b=1.1)]],0)
  self.assertEqual(a['last_rear_time'],1.1);self.assertEqual(a['last_side_time'],1.2);self.assertAlmostEqual(a['estimate']['xy'][0],10)
  self.assertIsNone(t.update(1.5,[[obs(False)]],0)['estimate'])
  self.assertTrue(t.update(1.6,[[obs()]],0)['current_rear'])
 def test_near_object_sensor_conflict(self):
  t=LateralTrack(route());a=t.update(1,[[obs()],[obs(a=3,sensor='b')]],0)
  self.assertEqual(a['state'],'AMBIGUOUS');self.assertIsNone(a['estimate'])
 def test_origin_shift_and_direction(self):
  a=obs();b=obs(a=10.1,sensor='b');before=compatible(a,b)
  for o in (a,b):
   u,v=axes(o['heading']);shift=np.array([100,-200]);o['anchor']=(np.array(o['anchor'])+shift).tolist();o['a']+=float(u@shift);o['b']+=float(v@shift)
  self.assertEqual(compatible(a,b),before)
  f=initial_family(obs(heading=np.pi/2));self.assertAlmostEqual(f[0]['xy'][1],10)
 def test_causal_json_and_source_order(self):
  outputs=[]
  for future in (obs(a=11),obs(a=50)):
   t=LateralTrack(route());prefix=[t.update(1,[[obs()]],0),t.update(1.1,[],0)];t.update(1.2,[[future]],0);outputs.append(prefix)
  self.assertEqual(outputs[0],outputs[1]);self.assertFalse(outputs[0][0]['control_valid'])
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'o.json';p.write_text(json.dumps(outputs[0],allow_nan=False));self.assertEqual(json.loads(p.read_text()),outputs[0])
  with self.assertRaises(ValueError):t.update(1.2,[],0)
 def test_centered_rejection_revalidated_with_raw_support(self):
  xy=[[10,-.5],[10,0],[10,.5],[11,1],[12,1],[13,1]]
  pts=[dict(id=i,world=p+[0]) for i,p in enumerate(xy)]
  model=dict(parameters=dict(heading_rad=0,rear_plane=10,side_plane=1,side_sign=1),rear_ids=[0,1,2],side_ids=[3,4,5],rear_identified=True,side_identified=True,optimizer_success=True,unexplained_nearer_ids=[],points=[dict(point_id=i,residual_m=0,ray_earlier_surface_m=0) for i in range(6)],score=0,reason='SIDE_ROUTE_WIDTH_ASSUMPTION_CONFLICT')
  c=dict(candidate=dict(raw_detection_index=0),observation=dict(models=[model]));identity=dict(valid=True,coordinate_frame='project_world_y_left')
  oo,rr=observations(c,pts,np.array([0,3,0]),identity);self.assertEqual(len(oo),1);self.assertEqual(rr,[])
  model['unexplained_nearer_ids']=[9];oo,rr=observations(c,pts,np.array([0,3,0]),identity);self.assertFalse(oo);self.assertEqual(rr[0]['reason'],'UNEXPLAINED_NEARER_OBJECT')
 def test_bad_identity_and_incomplete_fit(self):
  with self.assertRaises(ValueError):observations({},[],np.zeros(3),dict(valid=False,coordinate_frame='project_world_y_left'))
  a=obs();a['anchor']=[-100,-100];b=obs(sensor='b');self.assertFalse(compatible(a,b))
if __name__=='__main__':unittest.main()

import unittest,json,tempfile
from pathlib import Path
from autonomy.m3_urban_temporal import SurfaceTrack
P=dict(position_gate_m=.6,max_path_speed_mps=2,heading_gate_deg=20,prediction_hold_s=.3)
def rear(gap=8,index=1,points=(1,2,3,4,5,6)):
 m=dict(gap_m=gap,reason=None,score=.02,rear_center=dict(route_s_m=gap+10,world_xy_m=[gap+10,0]),parameters=dict(heading_rad=0,side_plane=0),optimizer_success=True,side_identified=True,supporting_point_count=6,unexplained_nearer_ids=[],surface_kind='REAR_AND_SIDE')
 return dict(point_ids=list(points),candidate=dict(raw_detection_index=index),observation=dict(status='TEMPORARY_SURFACE_ESTIMATE',gap_m=gap,models=[m]))
class TrackTests(unittest.TestCase):
 def test_causal_prediction_expires_without_restamp(self):
  t=SurfaceTrack(P);self.assertEqual(t.update(1,[rear()])['state'],'MEASURED_REAR')
  a=t.update(1.1,[]);self.assertEqual(a['state'],'PREDICTED');self.assertEqual(a['last_full_rear_measurement_time'],1)
  self.assertEqual(t.update(1.31,[])['state'],'LOST')
 def test_candidate_index_not_identity_and_nearer_alternative_retained(self):
  t=SurfaceTrack(P);t.update(1,[rear()]);self.assertEqual(t.update(1.1,[rear(8.1,99)])['state'],'MEASURED_REAR')
  a=t.update(1.2,[rear(),rear(3,2,(7,8,9,10,11,12))]);self.assertEqual(a['state'],'AMBIGUOUS');self.assertIsNone(a['gap_m'])
 def test_source_order_and_json(self):
  t=SurfaceTrack(P);a=t.update(1,[rear(),rear(index=5)])
  self.assertEqual(a['current_rear_hypotheses'],1);self.assertFalse(a['control_valid']);self.assertIsNone(a['velocity'])
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'result.json';p.write_text(json.dumps(a,allow_nan=False));self.assertEqual(json.loads(p.read_text())['state'],'MEASURED_REAR')
  with self.assertRaises(ValueError):t.update(1,[])
 def test_side_does_not_refresh_rear(self):
  t=SurfaceTrack(P);t.update(1,[rear()]);s=rear();s['observation']['status']='NO_ESTIMATE';s['observation']['models'][0]['surface_kind']='SIDE_ONLY'
  a=t.update(1.1,[s]);self.assertEqual(a['state'],'SIDE_ONLY');self.assertEqual(a['last_full_rear_measurement_time'],1);self.assertEqual(a['last_any_surface_time'],1.1);self.assertIsNone(a['gap_m'])
if __name__=='__main__':unittest.main()

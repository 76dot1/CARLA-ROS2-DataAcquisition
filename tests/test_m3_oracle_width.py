import math,json,tempfile,unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from diagnose_m3_oracle_width import center_with_width,selected_surface
class Tests(unittest.TestCase):
 def test_straight_width_changes_only_normal_position(self):
  p=dict(rear=True,side=True,heading=0,a=10,b=2,sign=1)
  self.assertEqual(center_with_width(p,2).tolist(),[10,1]);self.assertEqual(center_with_width(p,1).tolist(),[10,1.5])
 def test_rotated_sign(self):
  p=dict(rear=True,side=True,heading=math.pi/2,a=10,b=2,sign=-1)
  xy=center_with_width(p,2);self.assertAlmostEqual(xy[0],-3);self.assertAlmostEqual(xy[1],10)
 def test_old_surface_not_reused(self):
  self.assertIsNone(selected_surface([],dict(current_rear=False)))
  with self.assertRaises(ValueError):center_with_width(dict(rear=False,side=True),2)
 def test_json_and_invalid_width(self):
  p=dict(rear=True,side=True,heading=0,a=10,b=2,sign=1)
  with self.assertRaises(ValueError):center_with_width(p,float('nan'))
  with tempfile.TemporaryDirectory() as tmp:
   f=Path(tmp)/'result.json';f.write_text(json.dumps(dict(diagnostic='ORACLE_WIDTH_DIAGNOSTIC',xy=center_with_width(p,2).tolist()),allow_nan=False));self.assertEqual(json.loads(f.read_text())['xy'],[10,1])
if __name__=='__main__':unittest.main()

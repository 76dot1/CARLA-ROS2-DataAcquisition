import unittest,tempfile,json
from pathlib import Path
from unittest.mock import patch, Mock
from types import SimpleNamespace
from autonomy.adapters.m3_signal_prepare_smoke import PrepareSmokeAdapter, normalize_json_structure
class SmokeTests(unittest.TestCase):
 def test_isolation_a_twenty_ticks_without_follow_rpc_or_extra_sleep(self):
  with tempfile.TemporaryDirectory() as d:
   a=PrepareSmokeAdapter(Path(d));world=Mock();a._world=world
   world.tick.side_effect=list(range(100,120))
   world.get_snapshot.side_effect=[SimpleNamespace(frame=f,timestamp=SimpleNamespace(delta_seconds=.05)) for f in range(100,120)]
   # Keep pacing in its existing boundary; fake only the pacer clock/wait for this test.
   a.pacer=Mock();a.pacer.request.side_effect=lambda fn:(fn(),{})
   with patch.object(a,'follow_view') as follow,patch('time.sleep') as sleep:
    self.assertEqual([a.tick() for _ in range(20)],list(range(100,120)))
    follow.assert_not_called();sleep.assert_not_called()
   self.assertEqual(a.pacer.request.call_count,20)
   self.assertEqual(world.tick.call_count,20)
   self.assertEqual(world.get_snapshot.call_count,20)
   self.assertEqual(len(world.mock_calls),40)
   a.log.close()
   events=[json.loads(x) for x in (Path(d)/'rpc.jsonl').read_text().splitlines()]
   skipped=[x for x in events if x['operation']=='FOLLOW_VIEW_SKIPPED']
   self.assertEqual([x['iteration'] for x in skipped],list(range(1,21)))
 def test_one_call_no_retry(self):
  with tempfile.TemporaryDirectory() as d:
   a=PrepareSmokeAdapter(Path(d));calls=[]
   def fail():calls.append(1);raise RuntimeError('test')
   with self.assertRaises(RuntimeError):a.call('rpc',fail)
   a.log.close();self.assertEqual(calls,[1]);self.assertEqual([json.loads(x)['state'] for x in (Path(d)/'rpc.jsonl').read_text().splitlines()],['BEGIN','EXCEPTION'])
 def test_base_only(self):
  with tempfile.TemporaryDirectory() as d:
   a=PrepareSmokeAdapter(Path(d))
   with patch('autonomy.adapters.m3_signal_prepare_smoke.CarlaAdapter.prepare',return_value={'ok':True}) as base,patch('autonomy.adapters.m2_control_adapter.M2ControlAdapter.prepare') as sensors:
    a.prepare({});self.assertEqual(base.call_count,1);sensors.assert_not_called()
   a.log.close()
class StaticTargetTests(unittest.TestCase):
 def target(self):
  return dict(signal_id=28,road=5,lane=-1,stop_world=[114.082748,191.604538,0.],
              lamp_world_points=[(1.,2.,3.),(4.,5.,6.)],
              route=[dict(s=39.383682,road_id=5,lane_id=-1)],signal_transform='static pose')
 def matches(self,a,b):
  return normalize_json_structure(a)==normalize_json_structure(b)
 def test_json_round_trip(self):
  native=self.target();stored=json.loads(json.dumps(native))
  self.assertNotEqual(native,stored)  # Reproduce the original failing comparison.
  self.assertTrue(self.matches(native,stored))
  self.assertIsInstance(native['lamp_world_points'][0],tuple)  # No input mutation.
 def test_nested_containers(self):
  self.assertTrue(self.matches({'x':([(1,2,3),(4,5,6)],)}, {'x':[[[1,2,3],[4,5,6]]]}))
 def test_numeric_mismatch(self):
  for value in (1.001,1.0000000000000002):
   other=json.loads(json.dumps(self.target()));other['lamp_world_points'][0][0]=value
   self.assertFalse(self.matches(self.target(),other))
  other=self.target();other['stop_world'][0]+=0.001
  self.assertFalse(self.matches(self.target(),other))
 def test_identity_mismatch(self):
  for field,value in [('signal_id',29),('road',6),('lane',1),('signal_transform','other pose')]:
   with self.subTest(field=field):
    other=self.target();other[field]=value
    self.assertFalse(self.matches(self.target(),other))
 def test_missing_extra_field(self):
  other=self.target();del other['stop_world']
  self.assertFalse(self.matches(self.target(),other))
  other=self.target();other['extra_identity']='changed'
  self.assertFalse(self.matches(self.target(),other))
 def test_scalars_and_order_unchanged(self):
  for value in (None,True,1,1.001,'1'):
   self.assertIs(normalize_json_structure(value),value)
  self.assertFalse(self.matches([(1,2),(3,4)],[[3,4],[1,2]]))
if __name__=='__main__':unittest.main()

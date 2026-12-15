import sys,json,hashlib,unittest
from pathlib import Path
sys.path.insert(0,'src')
from replay_helpers import configs,decode,downstream
from autonomy.m3_vehicle_detection import VehicleShadowResult
C=Path(__file__).parent;plan=json.loads((C/'plan.json').read_text())
class Boundaries(unittest.TestCase):
 def test_fixed_input_set(self):
  self.assertEqual(len(plan['images']),20);self.assertEqual(plan['resolutions'],[384,512]);self.assertEqual(plan['normal_benchmark_calls'],60)
  for x in plan['images']:
   self.assertEqual(hashlib.sha256(Path(x['rgb'].replace(chr(92),'/')).read_bytes()).hexdigest(),x['sha256']);self.assertEqual(Path(x['rgb'].replace(chr(92),'/')).stat().st_size,3686400)
 def test_source_stamp_and_saved_core_replay(self):
  for x in plan['images'][:4]:
   d=x['context'];new=downstream(x,decode(VehicleShadowResult,d['detector']['detection']))
   self.assertEqual(new['selection']['observation'],d['selection']['observation']);self.assertEqual(new['selection']['candidate_index'],d['selection']['candidate_index']);self.assertEqual(json.loads(json.dumps(new['trace'])),d['selector_trace'])
 def test_all_configs_original_shape(self):
  for x in plan['images']:
   c=configs(x)[0];self.assertEqual((c.spec.width,c.spec.height),(1280,720))
 def test_all_replay_contexts(self):
  from dataclasses import replace
  from autonomy.types import Stamp,Source
  template=decode(VehicleShadowResult,plan['images'][0]['context']['detector']['detection'])
  for x in plan['images']:
   c=configs(x)[0];origin=replace(template.origin,sensor_id=c.sensor_id,config_reference=c.reference,stamp=Stamp(Source.SENSOR,x['timestamp'],x['frame'],True))
   d=replace(template,origin=origin,candidates=(),raw_detections=())
   b=downstream(x,d)
   if x['scope']=='FULL_SELECTOR':self.assertFalse(b['selection']['observation']['exists'])
 def test_live_default_unchanged(self):
  text=Path('src/autonomy/adapters/m3_detector_adapter.py').read_text();self.assertIn("resolution=384",text);self.assertNotIn('shape=(512',text)
if __name__=='__main__':unittest.main()

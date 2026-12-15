"""Real RED runner/load/backend/scheduler; only model and external sensors doubled."""
import contextlib,hashlib,json,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from autonomy.m3_detector_input import DetectorInput
from autonomy.adapters.m3_combined_red_adapter import RedCombinedAdapter
from autonomy.adapters import m3_detector_adapter as adapter
from autonomy.m3_raw import RgbSpec
from autonomy.m3_vehicle_detection import detector_image,image_view
from autonomy.sensor_contract import SimulationClock
from test_m3_shadow_collector import configs,rgb
from test_m3_combined_red import RedScriptedAdapter,ROOT
import test_m3_combined_red as red_tests
from test_m1_session import snapshot

class Array:
 shape=(720,1280,3)
 def reshape(self,*shape):assert shape==self.shape;return self
 def copy(self):return self
class Inner:
 def __init__(self):self.pre=None
 def to(self,device):return self
 def eval(self):return self
 def parameters(self):yield NS(device='cuda:0')
 def register_forward_pre_hook(self,hook,**kw):self.pre=hook
class Model:
 instances=[];ignore_shape=False
 def __init__(self,*,pretrain_weights,device,resolution):
  assert resolution==384;self.model=NS(model=Inner(),postprocess=Inner());self.calls=[];self.instances.append(self)
 def predict(self,array,*,threshold,include_source_image,shape=None):
  assert threshold==.05 and include_source_image is False and array.shape==(720,1280,3)
  self.calls.append(shape);s=384 if self.ignore_shape or shape is None else shape[0]
  self.model.model.pre(None,(NS(shape=(1,3,s,s),dtype='float32'),))
  self.model.postprocess.pre(None,(),{'target_sizes':NS(shape=(1,2))})
  return NS(xyxy=[[600.,380.,680.,455.]],confidence=[.7],class_id=[3])
TORCH=NS(float32='float32',cuda=NS(is_available=lambda:True,synchronize=lambda:None),inference_mode=contextlib.nullcontext)
MODULES={'numpy':NS(uint8='uint8',frombuffer=lambda *a,**k:Array()),'torch':TORCH,'rfdetr':NS(RFDETRNano=Model),'rfdetr.assets.coco_classes':NS(COCO_CLASSES={3:'car'})}
class InputTests(unittest.TestCase):
 def test_no_silent_fallback_or_precision_change(self):
  m=Model(pretrain_weights='',device='cuda',resolution=384);i=DetectorInput(m,TORCH,512);m.ignore_shape=True
  with self.assertRaisesRegex(RuntimeError,'shape/FP32'):i.predict(Array())
  with self.assertRaisesRegex(RuntimeError,'shape/FP32'):i._forward(None,(NS(shape=(1,3,512,512),dtype='float16'),))
 def run_case(self,res=384,fail=False):
  with tempfile.TemporaryDirectory() as td:
   path=Path(td);w=path/'weights';w.write_bytes(b'offline-weight-double');out=path/'run';m=red_tests.RedTests().module();instances=[]
   class Wired(RedScriptedAdapter):
    def load_and_warm(self,weights):
     self.front_folder=self.output/'front';self.front_configs=(replace(configs()[0],spec=RgbSpec(1280,720,90.)),configs()[1])
     packet=replace(rgb(2000),width=1280,height=720,payload=bytes(1280*720*4))
     self.bridge.latest=packet;self.clock=lambda:SimulationClock(100.,2000);self.gpu_sample=lambda label:None
     RedCombinedAdapter.load_and_warm(self,weights)
     # Normal worker uses the very same backend created above; no success mock.
     image=detector_image(image_view(packet,self.front_configs[0],self.clock(),max_image_bytes=len(packet.payload)),'RGB')
     batch=self.scheduler._backend.detect(image)
     assert batch.origin.stamp==packet.stamp and batch.detections[0].bbox_xyxy_px==(600.,380.,680.,455.)
     self.scheduler.finish(3)
   def factory(*args,**kw):
    a=Wired(*args,**kw);a.fail_vehicle=fail;instances.append(a);return a
   baseline=snapshot();baseline['settings']['fixed_delta_seconds']=None
   class Observer:
    def snapshot(self,host):return baseline
   with patch.dict('sys.modules',MODULES),patch.object(adapter,'WEIGHT_SHA256',hashlib.sha256(w.read_bytes()).hexdigest()),patch.object(m,'CombinedAdapter',factory),patch.object(m,'SessionObserver',Observer):
    r=m.execute(out,'offline',str(w),ROOT/'config/m3_combined_red_scenario.json',detector_input=res)
   self.assertEqual('FAIL' if fail else 'PASS_PENDING_SERVER_EXIT',r['status'],r['errors'])
   stored=json.loads((out/'result.json').read_text());record=stored['model'];self.assertEqual(res,record['input_override']['requested_resolution']);self.assertEqual([1,3,res,res],record['input_override']['applied_shape']);self.assertEqual(10,record['warmup_forward_calls']);self.assertEqual(11,record['input_override']['forward_calls'])
   self.assertEqual([None if res==384 else (512,512)]*11,Model.instances[-1].calls)
   rows=[json.loads(x) for x in (out/'control.jsonl').read_text().splitlines()];self.assertTrue(rows);self.assertTrue(instances[0].closed)
   if fail:self.assertIn('INJECTED_VEHICLE_COMMAND_FAILURE',r['errors'][0]);self.assertFalse(rows[-1]['cycle_completed'])
   else:self.assertTrue(any(x['control_mode']=='NORMAL' for x in rows));self.assertTrue(any(x['control_mode']=='STARTUP' for x in rows))
   warm=json.loads((out/'model-warmup.json').read_text());self.assertEqual(10,warm['input_override']['forward_calls'])
 def test_default384_real_runner_load_warm_normal_writer(self):self.run_case()
 def test_override512_real_runner_load_warm_normal_writer(self):self.run_case(512)
 def test_512_command_failure_persists(self):self.run_case(512,True)
 def test_cli_passes_explicit_argument(self):
  import ast
  tree=ast.parse((ROOT/'scripts/run_m3_combined_red.py').read_text());calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='execute'];self.assertTrue(any(any(k.arg=='detector_input' and isinstance(k.value,ast.Attribute) and k.value.attr=='detector_input' for k in n.keywords) for n in calls))
if __name__=='__main__':unittest.main()

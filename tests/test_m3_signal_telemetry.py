"""Actual metadata builder/writer and main finally path, without CARLA/API."""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from autonomy.adapters.m3_signal_adapter import SignalShadowAdapter

class MethodSensor:
 id=139
 parent=NS(id=135)
 is_alive=True
 attributes={'image_size_x':'1280','sensor_tick':'0.0'}
 def is_listening(self):return False

class PropertySensor(MethodSensor):
 @property
 def is_listening(self):return False

class BrokenSensor(MethodSensor):
 def is_listening(self):raise RuntimeError('diagnostic unavailable')

class TelemetryTests(unittest.TestCase):
 def module(self):
  spec=importlib.util.spec_from_file_location('no_listen_test_runner',Path(__file__).resolve().parents[1]/'scripts/run_m3_signal_rgb_no_listen.py')
  module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

 def run_main(self,sensor,write_failure=False,close_failure=False):
  module=self.module()
  target={'signal_id':28,'road':5,'lane':-1,'route':[]}
  original_read=Path.read_text
  def read_fixture(path,*args,**kwargs):
   if str(path).replace('\\','/').endswith('m3signal-20260928-shadow-01/selected-target.json'):return json.dumps(target)
   return original_read(path,*args,**kwargs)
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)/'run';a=SignalShadowAdapter(out,listen_rgb=False);a.camera=sensor
   a._vehicle=NS(id=135);a._sensors=[sensor];a.tick_timings=[{}]*20
   a.connect=Mock();a.inspect_target=Mock(return_value=[target]);a.setup_signal=Mock()
   a.prepare=Mock(return_value={});a.safe=Mock()
   a.close=Mock(side_effect=RuntimeError('close failure')) if close_failure else Mock(return_value={'ok':True,'signal_restore_errors':[]})
   snapshot={'settings':{'fixed_delta_seconds':None}}
   original_write=module.write
   def writer(path,value):
    if write_failure and path.name=='prepare-metadata.json':raise OSError('forced metadata write failure')
    original_write(path,value)
   with patch.object(Path,'read_text',autospec=True,side_effect=read_fixture),patch.object(module,'SignalShadowAdapter',return_value=a),patch.object(module,'SessionObserver') as observer,patch.object(module,'validate_snapshot'),patch.object(module,'compare_snapshots',return_value={'ok':True}),patch.object(module,'runtime_window',side_effect=RuntimeError('forced before first runtime tick')) as runtime,patch.object(module,'write',side_effect=writer),patch.object(module.sys,'argv',['runner',str(out)]),contextlib.redirect_stdout(io.StringIO()):
    observer.return_value.snapshot.return_value=snapshot
    code=module.main()
   result=json.loads((out/'result.json').read_text())
   self.assertEqual(code,1);self.assertEqual(result['status'],'FAIL')
   self.assertTrue(result['errors']);self.assertTrue(all(isinstance(e,str) for e in result['errors']))
   a.close.assert_called_once();a.safe.assert_called_once()
   self.assertTrue((out/'post.json').exists())
   json.dumps(result,allow_nan=False)
   metadata=json.loads((out/'prepare-metadata.json').read_text()) if (out/'prepare-metadata.json').exists() else None
   return result,metadata,runtime.call_count

 def assert_primitive_metadata(self,sensor):
  result,metadata,calls=self.run_main(sensor)
  self.assertEqual(calls,1)
  t=metadata['rgb_before_runtime']
  self.assertIs(t['listening'],False);self.assertIs(t['alive'],True)
  self.assertIs(type(t['actor_id']),int);self.assertEqual(t['parent_id'],135)
  self.assertEqual(t['callbacks'],0)
  self.assertEqual(t,result['rgb_before_runtime'])

 def test_method_binding_prepare_metadata_real_writer(self):self.assert_primitive_metadata(MethodSensor())
 def test_property_binding_prepare_metadata_real_writer(self):self.assert_primitive_metadata(PropertySensor())
 def test_metadata_disk_error_still_persists_failure_result(self):
  result,metadata,calls=self.run_main(MethodSensor(),write_failure=True)
  self.assertIsNone(metadata);self.assertEqual(calls,0)
  self.assertIn('forced metadata write failure',''.join(result['errors']))
  self.assertIs(result['rgb_before_runtime']['listening'],False)
 def test_query_exception_does_not_publish_partial_bad_telemetry(self):
  result,metadata,calls=self.run_main(BrokenSensor())
  self.assertIsNone(metadata);self.assertEqual(calls,0)
  self.assertNotIn('rgb_before_runtime',result)
  self.assertIn('diagnostic unavailable',''.join(result['errors']))
 def test_close_exception_does_not_erase_primary_failure(self):
  result,_,_=self.run_main(MethodSensor(),close_failure=True)
  self.assertFalse(result['cleanup']['ok'])
  self.assertIn('forced before first runtime tick',''.join(result['errors']))
  self.assertIn('close failure',''.join(result['errors']))
 def test_unknown_attribute_not_silently_stringified(self):
  sensor=MethodSensor();sensor.attributes={'bad':object()}
  result,_,calls=self.run_main(sensor)
  self.assertEqual(calls,0);self.assertNotIn('rgb_before_runtime',result)
  self.assertIn('RGB attributes must be string pairs',''.join(result['errors']))

if __name__=='__main__':unittest.main()

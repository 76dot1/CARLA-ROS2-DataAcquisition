import contextlib,importlib.util,io,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from autonomy.m3_signal_collection import SignalFrameHistory
from autonomy.adapters.m3_signal_recovery import SignalRecoveryAdapter
from autonomy.types import EgoState,Point,Stamp,Source


class RecoveryTests(unittest.TestCase):
 def test_real_connect_initializes_preprepare_map_and_diagnostics(self):
  a=SignalRecoveryAdapter(Path('unused'));world=Mock();client=Mock()
  client.get_client_version.return_value=client.get_server_version.return_value='0.9.16'
  client.get_world.return_value=world
  binding=NS(Client=Mock(return_value=client))
  with patch.dict('sys.modules',carla=binding):a.connect()
  self.assertIs(a._road_map,world.get_map.return_value)
  self.assertEqual(a.route_diagnostics({'route':[]}),[])
  world.apply_settings.assert_not_called();world.spawn_actor.assert_not_called()

 def module(self):
  spec=importlib.util.spec_from_file_location('recovery_runner',Path(__file__).resolve().parents[1]/'scripts/run_m3_signal_recovery.py')
  mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod

 def test_late_rgb_uses_source_label_not_current(self):
  h=SignalFrameHistory();h.add(1,.05,label='RED');h.add(2,.1,label='GREEN')
  self.assertEqual(h.join(dict(frame=1,timestamp=.05,raw=bytes(1280*720*4)))['label'],'RED')
 def test_history_rejects_unmatched_and_duplicate(self):
  h=SignalFrameHistory(2)
  for f in (1,2,3):h.add(f,f*.05)
  self.assertEqual(h.evicted_without_rgb,[1])
  with self.assertRaisesRegex(ValueError,'outside'):h.join(dict(frame=1))
  image=dict(frame=3,timestamp=.15,raw=bytes(1280*720*4))
  with self.assertRaisesRegex(ValueError,'timestamp'):h.join(image)
  image['timestamp']=3*.05;h.join(image)
  with self.assertRaisesRegex(ValueError,'duplicate'):h.join(image)

 def run_main(self,failure=None,unknown=False):
  mod=self.module()
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);out=root/'run';target=dict(signal_id=28,road=5,lane=-1,route=[])
   rhi=dict(renderer_requested='dx11',renderer_observed=None if unknown else 'D3D11',renderer_verification='UNVERIFIED' if unknown else 'VERIFIED')
   mod.write(root/'target.json',target);mod.write(root/'rhi.json',rhi)
   a=SignalRecoveryAdapter(out);a._vehicle=NS(id=135);a._sensors=[]
   a.camera=NS(id=139,parent=a._vehicle,is_alive=True,is_listening=lambda:True,attributes={'fov':'90'})
   a.connect=Mock();a.inspect_target=Mock(return_value=[target]);a.setup_signal=Mock();a.safe=Mock();a.finish_camera=Mock(return_value=[])
   a.route_diagnostics=Mock(return_value=[]);a.preflight_route=Mock(return_value={'gate':{'status':'PASS'}})
   if failure=='connect':a.connect.side_effect=RuntimeError('forced connect')
   if failure=='route':a.preflight_route.side_effect=RuntimeError('forced route')
   a.prepare=Mock(side_effect=RuntimeError('forced prepare')) if failure=='prepare' else Mock(return_value={})
   a.close=Mock(return_value=dict(ok=True,signal_restore_errors=[]));a.verify_signals=Mock(return_value=dict(ok=True))
   def collection(adapter,target,out,result):
    if failure=='runtime':raise RuntimeError('forced runtime')
    result.update(color_counts=dict(RED=60,YELLOW=60,GREEN=60),evaluator_label_matches=True)
   with patch.object(mod,'SignalRecoveryAdapter',return_value=a),patch.object(mod,'SessionObserver') as ob,patch.object(mod,'validate_snapshot'),patch.object(mod,'compare_snapshots',return_value=dict(ok=True)),patch.object(mod,'collect',side_effect=collection),contextlib.redirect_stdout(io.StringIO()):
    ob.return_value.snapshot.return_value={'settings':{'fixed_delta_seconds':None}}
    code=mod.main([str(out),'--target',str(root/'target.json'),'--rhi-evidence',str(root/'rhi.json')])
   saved=json.loads((out/'result.json').read_text());a.close.assert_called_once()
   self.assertEqual(saved['rhi'],rhi);self.assertEqual(saved['rhi_evidence_policy'],'RECORD_ONLY')
   self.assertEqual(code,int(failure is not None))
   if failure:self.assertEqual(saved['status'],'FAIL');self.assertIn('forced '+failure,''.join(saved['errors']))
   else:
    metadata=json.loads((out/'prepare-metadata.json').read_text());self.assertIs(metadata['rgb']['listening'],True)
    self.assertEqual(saved['status'],'COLLECTED_PENDING_SERVER_EXIT_AND_ROI_AUDIT')
   if failure=='route':
    a.setup_signal.assert_not_called();a.prepare.assert_not_called()
   if not failure:
    self.assertEqual(json.loads((out/'selected-target.json').read_text()),target)
 def test_main_success_real_writer(self):self.run_main()
 def test_main_prepare_failure_real_writer(self):self.run_main('prepare')
 def test_main_runtime_failure_real_writer(self):self.run_main('runtime')
 def test_route_failure_persists_without_freeze_or_prepare(self):self.run_main('route')
 def test_unknown_rhi_allows_collection_without_promoting_verification(self):self.run_main(unknown=True)
 def test_unknown_rhi_does_not_hide_connect_failure(self):self.run_main('connect',unknown=True)
 def test_unknown_rhi_does_not_hide_prepare_failure(self):self.run_main('prepare',unknown=True)
 def test_session_actor_id_only_is_not_static_geometry(self):
  mod=self.module();a=dict(signal_id=28,road=5,lane=-1,lamp_world_points=[(1,2,3)])
  b=dict(a,signal_id=128,lamp_world_points=[[1,2,3]])
  self.assertEqual(mod.static_geometry(a),mod.static_geometry(b))
  self.assertNotEqual(mod.static_geometry(a),mod.static_geometry(dict(b,lane=1)))

 def test_global_baseline_queried_before_freeze(self):
  a=SignalRecoveryAdapter(Path('unused'));actors=[];calls=[]
  for i in (28,29,30,99):
   s=Mock(id=i);s.get_state.return_value='Red';s.is_frozen.return_value=False
   for key in ('red','yellow','green'):getattr(s,'get_'+key+'_time').return_value=3.
   s.freeze.side_effect=lambda v:calls.append(('freeze',v));actors.append(s)
  actors[0].get_group_traffic_lights.return_value=actors[:3]
  a._world=Mock();a._world.get_actor.return_value=actors[0];a._world.get_actors.return_value.filter.return_value=actors
  a.setup_signal(dict(signal_id=28))
  self.assertEqual(len(a.all_signal_saved),4);self.assertEqual(a.group_ids,[28,29,30]);self.assertEqual(calls,[('freeze',True)])
  a._carla=NS(TrafficLightState=NS(Red='Red'))
  with patch('autonomy.adapters.m3_signal_recovery.M2ControlAdapter.close',return_value={'ok':True}):a.close()
  self.assertEqual(calls,[('freeze',True),('freeze',False)])
  actors[-1].set_state.assert_called_once_with('Red')

 def test_real_collector_delayed_images_and_png_inventory(self):
  mod=self.module();a=Mock();pending=[];index=0;label='RED'
  raw=bytes(1280*720*4);a.tick_timings=[{}];a.events.return_value=[]
  def command(value):
   nonlocal label
   label=value
  def advance():
   nonlocal index
   index+=1;clock=NS(frame=index,timestamp_s=index*.05)
   pending.append(dict(frame=index,timestamp=index*.05,arrival=1.,raw=raw))
   a.provider.update.return_value=NS(status='READY',ego=EgoState(Point(0,0,0),0,0,Stamp(Source.DERIVED,index*.05,index,True)))
   return clock,None,None,dict(collector_violation=False)
  a.advance_sensors.side_effect=advance;a.command_signal.side_effect=command;a.evaluator_label.side_effect=lambda:label
  # First image arrives only after three ticks; last two arrive during drain.
  a.ready_images.side_effect=lambda:[pending.pop(0)] if len(pending)>2 or index>=183 and pending else []
  with tempfile.TemporaryDirectory() as d:
   out=Path(d);(out/'selected').mkdir();result={}
   mod.collect(a,dict(lamp_world_points=[(21.5,-.1,1.9),(21.5,.1,2.1)]),out,result)
   self.assertEqual(result['acquisition_ticks'],3);self.assertEqual(result['color_ticks'],180)
   self.assertEqual(result['color_counts'],dict(RED=60,YELLOW=60,GREEN=60));self.assertTrue(result['evaluator_label_matches'])
   inv=json.loads((out/'inventory.json').read_text());self.assertEqual(len(inv),18)
   self.assertEqual(sum((out/r['path']).stat().st_size for r in inv),result['final_capture_bytes'])
   self.assertTrue(all(json.loads(line)['camera_frame']==json.loads(line)['frame'] for line in (out/'frames.jsonl').read_text().splitlines()))

if __name__=='__main__':unittest.main()

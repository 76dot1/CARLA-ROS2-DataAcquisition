"""Production prepare chain with server doubles; no CARLA imports or real sleep."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from autonomy.adapters.m3_signal_adapter import SignalShadowAdapter

class RgbAbsenceTests(unittest.TestCase):
 def prepare_case(self,enabled,listen=True):
  with tempfile.TemporaryDirectory() as d:
   a=SignalShadowAdapter(Path(d),**({} if enabled and listen else {'enable_rgb':enabled,'listen_rgb':listen}))
   world=a._world=Mock();a._carla=Mock()
   traffic=Mock();traffic.filter.return_value=[];world.get_actors.return_value=traffic
   world.get_map.return_value.name='Town02'
   world.get_map.return_value.to_opendrive.return_value='<OpenDRIVE><header><geoReference>+lat_0=0 +lon_0=0</geoReference></header></OpenDRIVE>'
   names=[]
   def blueprint(name):
    b=Mock();b.sensor_name=name;return b
   world.get_blueprint_library.return_value.find.side_effect=blueprint
   actors=[]
   def spawn(bp,*args,**kwargs):
    names.append(bp.sensor_name);actor=Mock();actor.id=len(actors)+1;actor.attributes={}
    actor.bounding_box=NS(location=NS(x=0),extent=NS(x=2))
    actor.get_physics_control.return_value.wheels=[NS(position=NS(x=x),max_steer_angle=30) for x in (150,150,-150,-150)]
    actors.append(actor);return actor
   world.spawn_actor.side_effect=spawn
   world.tick.side_effect=range(100,120)
   world.get_snapshot.side_effect=[NS(frame=f,timestamp=NS(delta_seconds=.05,elapsed_seconds=f*.05)) for f in range(100,120)]
   a.pacer=Mock();a.pacer.request.side_effect=lambda fn:(fn(),{})
   cfg=dict(map='Town02',dt=.05,blueprint='vehicle.lincoln.mkz_2020',route=[dict(x_m=0,y_m=0,z_m=0,yaw_rad=0,road_id=5,lane_id=-1)])
   try:
    with patch('autonomy.adapters.m1_adapter.validate_route_map',return_value={}),patch('time.sleep') as sleep:
     a.prepare(cfg)
     sleep.assert_not_called()
    expected=['vehicle.lincoln.mkz_2020','sensor.other.collision','sensor.other.gnss','sensor.other.imu']
    self.assertEqual(names,expected+(['sensor.camera.rgb'] if enabled else []))
    for actor in actors[1:4]:actor.listen.assert_called_once()
    if enabled:
     if listen:actors[4].listen.assert_called_once()
     else:actors[4].listen.assert_not_called()
     self.assertIs(world.spawn_actor.call_args.kwargs['attach_to'],actors[0])
    self.assertEqual(world.tick.call_count,20)
    self.assertEqual(world.get_snapshot.call_count,20)
    self.assertEqual(len(a.follow_events),20)
    # Only initial baseline view save, never a settling follow get/set.
    world.get_spectator.assert_called_once()
    world.get_spectator.return_value.set_transform.assert_not_called()
    if listen:self.assertEqual(a.rgb.qsize(),0)
    else:
     self.assertIsNone(a.rgb)
     self.assertEqual(a.rgb_listen_calls,0);self.assertEqual(a.rgb_callbacks,0)
     with self.assertRaisesRegex(RuntimeError,'listening disabled'):a.image(100)
     self.assertEqual(a.finish_camera(),[])
     actors[-1].stop.assert_not_called()
    self.assertEqual(a.camera is not None,enabled)
   finally:
    if a.tap:a.tap.close()

 def test_spawn_without_listen(self):self.prepare_case(True,False)

 def test_disabled_actual_prepare_chain_spawns_only_non_rgb(self):self.prepare_case(False)
 def test_default_prepare_still_creates_rgb(self):self.prepare_case(True)

 def test_no_listen_runtime_20_ticks_without_queue(self):
  spec=importlib.util.spec_from_file_location('rgb_no_listen_runner',Path(__file__).resolve().parents[1]/'scripts/run_m3_signal_rgb_no_listen.py')
  module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  a=Mock();a.camera=object();a.rgb=None;a.rgb_listen_calls=0;a.rgb_callbacks=0
  a.events.return_value=[];a.tick_timings=[{}];a.follow_events=[{'operation':'FOLLOW_VIEW_SKIPPED'}]
  a.advance_sensors.side_effect=[(NS(frame=f,timestamp_s=f*.05),object(),object(),dict(gnss={'sensor_frame':f},imu={'sensor_frame':f},collector_violation=False)) for f in range(20)]
  rows=[]
  with patch('time.sleep') as sleep:module.runtime_window(a,rows.append);sleep.assert_not_called()
  a.command_signal.assert_called_once_with('RED')
  self.assertEqual(a.advance_sensors.call_count,20);self.assertEqual(a.safe.call_count,20)
  a.image.assert_not_called();self.assertEqual(len(rows),20)
  self.assertTrue(all(r['same_frame_pair'] and r['rgb_actor_count']==1 and r['rgb_callback_count']==r['rgb_listen_calls']==0 for r in rows))

 def test_runtime_window_exactly_20_same_frame_ticks_no_image_or_sleep(self):
  spec=importlib.util.spec_from_file_location('rgb_absence_runner',Path(__file__).resolve().parents[1]/'scripts/run_m3_signal_rgb_absence.py')
  module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  a=Mock();a.camera=None;a.rgb.qsize.return_value=0;a.rgb.empty.return_value=True
  a.events.return_value=[];a.tick_timings=[{}];a.follow_events=[{'operation':'FOLLOW_VIEW_SKIPPED'}]
  a.advance_sensors.side_effect=[(NS(frame=f,timestamp_s=f*.05),object(),object(),dict(gnss={'sensor_frame':f},imu={'sensor_frame':f},collector_violation=False)) for f in range(20)]
  rows=[]
  with patch('time.sleep') as sleep:module.runtime_window(a,rows.append);sleep.assert_not_called()
  a.command_signal.assert_called_once_with('RED')
  self.assertEqual(a.advance_sensors.call_count,20);self.assertEqual(a.safe.call_count,20)
  a.image.assert_not_called();self.assertEqual(len(rows),20)
  self.assertTrue(all(r['same_frame_pair'] and r['rgb_actor_count']==r['rgb_callback_count']==0 for r in rows))

if __name__=='__main__':unittest.main()

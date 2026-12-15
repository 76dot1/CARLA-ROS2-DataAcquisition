import json,tempfile,time,unittest,sys
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from autonomy.adapters.m3_urban_temporal import UrbanTemporalAdapter
from autonomy.adapters.m3_urban_static import UrbanStaticAdapter
from autonomy.m3_split_collection import PairCapture
from autonomy.sensor_contract import SimulationClock
from tests.test_m3_split_collection import configs,Stop
import run_m3_urban_temporal as runner

class Lead:
 def __init__(self):self.auto=[];self.controls=[]
 def set_autopilot(self,enabled,port):self.auto.append((enabled,port))
 def apply_control(self,command):self.controls.append(command)
class TM:
 def __init__(self):self.paths=[];self.speeds=[]
 def set_path(self,actor,path):self.paths.append(path)
 def set_desired_speed(self,actor,speed):self.speeds.append(speed)
 def set_synchronous_mode(self,mode):raise RuntimeError('TM_CLOSE_FAILURE')

class TemporalTests(unittest.TestCase):
 def adapter(self,tmp):
  p=json.loads(Path('config/m3_urban_temporal_candidate.json').read_text());d=json.loads(Path(p['route_file']).read_text())
  a=UrbanTemporalAdapter(Path(tmp),d,p,p['setups'][0]);a.lead=Lead();a.tm=TM()
  a._carla=NS(VehicleControl=lambda **k:k,Location=lambda **k:k);return a
 def test_motion_start_stop_once(self):
  with tempfile.TemporaryDirectory() as tmp:
   a=self.adapter(tmp);self.assertEqual(a.motion(69,72),'INITIAL_HOLD');self.assertEqual(a.lead.auto,[])
   self.assertEqual(a.motion(70,72),'MOVE');a.motion(71,72.1)
   self.assertEqual(a.tm.speeds,[3.6]);self.assertEqual(len(a.tm.paths),1)
   self.assertEqual(a.motion(310,80),'FINAL_HOLD');a.motion(311,80)
   self.assertEqual(a.lead.auto,[(True,8000),(False,8000)])
 def test_progress_brake_and_cleanup_failure_still_calls_base(self):
  with tempfile.TemporaryDirectory() as tmp:
   a=self.adapter(tmp);a.motion(70,72);self.assertEqual(a.motion(100,84),'FINAL_HOLD')
   with patch.object(UrbanStaticAdapter,'close',return_value={'ok':True}) as close:
    result=a.close();self.assertFalse(result['ok']);close.assert_called_once();self.assertIn('TM_CLOSE_FAILURE',result['tm_cleanup_errors'])
 def test_scheduled_source_writer_and_durable_failure(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=PairCapture(Path(tmp)/'pair',configs('front'),SimulationClock(.5,10),selected_offsets=(2,4),max_images=3)
   for frame in (11,12,13,14):
    p.publish(SimulationClock(frame*.05,frame),time.monotonic_ns())
    p.callback('rgb',NS(frame=frame,timestamp=frame*.05,width=4,height=2,fov=90.,raw_data=bytes(32)))
   r=p.close(SimulationClock(14*.05,14),[Stop(),Stop()]);self.assertTrue(r['ok'],r)
   self.assertEqual([v['frame'] for v in p.writer.ledger],[11,12,14])
   self.assertEqual(json.loads((p.folder/'shutdown.json').read_text())['image_count'],3)
 def test_budget_default_unchanged(self):
  p=json.loads(Path('config/m3_urban_temporal_candidate.json').read_text())
  self.assertEqual(len(p['selected_offsets']),200);self.assertEqual(p['budget_bytes'],2*1024**3)
  self.assertLess(402*1280*720*4+256*1024**2,p['budget_bytes'])
  self.assertEqual(json.loads(Path('config/m3_urban_split_candidate.json').read_text())['budget_bytes'],200*1024**2)
 def test_actual_entry_map_load_before_spawn(self):
  from tests.test_m3_split_baseline import BaselineTests,Transport
  t=Transport();r,f=BaselineTests().run_entry(t,runner.execute)
  self.assertEqual(t.loads,['Town02']);self.assertEqual(t.spawn_maps,['Town02'])
  self.assertEqual(r['status'],'FAIL');self.assertIn('EXPECTED_FIRST_SPAWN_BOUNDARY',r['setups'][0]['errors'][0])

if __name__=='__main__':unittest.main()

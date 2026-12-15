import json,math,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from autonomy.m3_split_collection import PairCapture
from autonomy.m3_raw import FrontSensorConfig,SensorMount,RgbSpec,RadarSpec
from autonomy.sensor_contract import SimulationClock
from autonomy.m3_radar_camera import radar_to_camera,project_camera
from autonomy.adapters.m3_front_adapter import front_specs
import run_m3_urban_static as runner


def configs(prefix):
    m=SensorMount((0.,0.,0.),(0.,0.,0.))
    return [FrontSensorConfig(prefix+'rgb',prefix+'1','sensor.camera.rgb','ego',m,0.,RgbSpec(4,2,90.)),
            FrontSensorConfig(prefix+'radar',prefix+'2','sensor.other.radar','ego',m,0.,RadarSpec(30.,10.,60.,1500))]


class Radar(list):
    frame=11;timestamp=.55


class Stop:
    def __init__(self):self.calls=0
    def stop(self):self.calls+=1


class SplitTests(unittest.TestCase):
    def test_actual_extra_sensor_construction_and_cleanup(self):
        from autonomy.adapters.m3_urban_static import UrbanStaticAdapter
        from autonomy.adapters.m2_control_adapter import M2ControlAdapter
        class Blueprint:
            def __init__(self,name):self.name=name;self.attrs={}
            def has_attribute(self,k):return k in {'image_size_x','image_size_y','fov','sensor_tick','lens_k','lens_kcube','horizontal_fov','vertical_fov','range','points_per_second'}
            def set_attribute(self,k,v):self.attrs[k]=v
        class Box:
            location=SimpleNamespace(x=0.,y=0.,z=0.);extent=SimpleNamespace(x=2.44,y=.92,z=.75)
            def get_local_vertices(self):return [SimpleNamespace(x=x,y=y,z=z) for x in (-2.45,2.44) for y in (-.92,.92) for z in (0.,1.5)]
        class Actor:
            def __init__(self,bp,number):self.id=number;self.type_id=bp.name;self.attributes=dict(bp.attrs);self.bounding_box=Box();self.listens=0;self.stops=0;self.destroyed=False
            def listen(self,callback):self.listens+=1
            def stop(self):self.stops+=1
            def destroy(self):self.destroyed=True;return True
            def apply_control(self,command):pass
        class World:
            def __init__(self):self.actors=[]
            def get_blueprint_library(self):return self
            def find(self,name):return Blueprint(name)
            def spawn_actor(self,bp,transform,attach_to=None):
                a=Actor(bp,len(self.actors)+10);self.actors.append(a);return a
            def get_actors(self):return [a for a in self.actors if not a.destroyed]
        def base_prepare(a,*args,**kw):
            a._world=World();a._vehicle=Actor(Blueprint('vehicle.lincoln.mkz_2020'),1)
            a._carla=SimpleNamespace(Location=lambda **k:k,Rotation=lambda **k:k,Transform=lambda *a:a,VehicleControl=lambda **k:k)
            a.tap=SimpleNamespace(queue=None);a._snapshot=SimpleNamespace(frame=10,timestamp=SimpleNamespace(elapsed_seconds=.5));return {}
        def base_close(a):
            for sensor in a._sensors:sensor.destroy()
            return {'ok':True}
        plan=json.loads(Path('config/m3_urban_split_candidate.json').read_text());doc=json.loads(Path(plan['route_file']).read_text())
        with tempfile.TemporaryDirectory() as tmp,patch.object(M2ControlAdapter,'prepare',base_prepare),patch.object(M2ControlAdapter,'close',base_close):
            a=UrbanStaticAdapter(Path(tmp),doc,plan,plan['setups'][0]);a.prepare()
            sensors=a._sensors;self.assertEqual(len(sensors),4);self.assertEqual([s.listens for s in sensors],[1]*4)
            cfg=json.loads((Path(tmp)/'sensor-configs.json').read_text())
            self.assertEqual(cfg['left'][0]['mounting']['rotation_deg'],[0.,-45.,0.])
            self.assertEqual(cfg['front'][1]['spec']['points_per_second'],1500)
            self.assertTrue(a.close()['ok']);self.assertTrue(all(s.destroyed for s in sensors))

    def test_real_ingress_writer_isolated_and_reset(self):
        with tempfile.TemporaryDirectory() as tmp:
            captures=[]
            for name in ('front','left'):
                p=PairCapture(Path(tmp)/name,configs(name),SimulationClock(.5,10));captures.append(p)
                p.publish(SimulationClock(.55,11),time.monotonic_ns())
                p.callback('rgb',SimpleNamespace(frame=11,timestamp=.55,width=4,height=2,fov=90.,raw_data=bytes(32)))
                p.callback('radar',Radar([SimpleNamespace(depth=10.,azimuth=0.,altitude=0.,velocity=0.)]))
            for p in captures:
                actors=[Stop(),Stop()];r=p.close(SimulationClock(.55,11),actors)
                self.assertTrue(r['ok'],r);self.assertEqual([a.calls for a in actors],[1,1])
                rows=[json.loads(x) for x in (p.folder/'packets.jsonl').read_text().splitlines()]
                self.assertTrue(all(x['sensor_id'].startswith(p.folder.name) for x in rows))
                self.assertFalse(next(x for x in rows if x['kind']=='radar')['velocity_eligible'])
                self.assertEqual(len(p.writer.ledger),1);self.assertTrue(r['raw_integrity']['passed'])
            p=PairCapture(Path(tmp)/'new-setup',configs('new'),SimulationClock(1.,20))
            self.assertIsNone(p.previous_radar);self.assertEqual(p.writer.ledger,[])
            self.assertTrue(p.close(SimulationClock(1.,20),[Stop(),Stop()])['ok'])

    def test_rotation_sign_and_projection(self):
        origin=SensorMount((0.,0.,0.),(0.,0.,0.));left=SensorMount((0.,0.,0.),(0.,-45.,0.))
        ego=radar_to_camera((10.,0.,0.),left,origin)
        self.assertAlmostEqual(ego[0],math.sqrt(50));self.assertAlmostEqual(ego[1],-math.sqrt(50))
        camera=radar_to_camera(ego,origin,left);self.assertAlmostEqual(camera[1],0.)
        self.assertEqual(project_camera(camera,RgbSpec(1280,720,90.)),(640.,360.))

    def test_config_budget_defaults(self):
        plan=json.loads(Path('config/m3_urban_split_candidate.json').read_text())
        self.assertEqual(sum(s['pps'] for s in plan['sensors'].values()),5000)
        self.assertEqual(len(plan['setups']),5);self.assertEqual(plan['observation_ticks'],40)
        old=front_specs([(x,y,z) for x in (-2.45,2.44) for y in (-.92,.92) for z in (0.,1.5)])
        self.assertEqual(old['rgb'][1]['fov'],'90');self.assertEqual(old['radar'][1]['horizontal_fov'],'30')
        self.assertEqual(old['radar'][1]['points_per_second'],'1500')
        # 30 BGRA originals + bounded metadata + JPEG overlays/analysis allowance.
        self.assertLess(30*1280*720*4+30*1024**2+30*1024**2,plan['budget_bytes'])

    def test_runner_failure_preserves_raw_and_result(self):
        class Observer:
            events=[]
            def snapshot(self,host):return {'map':'Town02','settings':{'fixed_delta_seconds':None}}
        class Adapter:
            def __init__(self,folder,document,plan,setup):self.folder=folder
            def connect(self):pass
            def prepare(self):return {'prepared':True}
            def static_bindings(self):return []
            def sample(self,index):
                if index==0:
                    from autonomy.m3_raw_writer import RawWriter
                    from autonomy.m3_raw import FrontRgbPacket
                    from autonomy.types import Stamp,Source
                    w=RawWriter(self.folder/'first',max_images=1,budget_bytes=32)
                    w(FrontRgbPacket('1','test',Stamp(Source.SENSOR,.5,10,True),1.,4,2,90.,'BGRA8',bytes(32)))
                    return {'frame':10}
                raise RuntimeError('INJECTED_RUNTIME_FAILURE')
            def emergency_brake(self):self.braked=True
            def close(self):return {'ok':True,'braked':self.braked}
        with tempfile.TemporaryDirectory() as tmp,patch.object(runner,'UrbanStaticAdapter',Adapter),patch.object(runner,'SessionObserver',Observer),patch.object(runner,'validate_snapshot'),patch.object(runner,'compare_snapshots',return_value={'ok':True}):
            out=Path(tmp)/'run';r=runner.execute(out)
            self.assertEqual(r['status'],'FAIL');self.assertEqual(len(r['setups']),1)
            self.assertEqual(r['setups'][0]['completed'],1);self.assertTrue(r['setups'][0]['cleanup']['braked'])
            self.assertIn('INJECTED_RUNTIME_FAILURE',r['setups'][0]['errors'][0])
            self.assertEqual(json.loads((out/'result.json').read_text())['status'],'FAIL')
            self.assertTrue(list(out.rglob('*.bgra')))


if __name__=='__main__':unittest.main()

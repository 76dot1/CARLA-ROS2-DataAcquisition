"""Real entrypoint/SessionObserver/adapter up to spawn; only server transport fake.

Uses installed local CARLA value types/Map, never a Client RPC or server.
"""
import copy,inspect,json,tempfile,types,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import carla
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_m3_urban_static as runner
from autonomy.adapters.m1_session_adapter import WEATHER


class Actors(list):
    def filter(self,pattern):return list(self) if pattern=='vehicle.*' else []


class World:
    def __init__(self,name,transport):
        self.owner=transport
        xodr=Path('D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town02.xodr').read_text()
        self.map=carla.Map(name,xodr);self.actors=Actors();self.weather=carla.WeatherParameters.ClearNoon
        self.settings=NS(synchronous_mode=False,no_rendering_mode=False,fixed_delta_seconds=None,
            substepping=True,max_substep_delta_time=.01,max_substeps=10,max_culling_distance=0.,
            deterministic_ragdolls=True,tile_stream_distance=3000.,actor_active_distance=2000.,spectator_as_ego=True)
        self.view=carla.Transform()
    def get_map(self):return self.map
    def get_actors(self):return self.actors
    def get_settings(self):return copy.copy(self.settings)
    def apply_settings(self,value):self.settings=copy.copy(value)
    def get_weather(self):return self.weather
    def set_weather(self,value):self.weather=value
    def get_spectator(self):return self
    def get_transform(self):return self.view
    def set_transform(self,value):self.view=value
    def get_snapshot(self):return NS(id=1,frame=1,timestamp=NS(elapsed_seconds=.05,delta_seconds=.05,platform_timestamp=1.))
    def get_blueprint_library(self):return self
    def find(self,name):return self
    def set_attribute(self,key,value):pass
    def spawn_actor(self,blueprint,transform):
        self.owner.spawn_maps.append(self.map.name)
        raise RuntimeError('EXPECTED_FIRST_SPAWN_BOUNDARY')


class Transport:
    def __init__(self,initial='Town10HD_Opt',load_failure=None):
        self.loads=[];self.spawn_maps=[];self.load_failure=load_failure;self.world=World(initial,self)
    def __call__(self,host,port):return self
    def set_timeout(self,value):pass
    def get_client_version(self):return '0.9.16'
    def get_server_version(self):return '0.9.16'
    def get_world(self):return self.world
    def load_world(self,name):
        self.loads.append(name)
        if self.load_failure=='exception':raise RuntimeError('LOAD_FAILED')
        self.world=World('Town10HD_Opt' if self.load_failure=='wrong_map' else name,self)
        return self.world


class BaselineTests(unittest.TestCase):
    def run_entry(self,transport,execute=None):
        with tempfile.TemporaryDirectory() as tmp,patch.object(carla,'Client',transport):
            out=Path(tmp)/'run';result=(execute or runner.execute)(out)
            saved=json.loads((out/'result.json').read_text())
            files={p.name:json.loads(p.read_text()) for p in out.glob('*.json')}
            self.assertEqual(saved,result)
            return result,files

    def test_wrong_initial_map_loads_once_new_world_before_real_spawn(self):
        t=Transport();r,f=self.run_entry(t)
        self.assertEqual(t.loads,['Town02']);self.assertEqual(t.spawn_maps,['Town02'])
        self.assertEqual(f['initial.json']['map'],'Town10HD_Opt');self.assertEqual(f['pre.json']['map'],'Town02')
        self.assertIn('EXPECTED_FIRST_SPAWN_BOUNDARY',r['setups'][0]['errors'][0])
        self.assertTrue(r['restoration']['ok'])

    def test_already_town02_no_reload(self):
        t=Transport('Town02');r,f=self.run_entry(t)
        self.assertEqual(t.loads,[]);self.assertEqual(t.spawn_maps,['Town02'])

    def test_load_failure_preserves_primary_no_spawn(self):
        t=Transport(load_failure='exception');r,f=self.run_entry(t)
        self.assertEqual(t.loads,['Town02']);self.assertEqual(t.spawn_maps,[])
        self.assertEqual(r['status'],'FAIL');self.assertIn('LOAD_FAILED',r['errors'][0]);self.assertNotIn('pre.json',f)

    def test_wrong_post_load_map_no_spawn(self):
        t=Transport(load_failure='wrong_map');r,f=self.run_entry(t)
        self.assertEqual(t.spawn_maps,[]);self.assertIn('Town02 not confirmed',r['errors'][0])

    def test_occupied_initial_world_no_load(self):
        t=Transport();t.world.actors.append(NS(id=999));r,f=self.run_entry(t)
        self.assertEqual(t.loads,[]);self.assertEqual(t.spawn_maps,[]);self.assertIn('actors remain',r['errors'][0])

    def test_pre_fix_missing_preparation_is_detected(self):
        # In-memory mutation recreates the missing prepare call, no checkout/reset.
        source=inspect.getsource(runner.execute).replace("observer.snapshot('localhost',prepare_town02=True)","observer.snapshot('localhost')")
        namespace=dict(vars(runner));exec(compile(source,'<missing-prepare-regression>','exec'),namespace)
        t=Transport();r,f=self.run_entry(t,namespace['execute'])
        self.assertEqual(t.loads,[]);self.assertEqual(t.spawn_maps,[])
        self.assertEqual(r['status'],'FAIL');self.assertIn('Session version/map mismatch',r['errors'][0])


if __name__=='__main__':unittest.main()

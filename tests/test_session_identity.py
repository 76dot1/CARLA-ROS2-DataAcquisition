"""Explicit read-only API doubles; no CARLA connection."""
import copy
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock
from pathlib import Path
from unittest.mock import patch
from autonomy.adapters.scenario_runtime import record_session_phase,runner_type
from autonomy.adapters.m1_session_adapter import WEATHER

ROOT=Path(__file__).resolve().parents[1]
from autonomy.adapters.session_identity import collect_identity,classify_identity,validate_diagnostic_approval


class IdentityTests(unittest.TestCase):
    def collect(self,cv='0.9.16',sv='0.9.16',town='/Game/Carla/Maps/Town02'):
        world=Mock(spec=['get_map']);world.get_map.return_value=NS(name=town)
        client=Mock(spec=['get_client_version','get_server_version','get_world'])
        client.get_client_version.return_value=cv;client.get_server_version.return_value=sv
        client.get_world.return_value=world
        rows=[]
        data=collect_identity(client,run_id='synthetic',module_path='synthetic/carla',
            expected_version='0.9.16',expected_map='Town02',phase='BEFORE_SCENARIO_MAP_LOADING',persist=rows.append)
        return data,rows,client

    def test_raw_values_and_classification(self):
        for cv,sv,town,expected in [('0.9.16','0.9.16','Town02','MATCH'),
            ('0.9.16','0.9.16','/Game/Carla/Maps/Town02','MATCH'),
            ('0.9.16','0.9.16','/Game/Carla/Maps/Town10HD_Opt','MAP_MISMATCH'),
            ('0.9.16-x','0.9.16','Town02','CLIENT_SERVER_VERSION_MISMATCH'),
            ('0.9.16','0.9.15','Town03','BOTH_MISMATCH')]:
            data,rows,client=self.collect(cv,sv,town)
            self.assertEqual(expected,data['classification']);self.assertEqual(town,data['map_raw'])
            self.assertEqual(cv,rows[1]['client_version']);self.assertNotIn('classification',rows[1])
            self.assertEqual([],data['world_mutation_calls'])
            self.assertEqual(['get_client_version','get_server_version','get_world','get_world().get_map'],
                             [c[0] for c in client.mock_calls])

    def test_partial_failure_preserved(self):
        client=Mock(spec=['get_client_version','get_server_version','get_world'])
        client.get_client_version.return_value='0.9.16'
        client.get_server_version.side_effect=TimeoutError('synthetic')
        client.get_world.side_effect=TimeoutError('synthetic world')
        rows=[]
        data=collect_identity(client,run_id='synthetic',module_path='carla',expected_version='0.9.16',
            expected_map='Town02',phase='BEFORE_SCENARIO_MAP_LOADING',persist=rows.append)
        self.assertEqual('MISSING_OR_INVALID_SNAPSHOT',data['classification'])
        self.assertEqual('0.9.16',rows[-1]['client_version']);self.assertEqual(2,len(data['errors']))

    def test_invalid_fields_not_normalized_to_success(self):
        data,_,_=self.collect()
        for value in (None,'',12):
            bad=copy.deepcopy(data);bad['map_raw']=value
            self.assertEqual('MISSING_OR_INVALID_SNAPSHOT',classify_identity(bad))
        for value in ('prefixTown02','Town02_extra','Town02/','town02'):
            bad=copy.deepcopy(data);bad['map_raw']=value
            self.assertEqual('MAP_MISMATCH',classify_identity(bad))

    def test_read_only_approval_cannot_enable_driving(self):
        data=dict(scope='SESSION_IDENTITY_READ_ONLY',execution_authorized=False,read_only_diagnostic_authorized=True,
            diagnostics_ready=True,max_server_starts=1,host='172.29.80.1',port=2000,
            observation_status='NOT_CONFIRMED',run_id='m4sr-20261012-session-diagnostic-05')
        self.assertEqual(data,validate_diagnostic_approval(data))
        for key,value in [('execution_authorized',True),('max_server_starts',2),('scope','ACTUAL'),('port',True)]:
            with self.assertRaises(ValueError):validate_diagnostic_approval(dict(data,**{key:value}))

    def phase_fixture(self,town='Town10HD_Opt',cv='0.9.16'):
        client=Mock(spec=['get_client_version','get_server_version','get_world'])
        client.get_client_version.return_value=cv;client.get_server_version.return_value='0.9.16'
        client.get_world.return_value=NS(get_map=lambda:NS(name='Carla/Maps/'+town))
        snapshot=dict(client_version=cv,server_version='0.9.16',map=town,
            actors={'vehicle.*':[],'walker.*':[],'sensor.*':[]},
            settings={'synchronous_mode':False,'no_rendering_mode':False},
            weather={k:0. for k in WEATHER},view={'location':dict(x=0.,y=0.,z=0.),'rotation':dict(pitch=0.,yaw=0.,roll=0.)})
        return client,snapshot

    def run_phase(self,client,snapshot,phase):
        rows={}
        with patch('autonomy.adapters.m1_session_adapter.SessionObserver') as observer:
            observer.return_value.snapshot.return_value=snapshot;observer.return_value.events=[]
            try:
                result=record_session_phase(lambda n,d:rows.update({n:copy.deepcopy(d)}),client,ROOT,'synthetic','carla',phase)
            except Exception as exc:return rows,exc
        return rows,result

    def test_initial_map_is_restoration_state_and_final_map_is_strict(self):
        client,snapshot=self.phase_fixture()
        rows,result=self.run_phase(client,snapshot,'BEFORE_SCENARIO_MAP_LOADING')
        self.assertEqual(snapshot,result);self.assertEqual('Town10HD_Opt',rows['world-before.json']['map'])
        rows,result=self.run_phase(client,snapshot,'AFTER_SCENARIO_MAP_LOADING_BEFORE_ACTORS')
        self.assertIsInstance(result,ValueError);self.assertIn('MAP_MISMATCH',str(result))
        self.assertIn('world-after-map-loading.json',rows)
        client,snapshot=self.phase_fixture('Town02')
        rows,result=self.run_phase(client,snapshot,'AFTER_SCENARIO_MAP_LOADING_BEFORE_ACTORS')
        self.assertEqual(snapshot,result)

    def test_versions_actors_and_settings_still_block_initial_world(self):
        client,snapshot=self.phase_fixture('Town02',cv='0.9.16-other')
        rows,result=self.run_phase(client,snapshot,'BEFORE_SCENARIO_MAP_LOADING')
        self.assertIsInstance(result,ValueError);self.assertIn('CLIENT_SERVER_VERSION_MISMATCH',str(result))
        self.assertIn('initial-identity.json',rows)
        for change in ('actors','settings'):
            client,snapshot=self.phase_fixture()
            if change=='actors':snapshot['actors']['vehicle.*']=[99]
            else:snapshot['settings']['synchronous_mode']=True
            rows,result=self.run_phase(client,snapshot,'BEFORE_SCENARIO_MAP_LOADING')
            self.assertIsInstance(result,ValueError);self.assertIn('world-before.json',rows)

    def test_wrong_map_blocks_before_official_settings_tick_or_actor_calls(self):
        class Base:
            def __init__(self,args):self.client=object();self.base_called=False;self.manager=None
            def _load_and_wait_for_world(self,*args):self.base_called=True;raise AssertionError('must not mutate world')
        wrapper=runner_type(Base,None,None,NS(__file__='synthetic'))(NS(),ROOT,ROOT,{'run_id':'synthetic'},None)
        with patch('autonomy.adapters.scenario_runtime.record_session_phase',side_effect=ValueError('MAP_MISMATCH')):
            with self.assertRaisesRegex(ValueError,'MAP_MISMATCH'):wrapper._load_and_wait_for_world('Town02')
        self.assertFalse(wrapper.base_called)


if __name__=='__main__':unittest.main()

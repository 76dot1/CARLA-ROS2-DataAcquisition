"""Offline wiring: real constructors/connect/snapshot; only CARLA is a recorder."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from pi_straight_support import Adapter, Observer, ROOT, VehicleCommand, load, runner
from autonomy.adapters.pi_straight_adapter import StraightPIAdapter
from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.adapters.m1_session_adapter import SessionObserver, WEATHER

EXPLICIT=dict(host='127.0.0.1',port=2000,connect_timeout=30)
BASELINE=ROOT/'config/m3_pi_straight_baseline.json'
CANDIDATE=ROOT/'config/m3_pi_straight_candidate.json'


def world():
    fields=('synchronous_mode','no_rendering_mode','fixed_delta_seconds','substepping',
        'max_substep_delta_time','max_substeps','max_culling_distance','deterministic_ragdolls',
        'tile_stream_distance','actor_active_distance','spectator_as_ego')
    settings=SimpleNamespace(**dict.fromkeys(fields,0))
    settings.synchronous_mode=False;settings.no_rendering_mode=False;settings.fixed_delta_seconds=None
    transform=SimpleNamespace(location=SimpleNamespace(x=0,y=0,z=0),
        rotation=SimpleNamespace(pitch=0,yaw=0,roll=0))
    # No mutation, spawn, or tick methods on this external boundary double.
    return SimpleNamespace(get_map=lambda:SimpleNamespace(name='Town02'),
        get_actors=lambda:SimpleNamespace(filter=lambda pattern:[]),get_settings=lambda:settings,
        get_weather=lambda:SimpleNamespace(**dict.fromkeys(WEATHER,0)),
        get_spectator=lambda:SimpleNamespace(get_transform=lambda:transform),
        get_snapshot=lambda:SimpleNamespace(id=1,frame=2,timestamp=SimpleNamespace(
            elapsed_seconds=.1,delta_seconds=.05,platform_timestamp=1.)))


class Boundary:
    def __init__(self,fail=None):self.calls=[];self.count=0;self.fail=fail;self.world=world()
    def client(self,host,port):
        self.count+=1;number=self.count;owner=self
        def call(stage,*args):
            owner.calls.append((number,stage,*args))
            if owner.fail==(number,stage):raise TimeoutError('BOUNDARY_'+str(number)+'_'+stage)
        call('Client',host,port)
        class Client:
            def set_timeout(self,value):call('set_timeout',value)
            def get_client_version(self):call('get_client_version');return '0.9.16'
            def get_server_version(self):call('get_server_version');return '0.9.16'
            def get_world(self):call('get_world');return owner.world
        return Client()
    def module(self):return SimpleNamespace(Client=self.client,VehicleControl=VehicleCommand)


class LifecycleAdapter(StraightPIAdapter):
    """Real construction and inherited connect, explicit synthetic lifecycle inputs."""
    execution_scope='SYNTHETIC_OFFLINE';fault=None
    def __init__(self,folder,document):
        super().__init__(folder,document)
        Adapter.__init__(self,folder,document)
    def prepare(self,config):return Adapter.prepare(self,config)
    def control_sensor_step(self):return Adapter.control_sensor_step(self)
    def evaluation_ego(self):return Adapter.evaluation_ego(self)
    def lane_margin(self):return Adapter.lane_margin(self)
    def close(self):
        try:return Adapter.close(self)
        finally:self.sensor_log.close()


class ConnectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.sequence=0

    def execute(self,*,options=None,boundary=None,fault=None,config=BASELINE,save_fail=False):
        self.sequence+=1;out=self.root/str(self.sequence)
        boundary=boundary or Boundary()
        class Trial(LifecycleAdapter):pass
        Trial.fault=fault
        write=runner.write_json_new
        def save(path,value):
            if save_fail and path.name=='result.json':raise OSError('SYNTHETIC_RESULT_SAVE_FAILURE')
            return write(path,value)
        with patch.dict(sys.modules,{'carla':boundary.module()}),patch.object(runner,'write_json_new',side_effect=save):
            result=runner.execute(out,config,adapter_factory=Trial,
                observer_factory=lambda:SessionObserver(clock=lambda:0.),display=None,**(options or {}))
        return result,boundary,out

    def assert_clients(self,boundary,host='127.0.0.1',port=2000,timeouts=(30,30,30)):
        self.assertEqual([c for c in boundary.calls if c[1]=='Client'],
            [(i,'Client',host,port) for i in range(1,len(timeouts)+1)])
        for i,value in enumerate(timeouts,1):
            calls=[c[1:] for c in boundary.calls if c[0]==i]
            self.assertEqual(calls[:3],[('Client',host,port),('set_timeout',value),('get_client_version',)])
            self.assertTrue(all(c[1]==value for c in calls if c[0]=='set_timeout'))

    def test_explicit_full_runner_real_connect_pre_and_post(self):
        self.assertIs(LifecycleAdapter.connect,CarlaAdapter.connect)
        result,boundary,_=self.execute(options=EXPLICIT)
        self.assertEqual(result['status'],'OFFLINE_SYNTHETIC_COMPLETE');self.assert_clients(boundary)
        connection=result['connection']
        self.assertEqual(connection['requested'],dict(host='127.0.0.1',port=2000,timeout_s=30))
        self.assertEqual(connection['network_verification'],'NOT_VERIFIED')
        self.assertEqual(connection['evidence_scope'],'SYNTHETIC_OFFLINE')
        self.assertEqual(connection['adapter']['reported_endpoint'],dict(host='127.0.0.1',port=2000))
        for name in ('pre','post'):
            self.assertEqual(connection[name]['status'],'RETURNED')
            self.assertEqual(connection[name]['used']['client_arguments'],dict(host='127.0.0.1',port=2000))
            self.assertTrue(all(t==30 for t in connection[name]['used']['applied_timeouts_s']))

    def test_straight_adapter_object_uses_inherited_connect(self):
        out=self.root/'direct';out.mkdir();a=StraightPIAdapter(out,load('config/m3_pi_straight_route.json'))
        self.addCleanup(a.sensor_log.close)
        boundary=Boundary()
        with patch.dict(sys.modules,{'carla':boundary.module()}):a.connect('127.0.0.1',2000,30)
        self.assert_clients(boundary,timeouts=(30,))
        self.assertIs(a._world,boundary.world)
        self.assertEqual(a.metadata['host'],'127.0.0.1')

    def test_adapter_original_exception_preserved(self):
        out=self.root/'direct';out.mkdir();a=StraightPIAdapter(out,load('config/m3_pi_straight_route.json'))
        self.addCleanup(a.sensor_log.close);boundary=Boundary((1,'get_server_version'))
        with patch.dict(sys.modules,{'carla':boundary.module()}),self.assertRaisesRegex(TimeoutError,'BOUNDARY_1_get_server_version'):
            a.connect('127.0.0.1',2000,30)
        self.assert_clients(boundary,timeouts=(30,))

    def test_default_real_boundaries_and_original_receipt_shape(self):
        result,boundary,_=self.execute()
        self.assertEqual(result['status'],'OFFLINE_SYNTHETIC_COMPLETE')
        self.assertNotIn('connection',result)
        self.assert_clients(boundary,'localhost',2000,(30,10,30))

    def test_nondefault_port_and_timeout_reach_all_boundaries(self):
        result,boundary,_=self.execute(options=dict(host='offline.invalid',port=2345,connect_timeout=7.5))
        self.assertEqual(result['status'],'OFFLINE_SYNTHETIC_COMPLETE')
        self.assert_clients(boundary,'offline.invalid',2345,(7.5,7.5,7.5))

    def test_connection_failure_keeps_original_error_and_same_post(self):
        result,boundary,_=self.execute(options=EXPLICIT,boundary=Boundary((2,'get_server_version')))
        self.assertEqual(result['status'],'FAIL');self.assert_clients(boundary)
        self.assertIn('BOUNDARY_2_get_server_version',result['errors'][0])
        self.assertEqual(result['connection']['adapter']['status'],'FAILED')
        self.assertEqual(result['connection']['post']['status'],'RETURNED')

    def test_sensor_preparation_failure_same_post(self):
        result,boundary,_=self.execute(options=EXPLICIT,fault='prepare')
        self.assertEqual(result['status'],'FAIL');self.assert_clients(boundary)
        self.assertIn('SYNTHETIC_PREPARE_FAILURE',result['errors'][0])

    def test_driving_exception_same_post(self):
        result,boundary,_=self.execute(options=EXPLICIT,fault='sensor')
        self.assertEqual(result['status'],'FAIL');self.assert_clients(boundary)
        self.assertTrue(result['errors']);self.assertTrue(result['cleanup']['ok'])

    def test_interrupt_same_post(self):
        result,boundary,_=self.execute(options=EXPLICIT,fault='interrupt')
        self.assertEqual(result['status'],'FAIL');self.assert_clients(boundary)
        self.assertIn('KeyboardInterrupt',result['errors'][0])

    def test_cleanup_failure_same_post(self):
        result,boundary,_=self.execute(options=EXPLICIT,fault='cleanup')
        self.assertEqual(result['status'],'FAIL');self.assert_clients(boundary)
        self.assertTrue(any('SYNTHETIC_CLEANUP_FAILURE' in s for s in result['secondary_errors']))

    def test_result_save_failure_preserves_post_and_connection_receipt(self):
        result,boundary,out=self.execute(options=EXPLICIT,save_fail=True)
        self.assertEqual(result['status'],'FAIL');self.assert_clients(boundary)
        saved=json.loads((out/'save-failure.json').read_text('utf-8'))
        self.assertEqual(saved['connection'],result['connection'])
        self.assertEqual(saved['connection']['post']['status'],'RETURNED')

    def test_pre_failure_records_why_post_not_attempted(self):
        result,boundary,_=self.execute(options=EXPLICIT,boundary=Boundary((1,'get_world')))
        self.assertEqual(result['status'],'FAIL');self.assert_clients(boundary,timeouts=(30,))
        self.assertEqual(result['connection']['pre']['status'],'FAILED')
        self.assertEqual(result['connection']['post'],dict(status='NOT_ATTEMPTED',reason='PRE_SNAPSHOT_UNAVAILABLE'))

    def test_post_failure_is_not_silently_retried(self):
        result,boundary,_=self.execute(options=EXPLICIT,boundary=Boundary((3,'get_world')))
        self.assertEqual(result['status'],'FAIL');self.assert_clients(boundary)
        self.assertEqual(result['connection']['post']['status'],'FAILED')
        self.assertTrue(any('BOUNDARY_3_get_world' in s for s in result['secondary_errors']))

    def test_ignored_explicit_observer_values_block_success(self):
        class IgnoringObserver(Observer):
            def snapshot(self,host,**kwargs):return super().snapshot(host)
        with patch.dict(sys.modules,{'carla':Boundary().module()}):
            result=runner.execute(self.root/'ignored',BASELINE,adapter_factory=LifecycleAdapter,
                observer_factory=IgnoringObserver,display=None,**EXPLICIT)
        self.assertEqual(result['status'],'FAIL')
        self.assertIn('APPLICATION_NOT_CONFIRMED',result['errors'][0])

    def test_adapter_reported_endpoint_mismatch_blocks_prepare(self):
        class IgnoringAdapter(Adapter):
            def connect(self,**kwargs):self.metadata=dict(host='localhost',port=2000)
            def prepare(self,*args):raise AssertionError('prepare must not run')
        with patch.dict(sys.modules,{'carla':Boundary().module()}):
            result=runner.execute(self.root/'ignored',BASELINE,adapter_factory=IgnoringAdapter,
                observer_factory=lambda:SessionObserver(clock=lambda:0.),display=None,**EXPLICIT)
        self.assertEqual(result['status'],'FAIL')
        self.assertIn('ADAPTER_CONNECTION_ENDPOINT_MISMATCH',result['errors'][0])

    def test_two_policies_share_connection_and_only_policy_differs(self):
        a=load('config/m3_pi_straight_baseline.json');b=load('config/m3_pi_straight_candidate.json')
        self.assertEqual({k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)},{'controller_integral_policy'})
        for config in (BASELINE,CANDIDATE):
            result,boundary,_=self.execute(options=EXPLICIT,config=config)
            self.assertEqual(result['status'],'OFFLINE_SYNTHETIC_COMPLETE');self.assert_clients(boundary)

    def test_same_policy_control_commands_unchanged_by_connection(self):
        _,_,default=self.execute();_,_,explicit=self.execute(options=EXPLICIT)
        def commands(out):
            return [(r['command'],r['target']) for r in map(json.loads,(out/'control.jsonl').read_text('utf-8').splitlines())]
        self.assertEqual(commands(default),commands(explicit))

    def test_invalid_inputs_block_before_output_or_factories(self):
        invalid=[dict(host=h,port=2000,connect_timeout=30) for h in ('',' ',12,False)]
        invalid += [dict(host='x',port=p,connect_timeout=30) for p in (0,65536,1.5,True,'2000')]
        invalid += [dict(host='x',port=2000,connect_timeout=t) for t in (0,-1,float('nan'),float('inf'),True,'30')]
        invalid += [dict(host='x'),dict(port=2000),dict(connect_timeout=30),dict(host='x',port=2000)]
        for options in invalid:
            with self.subTest(options=options),self.assertRaises(ValueError):
                runner.execute(self.root/'invalid',BASELINE,**options)
            self.assertFalse((self.root/'invalid').exists())

    def test_cli_explicit_dispatch(self):
        with patch.object(runner,'execute',return_value={'status':'FUNCTIONAL_PASS_PENDING_SERVER_EXIT'}) as execute,contextlib.redirect_stdout(io.StringIO()):
            code=runner.main(['--actual-authorized','--output','unused','--host','127.0.0.1','--port','2000','--connect-timeout','30'])
        self.assertEqual(code,0)
        execute.assert_called_once_with('unused','config/m3_pi_straight_baseline.json',actual_authorized=True,**EXPLICIT)

    def test_cli_default_dispatch_unchanged(self):
        with patch.object(runner,'execute',return_value={'status':'FUNCTIONAL_PASS_PENDING_SERVER_EXIT'}) as execute,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(runner.main(['--actual-authorized','--output','unused']),0)
        execute.assert_called_once_with('unused','config/m3_pi_straight_baseline.json',actual_authorized=True)

    def test_cli_invalid_partial_and_duplicate_options(self):
        base=['--host','127.0.0.1','--port','2000','--connect-timeout','30']
        cases=[['--host','x'],['--port','2000'],['--connect-timeout','30'],base+['--host','localhost'],base+['--port','2001'],base+['--connect-timeout','20']]
        for key,value in (('--host',''),('--port','0'),('--port','65536'),('--port','2.5'),('--connect-timeout','nan'),('--connect-timeout','inf'),('--connect-timeout','0')):
            args=base.copy();args[args.index(key)+1]=value;cases.append(args)
        with patch.object(runner,'execute') as execute,contextlib.redirect_stderr(io.StringIO()):
            for args in cases:
                with self.subTest(args=args),self.assertRaises(SystemExit) as error:runner.main(args)
                self.assertEqual(error.exception.code,2)
            execute.assert_not_called()

    def test_cli_validation_only_never_connects(self):
        boundary=Boundary()
        with patch.dict(sys.modules,{'carla':boundary.module()}),contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(runner.main(['--host','127.0.0.1','--port','2000','--connect-timeout','30']),0)
        self.assertEqual(json.loads(output.getvalue())['status'],'CONFIG_VALID_ONLY_NO_CLIENT')
        self.assertEqual(boundary.calls,[])

    def test_observer_deadline_still_caps_rpc_timeout(self):
        boundary=Boundary();time=[0.]
        def clock():time[0]+=1;return time[0]
        observer=SessionObserver(client_factory=boundary.client,clock=clock)
        observer.snapshot('offline',port=2345,rpc_timeout_s=100)
        values=[c[2] for c in boundary.calls if c[1]=='set_timeout']
        self.assertTrue(values);self.assertLess(values[0],60);self.assertLess(values[-1],values[0])
        self.assertEqual(values,observer.connection['applied_timeouts_s'])

    def test_observer_deadline_failure_no_world_or_retry(self):
        boundary=Boundary();time=[0.]
        def clock():time[0]+=20;return time[0]
        observer=SessionObserver(client_factory=boundary.client,clock=clock)
        with self.assertRaises(TimeoutError):observer.snapshot('offline',port=2345,rpc_timeout_s=30)
        self.assertEqual(boundary.count,1)
        self.assertFalse(any(c[1]=='get_world' for c in boundary.calls))

    def test_shared_observer_invalid_options_never_construct_client(self):
        boundary=Boundary();observer=SessionObserver(client_factory=boundary.client)
        for kwargs in (dict(port=0),dict(port=True),dict(rpc_timeout_s=0),dict(rpc_timeout_s=float('nan'))):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):observer.snapshot('offline',**kwargs)
        self.assertEqual(boundary.calls,[])


if __name__=='__main__':unittest.main()

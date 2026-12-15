"""Project entry/session wiring with explicit SR/CARLA/model doubles.

This does not exercise the official runtime parser or any simulator RPC.
"""
import json
import copy
import ast
import operator
import hashlib
from dataclasses import replace, asdict
from pathlib import Path
from types import SimpleNamespace as NS
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from autonomy.adapters.scenario_runtime import approval_data, prepare_xosc, PacedWorld, runner_type, validate_preparation, finalize_result
from autonomy.adapters.scenario_session import claim_session, ScenarioSession
from autonomy.adapters.scenario_sensors import BorrowedSensorLease
from autonomy.adapters.scenario_bridge import load_stationary_lead_bridge
from autonomy.behavior import BehaviorConfig
from autonomy.m3_tick_pacing import TickPacer
from autonomy.sensor_contract import EgoEstimate, MeasurementOrigin, SimulationClock
from autonomy.types import EgoState, Source, Stamp
import test_scenario_bridge as bridge_fixtures
from test_scenario_hook import Backend, World, ROOT


class Vector(NS):
    def __add__(self, other):
        return Vector(**{k:getattr(self,k,0)+getattr(other,k,0) for k in ('x','y','z')})


API=NS(__file__='EXPLICIT_TEST_DOUBLE',Location=lambda **kw:Vector(**kw),Rotation=lambda **kw:NS(**kw),
       Transform=lambda location=None,rotation=None:NS(location=location,rotation=rotation))


def approved():
    return {'approval_id':'m4-resume06','run_id':'m4sr-test-only','scenario':'m4_town02_stationary_lead',
            'execution_authorized':True,'observation_ready':True,'criteria_confirmed':True,
            'diagnostics_ready':True,'host':'172.28.48.1','port':2000,'dt_s':.05,'observation_s':18,
            'requested_speed_kmh':10.,'lead_ready_timeout_s':2.,
            'criteria':{'approach_m':1.,'final_gap_min_m':1.5,'final_gap_max_m':4.5,
                        'minimum_safe_gap_m':1.5,'approved':True,
                        'initial_gap_min_m':9.5,'initial_gap_max_m':10.5}}


def weather_fixture(world, provider, board, output, session):
    """Real WeatherGate and official method; only environment/provider are doubles."""
    from autonomy.adapters.scenario_weather import WeatherGate,load_weather_contract
    source=ROOT/'results/dependencies/scenario_runner-v0.9.16/srunner/scenariomanager/weather_sim.py'
    target=load_weather_contract(ROOT)['weather'];state=[NS(**target)]
    world.get_weather=lambda:state[0]
    world.set_weather=lambda value:state.__setitem__(0,value)
    board.InitialWeather=True;board.InitialEnvironmentSettings=True
    board.set=lambda key,value,**kw:setattr(board,key,value)
    trees=NS(blackboard=NS(Blackboard=lambda:board),common=NS(Status=NS(RUNNING='RUNNING')))
    cls=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='OSCWeatherBehavior')
    method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='update')
    scope=dict(operator=operator,CarlaDataProvider=provider,py_trees=trees,GameTime=NS(get_time=lambda:0.))
    exec(compile(ast.Module(body=[method],type_ignores=[]),str(source),'exec'),scope)
    behavior_type=type('OSCWeatherBehavior',(),dict(update=scope['update'],__module__='srunner.scenariomanager.weather_sim'))
    gate=WeatherGate(ROOT,output,session,world,provider.get_world,NS)
    def apply():
        board.CarlaWeather=NS(carla_weather=NS(**target),animation=0,datetime=None)
        behavior=behavior_type();behavior._weather=None;behavior._current_time=0.;behavior.update()
    return behavior_type,gate,apply


class BoundaryDouble:
    """Only checks wiring; supervisor/GT/apply semantics have separate tests."""
    def __init__(self,world,ego,lead,route,output,**kw):
        self.closed=False;self.calls=[];self.kw=kw
        self.ego=ego;self.lead=lead
        self.pending_control=None;self.abort_reason=None
    def normal_stop_candidate(self):return False
    def check_terminal_safety(self,clock,*,normal_stop):return None
    def arm(self,session_id):
        assert session_id==self.kw['session_id']
        self.kw['validate_session'](self.ego)
        assert self.kw['exclusive_writer_check']()
    def step(self,command,estimate,selection,clock,detail,*,ready):
        assert self.kw['exclusive_writer_check']()
        self.calls.append((command,estimate,selection,clock,detail,ready))
        return {'applied':True,'abort_reason':None,'evidence':'EXPLICIT_TEST_DOUBLE'}
    def emergency_stop(self,reason,clock=None):
        self.calls.append(('STOP',reason))
        self.abort_reason=reason
        self.pending_control={'clock':asdict(clock),'command':{'throttle':0.,'brake':1.}}
    def confirm_previous(self,clock):
        pending=self.pending_control;self.pending_control=None
        return {'request_clock':pending['clock'],'actual':{'throttle':0.,'brake':1.}} if pending else None
    def close(self):self.closed=True;return {'errors':[]}


class RuntimeTests(unittest.TestCase):
    def test_worker_cleanup_precedes_official_actor_cleanup(self):
        events=[]
        class Base:
            def __init__(self,args):self.manager=NS(cleanup=lambda:events.append('manager'))
            def _cleanup(self):events.append('actors')
        backend=NS(close=lambda:events.append('worker'))
        runner=runner_type(Base,None,None,API)(NS(),ROOT,self.folder,approved(),backend)
        runner.project_session=NS(loop=NS(close=lambda reason:events.append('sensors')),
                                  close=lambda:events.append('session'))
        runner._cleanup()
        self.assertEqual(['sensors','worker','manager','actors','session'],events)

    def test_rejected_initial_snapshot_is_saved_without_weakening_guard(self):
        from autonomy.adapters.scenario_runtime import record_initial_snapshot
        for identity in (('0.9.16','0.9.16','OtherMap'),('different','0.9.16','Town02')):
            snapshot=dict(zip(('client_version','server_version','map'),identity))
            recorded=[]
            with self.assertRaisesRegex(ValueError,'Session version/map mismatch'):
                record_initial_snapshot(lambda name,data:recorded.append((name,data.copy())),snapshot)
            self.assertEqual([('world-before.json',snapshot)],recorded)

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.folder=Path(self.tmp.name);self.loops=[];self.pacers=[]
    def tearDown(self):
        for loop in self.loops:loop.close('TEST_CLEANUP')
        for pacer in self.pacers:pacer.close()
        self.tmp.cleanup()

    def prepared_loop(self,mode='lead',*,cap=10/3.6):
        world=World();backend=NS(closed=False)
        class LeaseDouble:
            start_clock=SimulationClock(0.,0)
            closed=False
            def read(lease,clock):
                if clock.frame==1:return EgoEstimate('INITIALIZING',None),None,{'synthetic':True}
                if lease.mode=='worker_error':raise TimeoutError('WORKER_RESPONSE_TIMEOUT')
                _,selection,_=bridge_fixtures.ScenarioBridgeTests().inputs(clock.frame,0.,100.)
                raw=Stamp(Source.SENSOR,clock.timestamp_s,clock.frame,True)
                derived=replace(raw,source=Source.DERIVED)
                previous=replace(raw,timestamp_s=clock.timestamp_s-.05,frame=clock.frame-1)
                route=load_stationary_lead_bridge(ROOT).follow.route
                estimate=EgoEstimate('READY',EgoState(route.points[0],0.,3.140912482247387,derived),
                    (MeasurementOrigin('gnss',previous),MeasurementOrigin('imu',previous),
                     MeasurementOrigin('gnss',raw),MeasurementOrigin('imu',raw)))
                selection=replace(selection,observation=replace(selection.observation,stamp=derived),
                    evidence=replace(selection.evidence,origins=(MeasurementOrigin('rgb',raw),MeasurementOrigin('radar',raw))))
                if lease.mode in ('absence','invalid_absence','stale_absence','gt_absence'):
                    selection=replace(selection,observation=replace(selection.observation,
                        exists=False,on_route=False,gap_m=None,relative_speed_mps=None))
                if lease.mode=='invalid_absence':
                    selection=replace(selection,evidence=replace(selection.evidence,coverage_valid=False,invalid_reason='SYNTHETIC_INVALID'))
                if lease.mode=='stale_absence':
                    selection=replace(selection,observation=replace(selection.observation,
                        stamp=replace(derived,timestamp_s=0.,frame=0)))
                if lease.mode=='gt_absence':
                    selection=replace(selection,observation=replace(selection.observation,
                        stamp=replace(derived,source=Source.GROUND_TRUTH)))
                return estimate,None if lease.mode=='missing' else selection,{'synthetic':True}
            def close(lease):lease.closed=True;backend.closed=True;return {'errors':[]}
        lease=LeaseDouble();lease.mode=mode
        def boundary(w,e,p,validate):
            result=BoundaryDouble(w,e,None,None,p,session_id='review-'+str(len(self.loops)),
                validate_session=lambda a:validate(),exclusive_writer_check=lambda:True)
            result.arm(result.kw['session_id']);return result
        session=ScenarioSession('review-'+str(len(self.loops)),world,lambda:world,ROOT,
            self.folder/('case-'+str(len(self.loops))),lambda w,e,p:lease,
            live_boundary_factory=boundary,actuation_approved=True,requested_speed_mps=cap,
            follow_complete=lambda:None)
        loop=session.claim(world.ego);self.loops.append(loop)
        loop.step();world.frame=1;loop.step()
        return world,lease,loop,backend

    def test_approval_requires_each_gate_and_fixed_trial(self):
        path=self.folder/'approval.json'
        for key in ('execution_authorized','observation_ready','criteria_confirmed','diagnostics_ready'):
            data=approved();data[key]=False;path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError,'APPROVAL_REQUIRED'):
                approval_data(path)
        for changes in ({'host':'127.0.0.1'},{'host':'8.8.8.8'},{'dt_s':.1},{'scenario':'another'}):
            data=approved();data.update(changes);path.write_text(json.dumps(data))
            with self.assertRaises(ValueError):approval_data(path)
        path.write_text(json.dumps(approved()))
        self.assertEqual(approved(),approval_data(path))

    def test_observation_waiver_is_explicit_scoped_and_preserves_other_gates(self):
        path=self.folder/'waiver.json'
        data=approved();data.update(observation_ready=False,observation_status='NOT_CONFIRMED',
            observation_confirmation_waiver={'authorized':True,'run_id':data['run_id'],
                                            'instruction_sha256':'a'*64})
        path.write_text(json.dumps(data))
        self.assertEqual(data,approval_data(path))
        for key,value in (('execution_authorized',False),('diagnostics_ready',False),
                          ('criteria_confirmed',False),('observation_ready','false'),
                          ('observation_ready',1),('observation_status','OBSERVED')):
            invalid=copy.deepcopy(data);invalid[key]=value;path.write_text(json.dumps(invalid))
            with self.subTest(key=key),self.assertRaises(ValueError):approval_data(path)
        for key,value in (('authorized',False),('authorized',1),('run_id','m4sr-other'),
                          ('instruction_sha256',''),('instruction_sha256','g'*64)):
            invalid=copy.deepcopy(data);invalid['observation_confirmation_waiver'][key]=value
            path.write_text(json.dumps(invalid))
            with self.subTest(key=key),self.assertRaises(ValueError):approval_data(path)
        for key in ('observation_confirmation_waiver','observation_status','observation_ready'):
            invalid=copy.deepcopy(data);del invalid[key];path.write_text(json.dumps(invalid))
            with self.subTest(key=key),self.assertRaises(ValueError):approval_data(path)

    def test_run_copy_only_selects_same_session_explicit_actuation(self):
        original=(ROOT/'config/scenarios/m4_town02_stationary_lead.xosc').read_bytes()
        path=prepare_xosc(ROOT,self.folder,'m4sr-test-only')
        properties={p.get('name'):p.get('value') for p in ET.parse(path).findall('.//Controller/Properties/Property')}
        self.assertEqual(properties['session_id'],'m4sr-test-only')
        self.assertEqual(properties['actuation_enabled'],'true')
        self.assertEqual(properties['module'],'autonomy.adapters.scenario_controller')
        self.assertEqual(original,(ROOT/'config/scenarios/m4_town02_stationary_lead.xosc').read_bytes())

    def test_preparation_requires_same_run_identity_hash_and_unconsumed_receipt(self):
        approval=approved();checks=self.folder/'results/m4'/(approval['run_id']+'-checks')
        server=self.folder/'results/m4'/(approval['run_id']+'-server')
        (checks/'preparation-invocation').mkdir(parents=True);server.mkdir()
        approval_path=self.folder/'approval.json';approval_path.write_text(json.dumps(approval))
        proof={'run_id':approval['run_id'],'preparation_gate_pass':True,'window_visible':True,
               'diagnostics_verified':True,'approval_sha256':hashlib.sha256(approval_path.read_bytes()).hexdigest(),
               'host':approval['host'],'port':2000,'server_pid':12345,'server_created_utc':'2026-10-12T13:00:00Z'}
        path=checks/'runtime-dispatch.json'
        gate={'Status':'PREPARATION_GATE_PASS','AllowRpcProbe':True,'Last':{'ApprovedServerPid':12345}}
        (checks/'preparation-invocation/gate.json').write_text(json.dumps(gate))
        (server/'server-started.json').write_text(json.dumps({'ServerPid':12345,'CreatedAt':proof['server_created_utc']}))
        path.write_text(json.dumps(proof))
        self.assertEqual(proof,validate_preparation(self.folder,path,approval,approval_path))
        for key,value in (('run_id','m4sr-another'),('approval_sha256','wrong'),('server_pid',12346),
                          ('server_created_utc','other'),('server_created_utc',''),('server_pid',None),
                          ('server_pid',True),('server_pid',0),('window_visible',False)):
            changed=dict(proof);changed[key]=value;path.write_text(json.dumps(changed))
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate_preparation(self.folder,path,approval,approval_path)
        path.write_text(json.dumps(proof))
        with self.assertRaisesRegex(ValueError,'APPROVAL_OBJECT_FILE_MISMATCH'):
            validate_preparation(self.folder,path,dict(approval,requested_speed_kmh=12.),approval_path)
        with self.assertRaisesRegex(ValueError,'PATH'):
            validate_preparation(self.folder,checks/'another.json',approval,approval_path)
        (checks/'runtime-consumed.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'CONSUMED'):
            validate_preparation(self.folder,path,approval,approval_path)

    def finalization_evidence(self):
        checks={k:True for k in ('criteria_approved','approached','moving','stop_hold','no_errors','has_samples',
            'owned_sensors_clean','scenario_actors_clean','world_restored','runner_exit_ok','server_exit_ok',
            'ports_released','no_gt_safety_intervention','no_abort','no_application_errors','initial_gap_confirmed',
            'collision_sensors_clean','final_gap_within_confirmed_range','normal_commands_confirmed',
            'no_readback_errors','final_brake_confirmed')}
        status='RUNTIME_COMPLETED_PENDING_EXTERNAL_CLEANUP'
        runtime={'run_id':'m4sr-test-only','status':status,'actual_driving':'EXERCISED','errors':[],
            'follow_termination':{'status':'NORMAL_STOP_CANDIDATE','brake_confirmed':True,'follow':'EXERCISED'},
            'all_new_actor_cleanup':{'status':'PASS','remaining_new_actors':[]},
            'pending_evaluation':{'checks':checks,'errors':[]},
            'worker_cleanup':{'exit_code':0,'alive':False,'forced_kill':False,'failure':None,'errors':[]}}
        supervisor={'run_id':'m4sr-test-only','runner_exit_code':0,'owned_wsl_exited':True,
            'runtime_status':status,'server_exit_code':0,'supervisor_exit_code':0,'server_identity_matched':True,
            'forced_termination':False,'after':{'processes':[],'ports':[]},'errors':[],'normal_run_entered':True}
        return runtime,supervisor

    def test_finalization_requires_complete_pending_evidence(self):
        runtime,supervisor=self.finalization_evidence()
        self.assertEqual('PASS',finalize_result(runtime,supervisor)['status'])
        for missing in ('pending_evaluation','worker_cleanup'):
            value=copy.deepcopy(runtime);value.pop(missing)
            with self.subTest(missing=missing):
                self.assertEqual('NOT_PASSED',finalize_result(value,supervisor)['status'])
        for key in runtime['pending_evaluation']['checks']:
            value=copy.deepcopy(runtime);value['pending_evaluation']['checks'].pop(key)
            with self.subTest(key=key):
                self.assertEqual('NOT_PASSED',finalize_result(value,supervisor)['status'])
        value=copy.deepcopy(runtime);value['pending_evaluation']['checks']={}
        self.assertEqual('NOT_PASSED',finalize_result(value,supervisor)['status'])
        with self.assertRaisesRegex(ValueError,'SESSION_MISMATCH'):
            finalize_result(runtime,dict(supervisor,run_id='m4sr-another'))

    def test_finalization_external_cleanup_and_runtime_failure_cannot_pass(self):
        runtime,supervisor=self.finalization_evidence()
        for key,value in (('runner_exit_code',1),('server_exit_code',1),('supervisor_exit_code',1),
                          ('server_identity_matched',False),('owned_wsl_exited',False),('forced_termination',True),
                          ('normal_run_entered',False),('after',{}),('after',{'processes':[],'ports':[2000]}),
                          ('errors',['cleanup_failed'])):
            with self.subTest(key=key,value=value):
                self.assertEqual('NOT_PASSED',finalize_result(runtime,dict(supervisor,**{key:value}))['status'])
        for key,value in (('status','ERROR'),('actual_driving','NOT_RUN'),('errors',['runtime_failed'])):
            with self.subTest(key=key):
                self.assertEqual('NOT_PASSED',finalize_result(dict(runtime,**{key:value}),supervisor)['status'])

    def test_paced_world_single_tick_after_delay_has_no_catch_up(self):
        clock=[0];calls=[]
        def sleep(seconds):clock[0]+=int(seconds*1e9)
        def tick():calls.append(clock[0]);return len(calls)
        world=PacedWorld(NS(tick=tick,id=12),self.folder,
                         TickPacer(clock=lambda:clock[0],sleep=sleep))
        self.assertEqual(world.tick(),1)
        clock[0]=180_000_000
        self.assertEqual(world.tick(),2)
        self.assertEqual(world.tick(),3)
        self.assertEqual(calls,[0,180_000_000,230_000_000])
        self.assertEqual(world.id,12)
        world.close()
        rows=list(map(json.loads,(self.folder/'ticks.jsonl').read_text().splitlines()))
        self.assertEqual([r['frame'] for r in rows],[1,2,3])
        self.assertTrue(all(r['policy']=='NO_CATCH_UP' for r in rows))

    def test_same_process_registration_first_tick_core_delivery_and_cleanup(self):
        world=World();lead=NS(id=18,attributes={'role_name':'lead'})
        world.ego.get_transform=lambda:API.Transform(Vector(x=0,y=0,z=0),NS(yaw=180.))
        world.get_spectator=lambda:NS(set_transform=lambda _:None)
        world.get_actors=lambda:NS(filter=lambda pattern:[world.ego,lead] if pattern=='vehicle.*' else [])
        provider=NS(current=world)
        provider.get_world=lambda:provider.current
        provider.set_world=lambda w:setattr(provider,'current',w)
        board=NS(ActorsWithController={})
        trees=NS(blackboard=NS(Blackboard=lambda:board))

        class BaseDouble:
            def __init__(self,args):
                self.world=world;self.ego_vehicles=[];self.cleanup_count=0
                self.client=object()  # Phase observation is independently tested with read-only doubles.
                self.manager=NS(cleanup=lambda:None)
            def _load_and_wait_for_world(self,*a):return True
            def _prepare_ego_vehicles(self,vehicles):self.ego_vehicles=[world.ego]
            def _cleanup(self):self.cleanup_count+=1

        weather_type,gate,apply_weather=weather_fixture(world,provider,board,self.folder,'m4sr-test-only')
        runner=runner_type(BaseDouble,provider,trees,API,weather_behavior_type=weather_type)(NS(),ROOT,self.folder,approved(),Backend())
        runner.weather_gate=gate
        with patch('autonomy.adapters.scenario_actuation.ScenarioActuation',BoundaryDouble), \
             patch('autonomy.adapters.scenario_runtime.record_session_phase') as phase:
            self.assertTrue(runner._load_and_wait_for_world('Town02'))
            apply_weather()
            self.assertEqual('AFTER_SCENARIO_MAP_LOADING_BEFORE_ACTORS',phase.call_args.args[-1])
            self.pacers.append(runner.paced_world)
            runner._prepare_ego_vehicles([NS()])
            loop=claim_session('m4sr-test-only',world.ego,actuation_enabled=True)
            from autonomy.adapters.scenario_preparation import ActorPreparation
            self.assertIsInstance(runner.boundary.kw['preparation'],ActorPreparation)
            self.loops.append(loop)
            self.assertEqual(10/3.6,loop.bridge.follow.behavior_config.cruise_speed_mps)
            board.ActorsWithController[world.ego.id]=NS(control_instance=NS(loop=loop))
            # Registration/arm must not wait on future sensor messages or tick.
            command=loop.step();self.assertEqual(1.,command.brake)
            world.emit();self.assertEqual(1.,loop.step().brake)
            world.emit();command=loop.step()
            normal=runner.boundary.calls[-1]
            self.assertTrue(normal[-1]);self.assertEqual('CRUISE',normal[4]['behavior'])
            self.assertIn('lead_gap_limit',normal[4]['target']['reasons'])
            self.assertEqual(command,normal[0]);self.assertEqual(4,len(normal[1].origins))
            runner._cleanup()
            self.assertTrue(loop.closed);self.assertTrue(runner.boundary.closed)
            self.assertTrue(world.ego.is_alive)
            self.assertTrue(all(not s.is_alive for s in world.sensors))
            with self.assertRaisesRegex(RuntimeError,'UNREGISTERED'):
                claim_session('m4sr-test-only',world.ego,actuation_enabled=True)
        runner.paced_world.close()

    def test_trial_speed_cap_reaches_behavior_without_changing_default(self):
        default=load_stationary_lead_bridge(ROOT)
        capped=load_stationary_lead_bridge(ROOT,requested_speed_mps=10/3.6)
        self.assertEqual(BehaviorConfig(),default.follow.behavior_config)
        self.assertEqual(20/3.6,BehaviorConfig().cruise_speed_mps)
        self.assertEqual(replace(BehaviorConfig(),cruise_speed_mps=10/3.6),capped.follow.behavior_config)
        e,s,c=bridge_fixtures.ScenarioBridgeTests().inputs(20,0.,100.)
        for bridge,expected in ((default,20/3.6),(capped,10/3.6)):
            bridge.start()
            ego=replace(e,ego=replace(e.ego,position=bridge.follow.route.points[0],yaw_rad=3.140912482247387))
            _,detail=bridge.observe(ego,s,c)
            self.assertEqual(expected,detail['target']['speed_mps'])
            self.assertEqual('baseline',bridge.follow.controller.integral_policy)
        self.assertEqual(20/3.6,load_stationary_lead_bridge(ROOT).follow.behavior_config.cruise_speed_mps)

    def test_valid_absence_waits_braked_and_only_real_lead_opens_core(self):
        world,lease,loop,_=self.prepared_loop('absence')
        world.frame=2;self.assertEqual(1.,loop.step().brake)
        self.assertEqual('CREATED',loop.bridge.state)
        self.assertEqual('WAITING_FOR_FIRST_LEAD',loop.boundary.calls[-1][4]['state'])
        self.assertFalse(loop.boundary.calls[-1][-1])
        lease.mode='lead';world.frame=3;loop.step()
        self.assertEqual('RUNNING',loop.bridge.state)
        self.assertTrue(loop.boundary.calls[-1][-1])
        self.assertEqual(10/3.6,loop.boundary.calls[-1][4]['target']['speed_mps'])

    def test_missing_preparation_times_out_and_does_not_resume(self):
        world,lease,loop,backend=self.prepared_loop('missing')
        for frame in range(2,41):
            world.frame=frame;self.assertEqual(1.,loop.step().brake)
        world.frame=41
        loop.step();self.assertIn('LEAD_PREPARATION_TIMEOUT',loop.termination.request['reason'])
        self.assertIsNone(loop.termination.start)
        world.frame=42;loop.step();loop.close('OFFLINE_SR_CLEANUP')
        self.assertTrue(loop.closed and lease.closed and backend.closed)
        self.assertTrue(any(c[0]=='STOP' and 'LEAD_PREPARATION_TIMEOUT' in c[1] for c in loop.boundary.calls))
        lease.mode='lead';world.frame=42
        with self.assertRaisesRegex(RuntimeError,'CLOSED'):loop.step()

    def test_invalid_stale_or_gt_absence_is_not_preparation_wait(self):
        for mode in ('invalid_absence','stale_absence','gt_absence'):
            with self.subTest(mode=mode):
                world,lease,loop,_=self.prepared_loop(mode)
                # STALE case must be over .25s old, but the clock stays consecutive.
                if mode=='stale_absence':
                    lease.mode='missing'
                    for frame in range(2,7):world.frame=frame;loop.step()
                    lease.mode=mode;world.frame=7
                else:world.frame=2
                loop.step();self.assertIn('SAFETY_ABORT',loop.termination.request['reason'])
                world.frame+=1;loop.step();loop.close('OFFLINE_SR_CLEANUP')
                self.assertTrue(loop.closed)
                self.assertFalse(any(len(c)==6 and c[-1] for c in loop.boundary.calls))

    def test_started_missing_or_worker_failure_stops_without_next_tick(self):
        for mode in ('missing','worker_error'):
            with self.subTest(mode=mode):
                world,lease,loop,backend=self.prepared_loop('lead')
                world.frame=2;loop.step()
                lease.mode=mode;world.frame=3
                loop.step();self.assertIn('SAFETY_ABORT',loop.termination.request['reason'])
                self.assertTrue(any(c[0]=='STOP' for c in loop.boundary.calls))
                self.assertEqual(3,world.frame)
                world.frame=4;loop.step();loop.close('OFFLINE_SR_CLEANUP')
                self.assertTrue(loop.closed and lease.closed and backend.closed)

    def test_live_duplicate_tick_and_wrong_timestamp_are_stopped(self):
        for mode in ('duplicate','timestamp'):
            with self.subTest(mode=mode):
                world,lease,loop,_=self.prepared_loop('lead')
                world.frame=2;loop.step()
                if mode=='timestamp':
                    world.frame=3;original=world.get_snapshot
                    def bad_snapshot():
                        value=original();value.timestamp.elapsed_seconds+=.05;return value
                    world.get_snapshot=bad_snapshot
                loop.step();self.assertRegex(loop.termination.request['reason'],'CLOCK|TICK')
                self.assertTrue(any(c[0]=='STOP' for c in loop.boundary.calls))

    def test_localization_callback_after_close_is_discarded(self):
        world=World();folder=self.folder/'late-callback';folder.mkdir()
        lease=BorrowedSensorLease(world,world.ego,folder,carla_api=API,
            project_root=ROOT,session_id='late-callback',backend=Backend())
        callbacks=[s.callback for s in world.sensors if s.type_id in ('sensor.other.gnss','sensor.other.imu')]
        lease.close();before=(lease.tap.sequence,lease.tap.queue.qsize())
        value=NS(frame=1,timestamp=.05,latitude=0.,longitude=0.,altitude=0.,compass=0.,
                 accelerometer=NS(x=0.,y=0.,z=0.),gyroscope=NS(x=0.,y=0.,z=0.))
        for callback in callbacks:callback(value)
        self.assertEqual(before,(lease.tap.sequence,lease.tap.queue.qsize()))


if __name__=='__main__':unittest.main()

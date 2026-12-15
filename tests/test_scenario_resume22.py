"""Weather ownership/readback tests on explicit doubles, no CARLA imports."""
import ast
import copy
import json
import operator
from pathlib import Path
from types import SimpleNamespace as NS
import tempfile
import unittest
from unittest.mock import Mock, patch
import xml.etree.ElementTree as ET

from autonomy.adapters.scenario_runtime import PacedWorld, prepare_xosc
from autonomy.adapters.scenario_weather import WeatherGate, load_weather_contract, values, FIELDS
from autonomy.adapters.scenario_session import ScenarioSession, ProposalLoop
from autonomy.adapters.scenario_lifecycle import LifecycleJournal, restore_world
from test_scenario_resume09 import world

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'results/dependencies/scenario_runner-v0.9.16/srunner/scenariomanager/weather_sim.py'


class WeatherTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.out=Path(self.temp.name)
        self.w=world();self.current=self.w
        self.target=load_weather_contract(ROOT)['weather']
        self.initial=dict(self.target,cloudiness=10.,sun_altitude_angle=30.,sun_azimuth_angle=250.)
        self.weather=NS(**self.initial);self.calls=[]
        self.w.get_weather=lambda:self.weather
        def set_weather(v):self.calls.append(values(v));self.weather=v
        self.w.set_weather=set_weather
        self.gate=WeatherGate(ROOT,self.out,'offline22',self.w,lambda:self.current,NS)
        self.p=PacedWorld(self.w,self.out)
        # Unmodified official update body + inert Blackboard/provider. This
        # checks the real callsite, not a test-only allowlist bypass.
        cls=next(n for n in ast.parse(SOURCE.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='OSCWeatherBehavior')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='update')
        self.board=NS(set=lambda key,val,**kw:setattr(self.board,key,val))
        scope={'operator':operator,'CarlaDataProvider':NS(get_world=lambda:self.p),
            'py_trees':NS(blackboard=NS(Blackboard=lambda:self.board),common=NS(Status=NS(RUNNING='RUNNING'))),
            'GameTime':NS(get_time=lambda:5.)}
        exec(compile(ast.Module(body=[method],type_ignores=[]),str(SOURCE),'exec'),scope)
        self.behavior_type=type('OSCWeatherBehavior',(),{'update':scope['update'],
            '__module__':'srunner.scenariomanager.weather_sim'})
        self.b=self.behavior_type();self.b._weather=None;self.b._current_time=0.
        self.environment={'InitialWeather':True,'InitialEnvironmentSettings':True}
        self.p.bind_weather_owner(self.gate,self.behavior_type,SOURCE,lambda:self.environment)
    def tearDown(self):self.p.close();self.temp.cleanup()
    def apply(self,animation=0):
        self.board.CarlaWeather=NS(carla_weather=NS(**dict(self.target,wind_intensity=30.,fog_density=100.)),
                                   animation=animation,datetime=None)
        return self.b.update()
    def rows(self):return [json.loads(s) for s in (self.out/'weather-readbacks.jsonl').read_text().splitlines()]
    def test_full_recorded_contract_and_generated_copy(self):
        original=ROOT/'config/scenarios/m4_town02_stationary_lead.xosc';before=original.read_bytes()
        x=ET.parse(prepare_xosc(ROOT,self.out,'offline22',follow_window=True))
        self.assertEqual(14,len(self.target));self.assertEqual(-1,self.target['sun_azimuth_angle'])
        self.assertEqual(1,len(x.findall('.//EnvironmentAction')))
        self.assertEqual(14,len(x.findall('.//Environment/ParameterDeclarations/ParameterDeclaration')))
        self.assertEqual('false',x.find('.//TimeOfDay').get('animation'))
        self.assertEqual('1.0',x.find('.//RoadCondition').get('frictionScaleFactor'))
        self.assertEqual(before,original.read_bytes())
    def test_official_first_update_pending_then_apply_and_readbacks(self):
        self.assertEqual('RUNNING',self.b.update());self.assertFalse(self.gate.applied)
        self.assertEqual('RUNNING',self.apply());self.assertEqual([self.target],self.calls)
        for stage in ('BEFORE_SENSOR_PREPARATION','BEFORE_FOLLOW_ACTIVE','BEFORE_NORMAL_COMMAND'):
            self.assertEqual(self.target,self.gate.check(stage))
        self.assertTrue(all(r['run_id']=='offline22' for r in self.rows()))
        self.assertEqual(100,self.rows()[-1]['frame']);self.assertEqual(5.,self.rows()[-1]['simulation_time_s'])
        self.b.update();self.assertEqual(1,len(self.calls))
    def test_set_return_success_but_readback_mismatch(self):
        self.w.set_weather=lambda _:None
        with self.assertRaisesRegex(RuntimeError,'READBACK_MISMATCH'):self.apply()
        self.assertFalse(self.gate.applied)
    def test_set_failure(self):
        self.w.set_weather=Mock(side_effect=RuntimeError('APPLY_FAILED'))
        with self.assertRaisesRegex(RuntimeError,'APPLY_FAILED'):self.apply()
        self.assertEqual('FAIL',self.gate.summary()['status'])
    def test_missing_nonfinite_invalid_and_read_exception(self):
        self.apply()
        for field,value in [('cloudiness',float('nan')),('fog_density',float('inf')),('wetness',-1.)]:
            with self.subTest(field=field):
                self.gate.failure=None;self.weather=NS(**dict(self.target,**{field:value}))
                with self.assertRaisesRegex(RuntimeError,'WEATHER_NOT_VERIFIED'):self.gate.check('TEST')
        self.gate.failure=None;self.weather=NS(**self.target);delattr(self.weather,'dust_storm')
        with self.assertRaises(RuntimeError):self.gate.check('MISSING')
        self.gate.failure=None;self.w.get_weather=Mock(side_effect=RuntimeError('READ_FAILED'))
        with self.assertRaisesRegex(RuntimeError,'READ_FAILED'):self.gate.check('EXCEPTION')
    def test_followup_official_write_latches_without_second_application(self):
        self.apply()
        with self.assertRaisesRegex(RuntimeError,'SUBSEQUENT'):self.apply()
        self.assertEqual(1,len(self.calls))
        with self.assertRaises(RuntimeError):self.gate.check('BEFORE_NORMAL_COMMAND')
    def test_nonofficial_write_or_animated_initial_rejected(self):
        with self.assertRaisesRegex(RuntimeError,'UNVERIFIED_OFFICIAL'):self.p.set_weather(NS(**self.target))
        self.assertEqual([],self.calls)
        self.gate.failure=None
        with self.assertRaisesRegex(RuntimeError,'UNVERIFIED_OFFICIAL'):self.apply(animation=1)
        self.assertEqual([],self.calls)
    def test_external_weather_change_blocks_next_command(self):
        self.apply();self.weather=NS(**dict(self.target,cloudiness=99.))
        boundary=NS(step=Mock())
        loop=object.__new__(ProposalLoop);loop.session=NS(weather_gate=self.gate)
        loop.boundary=boundary;loop.normal_start=None
        with self.assertRaisesRegex(RuntimeError,'READBACK_MISMATCH'):
            loop.record(None,NS(throttle=.4),{},ready=True)
        boundary.step.assert_not_called()
    def test_unverified_blocks_sensor_factory_and_follow_boundary(self):
        loop=object.__new__(ProposalLoop);factory=Mock();boundary=NS(step=Mock())
        loop.session=NS(weather_gate=self.gate,factory=factory);loop.boundary=boundary;loop.normal_start=None
        with self.assertRaisesRegex(RuntimeError,'NOT_OBSERVED'):loop._start_sensors()
        factory.assert_not_called()
        with self.assertRaises(RuntimeError):loop.record(None,NS(throttle=.3),{},ready=True)
        boundary.step.assert_not_called()
    def test_changed_world_blocks_apply_and_read(self):
        self.current=NS(id=999)
        with self.assertRaisesRegex(RuntimeError,'WORLD_ID_CHANGED'):self.apply()
        self.assertEqual([],self.calls)
    def test_initial_environment_completion_required_before_readback(self):
        self.environment['InitialEnvironmentSettings']=False
        with self.assertRaisesRegex(RuntimeError,'INITIAL_ENVIRONMENT_NOT_COMPLETE'):self.apply()
        self.assertEqual([],self.calls);self.assertFalse(self.gate.applied)
    def test_restore_uses_initial_weather_after_success_and_failure(self):
        self.apply()
        self.weather=NS(**dict(self.target,cloudiness=88.))
        with self.assertRaises(RuntimeError):self.gate.check('MISMATCH')
        writes={}
        receipt=restore_world(NS(get_world=lambda:self.w),{'map':'Town02'},('s',NS(**self.initial),'view'),
            lambda n,d:writes.update({n:copy.deepcopy(d)}),LifecycleJournal(self.out),
            lambda:{'weather':values(self.w.get_weather())},lambda a,b:{'ok':b['weather']==self.initial},
            expected_world_id=self.w.id,initial_actor_identity={'world_id':self.w.id,'actors':[]})
        self.assertTrue(receipt['ok']);self.assertEqual(self.initial,self.gate.restored())
        self.assertEqual('FAIL',self.gate.summary()['status']) # trial failure never erased
        self.assertEqual(0,receipt['map_load_calls']);self.assertEqual('PASS',receipt['all_new_actor_cleanup']['status'])
    def test_float32_roundoff_only_and_missing_stage_never_passes(self):
        self.apply();self.weather.mie_scattering_scale=.029999999329447746
        self.gate.check('ROUNDING');self.weather.sun_altitude_angle=44.999
        with self.assertRaises(RuntimeError):self.gate.check('MISMATCH')
    def test_real_proposal_loop_weather_loss_brakes_then_confirms_and_cleans(self):
        import test_scenario_resume18 as fixture_module
        fixture=fixture_module.Resume18Tests();fixture.setUp()
        folder=self.out/'loop';folder.mkdir()
        state=[NS(**self.target)]
        fixture.w.get_weather=lambda:state[0]
        fixture.w.set_weather=lambda v:state.__setitem__(0,v)
        gate=WeatherGate(ROOT,folder,'resume18-offline',fixture.w,lambda:fixture.w,NS)
        gate.apply_initial(fixture.w,NS(**self.target),verified_call=True,animation=False,environment_status=self.environment)
        def session(*a,**kw):return ScenarioSession(*a,**kw,weather_gate=gate)
        try:
            with patch.object(fixture_module,'ScenarioSession',side_effect=session):loop=fixture.build_loop()
            rows=[json.loads(s) for s in (folder/'weather-readbacks.jsonl').read_text().splitlines()]
            self.assertIn('BEFORE_SENSOR_PREPARATION',[r['stage'] for r in rows])
            self.assertIn('BEFORE_FOLLOW_ACTIVE',[r['stage'] for r in rows])
            count=sum(c.throttle>0 for c in fixture.w.ego.commands)
            state[0]=NS(**dict(self.target,sun_altitude_angle=-30.))
            fixture.clock(29);loop.step()
            self.assertIn('WEATHER_NOT_VERIFIED',loop.termination.request['reason'])
            self.assertEqual(count,sum(c.throttle>0 for c in fixture.w.ego.commands))
            self.assertEqual((0.,1.),(fixture.w.ego.commands[-1].throttle,fixture.w.ego.commands[-1].brake))
            fixture.clock(30);loop.step()
            self.assertTrue(loop.termination.result['brake_confirmed'])
            self.assertEqual(['SR_STOP'],fixture.stops)
            loop.close();self.assertTrue(fixture.lease.closed)
        finally:fixture.tearDown()
    def test_gate_bound_brake_only_never_starts_core(self):
        import test_scenario_hook as hook
        from autonomy.adapters.scenario_sensors import BorrowedSensorLease
        w=hook.World();w.get_weather=lambda:NS(**self.target);w.set_weather=lambda v:None
        folder=self.out/'brake';folder.mkdir()
        gate=WeatherGate(ROOT,folder,'brake22',w,lambda:w,NS)
        gate.apply_initial(w,NS(**self.target),verified_call=True,animation=False,environment_status=self.environment)
        stops=[]
        session=ScenarioSession('brake22',w,lambda:w,ROOT,folder/'session',
            lambda w,e,p:BorrowedSensorLease(w,e,p,carla_api=hook.API,project_root=ROOT,
                session_id='brake22',backend=hook.Backend()),brake_only=True,
            diagnostic_complete=lambda:stops.append('SR_STOP'),weather_gate=gate)
        loop=session.claim(w.ego)
        try:
            loop.step();w.emit();loop.step();w.emit();command=loop.step()
            self.assertEqual((0.,1.),(command.throttle,command.brake))
            self.assertEqual('CREATED',loop.bridge.state);self.assertEqual(['SR_STOP'],stops)
        finally:loop.close()
        self.assertTrue(all(not s.is_alive for s in w.sensors))


if __name__=='__main__':unittest.main()

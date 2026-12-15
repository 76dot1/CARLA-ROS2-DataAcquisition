"""Offline session tests. Production CARLA factory is never used."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from autonomy.adapters.m1_session_adapter import SessionObserver, WEATHER, compare_snapshots, validate_snapshot

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('m1_session_cli', ROOT/'scripts/run_m1_session.py')
session = importlib.util.module_from_spec(spec)
spec.loader.exec_module(session)


def snapshot():
    return {'client_version': '0.9.16', 'server_version': '0.9.16', 'map': 'Town02',
            'actors': {p: [] for p in ('vehicle.*', 'walker.*', 'sensor.*')},
            'settings': {'synchronous_mode': False, 'no_rendering_mode': False},
            'weather': dict.fromkeys(WEATHER, 0.0),
            'view': {'location': dict.fromkeys(('x', 'y', 'z'), 0.0),
                     'rotation': dict.fromkeys(('pitch', 'yaw', 'roll'), 0.0)}}


def result():
    return {'status': 'PASS', 'errors': [], 'collisions': [], 'sample_count': 1,
            'hashes': {'src/test.py':'hash'}, 'capture':True,'offset_m':0,'cruise_speed_mps':20/3.6,
            'cleanup': {'ok': True, 'collision_query_ok': True},
            'environment': {'collision_listening': True},
            'collision_sensor_proof': {'status': 'PASS'}, 'evaluation': {'pass': True},
            'planned_interrupt_step': None}


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name)/'session'
        self.config = json.loads((ROOT/'config/m1_route.json').read_text(encoding='utf-8'))
        self.observer = Mock(events=[])
        self.observer.snapshot.side_effect = [snapshot(), snapshot()]
        self.value = result()
        self.runner = Mock(side_effect=self.drive)
        self.space = Mock(return_value={'test': 30*session.GIB})
        self.hashes = Mock(return_value={'src/test.py': 'hash'})
        self.server = Mock(return_value={'receipt_sha256': 'receipt'})

    def drive(self, config, output, *args):
        (output/'frames').mkdir(parents=True)
        (output/'frames/1.png').write_bytes(b'image fixture')
        session.save(output/'result.json', self.value)
        return self.value

    def execute(self, kind='normal', **kwargs):
        return session.execute(self.output, 'example.invalid', kind, config=self.config,
                               observer=self.observer, runner=self.runner,
                               space_check=self.space, hash_fn=self.hashes,
                               server_check=self.server, **kwargs)

    def test_normal_one_run_and_no_extra_tick(self):
        r = self.execute()
        self.assertEqual(r['status'], 'PASS')
        self.assertEqual(r['overall_status'], 'PENDING_WINDOWS_POSTCHECK')
        self.assertEqual(r['scope'], 'WSL_WORKER')
        self.assertEqual(r['server_state'], 'TOWN02_OBSERVED_PENDING_WINDOWS_POSTCHECK')
        self.assertEqual(self.runner.call_count, 1)
        self.assertEqual(self.observer.snapshot.call_count, 2)
        self.assertEqual(self.observer.snapshot.call_args_list[0].kwargs, {'prepare_town02': True})
        self.assertEqual(self.observer.snapshot.call_args_list[1].kwargs, {})
        self.assertEqual(self.runner.call_args.args[5:], (None, True))
        self.assertEqual(json.loads((self.output/'session-result.json').read_text())['status'], 'PASS')

    def test_invalid_numbers_and_kind_before_connect(self):
        for speed, offset in ((float('nan'), 0), (float('inf'), 0), (10, 0), (20, .5)):
            with self.subTest(speed=speed, offset=offset), self.assertRaises(ValueError):
                self.execute(speed=speed, offset=offset)
        self.observer.snapshot.assert_not_called()

    def test_bad_config_before_connect(self):
        self.config['dt'] = .1
        with self.assertRaises(ValueError): self.execute()
        self.observer.snapshot.assert_not_called()

    def test_existing_output_preserved(self):
        self.output.mkdir()
        with self.assertRaises(ValueError): self.execute()
        self.runner.assert_not_called()

    def test_space_blocks_before_connect(self):
        self.space.side_effect = ValueError('space')
        with self.assertRaises(ValueError): self.execute()
        self.observer.snapshot.assert_not_called()

    def test_wrong_map_blocks_runner(self):
        s = snapshot(); s['map'] = 'Town10HD_Opt'
        self.observer.snapshot.side_effect = [s]
        self.assertEqual(self.execute()['status'], 'FAIL')
        self.runner.assert_not_called()

    def test_snapshot_preconditions(self):
        for key in ('version', 'actor', 'sync', 'numeric'):
            s = snapshot()
            if key == 'version': s['server_version'] = '0.9.15'
            if key == 'actor': s['actors']['sensor.*'] = [123]
            if key == 'sync': s['settings']['synchronous_mode'] = True
            if key == 'numeric': s['weather']['wetness'] = float('nan')
            with self.subTest(key=key), self.assertRaises(ValueError): validate_snapshot(s)

    def test_runner_failure_preserved(self):
        self.value['status'] = 'FAIL'
        self.assertEqual(self.execute()['status'], 'FAIL')
        self.assertEqual(self.observer.snapshot.call_count, 1)

    def test_runner_exception_not_retried(self):
        self.runner.side_effect = RuntimeError('run failed')
        self.assertEqual(self.execute()['errors'][0]['stage'], 'drive')
        self.assertEqual(self.runner.call_count, 1)

    def test_post_timeout_no_retry(self):
        self.observer.snapshot.side_effect = [snapshot(), TimeoutError('post timeout')]
        r = self.execute()
        self.assertEqual(r['status'], 'FAIL')
        self.assertEqual(r['errors'][0]['stage'], 'after_snapshot')
        self.assertEqual(self.observer.snapshot.call_count, 2)

    def test_cleanup_failure(self):
        self.value['cleanup']['ok'] = False
        self.assertEqual(self.execute()['status'], 'FAIL')

    def test_missing_result(self):
        self.runner.side_effect = lambda *args: self.value
        self.assertEqual(self.execute()['errors'][0]['stage'], 'saved_result')

    def test_corrupt_result(self):
        def bad(*args):
            self.drive(*args)
            (args[1]/'result.json').write_text('{')
            return self.value
        self.runner.side_effect = bad
        self.assertEqual(self.execute()['status'], 'FAIL')

    def test_result_mismatch(self):
        def bad(*args):
            self.drive(*args)
            return dict(self.value, status='FAIL')
        self.runner.side_effect = bad
        self.assertEqual(self.execute()['errors'][0]['stage'], 'saved_result')

    def test_manual_interrupt_keeps_original(self):
        self.value.update(status='INTERRUPTED', interruption={'stage': 'run'})
        r = self.execute('manual-interrupt')
        self.assertEqual((r['status'], r['interrupt_check'], r['run_status']), ('PASS', 'PASS', 'INTERRUPTED'))

    def test_wrong_interrupts_rejected(self):
        for status, stage, step in (('PASS','run',None), ('INTERRUPTED','prepare',None),
                                    ('EXPECTED_INTERRUPT','run',10)):
            r = result(); r.update(status=status, interruption={'stage': stage}, planned_interrupt_step=step)
            with self.subTest(status=status), self.assertRaises(ValueError):
                session.check_run(r, 'manual-interrupt')
        r=result();r['status']='INTERRUPTED'
        with self.assertRaises(ValueError):session.check_run(r,'normal')

    def test_hash_change(self):
        self.hashes.side_effect = [{'src/test.py':'hash'}, {'src/test.py':'new'}]
        self.assertEqual(self.execute()['errors'][0]['stage'], 'after_hashes')

    def test_image_budget(self):
        with patch.object(session, 'MAX_IMAGE_BYTES', 1):
            self.assertEqual(self.execute()['status'],'FAIL')

    def test_final_save_failure_is_failure(self):
        original = session.save
        def fail_final(path,data):
            if path.name == 'session-result.json': raise OSError('disk full')
            original(path,data)
        with patch.object(session,'save',side_effect=fail_final):
            self.assertEqual(self.execute()['status'],'FAIL')

    def test_atomic_save_failure_keeps_previous(self):
        p=Path(self.tmp.name)/'result.json';p.write_text('old')
        with self.assertRaises(ValueError): session.save(p,{'value':float('nan')})
        self.assertEqual(p.read_text(),'old')

    def test_pose_weather_settings_comparison(self):
        a=snapshot();b=copy.deepcopy(a)
        a['view']['rotation']['yaw']=180;b['view']['rotation']['yaw']=-180
        self.assertTrue(compare_snapshots(a,b)['ok'])
        b['view']['location']['x']=.001
        self.assertFalse(compare_snapshots(a,b)['ok'])
        b=copy.deepcopy(a);b['weather']['wetness']=1
        self.assertFalse(compare_snapshots(a,b)['ok'])
        b=copy.deepcopy(a);b['settings']['extra']=True
        self.assertFalse(compare_snapshots(a,b)['ok'])

    def test_offset_configuration(self):
        session.validate_request(self.config,'offset',20,-.5)
        session.validate_request(self.config,'offset',20,.5)
        with self.assertRaises(ValueError):session.validate_request(self.config,'offset',20,0)

    def test_observer_error_has_stage_and_no_retry(self):
        client=Mock()
        client.get_client_version.return_value='0.9.16'
        client.get_server_version.side_effect=TimeoutError('offline timeout')
        observer=SessionObserver(client_factory=Mock(return_value=client))
        with self.assertRaises(TimeoutError):observer.snapshot('example.invalid')
        self.assertEqual(observer.events[-1]['stage'],'server_version')
        self.assertIn('TimeoutError',observer.events[-1]['traceback'])
        client.get_world.assert_not_called()
        self.assertEqual(client.get_server_version.call_count,1)

    def test_observer_deadline(self):
        client=Mock()
        clock=Mock(side_effect=[0,61,61])
        factory=Mock(return_value=client)
        observer=SessionObserver(client_factory=factory,clock=clock)
        with self.assertRaises(TimeoutError):observer.snapshot('example.invalid')
        factory.assert_not_called()

    def test_ownership_failure_before_connect(self):
        self.server.side_effect=ValueError('PID mismatch')
        with self.assertRaises(ValueError): self.execute()
        self.observer.snapshot.assert_not_called()

    def test_server_receipt_matches_current_process(self):
        p=Path(self.tmp.name)/'server-started.json'
        receipt={'State':'STARTED_MAP_NOT_VERIFIED','ServerPid':123,
                 'CreatedAt':'2026-09-14T09:00:00+00:00',
                 'Plan':{'Arguments':['/Game/Carla/Maps/Town02'],'CanStart':True,'Executable':'D:/Carla.exe'}}
        p.write_text(json.dumps(receipt))
        current={'Pid':123,'CreatedAt':receipt['CreatedAt'],'Path':'D:/Carla.exe','Owners':[123]}
        with patch.object(session.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=json.dumps(current))):
            self.assertEqual(session.check_server(p, current)['process']['Pid'],123)
        current['Owners']=[456]
        with patch.object(session.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=json.dumps(current))):
            with self.assertRaises(ValueError):session.check_server(p, current)

    def test_observer_success_only_reads(self):
        from autonomy.adapters.m1_adapter import settings_data
        # A strict object has no world mutation methods; accidental writes fail this test.
        fields=('synchronous_mode','no_rendering_mode','fixed_delta_seconds','substepping',
                'max_substep_delta_time','max_substeps','max_culling_distance','deterministic_ragdolls',
                'tile_stream_distance','actor_active_distance','spectator_as_ego')
        settings=SimpleNamespace(**dict.fromkeys(fields,0))
        settings.synchronous_mode=False;settings.no_rendering_mode=False
        transform=SimpleNamespace(location=SimpleNamespace(x=0,y=0,z=0),
                                  rotation=SimpleNamespace(pitch=0,yaw=0,roll=0))
        world=SimpleNamespace(get_map=lambda:SimpleNamespace(name='Carla/Maps/Town02'),
            get_snapshot=lambda:SimpleNamespace(id=12,frame=34,timestamp=SimpleNamespace(
                elapsed_seconds=1.25,delta_seconds=.05,platform_timestamp=1700000000.5)),
            get_actors=lambda:SimpleNamespace(filter=lambda p:[]),get_settings=lambda:settings,
            get_weather=lambda:SimpleNamespace(**dict.fromkeys(WEATHER,0)),
            get_spectator=lambda:SimpleNamespace(get_transform=lambda:transform))
        client=SimpleNamespace(set_timeout=lambda s:None,get_client_version=lambda:'0.9.16',
                               get_server_version=lambda:'0.9.16',get_world=lambda:world)
        observer=SessionObserver(client_factory=lambda h,p:client)
        data=observer.snapshot('example.invalid')
        validate_snapshot(data)
        self.assertTrue(all(e['ok'] for e in observer.events))
        json.dumps(data,allow_nan=False)

    def test_new_modules_import_without_carla(self):
        import subprocess, sys
        command = "import sys,runpy; runpy.run_path('scripts/run_m1_session.py',run_name='offline_import'); assert 'carla' not in sys.modules; assert 'rclpy' not in sys.modules"
        p=subprocess.run([sys.executable,'-B','-S','-c',command],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_run_hash_mismatch(self):
        self.value['hashes']={'src/test.py':'other'}
        self.assertEqual(self.execute()['errors'][0]['stage'],'run_checks')


class ServerTimestampTests(unittest.TestCase):
    ACTUAL = '2026-09-14T12:02:07.5380494Z'

    def test_actual_seven_digits_and_utc(self):
        parsed=session.parse_server_created_at(self.ACTUAL)
        self.assertEqual(parsed[1],5380494)
        self.assertEqual(parsed,session.parse_server_created_at(self.ACTUAL[:-1]+'+00:00'))

    def test_fraction_lengths(self):
        for digits in ('','1','12','123','1234','12345','123456','1234567'):
            with self.subTest(digits=digits):
                value='2026-09-14T12:02:07'+('.'+digits if digits else '')+'Z'
                self.assertEqual(session.parse_server_created_at(value)[1],int(digits.ljust(7,'0')))

    def test_timezones_and_date_boundary(self):
        self.assertEqual(session.parse_server_created_at(self.ACTUAL),
                         session.parse_server_created_at('2026-09-14T21:02:07.5380494+09:00'))
        self.assertEqual(session.parse_server_created_at('2026-09-14T00:00:00.1+09:00'),
                         session.parse_server_created_at('2026-09-13T15:00:00.1000000Z'))

    def test_precision_not_truncated(self):
        base=session.parse_server_created_at(self.ACTUAL)
        for value in ('2026-09-14T12:02:07.5380495Z','2026-09-14T12:02:07.5380504Z',
                      '2026-09-14T12:02:08.5380494Z','2026-09-14T12:02:07.538049Z'):
            with self.subTest(value=value):self.assertNotEqual(base,session.parse_server_created_at(value))
        self.assertEqual(session.parse_server_created_at('2026-09-14T12:02:07.538049Z'),
                         session.parse_server_created_at('2026-09-14T12:02:07.5380490Z'))

    def test_bad_formats(self):
        for value in (None,42,'',' '+self.ACTUAL,self.ACTUAL+' ',self.ACTUAL+'\n',
                      '2026-09-14T12:02:07.Z','2026-09-14T12:02:07.12345678Z',
                      '2026-09-14T12:02:07','2026-09-14T12:02:07Zjunk',
                      '2026-09-14 12:02:07Z','２０２６-09-14T12:02:07Z'):
            with self.subTest(value=value),self.assertRaises(ValueError):session.parse_server_created_at(value)

    def test_bad_calendar_and_offset(self):
        for value in ('2026-13-14T12:02:07Z','2026-02-29T12:02:07Z','2026-09-31T12:02:07Z',
                      '2026-09-14T24:02:07Z','2026-09-14T12:60:07Z','2026-09-14T12:02:60Z',
                      '2026-09-14T12:02:07+24:00','2026-09-14T12:02:07+00:60'):
            with self.subTest(value=value),self.assertRaises(ValueError):session.parse_server_created_at(value)
        session.parse_server_created_at('2024-02-29T12:02:07Z')

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'receipt.json'
        self.receipt={'State':'STARTED_MAP_NOT_VERIFIED','ServerPid':123,'CreatedAt':self.ACTUAL,
                      'Plan':{'Arguments':['/Game/Carla/Maps/Town02'],'CanStart':True,'Executable':'D:/Carla.exe'}}
        self.current={'Pid':123,'CreatedAt':self.ACTUAL[:-1]+'+00:00','Path':'D:/Carla.exe','Owners':[123]}
        self.write_receipt()

    def write_receipt(self):
        self.path.write_text(json.dumps(self.receipt),encoding='utf-8-sig')

    def check(self):
        with patch.object(session.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=json.dumps(self.current))):
            return session.check_server(self.path, self.current)

    def test_bom_real_precision_receipt_preserved(self):
        import hashlib
        raw=self.path.read_bytes()
        result=self.check()
        self.assertEqual(result['receipt_sha256'],hashlib.sha256(raw).hexdigest())
        self.assertEqual(self.path.read_bytes(),raw)
        self.assertEqual(result['process']['CreatedAt'],self.current['CreatedAt'])

    def test_reused_pid_with_different_time_blocked(self):
        self.current['CreatedAt']='2026-09-14T12:02:07.5380495Z'
        with self.assertRaisesRegex(ValueError,'mismatch'):self.check()

    def test_identity_guards_retained(self):
        for key,value in (('Pid',456),('Path','D:/Other.exe'),('Owners',[456])):
            old=self.current[key];self.current[key]=value
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'mismatch'):self.check()
            self.current[key]=old

    def test_invalid_receipt_no_windows_call(self):
        self.receipt['CreatedAt']='bad';self.write_receipt()
        with patch.object(session.subprocess,'run') as proc:
            with self.assertRaisesRegex(ValueError,'receipt.CreatedAt'):session.check_server(self.path, self.current)
            proc.assert_not_called()

    def test_invalid_current_label(self):
        self.current['CreatedAt']='bad'
        with self.assertRaisesRegex(ValueError,'current.CreatedAt'):self.check()

    def test_missing_evidence_and_bad_json(self):
        with self.assertRaises(ValueError): session.check_server(self.path)
        self.path.write_text('{')
        with self.assertRaises(ValueError): self.check()

    def test_timestamp_failure_blocks_session_connection(self):
        self.current['CreatedAt']='2026-09-14T12:02:07.5380495Z'
        observer=Mock();runner=Mock()
        with self.assertRaises(ValueError):
            session.execute(Path(self.tmp.name)/'out','example.invalid','normal',
                            observer=observer,runner=runner,space_check=lambda p:{},
                            server_check=lambda p:self.check())
        observer.snapshot.assert_not_called();runner.assert_not_called()


class WindowsPrecheckTests(unittest.TestCase):
    def setUp(self):
        import hashlib
        self.tmp = tempfile.TemporaryDirectory(prefix='m1 precheck ')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.output = self.root/'worker'
        self.receipt_path = self.root/'receipt.json'
        self.receipt = {'State':'STARTED_MAP_NOT_VERIFIED','ServerPid':123,
            'CreatedAt':ServerTimestampTests.ACTUAL,
            'Plan':{'CanStart':True,'Arguments':['/Game/Carla/Maps/Town02'],'Executable':'D:/Carla.exe'}}
        self.receipt_path.write_text(json.dumps(self.receipt),encoding='utf-8-sig')
        self.run_id = 'a'*32
        self.evidence = {'schema_version':1,'status':'PASS','run_id':self.run_id,
            'kind':'normal','host':'example.invalid','speed_kmh':20,'offset_m':0,
            'worker_output':str(self.output), 'hashes':{'src/test.py':'abc'},
            'server':{'receipt_sha256':hashlib.sha256(self.receipt_path.read_bytes()).hexdigest(),
                      'process':{'Pid':123,'CreatedAt':ServerTimestampTests.ACTUAL,
                                 'Path':'D:/Carla.exe','Owners':[123]}}}
        self.before = self.root/'windows-before.json'
        self.hash_patch = patch.object(session,'hashes',return_value={'src/test.py':'abc'})
        self.hash_patch.start(); self.addCleanup(self.hash_patch.stop)

    def write_before(self):
        self.before.write_text(json.dumps(self.evidence),encoding='utf-8-sig')

    def check(self):
        self.write_before()
        return session.check_precheck(self.before,self.receipt_path,self.run_id,self.output,
                                      'example.invalid','normal',20,0)

    def test_valid_bom_and_no_external_call(self):
        import hashlib
        with patch.object(session.subprocess,'run',side_effect=AssertionError('External call forbidden')):
            value = self.check()
        self.assertEqual(value['run_id'],self.run_id)
        self.assertEqual(value['precheck_sha256'],hashlib.sha256(self.before.read_bytes()).hexdigest())

    def test_binding_rejected_before_carla(self):
        for key,bad in (('schema_version',2),('status','FAIL'),('run_id','b'*32),
                        ('kind','offset'),('host','other'),('speed_kmh',10),('offset_m',.5),
                        ('worker_output',str(self.root/'other')),('hashes',{'src/test.py':'changed'})):
            old=self.evidence[key]; self.evidence[key]=bad; self.write_before()
            observer=Mock(); runner=Mock()
            with self.subTest(key=key),self.assertRaises(ValueError):
                session.execute(self.output,'example.invalid','normal',observer=observer,runner=runner,
                    space_check=lambda p:{},server_record=self.receipt_path,precheck=self.before,run_id=self.run_id)
            observer.snapshot.assert_not_called(); runner.assert_not_called()
            self.evidence[key]=old

    def test_receipt_change_and_bad_process(self):
        self.evidence['server']['receipt_sha256']='old'
        with self.assertRaises(ValueError):self.check()
        self.evidence['server']['process']['Owners']=[456]
        with self.assertRaises(ValueError):self.check()

    def test_missing_corrupt_and_no_legacy_fallback(self):
        self.before.write_text('{')
        with self.assertRaises(ValueError):
            session.check_precheck(self.before,self.receipt_path,self.run_id,self.output,'example.invalid','normal',20,0)
        with self.assertRaises(ValueError):session.check_server(self.receipt_path)
        self.before.unlink()
        with self.assertRaises(OSError):
            session.check_precheck(self.before,self.receipt_path,self.run_id,self.output,'example.invalid','normal',20,0)

    def test_production_worker_has_no_windows_program_call(self):
        source=(ROOT/'scripts/run_m1_session.py').read_text()
        self.assertNotIn('powershell.exe',source)
        self.assertNotIn('cmd.exe',source)


class Town02PreparationTests(unittest.TestCase):
    def setUp(self):
        self.order = []
        self.old = self.world('Town10HD_Opt', 'old')
        self.new = self.world('Town02', 'new')
        self.active = self.old
        self.client = Mock()
        self.client.get_client_version.return_value = '0.9.16'
        self.client.get_server_version.return_value = '0.9.16'
        self.client.get_world.side_effect = lambda: self.active
        self.client.load_world.side_effect = self.load
        self.observer = SessionObserver(client_factory=lambda h, p: self.client)

    def world(self, map_name, label, occupied=False):
        def read(name, value):
            self.order.append(label + '.' + name)
            return value
        fields = ('synchronous_mode','no_rendering_mode','fixed_delta_seconds','substepping',
                  'max_substep_delta_time','max_substeps','max_culling_distance','deterministic_ragdolls',
                  'tile_stream_distance','actor_active_distance','spectator_as_ego')
        settings = SimpleNamespace(**dict.fromkeys(fields, 0))
        settings.synchronous_mode = False
        settings.no_rendering_mode = False
        transform = SimpleNamespace(location=SimpleNamespace(x=0,y=0,z=0),
                                    rotation=SimpleNamespace(pitch=0,yaw=0,roll=0))
        # No spawn, tick or write methods: accidental mutation immediately fails.
        return SimpleNamespace(
            get_snapshot=lambda: read('snapshot', SimpleNamespace(id=11 if label=='old' else 22,
                frame=123 if label=='old' else 4, timestamp=SimpleNamespace(
                    elapsed_seconds=6.15 if label=='old' else .2,
                    delta_seconds=.05,platform_timestamp=1700000000.125))),
            get_map=lambda: read('map', SimpleNamespace(name='/Game/Carla/Maps/'+map_name)),
            get_actors=lambda: read('actors', SimpleNamespace(filter=lambda p:
                [SimpleNamespace(id=1)] if occupied and p == 'vehicle.*' else [])),
            get_settings=lambda: read('settings', settings),
            get_weather=lambda: read('weather', SimpleNamespace(**dict.fromkeys(WEATHER,0))),
            get_spectator=lambda: read('spectator', SimpleNamespace(
                get_transform=lambda: read('view', transform))))

    def load(self, name):
        self.order.append('load.'+name)
        self.active = self.new
        return self.new

    def test_already_town02_no_reload(self):
        self.active = self.new
        data = self.observer.snapshot('offline', prepare_town02=True)
        validate_snapshot(data)
        self.client.load_world.assert_not_called()
        self.assertLess(self.order.index('new.map'), self.order.index('new.settings'))

    def test_town10_load_once_then_new_world_baseline(self):
        data = self.observer.snapshot('offline', prepare_town02=True)
        self.client.load_world.assert_called_once_with('Town02')
        validate_snapshot(data)
        self.assertEqual(self.order[:4], ['old.map','old.actors','load.Town02','new.map'])
        for field in ('settings','weather','spectator','view'):
            self.assertNotIn('old.'+field,self.order)
            self.assertLess(self.order.index('new.map'),self.order.index('new.'+field))
        after = self.observer.snapshot('offline')
        self.assertTrue(compare_snapshots(data,after)['ok'])
        self.client.load_world.assert_called_once_with('Town02')
        self.assertEqual([e['map_name'] for e in self.observer.events if 'map_name' in e],
                         ['/Game/Carla/Maps/Town10HD_Opt','/Game/Carla/Maps/Town02','/Game/Carla/Maps/Town02'])

    def assert_session_blocked(self):
        runner=Mock()
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)/'session'
            record=session.execute(output,'offline','normal',observer=self.observer,runner=runner,
                space_check=lambda p:{},hash_fn=lambda:{},server_check=lambda p:{})
            self.assertEqual(record['status'],'FAIL')
            self.assertEqual(record['drive_attempts'],0)
            self.assertNotIn('before',record)
            self.assertFalse((output/'session-before.json').exists())
            self.assertFalse((output/'session-started.json').exists())
            self.assertFalse((output/'run').exists())
            self.assertTrue((output/'session-result.json').exists())
            runner.assert_not_called()
        self.assertFalse(any(x.endswith(('.settings','.weather','.spectator','.view')) for x in self.order))

    def test_load_timeout_blocks_n1_and_baseline(self):
        self.client.load_world.side_effect=TimeoutError('load timeout')
        self.assert_session_blocked()
        self.client.load_world.assert_called_once_with('Town02')
        self.assertEqual(self.observer.events[-1]['stage'],'load_world')
        self.assertFalse(self.observer.events[-1]['ok'])

    def test_load_exception_blocks_n1(self):
        self.client.load_world.side_effect=RuntimeError('load failed')
        self.assert_session_blocked()
        self.client.load_world.assert_called_once_with('Town02')

    def test_wrong_returned_map_blocks_n1(self):
        self.new=self.world('Town10HD_Opt','returned')
        self.assert_session_blocked()
        self.client.load_world.assert_called_once_with('Town02')

    def test_map_query_failure_blocks_n1(self):
        self.new.get_map=Mock(side_effect=TimeoutError('map query failed'))
        self.assert_session_blocked()
        self.client.load_world.assert_called_once_with('Town02')

    def test_occupied_old_world_blocks_load(self):
        self.active=self.world('Town10HD_Opt','occupied',occupied=True)
        self.assert_session_blocked()
        self.client.load_world.assert_not_called()

    def test_version_mismatch_blocks_load(self):
        self.client.get_server_version.return_value='0.9.15'
        self.assert_session_blocked()
        self.client.load_world.assert_not_called()

    def test_default_snapshot_never_loads(self):
        data=self.observer.snapshot('offline')
        self.assertEqual(data['map'],'Town10HD_Opt')
        self.client.load_world.assert_not_called()

    def test_snapshot_metadata_preserves_values_and_json_types(self):
        data=self.observer.snapshot('offline')
        expected={'id':11,'frame':123,'timestamp':{'elapsed_seconds':6.15,
            'delta_seconds':.05,'platform_timestamp':1700000000.125}}
        self.assertEqual(data['simulation_snapshot'],expected)
        self.assertEqual(json.loads(json.dumps(data))['simulation_snapshot'],expected)
        self.assertNotIn('episode_id',data['simulation_snapshot'])
        self.assertEqual(self.order.count('old.snapshot'),1)

    def test_snapshot_after_load_uses_new_world(self):
        data=self.observer.snapshot('offline',prepare_town02=True)
        self.assertEqual(data['simulation_snapshot']['id'],22)
        self.assertEqual(data['simulation_snapshot']['frame'],4)
        self.assertNotIn('old.snapshot',self.order)
        self.assertLess(self.order.index('load.Town02'),self.order.index('new.snapshot'))

    def test_snapshot_failure_is_recorded_and_propagated(self):
        self.old.get_snapshot=Mock(side_effect=TimeoutError('snapshot unavailable'))
        with self.assertRaisesRegex(TimeoutError,'snapshot unavailable'):
            self.observer.snapshot('offline')
        self.assertEqual(self.observer.events[-1]['stage'],'snapshot')
        self.assertFalse(self.observer.events[-1]['ok'])
        self.client.load_world.assert_not_called()


if __name__ == '__main__': unittest.main()

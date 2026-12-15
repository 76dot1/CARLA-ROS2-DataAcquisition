"""Offline tests of the direct recovery entry point, never a real CARLA factory."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import struct
import zlib
from unittest.mock import Mock, patch
from test_m1_session import snapshot, result

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('direct_recovery', ROOT/'scripts/run_m1_direct_recovery.py')
direct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(direct)


class DirectRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name)/'recovery'
        self.observer = Mock(events=[])
        self.observer.snapshot.side_effect = [snapshot(), snapshot()]
        self.value = result()
        self.value['capture'] = False
        self.options = {}
        self.samples = [{'frame': 1, 'simulation_seconds': .05, 'speed_mps': 1.0}]
        self.runner = Mock(side_effect=self.drive)

    def drive(self, config, output, host, speed, offset, interruption, capture):
        self.assertTrue((self.output/'before.json').exists())
        self.assertEqual((speed, offset, interruption, capture),
                         (20/3.6,self.options.get('offset',0),None,self.options.get('capture',False)))
        output.mkdir()
        (output/'samples.jsonl').write_text('\n'.join(json.dumps(s) for s in self.samples), encoding='utf-8')
        if capture:
            (output/'frames').mkdir()
            def chunk(name,data):
                return struct.pack('!I',len(data))+name+data+struct.pack('!I',zlib.crc32(name+data))
            png=(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('!2I5B',640,360,8,2,0,0,0))
                 +chunk(b'IDAT',zlib.compress(bytes(360*(1+640*3))))+chunk(b'IEND',b''))
            (output/'frames/00000001.png').write_bytes(png)
        direct.save(output/'result.json', self.value)
        return self.value

    def execute(self):
        return direct.execute('offline', self.output, observer=self.observer, runner=self.runner, **self.options)

    def capture_on(self):
        self.options.update(capture=True, kind='normal')
        self.value['capture']=True
        self.value['images']=[{'file':'00000001.png','frame':1,'simulation_seconds':.05}]

    def test_success_one_run_and_postcheck(self):
        record = self.execute()
        self.assertEqual(record['status'],'PASS')
        self.runner.assert_called_once()
        self.assertEqual(self.observer.snapshot.call_args_list[0].kwargs,{'prepare_town02':True})
        self.assertEqual(self.observer.snapshot.call_args_list[1].kwargs,{})
        self.assertEqual(json.loads((self.output/'recovery-result.json').read_text())['status'],'PASS')

    def test_load_failure_blocks_run(self):
        self.observer.snapshot.side_effect = TimeoutError('load failed')
        r=self.execute()
        self.assertEqual(r['errors'][0]['stage'],'town02_preparation')
        self.runner.assert_not_called()
        self.assertFalse((self.output/'before.json').exists())

    def test_wrong_map_blocks_run(self):
        wrong=snapshot(); wrong['map']='Town10HD_Opt'
        self.observer.snapshot.side_effect=[wrong]
        self.assertEqual(self.execute()['status'],'FAIL')
        self.runner.assert_not_called()

    def test_failed_run_stops_before_postcheck(self):
        self.value['cleanup']['ok']=False
        self.assertEqual(self.execute()['status'],'FAIL')
        self.runner.assert_called_once()
        self.assertEqual(self.observer.snapshot.call_count,1)

    def test_missing_result_stops(self):
        self.runner.side_effect=lambda *args:self.value
        self.assertEqual(self.execute()['errors'][0]['stage'],'run_result')
        self.runner.assert_called_once()

    def test_restoration_failure(self):
        wrong=snapshot(); wrong['view']['location']['x']=1
        self.observer.snapshot.side_effect=[snapshot(),wrong]
        self.assertEqual(self.execute()['errors'][0]['stage'],'restoration')

    def test_save_failure_not_success(self):
        original=direct.save
        def save(path,data):
            if path.name=='recovery-result.json':raise OSError('injected disk full')
            original(path,data)
        with patch.object(direct,'save',side_effect=save),patch.object(direct.sys,'stderr'):
            self.assertEqual(self.execute()['status'],'FAIL')

    def test_existing_directory_preserved(self):
        self.output.mkdir()
        with self.assertRaises(FileExistsError):self.execute()
        self.runner.assert_not_called()

    def test_capture_and_frame_evidence(self):
        self.capture_on()
        r=self.execute()
        self.assertEqual(r['status'],'PASS')
        self.assertEqual(r['evidence']['matched_drive_frames'],1)

    def test_capture_false_and_both_offsets(self):
        for offset in (-.5,.5):
            with self.subTest(offset=offset):
                self.output=Path(self.tmp.name)/str(offset)
                self.options={'kind':'offset','offset':offset,'capture':False}
                self.value['offset_m']=offset
                self.observer.snapshot.side_effect=[snapshot(),snapshot()]
                self.assertEqual(self.execute()['status'],'PASS')

    def test_manual_interrupt_keeps_raw_status(self):
        self.capture_on()
        self.options['kind']='manual-interrupt'
        self.value.update(status='INTERRUPTED',interruption={'stage':'run'},planned_interrupt_step=None)
        self.value.pop('evaluation')
        r=self.execute()
        self.assertEqual((r['status'],r['run_status'],r['interrupt_check']),('PASS','INTERRUPTED','PASS'))
        self.assertEqual(json.loads((self.output/'run/result.json').read_text())['status'],'INTERRUPTED')

    def test_manual_rejects_completion_injection_and_pre_run_interrupt(self):
        for i,updates in enumerate(({'status':'PASS'},
                {'status':'EXPECTED_INTERRUPT','planned_interrupt_step':100},
                {'status':'INTERRUPTED','interruption':{'stage':'prepare'}})):
            with self.subTest(updates=updates):
                self.output=Path(self.tmp.name)/str(i)
                self.options={'kind':'manual-interrupt'}
                self.value.update(status='INTERRUPTED',interruption={'stage':'run'},planned_interrupt_step=None)
                self.value.update(updates)
                self.assertEqual(self.execute()['status'],'FAIL')

    def test_normal_rejects_interrupt(self):
        self.options={'kind':'normal'}
        self.value['status']='INTERRUPTED'
        self.assertEqual(self.execute()['status'],'FAIL')

    def test_invalid_options_block_before_observation(self):
        for options in ({'offset':.2},{'offset':.5},{'kind':'offset'},{'capture':'true'},{'kind':'unknown'}):
            with self.subTest(options=options),self.assertRaises(ValueError):
                direct.execute('offline',self.output,observer=self.observer,runner=self.runner,**options)
        self.observer.snapshot.assert_not_called()
        self.runner.assert_not_called()

    def test_missing_capture_inventory(self):
        self.capture_on(); self.value['images']=[]
        self.assertEqual(self.execute()['errors'][0]['stage'],'capture_and_log_evidence')

    def test_image_timestamp_mismatch(self):
        self.capture_on(); self.value['images'][0]['simulation_seconds']=1
        self.assertEqual(self.execute()['status'],'FAIL')

    def test_missing_partial_log(self):
        self.samples=[]
        self.assertEqual(self.execute()['errors'][0]['stage'],'capture_and_log_evidence')

    def test_corrupt_png_and_over_budget(self):
        self.capture_on()
        self.output.mkdir()
        direct.save(self.output/'before.json',{})
        self.drive({},self.output/'run','offline',20/3.6,0,None,True)
        image_path=self.output/'run/frames/00000001.png'
        original_stat = Path.stat
        def oversized_image_stat(path, *args, **kwargs):
            actual = original_stat(path, *args, **kwargs)
            if path != image_path:
                return actual
            fields = list(actual)
            fields[6] = 201*1024**2  # st_size; preserve the real stat_result field types.
            return type(actual)(fields)
        with patch.object(Path,'stat',new=oversized_image_stat):
            with self.assertRaisesRegex(ValueError, 'capture budget exceeded'):
                direct.check_evidence(self.output,self.value,True)
        image_path.write_bytes(b'incomplete')
        with self.assertRaises((ValueError,OSError)):direct.check_evidence(self.output,self.value,True)

    def test_manual_brake_failure_is_not_success(self):
        self.options={'kind':'manual-interrupt'}
        self.value.update(status='INTERRUPTED',interruption={'stage':'run'},planned_interrupt_step=None,brake_error='failed')
        self.assertEqual(self.execute()['status'],'FAIL')

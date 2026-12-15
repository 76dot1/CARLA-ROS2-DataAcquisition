"""Offline capture interruption and postcheck regressions; never connect CARLA."""
import json
from pathlib import Path
import signal
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib

from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.capture_evidence import validate_png
import test_m1_direct_recovery as entry_tests
import test_m1_runner as runner_tests
from test_m1_session import snapshot

direct = entry_tests.direct


def png_bytes():
    def chunk(kind, data):
        return struct.pack('!I', len(data)) + kind + data + struct.pack('!I', zlib.crc32(kind + data))
    return (b'\x89PNG\r\n\x1a\n'
            + chunk(b'IHDR', struct.pack('!2I5B', 640, 360, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes(360 * (1 + 640 * 4))))
            + chunk(b'IEND', b''))


class CaptureTransactionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.adapter = CarlaAdapter()
        self.inventory = []
        self.previous_handler = signal.getsignal(signal.SIGINT)
        self.addCleanup(signal.signal, signal.SIGINT, self.previous_handler)

    def queue(self, frame=1, writer=None):
        if writer is None:
            writer = lambda path: Path(path).write_bytes(png_bytes())
        self.adapter._images.put(SimpleNamespace(frame=frame, timestamp=frame*.05, save_to_disk=writer))

    def save(self):
        self.adapter.save_images(self.folder, self.inventory)

    def assert_consistent(self, count):
        self.assertEqual(len(self.inventory), count)
        self.assertEqual({i['file'] for i in self.inventory}, {p.name for p in self.folder.glob('*.png')})
        for item in self.inventory:
            validate_png(self.folder/item['file'])
        self.assertIs(signal.getsignal(signal.SIGINT), self.previous_handler)

    def test_normal_complete_capture(self):
        self.queue(1); self.queue(2)
        self.save()
        self.assert_consistent(2)

    def test_ctrlc_immediately_after_file_save(self):
        def writer(path):
            Path(path).write_bytes(png_bytes())
            signal.raise_signal(signal.SIGINT)
            self.assertEqual(self.inventory, [])  # Signal deferred, not ignored.
        self.queue(writer=writer); self.queue(2)
        with self.assertRaises(KeyboardInterrupt):
            self.save()
        self.assert_consistent(1)
        self.assertEqual(self.adapter._images.qsize(), 1)  # No next image after Ctrl+C.

    def test_writer_raises_interrupt_after_complete_file(self):
        def writer(path):
            Path(path).write_bytes(png_bytes())
            raise KeyboardInterrupt('after disk write')
        self.queue(writer=writer)
        with self.assertRaises(KeyboardInterrupt):
            self.save()
        self.assert_consistent(1)

    def test_ctrlc_during_png_validation(self):
        def validate(path):
            signal.raise_signal(signal.SIGINT)
            validate_png(path)
        self.queue()
        with patch('autonomy.adapters.m1_adapter.validate_png', side_effect=validate):
            with self.assertRaises(KeyboardInterrupt):
                self.save()
        self.assert_consistent(1)

    def test_ctrlc_during_inventory_append(self):
        class InterruptingList(list):
            def append(self, value):
                signal.raise_signal(signal.SIGINT)
                super().append(value)
        self.inventory = InterruptingList()
        self.queue()
        with self.assertRaises(KeyboardInterrupt):
            self.save()
        self.assert_consistent(1)

    def test_partial_write_interrupt_is_not_registered(self):
        def writer(path):
            Path(path).write_bytes(png_bytes()[:40])
            raise KeyboardInterrupt('incomplete write')
        self.queue(writer=writer)
        with self.assertRaisesRegex(ValueError, 'Invalid or incomplete'):
            self.save()
        self.assertEqual(self.inventory, [])
        self.assertTrue((self.folder/'00000001.png').exists())  # Failed evidence preserved.
        self.assertIs(signal.getsignal(signal.SIGINT), self.previous_handler)

    def test_corrupt_payload_is_not_registered(self):
        data = bytearray(png_bytes()); data[50] ^= 1
        self.queue(writer=lambda path: Path(path).write_bytes(data))
        with self.assertRaisesRegex(ValueError, 'Invalid or incomplete'):
            self.save()
        self.assertEqual(self.inventory, [])

    def test_missing_saved_file_is_not_registered(self):
        self.queue(writer=lambda path: None)
        with self.assertRaises(FileNotFoundError):
            self.save()
        self.assertEqual(self.inventory, [])

    def test_completed_previous_images_survive_next_write_failure(self):
        self.queue(1)
        self.queue(2, lambda path: Path(path).write_bytes(b'broken'))
        with self.assertRaises(ValueError):
            self.save()
        self.assertEqual([i['file'] for i in self.inventory], ['00000001.png'])
        validate_png(self.folder/'00000001.png')

    def test_duplicate_frame_does_not_overwrite(self):
        self.queue(); self.save()
        before = (self.folder/'00000001.png').read_bytes()
        self.queue(writer=lambda path: Path(path).write_bytes(b'overwritten'))
        with self.assertRaisesRegex(ValueError, 'Duplicate capture frame'):
            self.save()
        self.assertEqual((self.folder/'00000001.png').read_bytes(), before)
        self.assert_consistent(1)


class EvidenceRestorationTests(unittest.TestCase):
    # Reuse fixtures without duplicating the original 19 test cases.
    setUp = entry_tests.DirectRecoveryTests.setUp
    drive = entry_tests.DirectRecoveryTests.drive
    execute = entry_tests.DirectRecoveryTests.execute
    capture_on = entry_tests.DirectRecoveryTests.capture_on

    def manual(self):
        self.capture_on()
        self.options['kind'] = 'manual-interrupt'
        self.value.update(status='INTERRUPTED', interruption={'stage': 'run'}, planned_interrupt_step=None)
        self.value.pop('evaluation')

    def mutate_capture(self, change):
        def drive(*args):
            value = self.drive(*args)
            change(args[1])
            return value
        self.runner.side_effect = drive

    def assert_evidence_fail_restoration_pass(self):
        record = self.execute()
        self.assertEqual(record['status'], 'FAIL')
        self.assertEqual(record['evidence']['status'], 'FAIL')
        self.assertEqual(record['restoration']['status'], 'PASS')
        self.assertTrue(record['restoration']['ok'])
        self.assertEqual(self.observer.snapshot.call_count, 2)
        self.assertEqual(record['errors'][0]['stage'], 'capture_and_log_evidence')
        self.assertEqual(json.loads((self.output/'recovery-result.json').read_text()), record)
        return record

    def test_manual_inventory_mismatch_keeps_failure_and_postcheck(self):
        self.manual()
        self.mutate_capture(lambda out: (out/'frames/00000002.png').write_bytes(png_bytes()))
        r = self.assert_evidence_fail_restoration_pass()
        self.assertEqual(r['interrupt_check'], 'PASS')
        self.assertEqual(r['run_status'], 'INTERRUPTED')

    def test_missing_actual_png_fails_with_postcheck(self):
        self.capture_on()
        self.mutate_capture(lambda out: (out/'frames/00000001.png').unlink())
        self.assert_evidence_fail_restoration_pass()

    def test_duplicate_inventory_fails_with_postcheck(self):
        self.capture_on()
        self.value['images'] *= 2
        self.assert_evidence_fail_restoration_pass()

    def test_corrupt_png_fails_with_postcheck(self):
        self.capture_on()
        def corrupt(out):
            data = bytearray(png_bytes()); data[50] ^= 1
            (out/'frames/00000001.png').write_bytes(data)
        self.mutate_capture(corrupt)
        self.assert_evidence_fail_restoration_pass()

    def test_log_failure_still_checks_restoration(self):
        self.manual()
        self.mutate_capture(lambda out: (out/'samples.jsonl').write_text('{broken'))
        self.assert_evidence_fail_restoration_pass()

    def test_evidence_and_restoration_mismatch_preserved(self):
        self.capture_on(); self.value['images'] = []
        wrong = snapshot(); wrong['view']['location']['x'] = 1
        self.observer.snapshot.side_effect = [snapshot(), wrong]
        r = self.execute()
        self.assertEqual(r['status'], 'FAIL')
        self.assertEqual(r['evidence']['status'], 'FAIL')
        self.assertEqual(r['restoration']['status'], 'FAIL')
        self.assertEqual([e['stage'] for e in r['errors']], ['capture_and_log_evidence', 'restoration'])

    def test_evidence_failure_and_restoration_timeout_preserved(self):
        self.capture_on(); self.value['images'] = []
        self.observer.snapshot.side_effect = [snapshot(), TimeoutError('postcheck timeout')]
        r = self.execute()
        self.assertEqual(r['status'], 'FAIL')
        self.assertEqual(r['restoration'], {'status': 'FAIL', 'ok': False})
        self.assertEqual([e['stage'] for e in r['errors']], ['capture_and_log_evidence', 'restoration'])

    def test_manual_complete_evidence_and_restoration_pass(self):
        self.manual()
        r = self.execute()
        self.assertEqual((r['status'], r['run_status']), ('PASS', 'INTERRUPTED'))
        self.assertEqual((r['evidence']['status'], r['restoration']['status']), ('PASS', 'PASS'))


class RunnerCaptureIntegrationTests(unittest.TestCase):
    setUp = runner_tests.RunnerTests.setUp
    run_case = runner_tests.RunnerTests.run_case
    assert_saved = runner_tests.RunnerTests.assert_saved

    def test_runner_saves_inventory_when_capture_interrupts(self):
        writer = CarlaAdapter()
        def save(path):
            Path(path).write_bytes(png_bytes())
            signal.raise_signal(signal.SIGINT)
        writer._images.put(SimpleNamespace(frame=1, timestamp=.05, save_to_disk=save))
        self.adapter.save_images = writer.save_images
        r = self.run_case(capture=True)
        self.assertEqual(r['status'], 'INTERRUPTED')
        self.assertEqual(r['interruption']['stage'], 'run')
        self.assertEqual(r['sample_count'], 1)
        self.assertEqual(r['images'], [{'file': '00000001.png', 'frame': 1, 'simulation_seconds': .05}])
        self.adapter.emergency_brake.assert_called_once()
        self.adapter.close.assert_called_once()
        self.assert_saved(r)
        validate_png(self.root/'out/frames/00000001.png')


if __name__ == '__main__':
    unittest.main()

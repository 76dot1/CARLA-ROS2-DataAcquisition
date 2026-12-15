"""Actual copy/writer/gate functions; no WSL, DDS, CARLA or system changes."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import m4_live3_delivery as delivery

OLD = ROOT / 'results/analysis/2026-10-12-m4-system-integration/resume-65/actual'
BASH = ROOT / 'results/analysis/2026-10-12-m4-system-integration/resume-62/import-only.bash'
OLD_RUN = 'm4sr-live3-e1b742dbb257432698dc14631d196b8f'


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        temp_root=ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-66/test-temp'
        temp_root.mkdir(parents=True,exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(prefix='한글 space ',dir=temp_root)
        self.root = Path(self.temp.name)
        self.folder, self.approval = self.prepare(1)

    def tearDown(self):
        self.temp.cleanup()

    def prepare(self, attempt):
        folder = self.root / f'prepare-attempt-{attempt:02d}'
        folder.mkdir()
        run = 'm4sr-live3-' + uuid.uuid4().hex
        delivery.deliver_helpers(OLD, BASH, folder, OLD_RUN, run)
        approval = {'run_id': run, 'session_id': run, 'approval_id': run.replace('m4sr-', 'm4-'),
            'phase_brake_profile': delivery.PROFILE, 'execution_authorized': True,
            'instruction_sha256': 'a' * 64,
            'delivery_manifest_sha256': delivery.digest((folder / 'delivery-manifest.json').read_bytes()),
            'source_manifest': {'scripts/m4_live3_delivery.py': delivery.digest(Path(delivery.__file__).read_bytes())},
            'preparation_delivery': dict(attempt=attempt, max_attempts=3, max_wsl_starts=3)}
        delivery.write_new(folder / 'approval-pending-diagnostics.json', delivery.json_bytes(approval))
        delivery.write_preparation_metadata(folder,approval['source_manifest'])
        return folder, approval

    def save_approval(self, value):
        (self.folder / 'approval-pending-diagnostics.json').write_bytes(delivery.json_bytes(value))

    def recovery(self, folder, fingerprint='line3-crlf'):
        delivery.claim_preparation(folder)
        result = dict(ActualWrapperExitCode=None, HolderExitCode=0, HolderHasExited=True,
                      FirewallUnchanged=True, WerAppKeyPresent=False, CarlaProcesses=[], CarlaConnections=[])
        delivery.write_new(folder / 'network-result.json', delivery.json_bytes(result))
        proof = b'EXPLICIT_OFFLINE_FIXTURE_NOT_ACTUAL\n'
        delivery.write_new(folder / 'stderr.log', proof)
        evidence = dict(cause='CONFIRMED_HELPER_BYTES', fingerprint=fingerprint, source_fix_scope='DELIVERY_ONLY',
            focused_checks_pass=True, owned_prepare_children_remaining=0, side_effects_known=True,
            source_uncertainty=False, resource_counts={k:0 for k in ('uac_apply','carla_server','sr_runtime',
                'ros_context','inference','vehicle_world_commands')},
            proof_files=[dict(path='stderr.log', sha256=delivery.digest(proof))])
        delivery.write_new(folder / 'delivery-recovery-evidence.json', delivery.json_bytes(evidence))

    def test_real_writer_lf_bytes_and_dynamic_binding(self):
        self.assertEqual(BASH.read_bytes(), (self.folder / 'import-only.bash').read_bytes())
        for name in ('invoke-admin.ps1','run-once.ps1','import-only.py'):
            data=(self.folder/name).read_bytes()
            self.assertNotIn(b'\r', data)
            self.assertFalse(data.startswith(b'\xef\xbb\xbf'))
        self.assertNotIn(OLD_RUN, (self.folder/'run-once.ps1').read_text())
        self.assertIn(self.approval['run_id'], (self.folder/'run-once.ps1').read_text())
        self.assertEqual('PASS',delivery.verify_delivery(self.folder)['status'])

    def test_failed_original_reproduction_and_fixed_copy(self):
        failed=(OLD/'import-only.bash').read_bytes()
        reproduced=BASH.read_text(encoding='utf-8').replace('\n','\r\n').encode('utf-8')
        self.assertEqual(failed,reproduced)
        with self.assertRaisesRegex(ValueError,'BASH_RAW_BYTES_INVALID'):delivery.validate_bash(failed)
        delivery.validate_bash((self.folder/'import-only.bash').read_bytes())

    def test_reject_crlf_bom_isolated_cr_nul_and_truncation_before_copy(self):
        raw=BASH.read_bytes()
        variants=[raw.replace(b'\n',b'\r\n'),b'\xef\xbb\xbf'+raw,raw+b'\r',raw+b'\0',raw[:180]]
        for index,bad in enumerate(variants):
            with self.subTest(index=index):
                source=self.root/f'bad-{index}.bash';source.write_bytes(bad)
                dest=self.root/f'bad-{index}';dest.mkdir()
                with self.assertRaises(ValueError):delivery.deliver_helpers(OLD,source,dest,OLD_RUN,self.approval['run_id'])
                self.assertEqual([],list(dest.iterdir()))

    def test_final_helper_tamper_blocks_before_claim(self):
        (self.folder/'import-only.bash').write_bytes(BASH.read_bytes().replace(b'\n',b'\r\n'))
        with self.assertRaisesRegex(ValueError,'DELIVERY_BYTES_CHANGED'):delivery.claim_preparation(self.folder)
        self.assertFalse((self.folder/'delivery-claimed.json').exists())

    def test_manifest_approval_profile_and_source_mismatches(self):
        for key,value in [('delivery_manifest_sha256','0'*64),('execution_authorized',False),
                          ('phase_brake_profile','phase_brake_only_c7_v1'),('session_id','wrong'),
                          ('source_manifest',{'scripts/m4_live3_delivery.py':'0'*64})]:
            with self.subTest(key=key):
                a=copy.deepcopy(self.approval);a[key]=value;self.save_approval(a)
                with self.assertRaises(ValueError):delivery.verify_delivery(self.folder)
        self.save_approval(self.approval)

    def test_missing_and_directory_helper(self):
        target=self.folder/'import-only.py';target.unlink();target.mkdir()
        with self.assertRaisesRegex(ValueError,'REGULAR_FILE'):delivery.verify_delivery(self.folder)

    def test_no_overwrite_or_approval_reuse(self):
        delivery.claim_preparation(self.folder)
        with self.assertRaises(FileExistsError):delivery.claim_preparation(self.folder)
        with self.assertRaisesRegex(ValueError,'DESTINATION_USED'):
            delivery.deliver_helpers(OLD,BASH,self.folder,OLD_RUN,self.approval['run_id'])

    def test_bounded_proved_redelivery_only(self):
        self.recovery(self.folder)
        second,_=self.prepare(2)
        self.assertEqual('PASS',delivery.claim_preparation(second)['status'])

    def test_resource_entry_or_unknown_recovery_blocks(self):
        self.recovery(self.folder);second,_=self.prepare(2)
        marker=self.folder/'uac-apply-consumed.json';marker.write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'AFTER_RESOURCE_ENTRY'):delivery.claim_preparation(second)
        marker.unlink()
        evidence=delivery.read_json(self.folder/'delivery-recovery-evidence.json');evidence['side_effects_known']=False
        (self.folder/'delivery-recovery-evidence.json').write_bytes(delivery.json_bytes(evidence))
        with self.assertRaisesRegex(ValueError,'RECOVERY_NOT_PROVEN'):delivery.claim_preparation(second)

    def test_residual_process_blocks_recovery(self):
        self.recovery(self.folder);second,_=self.prepare(2)
        p=self.folder/'network-result.json';d=delivery.read_json(p);d['HolderHasExited']=False;p.write_bytes(delivery.json_bytes(d))
        with self.assertRaisesRegex(ValueError,'RESOURCES_NOT_CLOSED'):delivery.claim_preparation(second)

    def test_same_failure_recurrence_and_attempt_cap(self):
        self.recovery(self.folder);second,_=self.prepare(2);self.recovery(second)
        third,_=self.prepare(3)
        with self.assertRaisesRegex(ValueError,'RECURRED'):delivery.claim_preparation(third)
        a=copy.deepcopy(self.approval);a['preparation_delivery']['attempt']=4;self.save_approval(a)
        with self.assertRaisesRegex(ValueError,'BUDGET'):delivery.claim_preparation(self.folder)

    def test_cli_exact_unicode_space_argument_list(self):
        command=[sys.executable,'-X','utf8','-B',str(ROOT/'scripts/m4_live3_delivery.py'),
                 '--record-directory',str(self.folder)]
        result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',timeout=10)
        self.assertEqual(0,result.returncode,result.stderr)
        self.assertEqual(str(self.folder.resolve()),json.loads(result.stdout)['path'])


if __name__=='__main__':unittest.main()

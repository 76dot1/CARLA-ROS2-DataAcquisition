"""Stricter single-attempt authority plus inherited delivery regression."""
import tempfile
from pathlib import Path
import test_m4_live3_delivery as base


class SingleBudgetTests(base.DeliveryTests):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='delivery-budget ')
        self.root=Path(self.temp.name)
        self.folder,self.approval=self.prepare(1)

    def test_single_attempt_and_wsl_cap_accepted(self):
        path=self.folder/'approval-pending-diagnostics.json'
        a=base.delivery.read_json(path)
        a['preparation_delivery']=dict(attempt=1,max_attempts=1,max_wsl_starts=1)
        path.write_bytes(base.delivery.json_bytes(a))
        self.assertEqual('PASS',base.delivery.claim_preparation(self.folder)['status'])

    def test_attempt_exceeding_stricter_cap_rejected(self):
        path=self.folder/'approval-pending-diagnostics.json'
        a=base.delivery.read_json(path)
        a['preparation_delivery']=dict(attempt=2,max_attempts=1,max_wsl_starts=1)
        path.write_bytes(base.delivery.json_bytes(a))
        with self.assertRaisesRegex(ValueError,'BUDGET_INVALID'):base.delivery.claim_preparation(self.folder)

    def test_metadata_missing_blocks_before_claim(self):
        (self.folder/'preflight-sources.json').rename(self.folder/'missing-fixture.json')
        with self.assertRaisesRegex(ValueError,'METADATA_MISSING'):base.delivery.claim_preparation(self.folder)
        self.assertFalse((self.folder/'delivery-claimed.json').exists())

    def test_metadata_mismatch_blocks_before_claim(self):
        (self.folder/'preflight-sources.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'SOURCES_MISMATCH'):base.delivery.claim_preparation(self.folder)
        self.assertFalse((self.folder/'delivery-claimed.json').exists())

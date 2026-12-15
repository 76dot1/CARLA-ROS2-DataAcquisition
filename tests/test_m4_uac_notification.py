import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import m4_live3_delivery as delivery


class NotificationTests(unittest.TestCase):
    def test_exact_consumer_schema_and_exclusive_write(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'approval-pending-diagnostics.json').write_text(json.dumps(dict(approval_id='synthetic-approval')))
            (p/'preflight-sources.json').write_text('{}');(p/'delivery-manifest.json').write_text('{}')
            with patch.object(delivery,'verify_delivery',return_value={'run_id':'synthetic-r72'}):
                value=delivery.write_uac_notification(p,'Already delivered notice')
                self.assertEqual('synthetic-r72',value['run_id'])
                self.assertNotIn('RunId',value)
                self.assertEqual('synthetic-approval',value['approval_id'])
                self.assertFalse((p/'ready-for-uac.json').exists())
                with self.assertRaises(FileExistsError):delivery.write_uac_notification(p,'No retry')

    def test_closed_or_entered_run_cannot_be_released(self):
        for marker in ('network-result.json','actual-wrapper-invocation.json','execution-entered.json',
                       'uac-apply-consumed.json','holder-exit.json'):
            with tempfile.TemporaryDirectory() as d:
                p=Path(d);(p/marker).write_text('{}')
                with self.assertRaisesRegex(ValueError,'CLOSED_OR_ENTERED'):delivery.write_uac_notification(p,'notice')
                self.assertFalse((p/'uac-notification-delivered.json').exists())

    def test_missing_binding_files_never_notifies(self):
        with tempfile.TemporaryDirectory() as d,patch.object(delivery,'verify_delivery',return_value={'run_id':'synthetic'}):
            with self.assertRaises(FileNotFoundError):delivery.write_uac_notification(d,'notice')
            self.assertFalse((Path(d)/'uac-notification-delivered.json').exists())


if __name__=='__main__':unittest.main()

"""Only spawn-offset plumbing changes; no simulator or controller tuning."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch

from autonomy.m2_closed_loop import drive
from test_m2_closed_loop import FakeAdapter,CONFIG
from test_m2_readiness import assessment,FROZEN
from test_m1_session import snapshot
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_m2_closed_loop as cli


class OffsetEntryTests(unittest.TestCase):
    def test_drive_forwards_only_spawn_offset_and_preserves_route(self):
        for offset in (0,-.5,.5):
            with self.subTest(offset=offset),tempfile.TemporaryDirectory() as tmp:
                adapter=FakeAdapter([0,0,None])
                adapter.prepare=Mock(wraps=adapter.prepare)
                config=copy.deepcopy(CONFIG);original=copy.deepcopy(config)
                result,_=drive(adapter,config,Path(tmp)/'run',assessment(),FROZEN,offset=offset,sleep=lambda _:None)
                adapter.prepare.assert_called_once_with(config,offset,True)
                self.assertEqual(config,original)
                self.assertEqual(result['status'],'ABORTED') # deliberate missing offline pair

    def test_execute_records_and_forwards_offset_before_prepare_failure(self):
        for offset in (-.5,.5):
            with self.subTest(offset=offset),tempfile.TemporaryDirectory() as tmp:
                observer=Mock(events=[]);before=snapshot();before['settings']['fixed_delta_seconds']=None
                observer.snapshot.side_effect=[before,before]
                adapter=Mock();adapter.prepare.side_effect=RuntimeError('offline prepare failure')
                adapter.close.return_value={'ok':True,'collisions':[]}
                with patch.object(cli,'assess_entry',return_value=assessment()):
                    result=cli.execute('offline',Path(tmp)/'trial',offset=offset,observer=observer,factory=lambda _:adapter)
                self.assertEqual(result['condition']['offset_m'],offset)
                self.assertEqual(adapter.prepare.call_args.args[1:],(offset,True))
                self.assertEqual(result['status'],'FAIL')
                self.assertTrue(result['restoration']['ok'])

    def test_invalid_offsets_rejected_before_any_output_or_api(self):
        for offset in (1,-1,float('nan'),float('inf'),True,'0.5'):
            with self.subTest(offset=offset),tempfile.TemporaryDirectory() as tmp:
                output=Path(tmp)/'trial';observer=Mock()
                with self.assertRaises(ValueError):cli.execute('offline',output,offset=offset,observer=observer)
                observer.snapshot.assert_not_called();self.assertFalse(output.exists())

    def test_cli_default_and_both_signs(self):
        for text,expected in [(None,0),('0.5',.5),('-0.5',-.5)]:
            args=['run_m2_closed_loop.py','--host','offline','--output','unused']
            if text:args+=['--offset',text]
            with self.subTest(text=text),patch.object(sys,'argv',args),patch.object(cli,'execute',return_value={'status':'FIRST_RUN_PASS'}) as run:
                self.assertEqual(cli.main(),0)
                run.assert_called_once_with('offline',Path('unused'),offset=expected,profile='N0',seed=2042)


if __name__=='__main__':unittest.main()

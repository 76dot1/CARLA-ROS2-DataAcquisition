"""CLI contract tests: run is always replaced, so no CARLA can be contacted."""
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1]/'scripts/run_m1.py'
spec = importlib.util.spec_from_file_location('m1_cli_under_test', SCRIPT)
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


class CLITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root/'config').mkdir()
        self.config = {'map_route_verified': True, 'dt': .05, 'initial_speed_mps': 0,
                       'map': 'Town02', 'route': [], 'cruise_speed_mps': 20/3.6}
        self.path = self.root/'config/m1_route.json'
        self.path.write_text(json.dumps(self.config), encoding='utf-8')
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.object(cli, 'ROOT', self.root))
        self.run = self.stack.enter_context(patch.object(cli, 'run', return_value={'status': 'PASS'}))
        self.output = self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.error = self.stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
        self.base = ['--host', 'never-connect', '--output', str(self.root/'out')]

    def assert_rejected(self, args):
        self.run.reset_mock()
        with self.assertRaises(SystemExit) as caught:
            cli.main(args)
        self.assertEqual(caught.exception.code, 2)
        self.run.assert_not_called()

    def test_missing_and_malformed_arguments(self):
        for args in ([], ['--host', 'x'], self.base+['--speed-kmh', 'word'],
                     self.base+['--interrupt-at', '1.5']):
            with self.subTest(args=args):self.assert_rejected(args)

    def test_rejected_numeric_inputs(self):
        cases = {'--speed-kmh': ['nan', 'inf', '-inf', '0', '-1', '20.001'],
                 '--offset': ['nan', 'inf', '-inf', '.5001', '-.5001'],
                 '--interrupt-at': ['0', '-1', '2400', '2401']}
        for option, values in cases.items():
            for value in values:
                with self.subTest(option=option, value=value):
                    self.assert_rejected(self.base+[option+'='+value])

    def test_valid_boundaries_forwarded(self):
        for speed, offset, interrupt in ((20, 0, None), (10, .5, 1), (20, -.5, 2399)):
            with self.subTest(speed=speed, offset=offset, interrupt=interrupt):
                self.run.reset_mock()
                args = self.base+['--speed-kmh',str(speed),'--offset',str(offset),'--capture']
                if interrupt is not None:args+=['--interrupt-at',str(interrupt)]
                self.assertEqual(cli.main(args),0)
                self.run.assert_called_once_with(self.config,self.root/'out','never-connect',
                                                 speed/3.6,offset,interrupt,True)

    def test_default_arguments(self):
        self.assertEqual(cli.main(self.base),0)
        self.run.assert_called_once_with(self.config,self.root/'out','never-connect',20/3.6,0,None,False)

    def test_bad_config_values_and_missing_fields(self):
        variants = [dict(self.config, map_route_verified=False), dict(self.config, dt=.1),
                    dict(self.config, initial_speed_mps=1), [], None]
        variants += [{k:v for k,v in self.config.items() if k!=key} for key in self.config]
        for config in variants:
            with self.subTest(config=config):
                self.path.write_text(json.dumps(config),encoding='utf-8')
                self.assert_rejected(self.base)

    def test_missing_or_broken_config(self):
        self.path.write_text('{broken',encoding='utf-8')
        self.assert_rejected(self.base)
        self.path.unlink()
        self.assert_rejected(self.base)

    def test_result_exit_codes(self):
        for status, code in [('PASS',0),('EXPECTED_INTERRUPT',0),('FAIL',1),('INTERRUPTED',1)]:
            with self.subTest(status=status):
                self.output.seek(0)
                self.output.truncate()
                self.run.return_value = {'status': status}
                self.assertEqual(cli.main(self.base), code)
                self.assertEqual(json.loads(self.output.getvalue())['status'], status)

    def test_execution_and_serialization_failures(self):
        self.run.side_effect = OSError('storage failure')
        self.assertEqual(cli.main(self.base),1)
        self.assertNotIn('PASS', self.output.getvalue())
        self.run.side_effect = None
        self.run.return_value = {'status':'PASS','invalid':object()}
        self.assertEqual(cli.main(self.base),1)
        self.assertNotIn('PASS', self.output.getvalue())

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from autonomy.adapters.carla_adapter import CarlaAdapter
from autonomy.config import load_json, validate_project, validate_scenario

ROOT = Path(__file__).resolve().parents[1]


class ConfigAdapterTests(unittest.TestCase):
    def test_drafts_not_runtime_ready(self):
        project = load_json(ROOT / "config/project.json")
        self.assertEqual(validate_project(project, runtime=False), [])
        self.assertTrue(validate_project(project))
        for name in ("normal", "red_light", "lead_vehicle"):
            data = load_json(ROOT / f"config/scenarios/{name}.json")
            self.assertEqual(validate_scenario(data, runtime=False), [])
            if name != "normal":
                self.assertTrue(validate_scenario(data))

    def test_invalid_config(self):
        data = load_json(ROOT / "config/project.json")
        for key, value in (("seed", True), ("initial_speed_kmh", 31), ("max_speed_kmh", 10),
                           ("route", [[1, 2]]), ("spawn", [0, float("nan"), 0]),
                           ("map", ""), ("fixed_delta_seconds", 0), ("extra", 1)):
            with self.subTest(key=key):
                self.assertTrue(validate_project(dict(data, **{key: value}), runtime=False))
        self.assertTrue(validate_project([]))
        self.assertTrue(validate_project({}))

    def test_invalid_scenario(self):
        data = load_json(ROOT / "config/scenarios/red_light.json")
        for key, value in (("kind", "unknown"), ("kind", []), ("timeout_s", -1), ("stop_boundary", []),
                           ("signal_red_duration_s", 0), ("lead_spawn", [0, 0, 0])):
            self.assertTrue(validate_scenario(dict(data, **{key: value}), runtime=False))

    def test_bad_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mock.json"
            for content in ('{"x":1,"x":2}', '{"x":NaN}', '{broken'):
                path.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_json(path)

    def test_cli_exit_codes_from_other_directory(self):
        for args, expected in ((["--draft"], 0), ([], 2)):
            result = subprocess.run([sys.executable, str(ROOT / "scripts/check_config.py"), *args],
                                    cwd=ROOT.parent, capture_output=True)
            self.assertEqual(result.returncode, expected)

    def test_adapter_never_fakes_success(self):
        adapter = CarlaAdapter()
        for call in (adapter.read_ego, adapter.read_observations,
                     lambda: adapter.apply_control(None)):
            with self.assertRaises(RuntimeError):
                call()
        self.assertTrue(adapter.close()['ok'])

    def test_import_does_not_load_carla_or_ros(self):
        code = "import sys; sys.path.insert(0, 'src'); import autonomy.behavior; import autonomy.adapters.carla_adapter; assert 'carla' not in sys.modules and 'rclpy' not in sys.modules"
        result = subprocess.run([sys.executable, "-S", "-c", code], cwd=ROOT, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

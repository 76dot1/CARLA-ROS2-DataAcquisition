"""Resume audit only: no live simulator, model, network, or source mutation."""
import importlib
import importlib.abc
import json
import os
from pathlib import Path
import sys
import unittest
import tempfile

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / "implementation-check-02"
OUT.mkdir(exist_ok=False)
os.chdir(ROOT)
TEMP_ROOT = OUT / "isolated-temp"
TEMP_ROOT.mkdir(exist_ok=False)
for key in ("TMP", "TEMP", "TMPDIR"):
    os.environ[key] = str(TEMP_ROOT)
tempfile.tempdir = str(TEMP_ROOT)
sys.path[:0] = [str(ROOT / name) for name in ("src", "scripts", "tests")]


class RejectExternalRuntime(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] in {"carla", "rclpy", "torch", "rfdetr"}:
            raise RuntimeError("External runtime import prohibited in this audit: " + fullname)
        return None


sys.meta_path.insert(0, RejectExternalRuntime())
baseline = json.loads((OUT.parent / "baseline.json").read_text(encoding="utf-8"))
receipt = {"scope": "OFFLINE_ENDPOINT_IMPLEMENTATION_REGRESSION", "python": sys.version,
           "executable": sys.executable, "actual": 0, "model_inference": 0,
           "external_runtime_imports_prohibited": True, "imports": [], "configs": []}
# The installation-map check is optional and intentionally not enabled here.
receipt["URBAN_XODR_was_set"] = "URBAN_XODR" in os.environ
os.environ.pop("URBAN_XODR", None)
for module in sorted(baseline["closure"]):
    importlib.import_module(module)
    receipt["imports"].append(module)
for name in baseline["config_paths"]:
    path = ROOT / name
    value = json.loads(path.read_text(encoding="utf-8"))
    receipt["configs"].append({"path": name, "exists": path.is_file(),
                               "json_type": type(value).__name__})
from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.adapters.m3_urban_ego import UrbanEgoAdapter
from autonomy.m3_urban_ego import route_from
assert UrbanEgoAdapter.apply_control is CarlaAdapter.apply_control
assert not hasattr(UrbanEgoAdapter, "apply")
assert not {"carla", "torch", "rfdetr", "rclpy"}.intersection(sys.modules)
doc = json.loads((ROOT / "config/m3_urban_town02_candidate.json").read_text())
route = route_from(doc)
receipt["route"] = {"points": len(route.points), "length_m": route.length}
receipt["apply_contract"] = "UrbanEgoAdapter.apply_control is CarlaAdapter.apply_control; no apply alias"
names = ["test_m3_urban_boundary", "test_m3_urban_ego", "test_m3_urban", "test_m3_urban_endpoint", "test_m1", "test_m2_stop_duration"]
suite = unittest.defaultTestLoader.loadTestsFromNames(names)
class CountedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.successful_tests = []
    def addSuccess(self, test):
        super().addSuccess(test)
        self.successful_tests.append(test.id())

with (OUT / "tests.log").open("x", encoding="utf-8") as stream:
    result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=CountedResult).run(suite)
receipt.update(test_modules=names, total=result.testsRun,
               passed=len(result.successful_tests),
               failures=len(result.failures), errors=len(result.errors),
               skipped=[{"test": test.id(), "reason": reason} for test, reason in result.skipped],
               success=result.wasSuccessful(), exit_code=0 if result.wasSuccessful() else 1)
assert not {"carla", "torch", "rfdetr", "rclpy"}.intersection(sys.modules)
with (OUT / "offline-result.json").open("x", encoding="utf-8") as stream:
    json.dump(receipt, stream, ensure_ascii=False, indent=2)
    stream.write("\n")
print(json.dumps({k: v for k, v in receipt.items() if k not in {"imports", "configs"}},
                 ensure_ascii=False, indent=2))
print("imports:", len(receipt["imports"]), "config JSON files:", len(receipt["configs"]))
sys.exit(receipt["exit_code"])

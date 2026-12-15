"""Related regression suite, process-local temporary directory, no CARLA runtime."""
from pathlib import Path
import importlib.abc,json,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
os.chdir(ROOT);sys.path[:0]=[str(ROOT/x) for x in ('src','scripts','tests')]
OUT=HERE/'test-run-02';OUT.mkdir(exist_ok=False)
TEMP=OUT/'temp';TEMP.mkdir()
for k in ('TEMP','TMP','TMPDIR'):os.environ[k]=str(TEMP)
tempfile.tempdir=str(TEMP)
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in {'rclpy','torch','rfdetr'}:raise RuntimeError('Prohibited runtime '+fullname)
sys.meta_path.insert(0,Block())
import carla
client_attempts=[]
def reject_client(*a,**kw):
    client_attempts.append(True);raise RuntimeError('CARLA client construction prohibited')
carla.Client=reject_client
os.environ['URBAN_XODR']='D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town02.xodr'
names=['test_controller_integral_release','test_m1','test_m1_runner','test_m1_cli','test_m1_session',
       'test_behavior','test_config_adapter','test_validation_semantics','test_m2_closed_loop','test_m2_localization',
       'test_m2_readiness','test_m2_stop_duration','test_m2_sensor_loss','test_m2_shadow',
       'test_m3_follow','test_m3_follow_freshness','test_m3_follow_handoff','test_m3_world',
       'test_m3_signal','test_m3_signal_control','test_m3_signal_natural',
       'test_m3_combined','test_m3_combined_red','test_m3_combined_runner',
       'test_m3_urban','test_m3_urban_boundary','test_m3_urban_ego','test_m3_urban_endpoint']
class Result(unittest.TextTestResult):
    def __init__(self,*a,**k):super().__init__(*a,**k);self.passed=[]
    def addSuccess(self,test):super().addSuccess(test);self.passed.append(test.id())
suite=unittest.defaultTestLoader.loadTestsFromNames(names)
with (OUT/'tests.log').open('x',encoding='utf-8') as stream:
    r=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=Result).run(suite)
receipt=dict(modules=names,total=r.testsRun,passed=len(r.passed),failures=[(t.id(),s) for t,s in r.failures],
             errors=[(t.id(),s) for t,s in r.errors],skipped=[(t.id(),s) for t,s in r.skipped],passed_ids=r.passed,
             python=sys.version,executable=sys.executable,URBAN_XODR_set='URBAN_XODR' in os.environ,
             actual_runs=0,client_attempts=len(client_attempts),local_map_only=True,forbidden_imports=[k for k in ('rclpy','torch','rfdetr') if k in sys.modules],
             exit_code=0 if r.wasSuccessful() else 1)
with (OUT/'result.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
print(json.dumps({k:v for k,v in receipt.items() if k!='passed_ids'},indent=2))
sys.exit(receipt['exit_code'])

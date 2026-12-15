"""Offline tests, unique IDs, isolated process temp, Client construction blocked."""
from pathlib import Path
import importlib.abc,hashlib,json,os,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];os.chdir(ROOT)
sys.path[:0]=[str(ROOT/p) for p in ('src','scripts','tests')]
OUT=HERE/sys.argv[1];OUT.mkdir(exist_ok=False);TMP=OUT/'temp';TMP.mkdir()
for key in ('TEMP','TMP','TMPDIR'):os.environ[key]=str(TMP)
tempfile.tempdir=str(TMP)
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in {'rclpy','torch','rfdetr'}:raise RuntimeError('PROHIBITED_IMPORT '+fullname)
sys.meta_path.insert(0,Block())
import carla
client_attempts=[]
def reject(*a,**k):client_attempts.append(True);raise RuntimeError('CLIENT_FORBIDDEN_OFFLINE')
carla.Client=reject
os.environ['URBAN_XODR']='D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town02.xodr'
names=sys.argv[2:] or ['test_m3_pi_straight','test_m3_pi_metrics','test_m3_pi_straight_map']
def flatten(s):
    for t in s:
        if isinstance(t,unittest.TestSuite):yield from flatten(t)
        else:yield t
tests=list(flatten(unittest.defaultTestLoader.loadTestsFromNames(names)))
unique={t.id():t for t in tests}
class Result(unittest.TextTestResult):
    def __init__(self,*a,**k):super().__init__(*a,**k);self.passed=[]
    def addSuccess(self,t):super().addSuccess(t);self.passed.append(t.id())
with (OUT/'tests.log').open('x',encoding='utf-8') as stream:
    r=unittest.TextTestRunner(stream=stream,verbosity=2,resultclass=Result).run(unittest.TestSuite(unique.values()))
sources={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
    for base in ('src','scripts','config','tests') for p in (ROOT/base).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
receipt=dict(total=r.testsRun,passed=len(r.passed),failures=[(t.id(),s) for t,s in r.failures],errors=[(t.id(),s) for t,s in r.errors],
    skipped=[(t.id(),s) for t,s in r.skipped],passed_ids=r.passed,test_ids=list(unique),duplicate_ids_removed=len(tests)-len(unique),
    modules=names,client_attempts=len(client_attempts),actual_runs=0,python=sys.version,source_sha256=sources,
    exit_code=0 if r.wasSuccessful() and not client_attempts else 1)
with (OUT/'result.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
print(json.dumps({k:v for k,v in receipt.items() if k not in ('passed_ids','test_ids','source_sha256')},indent=2))
sys.exit(receipt['exit_code'])

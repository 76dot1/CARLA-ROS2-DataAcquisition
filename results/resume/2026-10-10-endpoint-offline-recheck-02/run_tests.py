"""Run the unchanged, identified suites using an isolated process-local temp."""
from pathlib import Path
import importlib,importlib.abc,json,os,re,sys,tempfile,unittest
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];os.chdir(ROOT)
mode=sys.argv[1];assert mode in ('same-29','endpoint-72')
if mode=='endpoint-72':
 gate=json.loads((HERE/'same-29/result.json').read_text('utf-8'))
 assert gate['total']==29 and gate['passed']==28 and not gate['failures'] and not gate['errors'] and gate['same_29_ids']
OUT=HERE/mode;OUT.mkdir(exist_ok=False);TMP=OUT/'isolated-temp';TMP.mkdir()
original_temp={k:os.environ.get(k) for k in ('TEMP','TMP','TMPDIR')}
for k in ('TEMP','TMP','TMPDIR'):os.environ[k]=str(TMP)
tempfile.tempdir=str(TMP)
sys.path[:0]=[str(ROOT/n) for n in ('src','scripts','tests')]
attempts=[]
class RejectExternal(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in {'carla','rclpy','torch','rfdetr'}:
   attempts.append(fullname);raise RuntimeError('OFFLINE_EXTERNAL_RUNTIME_FORBIDDEN '+fullname)
sys.meta_path.insert(0,RejectExternal());os.environ.pop('URBAN_XODR',None)
base=ROOT/'results/resume/2026-10-10-baseline-check'
old_ids=re.findall(r'^test_\w+ \(([^)]+)\) \.\.\.',(base/'tests.log').read_text('utf-8'),flags=re.M)
old_error_ids=[re.search(r'\(([^)]+)\)',x['test']).group(1) for x in json.loads((base/'permission-diagnostic.json').read_text('utf-8'))['errors']]
names=['test_m3_urban_boundary','test_m3_urban_ego','test_m3_urban']
if mode=='endpoint-72':names+=['test_m3_urban_endpoint','test_m1','test_m2_stop_duration']
def flatten(s):
 for t in s:
  if isinstance(t,unittest.TestSuite):yield from flatten(t)
  else:yield t
tests=list(flatten(unittest.defaultTestLoader.loadTestsFromNames(names)));ids=[t.id() for t in tests]
same=sorted([n for n in ids if n.split('.')[0] in names[:3]])==sorted(old_ids) and len(old_ids)==29
assert same and len(ids)==len(set(ids))
class Counted(unittest.TextTestResult):
 def __init__(self,*a,**kw):super().__init__(*a,**kw);self.passed=[]
 def addSuccess(self,test):super().addSuccess(test);self.passed.append(test.id())
with (OUT/'tests.log').open('x',encoding='utf-8') as f:
 result=unittest.TextTestRunner(stream=f,verbosity=2,resultclass=Counted).run(unittest.TestSuite(tests))
record=dict(scope='OFFLINE_REVALIDATION_NO_ACTUAL',modules=names,python=sys.version,executable=sys.executable,
 original_process_temp=original_temp,isolated_temp=str(TMP),tempfile_effective=tempfile.gettempdir(),
 global_environment_modified=False,total=result.testsRun,passed=len(result.passed),
 failures=[dict(test=t.id(),traceback=s) for t,s in result.failures],errors=[dict(test=t.id(),traceback=s) for t,s in result.errors],
 skipped=[dict(test=t.id(),reason=s) for t,s in result.skipped],test_ids=ids,passed_ids=result.passed,same_29_ids=same,
 old_error_12={n:('PASS' if n in result.passed else 'NOT_PASS') for n in old_error_ids},
 external_runtime_attempts=attempts,server_starts=0,client_connections=0,model_inference=0,
 exit_code=0 if result.wasSuccessful() and not attempts else 1)
assert not {'carla','rclpy','torch','rfdetr'}.intersection(sys.modules)
with (OUT/'result.json').open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2)
print(json.dumps({k:v for k,v in record.items() if k not in ('test_ids','passed_ids','original_process_temp','old_error_12')},ensure_ascii=False,indent=2))
sys.exit(record['exit_code'])

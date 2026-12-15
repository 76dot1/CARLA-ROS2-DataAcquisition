from pathlib import Path
import os,sys,json,unittest,hashlib
root=Path.cwd();out=root/'results/analysis/2026-10-11-pi-preparation-invocation-offline'/sys.argv[1]
out.mkdir();os.environ['M3_INVOCATION_TEST_OUTPUT']=str(out)
sys.path.insert(0,str(root/'tests'))
suite=unittest.defaultTestLoader.loadTestsFromName('test_m3_pi_preparation_invocation')
ids=[]
def visit(s):
 for t in s:
  if isinstance(t,unittest.TestSuite):visit(t)
  else:ids.append(t.id())
visit(suite);assert len(ids)==len(set(ids))
with (out/'tests.log').open('w',encoding='utf-8') as log:result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
r=dict(total=result.testsRun,passed=result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),failures=[(t.id(),m) for t,m in result.failures],errors=[(t.id(),m) for t,m in result.errors],skipped=[(t.id(),m) for t,m in result.skipped],test_ids=ids,exit_code=0 if result.wasSuccessful() else 1,scope='OFFLINE_SAVED_OS_AND_TEST_DOUBLES',actual=0)
for name in ('scripts/observe_m3_pi_preparation.ps1','scripts/invoke_m3_pi_preparation.ps1','tests/test_m3_pi_preparation_invocation.py'):
 r.setdefault('source_sha256',{})[name]=hashlib.sha256((root/name).read_bytes()).hexdigest()
with (out/'result.json').open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2)
print(json.dumps({k:v for k,v in r.items() if k not in ('test_ids','source_sha256')},ensure_ascii=False));sys.exit(r['exit_code'])

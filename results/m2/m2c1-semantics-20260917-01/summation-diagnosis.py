import hashlib,json,sys,math,platform
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,'src')
from autonomy.m2_closed_loop import localization_metrics
from autonomy.evaluation import evaluate
p=Path('results/m2/m2c1-20260917-N0-retry01')
read=lambda n:json.loads((p/n).read_text())
top=read('result.json');rows=[json.loads(l) for l in (p/'sensors/shadow.jsonl').read_text().splitlines()];samples=[json.loads(l) for l in (p/'run/samples.jsonl').read_text().splitlines()]
def compute():return {'localization':localization_metrics(rows,read('sensors/collector.json'),top['cleanup'],top['restoration'],True),'driving':evaluate(samples,20/3.6,0)}
def sequential_sum(values,start=0):
 total=start
 for v in values:total+=v
 return total
normal=compute()
with patch('autonomy.shadow_metrics.sum',sequential_sum,create=True),patch('autonomy.metrics.sum',sequential_sum,create=True):sequential=compute()
stored={'localization':read('localization-metrics.json'),'driving':top['evaluation']}
def diffs(a,b,path=''):
 if isinstance(a,dict):return [d for k in a for d in diffs(a[k],b[k],path+'/'+k)]
 if a!=b:return [dict(path=path,stored=a,recomputed=b,delta=b-a if type(a) is float and type(b) is float else None)]
 return []
record=dict(python=sys.version,platform=platform.platform(),raw_hashes={n:hashlib.sha256((p/n).read_bytes()).hexdigest() for n in ['sensors/shadow.jsonl','run/samples.jsonl']},
 builtin_sum_differences=diffs(stored,normal),sequential_sum_differences=diffs(stored,sequential))
Path('results/m2/m2c1-semantics-20260917-01/summation-diagnosis-windows.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
print(json.dumps(record,indent=2))

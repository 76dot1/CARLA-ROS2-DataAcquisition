from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,hashlib,subprocess,re
O=Path('results/m3/m3b3b1-rfdetr-20260922')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):
 p=subprocess.run(['git','-c','core.safecrlf=false',*args],capture_output=True,text=True,encoding='utf-8')
 if p.returncode:raise RuntimeError(p.stderr)
 return p.stdout.strip()
baseline=json.loads((O/'before.json').read_text())
assert all(sha(Path(p))==h for p,h in baseline['source'].items())
assert all(sha(Path(p))==h for p,h in baseline['unrelated'].items())
docs=['docs/M3_B3B1_RFDETR_NANO_BENCHMARK_2026-09-22.md','STATUS.md','NEXT_ACTIONS.md','docs/DECISIONS.md','docs/DEVELOPMENT_LOG.md']
broken=[]
# Only the new report's links; older historical local links are not changed.
p=Path(docs[0])
for dest in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
 if '://' not in dest and not (p.parent/dest.split('#')[0]).exists():broken.append(dest)
assert not broken,broken
files=list(O.glob('*.json'))+list((O/'detections').glob('*.json'))
for p in files:json.loads(p.read_text(encoding='utf-8-sig'))
check=subprocess.run(['git','-c','core.safecrlf=false','diff','--check'],capture_output=True,text=True)
assert check.returncode==0,check.stdout+check.stderr
gitdir=Path(git('rev-parse','--git-dir'))
ops=[n for n in ('index.lock','MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-merge','rebase-apply') if (gitdir/n).exists()]
assert not ops
status=git('status','--porcelain=v1','--untracked-files=all').splitlines()
record=dict(at=datetime.now(timezone(timedelta(hours=9))).isoformat(),branch=git('branch','--show-current'),
 head=git('rev-parse','HEAD'),origin_main=git('rev-parse','origin/main'),
 staged=git('diff','--cached','--name-only').splitlines(),modified=git('diff','--name-only').splitlines(),
 untracked=git('ls-files','--others','--exclude-standard').splitlines(),diff_stat=git('diff','--stat'),
 git_operation_locks=ops,unrelated_preserved=len(baseline['unrelated']),existing_source_preserved=len(baseline['source']),
 report_links_broken=broken,parsed_json_files=len(files),diff_check_exit=check.returncode,
 new_code_hashes={p:sha(Path(p)) for p in ('src/autonomy/m3_rfdetr.py','tests/test_m3_rfdetr.py','scripts/benchmark_m3_rfdetr.py')},
 documents={p:sha(Path(p)) for p in docs})
assert not record['staged']
assert record['head']==record['origin_main']=='9e939361c2600a5ec62b5c5f68dcb450ed61ebf1'
with (O/'final-state.json').open('x',encoding='utf-8') as f:json.dump(record,f,indent=2,ensure_ascii=False)
print(json.dumps({k:v for k,v in record.items() if k not in ('untracked','documents','new_code_hashes')},ensure_ascii=True))
print('untracked_count',len(record['untracked']))

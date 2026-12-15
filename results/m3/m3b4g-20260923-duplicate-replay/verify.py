import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];out=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
before=read(out/'before.json')
allowed={'STATUS.md','NEXT_ACTIONS.md','docs/DECISIONS.md','docs/DEVELOPMENT_LOG.md'}
changed=[p for p,h in before['hashes'].items() if p not in allowed and hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
run=ROOT/'results/m3/m3b4g-20260923-sensor-only-lead-01'
original=read(ROOT/'results/m3/m3b4g-20260923/run-original-manifest.json')
raw_changed=[r['path'] for r in original if hashlib.sha256((run/r['path']).read_bytes()).hexdigest()!=r['sha256']]
parsed=0
for p in (out/'comparison-02').glob('*.json'):read(p);parsed+=1
def git(*args):return subprocess.check_output(['git',*args],text=True,encoding='utf-8').strip()
status=git('-c','core.quotepath=false','status','--short').splitlines()
result=dict(head=git('rev-parse','HEAD'),branch=git('branch','--show-current'),
    tracking_origin_main=git('rev-parse','origin/main'),remote_network_refresh=False,
    staged=git('diff','--cached','--name-only').splitlines(),status=status,
    modified_count=sum(not s.startswith('??') for s in status),untracked_count=sum(s.startswith('??') for s in status),
    original_run_files=len(original),original_run_changed=raw_changed,
    existing_files_checked=sum(p not in allowed for p in before['hashes']),existing_files_changed=changed,
    comparison_json_parsed=parsed,tests=dict(new=8,related=275,windows_full='NOT_RUN this turn',wsl_full='NOT_RUN this turn'),
    actual_runs=0,inference_calls=0,production_changes=0,corrected_selector='NOT_SELECTED',
    actual_corrected_readiness='NOT_READY; duplicate suppression did not remove known failure')
(out/'final-integrity-git.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='status'}))

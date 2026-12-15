"""Scoped final audit: old small sources/evidence retained; no bulk raw rehash."""
from pathlib import Path
from datetime import datetime,timezone
import ast,hashlib,json,re,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git','-c','core.quotepath=false',*args],cwd=ROOT,text=True,encoding='utf-8')
before=read(HERE/'before.json');edits=read(HERE/'document-edits.json');allowed={r['path'] for r in edits}
changed=[]
for n,meta in before['files'].items():
    p=ROOT/n;assert p.is_file(),n
    if sha(p)!=meta['sha256']:changed.append(n)
assert set(changed)==allowed,changed
for row in edits:
    old=(HERE/'before-files'/row['path']).read_bytes();new=(ROOT/row['path']).read_bytes()
    assert sha(ROOT/row['path'])==row['new_sha256']
    assert (new.startswith(old) if row['path'].startswith('docs/') else new.endswith(old))
old_core=[n for n in before['files'] if n.startswith(('src/','scripts/','tests/','config/'))]
assert len(old_core)==287 and all(sha(ROOT/n)==before['files'][n]['sha256'] for n in old_core)
previous=before['previous_recovery_manifest'];assert sha(ROOT/previous['path'])==previous['sha256']
old_entries=read(ROOT/previous['path'])['files'];preserved=[]
for row in old_entries:
    if row['path'] in allowed:continue
    assert sha(ROOT/row['path'])==row['sha256'],row['path'];preserved.append(row['path'])
# Only the four small original files read by this task, compared to prior audit.
old_snapshot=read(ROOT/'results/analysis/2026-10-10-pi-initial-signal-stop/before.json')
raw_names=['results/m3/m3urban-20261010-endpoint-01/'+n for n in ('front/config.json','result.json','control.jsonl','signal-ticks.jsonl')]
for n in raw_names:assert sha(ROOT/n)==old_snapshot['files'][n],n
reg=read(HERE/'regression-01/result.json');final=read(HERE/'tests-04-final/result.json')
new_ids=set(final['test_ids']);old_ids=set(reg['test_ids'])-new_ids
assert len(new_ids)==35 and len(old_ids)==493
assert all(n in final['passed_ids'] for n in new_ids) and all(n in reg['passed_ids'] for n in old_ids)
for n,h in final['source_sha256'].items():assert sha(ROOT/n)==h,n
assert reg['exit_code']==final['exit_code']==0 and reg['client_attempts']==final['client_attempts']==0
status=git('status','--porcelain=v1','--untracked-files=all');head=git('rev-parse','HEAD').strip()
assert head==before['HEAD'];assert not git('diff','--cached','--name-only').strip()
locks=[str(p.relative_to(ROOT)) for p in (ROOT/'.git').rglob('*.lock')];assert not locks
added=sorted(set(status.splitlines())-set(before['status'].splitlines()));removed=sorted(set(before['status'].splitlines())-set(status.splitlines()))
assert not removed and len(added)==17 and all(x.startswith('?? ') for x in added),(added,removed)
new_paths=[x[3:] for x in added]
for n in new_paths:
    p=ROOT/n
    if p.suffix=='.py':ast.parse(p.read_text('utf-8'))
    if p.suffix=='.json':read(p)
    assert all(line.rstrip()==line for line in p.read_text('utf-8').splitlines()),n
diff=subprocess.run(['git','diff','--check'],cwd=ROOT,capture_output=True,text=True)
assert diff.returncode==0,diff.stdout
report=ROOT/'docs/M3_PI_STRAIGHT_OFFLINE_2026-10-10.md'
for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)',report.read_text('utf-8')):
    dest=(report.parent/link).resolve()
    assert dest.exists() or dest==HERE/'final-preservation.json',link
counts=lambda s:dict(modified=sum(x.startswith(' M ') for x in s.splitlines()),untracked=sum(x.startswith('?? ') for x in s.splitlines()))
result=dict(status='PASS',timestamp=datetime.now(timezone.utc).isoformat(),branch=git('branch','--show-current').strip(),HEAD=head,
    git_before=before['status'],git_after=status,counts_before=counts(before['status']),counts_after=counts(status),
    added_files=new_paths,unexpected_changes=[],removed=[],staged=0,locks=locks,backed_up_files=300,
    unchanged_old_core_files=len(old_core),changed_old_files=changed,old_document_bytes_preserved=True,
    previous_manifest_entries_preserved=len(preserved),previous_manifest_exceptions=sorted(allowed),
    used_original_raw_files_unchanged=raw_names,bulk_raw_rehash=False,
    final_tests=dict(unique=528,new=35,existing=493,failures=0,errors=0,skips=0,
        receipts=['regression-01/result.json','tests-04-final/result.json'],new_test_ids=sorted(new_ids),existing_test_ids=sorted(old_ids)),
    new_file_sha256={n:sha(ROOT/n) for n in new_paths},source_files_match_final_test_manifest=True,
    actual_runs=0,client_attempts=0,commit_push_stage=0,remote_main='NOT_VERIFIED',OneDrive='OUT_OF_SCOPE',
    actual_status='NOT_RUN',live_precheck='REQUIRED',candidate_urban_verdict='FUNCTIONAL_PASS/PERFORMANCE_NOT_EVALUATED/OVERALL_D_UNCHANGED',
    new_analysis_or_trial_performance='OFFLINE_ONLY_NOT_ACTUAL_PASS',diff_check_exit_code=diff.returncode)
with (HERE/'final-preservation.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,ensure_ascii=False)
print(json.dumps({k:result[k] for k in ('status','HEAD','counts_before','counts_after','backed_up_files','unchanged_old_core_files','changed_old_files','previous_manifest_entries_preserved','actual_runs','diff_check_exit_code')},ensure_ascii=False,indent=2))
print('Unique test coverage: 493 existing + 35 new = 528; all passed; latest source hashes verified.')

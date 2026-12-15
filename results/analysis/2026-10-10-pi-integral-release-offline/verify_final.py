"""Final independent derived-data and non-destructive change-boundary audit."""
from pathlib import Path
import hashlib,json,subprocess,re,difflib
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,x):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False,allow_nan=False)
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,encoding='utf-8')
before=read(HERE/'before.json');edits=read(HERE/'documentation-edits.json')
docnames={e['path'] for e in edits};source={'src/autonomy/controller.py','scripts/run_m3_urban_ego.py'}
expected=source|docnames;changed=[];unchanged=[]
for name,digest in before['files'].items():
    p=ROOT/name;assert p.is_file(),name
    if sha(p)==digest:unchanged.append(name)
    else:
        changed.append(name);assert name in expected,name
        old=(HERE/'originals'/name).read_bytes();assert hashlib.sha256(old).hexdigest()==digest
        if name in docnames:assert old in p.read_bytes(),name
assert set(changed)==expected
for name in source:
    old=(HERE/'originals'/name).read_text().splitlines(True);new=(ROOT/name).read_text().splitlines(True)
    with (HERE/(Path(name).name+'.task.diff')).open('x',encoding='utf-8') as f:f.write(''.join(difflib.unified_diff(old,new,fromfile='task-start/'+name,tofile='task-end/'+name)))
for name,digest in read(HERE/'input-manifest.json').items():assert sha(ROOT/name)==digest,name
comparison=read(HERE/'comparison.json');checked=0
for run,summary in comparison.items():
    raw=[json.loads(x) for x in (ROOT/'results/m3'/run/'control.jsonl').read_text().splitlines()]
    rows=read(HERE/(run+'-commands.json'));assert len(raw)==len(rows)
    for r,x in zip(raw,rows):
        assert r['frame']==x['frame'] and r['time']==x['t']
        assert r['sensor_speed_mps']*3.6==x['sensor_kmh']
        assert r['evaluation_only']['ego']['speed_mps']*3.6==x['gt_kmh']
        assert r['target']['speed_mps']*3.6==x['target_kmh']
        for field in ('steer','throttle','brake'):assert r['command'][field]==x['b_'+field]
        if not x['bypass'] and not x['stop'] and x['error_mps']<=0:assert x['c_throttle']==0 and x['c_i_after']<=0
        if x['bypass'] or x['stop']:assert (x['b_throttle'],x['b_brake'])==(x['c_throttle'],x['c_brake'])
        checked+=1
    assert summary['peak']['frame']==max(raw,key=lambda r:r['evaluation_only']['ego']['speed_mps'])['frame']
    assert sum(x['b_throttle']!=x['c_throttle'] or x['b_brake']!=x['c_brake'] for x in rows)==summary['all']['command_changes']==87
    assert sum(x['c_released'] for x in rows)==3
assert checked==3353
baseline=read(HERE/'baseline-replay.json');assert baseline['compared']==3341 and baseline['mismatches']==0
test=read(HERE/'test-run-02/result.json');assert test['total']==test['passed']==465 and not test['errors'] and not test['failures'] and not test['skipped'] and test['exit_code']==0
assert test['client_attempts']==0 and test['actual_runs']==0 and not test['forbidden_imports']
base=read(ROOT/'config/m3_urban_ego_endpoint.json');candidate=read(ROOT/'config/m3_urban_ego_endpoint_pi_release.json')
assert candidate.pop('controller_integral_policy')=='release_positive_on_target' and candidate==base
status=git('status','--porcelain=v1','--untracked-files=all');head=git('rev-parse','HEAD').strip();staged=git('diff','--cached','--name-only')
assert head==before['HEAD'] and staged==before['staged']==''
new=set(status.splitlines())-set(before['status'].splitlines());removed=set(before['status'].splitlines())-set(status.splitlines())
assert not removed,removed
assert new=={' M src/autonomy/controller.py','?? config/m3_urban_ego_endpoint_pi_release.json','?? tests/test_controller_integral_release.py','?? docs/M3_URBAN_PI_INTEGRAL_RELEASE_OFFLINE_2026-10-10.md'},new
locks=[p.relative_to(ROOT).as_posix() for p in (ROOT/'.git').rglob('*.lock')];assert not locks
report=ROOT/'docs/M3_URBAN_PI_INTEGRAL_RELEASE_OFFLINE_2026-10-10.md'
missing=[link for link in re.findall(r'\]\(([^)]+)\)',report.read_text()) if not (report.parent/link).resolve().exists() and not link.endswith('/preservation-after.json')]
assert not missing,missing
receipt=dict(status='PASS',HEAD=head,remote_main='NOT_VERIFIED',baseline_files=len(before['files']),unchanged=len(unchanged),
    expected_changes=sorted(changed),missing=[],previous_document_bytes_preserved=True,
    previous_tests_changed=[n for n in changed if n.startswith('tests/')],previous_configs_changed=[n for n in changed if n.startswith('config/')],
    historical_actual_and_analysis_changes=[n for n in changed if n.startswith('results/')],
    status_before=before['status'],status_after=status,new_entries=sorted(new),removed_entries=sorted(removed),
    before_modified=sum(not x.startswith('??') for x in before['status'].splitlines()),before_untracked=sum(x.startswith('??') for x in before['status'].splitlines()),
    after_modified=sum(not x.startswith('??') for x in status.splitlines()),after_untracked=sum(x.startswith('??') for x in status.splitlines()),staged=staged,locks=locks,
    independent_derived_rows_checked=checked,baseline_commands_exact=3341,regression_passed=465,actual_runs=0,
    plot_review='Rendered PNG inspected; labels readable and data within axes; frozen historical inputs explicitly labeled',
    source_hashes_after={n:sha(ROOT/n) for n in sorted(source|{'tests/test_controller_integral_release.py','config/m3_urban_ego_endpoint_pi_release.json'})})
save('preservation-after.json',receipt)
save('output-manifest.json',{p.relative_to(HERE).as_posix():sha(p) for p in HERE.rglob('*') if p.is_file() and 'originals' not in p.parts})
print(json.dumps({k:v for k,v in receipt.items() if k not in ['status_before','status_after','source_hashes_after']},indent=2,ensure_ascii=False))

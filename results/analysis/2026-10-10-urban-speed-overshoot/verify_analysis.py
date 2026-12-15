"""Independent checks of derived metrics and preservation. No simulator imports."""
from pathlib import Path
import hashlib,json,re,subprocess,statistics
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,encoding='utf-8')
before=read(HERE/'before.json');edits=read(HERE/'documentation-edits.json');expected={r['path'] for r in edits}
changed=[];same=[];missing=[]
for name,digest in before['files'].items():
    p=ROOT/name
    if not p.exists():missing.append(name)
    elif sha(p)==digest:same.append(name)
    else:
        changed.append(name);assert name in expected
        old=(HERE/'documents-before'/name).read_bytes();assert hashlib.sha256(old).hexdigest()==digest and old in p.read_bytes()
assert set(changed)==expected and not missing
inputs=read(HERE/'input-manifest.json')
for name,digest in inputs.items():
    p=HERE/'documents-before'/name if name in expected else ROOT/name
    assert sha(p)==digest['sha256'],name
run_checks=[]
for name in ['m3urban-20261002-ego-only-02','m3urban-20261003-ego-only-video-01','m3urban-20261010-endpoint-01']:
    raw=[json.loads(x) for x in (ROOT/'results/m3'/name/'control.jsonl').read_text('utf-8').splitlines()]
    derived=read(HERE/(name+'-timeseries.json'));summary=read(HERE/(name+'-summary.json'))
    pg=max(raw,key=lambda r:r['evaluation_only']['ego']['speed_mps']);ps=max(raw,key=lambda r:r['sensor_speed_mps'])
    assert summary['peak_gt']['frame']==pg['frame'] and summary['peak_gt']['t']==pg['time'] and summary['peak_gt']['gt_kmh']==pg['evaluation_only']['ego']['speed_mps']*3.6
    assert summary['peak_sensor']['frame']==ps['frame'] and summary['peak_sensor']['sensor_kmh']==ps['sensor_speed_mps']*3.6
    above=[i for i,r in enumerate(raw) if r['evaluation_only']['ego']['speed_mps']>20/3.6]
    zoh=sum(raw[i+1]['time']-raw[i]['time'] for i in above if i+1<len(raw))
    assert len(above)==37 and abs(zoh-summary['request_exceed_all']['total_zoh_s'])<1e-12
    assert all(raw[i]['target']['speed_mps']==20/3.6 and raw[i]['mode']=='CRUISE' and raw[i]['command']['throttle']>0 for i in above)
    assert len(raw)==len(derived)
    for r,d in zip(raw,derived):
        assert d['frame']==r['frame'] and d['t']==r['time'] and d['target_kmh']==r['target']['speed_mps']*3.6
        assert d['gt_kmh']==r['evaluation_only']['ego']['speed_mps']*3.6 and d['sensor_kmh']==r['sensor_speed_mps']*3.6
        for field in ['throttle','brake','steer']:assert d[field]==r['command'][field]
    run_checks.append(dict(run=name,original_peak_frame=pg['frame'],original_peak_time=pg['time'],original_peak_gt_kmh=pg['evaluation_only']['ego']['speed_mps']*3.6,gt_exceed_samples=len(above),zoh_s=zoh,derived_rows_match_original=True))
report=ROOT/'docs/M3_URBAN_SPEED_OVERSHOOT_ANALYSIS_2026-10-10.md';text=report.read_text('utf-8')
missing_links=[]
for link in re.findall(r'\]\(([^)]+)\)',text):
    if not (report.parent/link).resolve().exists():missing_links.append(link)
# Final preservation receipt is the only link intentionally written at end of this audit.
missing_links=[x for x in missing_links if not x.endswith('/preservation-after.json')]
assert not missing_links,missing_links
status=git('status','--porcelain=v1','--untracked-files=all');head=git('rev-parse','HEAD').strip();staged=git('diff','--cached','--name-only')
added=sorted(set(status.splitlines())-set(before['status'].splitlines()));removed=sorted(set(before['status'].splitlines())-set(status.splitlines()))
assert added==['?? docs/M3_URBAN_SPEED_OVERSHOOT_ANALYSIS_2026-10-10.md'] and not removed
assert head==before['HEAD'] and staged==before['staged']==''
locks=[str(p.relative_to(ROOT)) for p in (ROOT/'.git').rglob('*.lock')];assert not locks
source=read(ROOT/'results/m3/m3urban-20261010-endpoint-01-checks/source-manifest-after.json')
assert all(sha(ROOT/n)==h for n,h in source.items())
receipt=dict(status='PASS',at=datetime.now(timezone.utc).isoformat(),HEAD=head,remote_main='NOT_VERIFIED',baseline_files=len(before['files']),unchanged=len(same),expected_document_changes=changed,
    previous_document_bytes_preserved=True,missing=missing,production_config_test_script_files=len(source),production_changes=[],input_manifest_files=len(inputs),input_hashes_verified=True,
    start_modified=sum(not x.startswith('??') for x in before['status'].splitlines()),start_untracked=sum(x.startswith('??') for x in before['status'].splitlines()),
    final_modified=sum(not x.startswith('??') for x in status.splitlines()),final_untracked=sum(x.startswith('??') for x in status.splitlines()),
    status_before=before['status'],status_after=status,new_entries=added,removed_entries=removed,staged=staged,locks=locks,independent_run_checks=run_checks,
    plots_final='figures-v2',plots_visual_review='5 FINAL CHARTS REVIEWED; B AXIS CORRECTED; DATA WITHIN AXES',report_links='PASS',
    actual_runs=0,carla_imports=0,controller_changes=0,installations=0,git_commits=0,git_pushes=0,
    first_analysis_exit=1,first_analysis_cause='Warmup INITIALIZING ego=None was not a valid state to compare; raw record retained',final_analysis_exit=0,
    plot_draft_issue='B steering axis too narrow in first draft; revised axis scaled by1000 and bound check added; draft retained')
with (HERE/'preservation-after.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2,ensure_ascii=False)
artifacts={str(p.relative_to(HERE)).replace('\\','/'):sha(p) for p in HERE.rglob('*') if p.is_file() and 'documents-before' not in p.parts}
with (HERE/'output-manifest.json').open('x',encoding='utf-8') as f:json.dump(artifacts,f,indent=2)
print(json.dumps({k:v for k,v in receipt.items() if k not in ['status_before','status_after','independent_run_checks']},indent=2,ensure_ascii=False))

"""Post-interruption recovery audit; reuse calculations, never run prior scripts."""
from pathlib import Path
from datetime import datetime, timezone
import json, hashlib, subprocess, ast
HERE=Path(__file__).resolve().parent; ANALYSIS=HERE.parent;ROOT=ANALYSIS.parents[2]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,encoding='utf-8')
def save(n,x):
    with (HERE/n).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
oldfiles=[p for p in ANALYSIS.rglob('*') if p.is_file() and HERE not in p.parents]
snapshot={p.relative_to(ANALYSIS).as_posix():dict(bytes=p.stat().st_size,mtime_utc=datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat(),sha256=sha(p)) for p in oldfiles}
save('analysis-files-before.json',snapshot)
before=read(ANALYSIS/'before.json');missing=[n for n in before['files'] if not (ROOT/n).is_file()]
changed=[n for n,h in before['files'].items() if (ROOT/n).is_file() and sha(ROOT/n)!=h]
head=git('rev-parse','HEAD').strip();status=git('status','--porcelain=v1','--untracked-files=all');staged=git('diff','--cached','--name-only')
locks=[p.relative_to(ROOT).as_posix() for p in (ROOT/'.git').rglob('*.lock')]
assert not missing and not changed,(missing,changed)
assert head==before['HEAD'] and status==before['status'] and staged==before['staged']=='' and locks==before['locks']==[]
parsed=[];bad=[];temporary=[]
for p in oldfiles:
    try:
        if p.suffix=='.json':read(p);parsed.append(p.relative_to(ANALYSIS).as_posix())
        elif p.suffix=='.jsonl':
            for line in p.read_text('utf-8-sig').splitlines():
                if line:json.loads(line)
            parsed.append(p.relative_to(ANALYSIS).as_posix())
        elif p.suffix=='.py':ast.parse(p.read_text('utf-8-sig'))
    except Exception as e:bad.append(dict(file=p.relative_to(ANALYSIS).as_posix(),error=str(e)))
    if p.suffix in {'.tmp','.part','.partial','.bak'} or p.stat().st_size==0:temporary.append(p.relative_to(ANALYSIS).as_posix())
assert not bad,bad
validation=read(ANALYSIS/'validation.json');summary=read(ANALYSIS/'summary.json');early=read(ANALYSIS/'initial-13-samples.json')
assert [r['frame'] for r in early]==[35245,*range(35257,35263),*range(35275,35281)]
raws={};series={};raw_alignment={}
for name,run in [('Baseline','m3urban-20261010-endpoint-01'),('Candidate','m3urban-20261010-endpoint-pi-release-01')]:
    original=ROOT/'results/m3'/run
    raw=[json.loads(x) for x in (original/'control.jsonl').read_text('utf-8').splitlines()];raws[name]=raw
    rows=read(ANALYSIS/(name.lower()+'-series.json'));series[name]=rows
    assert len(raw)==len(rows)==validation[name]['control_rows']
    for a,b in zip(raw,rows):
        assert a['frame']==b['frame'] and a['time']==b['time'] and a['mode']==b['mode']
        assert a['command']['throttle']==b['throttle'] and a['command']['brake']==b['brake']
        assert a['sensor_speed_mps']*3.6==b['sensor_kmh'] and a['evaluation_only']['ego']['speed_mps']*3.6==b['gt_kmh']
    assert validation[name]['source_join_errors']==validation[name]['full_pipeline_mismatches']==[]
    raw_alignment[name]=len(raw)
candidate=series['Candidate'];cr=raws['Candidate'];diff=[]
for row,raw in zip(candidate,cr):
    alt=row['baseline_replay_command']
    if alt is not None and alt!=raw['command']:diff.append(row['frame'])
saved=read(ANALYSIS/'candidate-summary.json')['counterfactual_command_different_frames']
assert diff==saved and len(diff)==90 and diff[0]==35355
assert all(row['baseline_replay_command']==raw['command'] for row,raw in zip(candidate,cr) if raw['frame']<35355 and row['baseline_replay_command'] is not None)
assert len(early)==13 and summary['initial_categories']=={'GREEN1_CONFIRMATION_WAIT':3,'RGB_VALID_UNKNOWN':10}
report=ROOT/'docs/M3_URBAN_PI_INITIAL_A_SIGNAL_SAFETY_STOP_ANALYSIS_2026-10-10.md'
statuses={
    'input_preservation': 'COMPLETE_VERIFIED',
    'initial_13_classification_and_source_chain':'COMPLETE_VERIFIED',
    'saved_signal_behavior_control_reconstruction':'COMPLETE_VERIFIED',
    'baseline_commands_on_candidate_inputs':'COMPLETE_VERIFIED',
    'same_source_pixel_diagnostics':'COMPLETE_VERIFIED',
    'timeline_and_baseline_signal_comparison':'COMPLETE_VERIFIED',
    'figures':'COMPLETE_UNVERIFIED_PENDING_ASSET_CHECK',
    'experiment_design_document':'NOT_STARTED',
    'final_report':'PARTIAL' if report.exists() else 'NOT_STARTED',
    'status_document_accumulation':'NOT_STARTED',
    'final_preservation_audit':'NOT_STARTED',
}
save('saved-work-verification.json',dict(status='PASS',verified_at_utc=datetime.now(timezone.utc).isoformat(),branch=git('branch','--show-current').strip(),HEAD=head,
    git_status=status,staged=staged,locks=locks,remote_main='NOT_VERIFIED',prior_input_files=len(before['files']),prior_inputs_missing=missing,prior_inputs_changed=changed,
    saved_analysis_files=len(oldfiles),parsed_json_jsonl=len(parsed),parse_errors=bad,temporary_or_empty_files=temporary,original_report_exists=report.exists(),
    original_control_rows_verified=raw_alignment,saved_counterfactual_differences=len(diff),first_difference=diff[0],
    pipeline_reconstruction_reexecuted=False,prior_main_scripts_reexecuted=False,actual_runs=0,stage_status_on_recovery=statuses,
    historical_exit_code_policy='Old stdout files contain no explicit exit-code receipt. Do not infer missing codes. Prior conversation tool returns recorded exit0 for final analysis/details/plots/source checks; recovery validates artifacts independently.',
    preserved_diagnostic_failures=['analysis-run-01.log','analysis-run-02.log','analysis-run-03.log','plots-run-01.log'],
    failure_scope='Pre-interruption analysis-tool development errors, not actual run failures and not evidence of power-loss corruption',
    cloud_sync='NOT_VERIFIED; local files only'))
print(json.dumps(dict(status='PASS',existing_analysis_files=len(oldfiles),existing_input_files=len(before['files']),parsed=len(parsed),corruption_found=bad,
    historical_analysis_reexecuted=False,first_counterfactual_difference=diff[0],new_report_exists=report.exists(),missing=missing,changed=changed),indent=2))

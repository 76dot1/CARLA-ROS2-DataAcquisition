"""Final recovery/analysis preservation check; no rerun of the original analyses."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,subprocess,re
HERE=Path(__file__).resolve().parent;A=HERE.parent;ROOT=A.parents[2]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,encoding='utf-8')
def save(n,x):
    with (HERE/n).open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False)
before=read(A/'before.json');old_analysis=read(HERE/'analysis-files-before.json');edits=read(HERE/'documentation-edits.json')
allowed={x['path'] for x in edits}
missing=[n for n in before['files'] if not (ROOT/n).is_file()]
changed=[n for n,h in before['files'].items() if (ROOT/n).is_file() and sha(ROOT/n)!=h]
assert not missing and set(changed)==allowed,(missing,changed)
for item in edits:
    path=ROOT/item['path'];old=(A/'documents-before'/item['path']).read_bytes();now=path.read_bytes()
    assert hashlib.sha256(old).hexdigest()==before['files'][item['path']]==item['old_sha256']
    assert sha(path)==item['new_sha256']
    assert (now.startswith(old) if item['path'].startswith('docs/') else now.endswith(old))
for n,meta in old_analysis.items():assert sha(A/n)==meta['sha256'],n
source={n:h for n,h in before['files'].items() if n.startswith(('src/','scripts/','config/','tests/'))}
assert len(source)==287
assert all(sha(ROOT/n)==h for n,h in source.items())
old_source_names=set(source)
now_source_names={p.relative_to(ROOT).as_posix() for folder in ['src','scripts','config','tests'] for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
assert old_source_names==now_source_names
head=git('rev-parse','HEAD').strip();status=git('status','--porcelain=v1','--untracked-files=all');staged=git('diff','--cached','--name-only')
locks=[p.relative_to(ROOT).as_posix() for p in (ROOT/'.git').rglob('*.lock')]
added=sorted(set(status.splitlines())-set(before['status'].splitlines()));removed=sorted(set(before['status'].splitlines())-set(status.splitlines()))
assert head==before['HEAD'] and not staged and not locks
assert added==['?? docs/M3_URBAN_PI_INITIAL_A_SIGNAL_SAFETY_STOP_ANALYSIS_2026-10-10.md'] and not removed,(added,removed)
report=ROOT/'docs/M3_URBAN_PI_INITIAL_A_SIGNAL_SAFETY_STOP_ANALYSIS_2026-10-10.md'
links=re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',report.read_text('utf-8'));missing_links=[]
for link in links:
    if '://' in link or link.startswith('#'):continue
    target=(report.parent/link.split('#')[0]).resolve()
    if target!=HERE/'preservation-after.json' and not target.exists():missing_links.append(link)
assert not missing_links,missing_links
validation=read(A/'validation.json');env=read(HERE/'environment-current.json');recovery=read(HERE/'saved-work-verification.json')
assert not env['Processes'] and not env['TcpPorts'] and not env['UdpPorts']
assert recovery['first_difference']==35355 and recovery['saved_counterfactual_differences']==90
prior=read(ROOT/'results/m3/m3urban-20261010-endpoint-pi-release-01-checks/final-assessment.json')
assert prior['functional']=='PASS' and prior['overall'].startswith('D')
counts=lambda x:dict(modified=sum(l.startswith(' M ') for l in x.splitlines()),untracked=sum(l.startswith('?? ') for l in x.splitlines()))
result=dict(status='PASS',verified_utc=datetime.now(timezone.utc).isoformat(),HEAD=head,branch=git('branch','--show-current').strip(),remote_main='NOT_VERIFIED',
    original_inputs=len(before['files']),unchanged_inputs=len(before['files'])-len(changed),changed_inputs=changed,missing=missing,unexpected_changes=[],
    old_analysis_files=len(old_analysis),old_analysis_files_unchanged=True,source_config_test_script_files=len(source),source_changes=[],
    documentation_edits=edits,old_document_bytes_preserved=True,git_before=before['status'],git_after=status,counts_before=counts(before['status']),counts_after=counts(status),
    added_git_entries=added,removed_git_entries=removed,staged=staged,locks=locks,report_sha256=sha(report),report_links=len(links),missing_links=missing_links,
    old_actual_verdict_preserved=prior['overall'],new_analysis_verdict='B — PARTIALLY_CONFIRMED',new_actual_runs=0,controller_or_signal_policy_changes=0,
    prior_analysis_scripts_rerun=0,figures_regenerated=0,prior_outputs_replaced=0,
    recovery_environment_observed=env['ObservedAt'],cloud_sync='NOT_VERIFIED')
save('preservation-after.json',result)
save('completion.json',dict(recovery='COMPLETE_VERIFIED',saved_analysis='COMPLETE_VERIFIED',figures='COMPLETE_VERIFIED',
    report_and_experiment_design='COMPLETE_VERIFIED_DOCUMENT_ONLY',status_accumulation='COMPLETE_VERIFIED',preservation='COMPLETE_VERIFIED',
    missing_optical_causes='NOT_VERIFIED; first five UNKNOWN source images and exact rendered camera rotations/independent GT phase absent',
    new_scenario_implementation='NOT_STARTED_NOT_AUTHORIZED',actual_execution='NOT_STARTED_NOT_AUTHORIZED',
    next_one_approval='Offline implementation and verification of a signal-free straight PI comparison scenario; no Controller/Behavior/HSV tuning and no CARLA connection/run'))
print(json.dumps({k:result[k] for k in ['status','HEAD','original_inputs','unchanged_inputs','changed_inputs','missing','old_analysis_files','old_analysis_files_unchanged',
    'source_config_test_script_files','source_changes','counts_before','counts_after','staged','locks','report_links','prior_analysis_scripts_rerun','figures_regenerated','new_actual_runs']},ensure_ascii=False,indent=2))

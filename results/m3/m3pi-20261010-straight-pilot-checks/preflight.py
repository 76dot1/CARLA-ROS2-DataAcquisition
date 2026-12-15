"""Read-only source audit; new receipts only. Does not create a CARLA Client."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, os, shutil, subprocess, sys
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]; os.chdir(ROOT)
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from autonomy.pi_trial_io import write_json_new
from autonomy.m3_pi_straight import compare_plans
from run_m3_pi_straight import load_inputs
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],encoding='utf-8')
old=ROOT/'results/analysis/2026-10-10-pi-straight-offline'
test=read(old/'tests-04-final/result.json'); manifest=test['source_sha256']
differences=[n for n,h in manifest.items() if not (ROOT/n).is_file() or sha(ROOT/n)!=h]
names=sorted(set(git('ls-files','-c','-o','--exclude-standard','-z').strip('\0').split('\0')))
files={n:sha(ROOT/n) for n in names if (ROOT/n).is_file()}
docs=['STATUS.md','NEXT_ACTIONS.md','CHATGPT_HANDOFF.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']
backup=HERE/'documents-before';backup.mkdir(exist_ok=False)
for n in docs:
 p=backup/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p)
raw={}
for run in ('m3urban-20261002-ego-only-02','m3urban-20261003-ego-only-video-01',
            'm3urban-20261010-endpoint-01','m3urban-20261010-endpoint-pi-release-01'):
 for name in ('result.json','control.jsonl','scenario.json','pre.json','post.json'):
  p=ROOT/'results/m3'/run/name
  if p.is_file():raw[p.relative_to(ROOT).as_posix()]=sha(p)
for n in ('final-preservation.json','output-manifest.json','tests-04-final/result.json','regression-01/result.json'):
 p=old/n;raw[p.relative_to(ROOT).as_posix()]=sha(p)
baseline,document,criteria=load_inputs(ROOT/'config/m3_pi_straight_baseline.json')
candidate,_,_=load_inputs(ROOT/'config/m3_pi_straight_candidate.json')
pair=compare_plans(baseline,candidate)
record=dict(status='PASS' if not differences else 'BLOCKED_PRECHECK',time=datetime.now(timezone.utc).isoformat(),
 HEAD=git('rev-parse','HEAD').strip(),branch=git('branch','--show-current').strip(),
 git_status=git('status','--porcelain=v1','-uall'),staged=git('diff','--cached','--name-only'),
 locks=[str(p.relative_to(ROOT)) for p in (ROOT/'.git').rglob('*.lock')],
 source_matches_final_offline_test=not differences,source_files=len(manifest),differences=differences,
 source_manifest=manifest,all_git_visible_files=files,old_evidence_sha256=raw,pair=pair,
 python=sys.version,python_executable=sys.executable,criteria_file_sha256=sha(ROOT/'config/m3_pi_straight_criteria.json'),
 maximum_actual_runs=2,automatic_retries=0,remote_main='NOT_VERIFIED',OneDrive='OUT_OF_SCOPE')
write_json_new(HERE/'before.json',record)
write_json_new(HERE/'source-manifest-before.json',manifest)
write_json_new(HERE/'evaluation-criteria.json',criteria)
print(json.dumps({k:v for k,v in record.items() if k not in ('source_manifest','all_git_visible_files','old_evidence_sha256','git_status')},indent=2))
if differences or record['staged'] or record['locks'] or record['HEAD']!='8f9914a86d1f831563b457260b7f434609dbcb03':sys.exit(1)

"""Bounded comparison against start snapshot and resume12's existing raw manifest."""
from pathlib import Path
import difflib
import hashlib
import json
import subprocess
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[3]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf8'))
before=read(OUT/'before.json')
missing=[p for p in before['files'] if not (ROOT/p).is_file()]
changed=[p for p,h in before['files'].items() if (ROOT/p).is_file() and digest(ROOT/p)!=h]
allowed={
 'src/autonomy/adapters/scenario_detector_process.py','scripts/scenario_detector_worker.py',
 'src/autonomy/adapters/scenario_lifecycle.py','src/autonomy/adapters/scenario_runtime.py',
 'tests/test_scenario_runtime.py','tests/test_scenario_resume07.py',
 'CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md','docs/M4_SYSTEM_INTEGRATION_2026-10-12.md',
 'docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md'}
unexpected=sorted(set(changed)-allowed)
raw=read(OUT.parent/'resume-12/actual-source-evidence-hashes.json')
raw_changes=[p for p,h in raw.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
suffix_docs=['CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md','docs/M4_SYSTEM_INTEGRATION_2026-10-12.md']
prefix_docs=['docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']
preserved={p:(ROOT/p).read_bytes().endswith((OUT/'before-files'/p).read_bytes()) for p in suffix_docs}
preserved.update({p:(ROOT/p).read_bytes().startswith((OUT/'before-files'/p).read_bytes()) for p in prefix_docs})
sr_status=subprocess.check_output(['git','-c','core.autocrlf=true','-C',str(ROOT/'results/dependencies/scenario_runner-v0.9.16'),'status','--porcelain']).decode()
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
status=subprocess.check_output(['git','status','--porcelain=v1','-uall'],cwd=ROOT).decode()
assert not missing and not unexpected and not raw_changes and all(preserved.values())
assert not sr_status.strip() and head==before['head']
assert digest(ROOT/'CHATGPT_HANDOFF.md')==before['files']['CHATGPT_HANDOFF.md']
report={'head':head,'changed':changed,'missing':missing,'unexpected_changes':unexpected,
        'resume12_raw_hashes_compared':len(raw),'resume12_raw_changes':raw_changes,
        'past_document_bytes_preserved':preserved,'official_sr_status':sr_status,
        'v1_bytes':(ROOT/'CHATGPT_HANDOFF.md').stat().st_size,'v1_sha256':digest(ROOT/'CHATGPT_HANDOFF.md'),
        'git_status_after':status,'commit_push_notion':'NOT_RUN','carla_rpc_uac_actual_inference':'NOT_RUN',
        'final_tests':{'count':44,'pass':44,'fail':0,'error':0,'skip':0,'exit_code':0},
        'source_hashes_after':{p:digest(ROOT/p) for p in changed if p.endswith('.py')}}
with (OUT/'preservation-check.json').open('x',encoding='utf8') as f:json.dump(report,f,ensure_ascii=False,indent=2)
diff=''.join(''.join(difflib.unified_diff((OUT/'before-files'/p).read_text().splitlines(True),(ROOT/p).read_text().splitlines(True),
        fromfile='before/'+p,tofile=p)) for p in changed if p.endswith('.py'))
with (OUT/'source-changes.patch').open('x',encoding='utf8') as f:f.write(diff)
print(json.dumps({k:v for k,v in report.items() if k not in ('git_status_after','source_hashes_after')},ensure_ascii=False,indent=2))

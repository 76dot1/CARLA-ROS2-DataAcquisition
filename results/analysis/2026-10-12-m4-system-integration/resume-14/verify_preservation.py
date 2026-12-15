import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path.cwd()
OUT = Path(__file__).parent
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
git = lambda *args: subprocess.check_output(['git',*args],text=True,encoding='utf8').strip()
before = read(OUT/'before.json')
changed = [p for p,h in before['files'].items() if Path(p).is_file() and digest(Path(p)) != h]
missing = [p for p in before['files'] if not Path(p).is_file()]
expected = {'scripts/invoke_m4_scenario_session.ps1',
    'src/autonomy/adapters/scenario_runtime.py','src/autonomy/adapters/scenario_detector_process.py',
    'CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md',
    'docs/M4_SYSTEM_INTEGRATION_2026-10-12.md','docs/DEVELOPMENT_LOG.md'}
unexpected = sorted(set(changed)-expected)
preserved = {}
for p in ['CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md','docs/M4_SYSTEM_INTEGRATION_2026-10-12.md']:
    preserved[p] = Path(p).read_bytes().endswith((OUT/'before-files'/p).read_bytes())
preserved['docs/DEVELOPMENT_LOG.md'] = Path('docs/DEVELOPMENT_LOG.md').read_bytes().startswith((OUT/'before-files/docs/DEVELOPMENT_LOG.md').read_bytes())
old = read(OUT.parent/'resume-12/actual-source-evidence-hashes.json')
old_changes = [p for p,h in old.items() if not Path(p).is_file() or digest(Path(p)) != h]
new = read(OUT/'actual-evidence-sha256.json')
new_changes = [p for p,h in new.items() if not Path(p).is_file() or digest(Path(p)) != h]
sources = read(OUT/'preflight-sources.json')
source_changes = [p for p,h in sources.items() if digest(Path(p)) != h]
v1 = Path('CHATGPT_HANDOFF.md')
sr = git('-C','results/dependencies/scenario_runner-v0.9.16','status','--porcelain')
assert not any([missing,unexpected,old_changes,new_changes,source_changes,sr])
assert all(preserved.values())
assert git('rev-parse','HEAD') == before['head']
assert v1.stat().st_size == 519340 and digest(v1) == 'fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94'
report = {'head':before['head'],'changed_this_turn':changed,'missing':missing,
    'unexpected_changes':unexpected,'past_document_bytes_preserved':preserved,
    'resume12_raw_hashes_compared':len(old),'resume12_raw_changes':old_changes,
    'resume14_evidence_hashes_compared':len(new),'resume14_evidence_changes':new_changes,
    'execution_frozen_source_changes':source_changes,'official_sr_status':sr,
    'v1_bytes':v1.stat().st_size,'v1_sha256':digest(v1),
    'git_status_after':git('status','--short'),
    'commit_push_notion':'NOT_RUN','additional_server_after_diagnostic':0,
    'checks':'PASS: preservation plus saved-evidence consistency; not a new CARLA test'}
with (OUT/'preservation-check.json').open('x',encoding='utf8') as stream:
    json.dump(report,stream,ensure_ascii=False,indent=2)
print(json.dumps({k:v for k,v in report.items() if k!='git_status_after'},ensure_ascii=False,indent=2))

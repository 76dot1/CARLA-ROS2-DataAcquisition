"""Small saved-file preservation check; no live CARLA or system changes."""
import difflib
import hashlib
import json
import subprocess
from pathlib import Path

OUT = Path(__file__).parent
ROOT = Path.cwd()
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
git = lambda *args: subprocess.check_output(['git', *args], text=True, encoding='utf8').strip()
before = read(OUT / 'before.json')
missing = [p for p in before['files'] if not Path(p).is_file()]
changed = [p for p, h in before['files'].items() if Path(p).is_file() and digest(Path(p)) != h]
expected = {'scripts/invoke_m4_scenario_session.ps1', 'src/autonomy/adapters/scenario_runtime.py',
            'CHATGPT_HANDOFF_V2.md', 'STATUS.md', 'NEXT_ACTIONS.md',
            'docs/M4_SYSTEM_INTEGRATION_2026-10-12.md', 'docs/DEVELOPMENT_LOG.md'}
unexpected = sorted(set(changed) - expected)
preserved = {p: Path(p).read_bytes().endswith((OUT / 'before-files' / p).read_bytes())
             for p in ['CHATGPT_HANDOFF_V2.md', 'STATUS.md', 'NEXT_ACTIONS.md',
                       'docs/M4_SYSTEM_INTEGRATION_2026-10-12.md']}
preserved['docs/DEVELOPMENT_LOG.md'] = Path('docs/DEVELOPMENT_LOG.md').read_bytes().startswith(
    (OUT / 'before-files/docs/DEVELOPMENT_LOG.md').read_bytes())
manifests = {}
for name, path in [('resume14_raw', OUT.parent / 'resume-14/actual-evidence-sha256.json'),
                   ('resume16_raw', OUT / 'actual-evidence-sha256.json'),
                   ('frozen_execution_sources', OUT / 'preflight-sources.json')]:
    values = read(path)
    mismatches = [p for p, h in values.items() if not Path(p).is_file() or digest(Path(p)) != h]
    manifests[name] = {'checked': len(values), 'mismatches': mismatches}
v1 = Path('CHATGPT_HANDOFF.md')
sr_status = git('-C', 'results/dependencies/scenario_runner-v0.9.16', 'status', '--porcelain')
sr_head = git('-C', 'results/dependencies/scenario_runner-v0.9.16', 'rev-parse', 'HEAD')
assert not missing and not unexpected and not sr_status
assert all(preserved.values()) and all(not x['mismatches'] for x in manifests.values())
assert git('rev-parse', 'HEAD') == before['head']
assert sr_head == '94ff3b8af752bad2b9d464ad5105868906aa34c0'
assert v1.stat().st_size == 519340
assert digest(v1) == 'fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94'
source_diffs = []
for name in ['scripts/invoke_m4_scenario_session.ps1', 'src/autonomy/adapters/scenario_runtime.py']:
    source_diffs.extend(difflib.unified_diff(
        (OUT / 'before-files' / name).read_text(encoding='utf-8-sig').splitlines(keepends=True),
        Path(name).read_text(encoding='utf-8-sig').splitlines(keepends=True),
        fromfile='before/' + name, tofile='after/' + name))
with (OUT / 'source-changes-this-turn.diff').open('x', encoding='utf8') as stream:
    stream.writelines(source_diffs)
report = {'status': 'PASS', 'head': before['head'], 'git_visible_files_checked': len(before['files']),
          'changed_this_turn': changed, 'missing': missing, 'unexpected_changes': unexpected,
          'past_document_bytes_preserved': preserved, 'manifests': manifests,
          'v1_bytes': v1.stat().st_size, 'v1_sha256': digest(v1),
          'official_sr_head': sr_head, 'official_sr_status': sr_status,
          'git_status_after': git('status', '--short'),
          'commit_push_notion': 'NOT_RUN', 'additional_actual_after_diagnostic': 0}
with (OUT / 'preservation-check.json').open('x', encoding='utf8') as stream:
    json.dump(report, stream, ensure_ascii=False, indent=2)
print(json.dumps({k: v for k, v in report.items() if k != 'git_status_after'}, ensure_ascii=False, indent=2))

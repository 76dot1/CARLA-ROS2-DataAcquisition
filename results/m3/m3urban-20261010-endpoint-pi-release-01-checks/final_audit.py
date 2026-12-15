"""Offline final integrity audit. Never imports CARLA or invokes the runner."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUN = ROOT / 'results/m3/m3urban-20261010-endpoint-pi-release-01'
REPORT = ROOT / 'docs/M3_URBAN_PI_INTEGRAL_RELEASE_ACTUAL_2026-10-10.md'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def save(name, value):
    with (HERE / name).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)

def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, encoding='utf-8')

before = read(HERE / 'before.json')
doc_edits = read(HERE / 'documentation-edits.json')
expected_changes = {item['path'] for item in doc_edits}
missing = [name for name in before['files'] if not (ROOT / name).is_file()]
assert not missing, missing
changed = [name for name, digest in before['files'].items() if sha(ROOT / name) != digest]
assert set(changed) == expected_changes, changed
for item in doc_edits:
    name = item['path']
    original = (HERE / 'documents-before' / name).read_bytes()
    current = (ROOT / name).read_bytes()
    assert hashlib.sha256(original).hexdigest() == before['files'][name] == item['old_sha256']
    assert sha(ROOT / name) == item['new_sha256']
    assert (current.startswith(original) if name.startswith('docs/') else current.endswith(original)), name

source_before = read(HERE / 'source-manifest-before.json')
source_now = {p.relative_to(ROOT).as_posix(): sha(p)
              for folder in ('src', 'scripts', 'config', 'tests')
              for p in (ROOT / folder).rglob('*')
              if p.is_file() and '__pycache__' not in p.parts}
assert source_now == source_before == read(HERE / 'source-manifest-after.json')

raw_manifest = read(HERE / 'raw-evidence-manifest.json')
assert raw_manifest == {p.relative_to(RUN).as_posix(): sha(p) for p in RUN.rglob('*') if p.is_file()}
criteria_hash = sha(HERE / 'evaluation-criteria.json')
gate = read(HERE / 'final-preflight.json')
final = read(HERE / 'final-assessment.json')
assert criteria_hash == gate['CriteriaSha256'] == final['frozen_criteria_sha256']
criteria = read(HERE / 'evaluation-criteria.json')
assert sha(ROOT / 'config/m3_urban_ego_endpoint_pi_release.json') == criteria['candidate_config_sha256']
assert sha(ROOT / criteria['source_report']) == criteria['source_report_sha256']
receipt = read(HERE / 'runner-receipt.json')
assert receipt['runner_invoked'] == final['actual_runs'] == 1
assert receipt['exit_code'] == final['runner_exit'] == final['server_exit'] == 0
assert not receipt['watchdog_fired'] and final['ports_free']
assert read(RUN / 'result.json')['status'] == 'PASS_PENDING_SERVER_EXIT'
policy = 'release_positive_on_target'
rows = [json.loads(line) for line in (RUN / 'control.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(rows) == 1956 and all(row['controller_integral_policy'] == policy for row in rows)
for name in ('scenario.json', 'controller-policy.json', 'result.json'):
    assert read(RUN / name)['controller_integral_policy'] == policy, name

# Preserve exact observed values at the requested events, including caps/reasons.
# P/I/effort fields are separately labelled reconstructed, not direct telemetry.
series = read(HERE / 'candidate-speed-series.json')
events = {
    'first_normal_positive_throttle': next(x for x in series if x['mode'] == 'CRUISE' and x['throttle'] > 0),
    'first_sensor_at_least_20': next(x for x in series if x['sensor_kmh'] >= 20),
    'first_gt_at_least_20': next(x for x in series if x['gt_kmh'] >= 20),
    'first_gt_above_20': next(x for x in series if x['gt_kmh'] > 20),
    'whole_gt_peak': max(series, key=lambda x: x['gt_kmh']),
    'first_positive_integral_release': next(x for x in series if x['release']),
}
events['first_direct_throttle_to_brake'] = next(b for a, b in zip(series, series[1:]) if a['throttle'] > 0 and b['brake'] > 0)
first_exceed_index = next(i for i, x in enumerate(series) if x['gt_kmh'] > 20)
end_index = next(i for i in range(first_exceed_index + 1, len(series)) if series[i]['gt_kmh'] <= 20)
events['first_exceed_last_above'] = series[end_index - 1]
events['first_exceed_next_at_or_below'] = series[end_index]
save('speed-event-details.json', {
    'scope': 'Descriptive actual event extraction; does not replace frozen NOT_COMPARABLE result',
    'units': 'time/relative_s seconds; progress_m metres; speed fields km/h; caps m/s',
    'reconstructed_only': ['error_mps', 'p', 'i_before', 'i_used', 'i_after', 'i_term', 'effort', 'release', 'target_drop'],
    'observed_fields': ['frame', 'time', 'sensor_kmh', 'gt_kmh', 'target_kmh', 'progress_m', 'mode', 'caps', 'binding', 'policy', 'throttle', 'brake', 'steer', 'returned', 'cycle_completed'],
    'events': events,
    'settling': 'NOT_SETTLED in descriptive initial spatial segment; no invented stable interval',
    'complete_series': 'candidate-speed-series.json',
})

head = git('rev-parse', 'HEAD').strip()
status = git('status', '--porcelain=v1', '--untracked-files=all')
staged = git('diff', '--cached', '--name-only')
locks = [p.relative_to(ROOT).as_posix() for p in (ROOT / '.git').rglob('*.lock')]
added_status = sorted(set(status.splitlines()) - set(before['status'].splitlines()))
removed_status = sorted(set(before['status'].splitlines()) - set(status.splitlines()))
assert head == before['HEAD']
assert staged == before['staged'] == '' and locks == before['locks'] == []
assert added_status == ['?? docs/M3_URBAN_PI_INTEGRAL_RELEASE_ACTUAL_2026-10-10.md'], added_status
assert removed_status == [], removed_status

links = re.findall(r'!?\[[^\]]*\]\(([^)]+)\)', REPORT.read_text(encoding='utf-8'))
bad_links = []
for link in links:
    if '://' in link or link.startswith('#'):
        continue
    target = (REPORT.parent / link.split('#')[0]).resolve()
    if target != HERE / 'preservation-after.json' and not target.is_file():
        bad_links.append(link)
assert not bad_links, bad_links

counts = lambda s: {'modified': sum(line.startswith(' M ') for line in s.splitlines()),
                    'untracked': sum(line.startswith('?? ') for line in s.splitlines())}
summary = dict(
    status='PASS', checked_utc=datetime.now(timezone.utc).isoformat(),
    HEAD=head, remote_main='NOT_VERIFIED', existing_file_count=len(before['files']),
    unchanged_existing_files=len(before['files']) - len(changed), changed_existing_files=changed,
    missing_existing_files=missing, unexpected_existing_changes=[],
    prior_document_bytes_preserved=True, documentation_edits=doc_edits,
    source_config_test_script_count=len(source_now), source_changes=[],
    source_manifest_sha256=sha(HERE / 'source-manifest-before.json'),
    raw_file_count=len(raw_manifest), raw_total_bytes=sum((RUN / n).stat().st_size for n in raw_manifest),
    raw_files_unchanged=True, raw_result_status='PASS_PENDING_SERVER_EXIT',
    frozen_criteria_sha256=criteria_hash, all_control_rows_policy_verified=len(rows),
    status_before=before['status'], status_after=status, counts_before=counts(before['status']), counts_after=counts(status),
    added_git_status=added_status, removed_git_status=removed_status, staged=staged, locks=locks,
    report_sha256=sha(REPORT), report_links_checked=len(links), missing_report_links=bad_links,
    actual_invocations=1, retries=0, runner_exit=0, server_exit=0,
    audit_did_not_import_carla_or_start_simulation=True,
)
save('preservation-after.json', summary)
save('output-manifest.json', {p.relative_to(HERE).as_posix(): sha(p) for p in HERE.rglob('*') if p.is_file() and p.name != 'output-manifest.json'})
print(json.dumps({k: summary[k] for k in (
    'status', 'HEAD', 'existing_file_count', 'unchanged_existing_files', 'changed_existing_files',
    'unexpected_existing_changes', 'source_config_test_script_count', 'source_changes',
    'raw_file_count', 'raw_files_unchanged', 'all_control_rows_policy_verified',
    'counts_before', 'counts_after', 'staged', 'locks', 'report_links_checked')}, ensure_ascii=False, indent=2))

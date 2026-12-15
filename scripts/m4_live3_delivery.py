"""Per-run helper byte delivery and bounded preparation gate. No WSL/ROS launch.

Replaces the former ad-hoc read_text/write_text copy, not runtime authority.
The official PowerShell preflight still validates full approval/source scope.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
NAMES = ('hold_session.py', 'readback.ps1', 'import-only.bash',
         'import-only.py', 'invoke-admin.ps1', 'run-once.ps1')
PROFILE = 'phase_brake_only_live3_functional_v1'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_new(path, data):
    with Path(path).open('xb') as stream:
        stream.write(data)


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def validate_bash(data):
    if (not data or data.startswith(b'\xef\xbb\xbf') or b'\r' in data or
            b'\x00' in data or not data.endswith(b'\n')):
        raise ValueError('BASH_RAW_BYTES_INVALID')
    text = data.decode('utf-8', errors='strict')
    required = ('#!/bin/bash\n', 'set -eo pipefail\n', '[[ $# == 3 ]] || exit 64\n',
                '[[ -d "$1" && -f "$2" ]] || exit 64\n',
                '[[ -z "${BASH_ENV:-}" ]] || exit 64\n',
                'source /opt/ros/humble/setup.bash\n', 'cd -- "$1"\n',
                'exec "$interpreter" -u -B "$2" "$3"\n')
    if not text.startswith(required[0]) or any(text.count(t) != 1 for t in required):
        raise ValueError('BASH_REQUIRED_CONTENT_MISSING')
    if not text.endswith(required[-1]):
        raise ValueError('BASH_FINAL_EXEC_REQUIRED')


def deliver_helpers(template_dir, bash_source, destination, old_run, new_run, *, profile=PROFILE):
    """Simple copies are bytes; only three explicit generated files use UTF8/LF."""
    source, destination = Path(template_dir), Path(destination)
    if profile not in (PROFILE,'phase_brake_only_live3_functional_v2','remote_follow_limited_v1','conflict_stop_diagnostic_v1','moving_crossing_stop_v1'):
        raise ValueError('DELIVERY_PROFILE_INVALID')
    if not re.fullmatch(r'm4sr-live3-[0-9a-f]{32}', new_run) or new_run == old_run:
        raise ValueError('NEW_RUN_REQUIRED')
    old_approval, new_approval = old_run.replace('m4sr-', 'm4-'), new_run.replace('m4sr-', 'm4-')
    staged = []
    for name in NAMES:
        path = Path(bash_source) if name == 'import-only.bash' else source / name
        raw = path.read_bytes()
        if name == 'import-only.bash':
            validate_bash(raw)
        data, mode = raw, 'BYTE_COPY'
        if name in ('invoke-admin.ps1', 'run-once.ps1', 'import-only.py'):
            text = raw.decode('utf-8').replace('\r\n', '\n')
            if '\r' in text or '\x00' in text or text.startswith('\ufeff'):
                raise ValueError('GENERATED_TEMPLATE_INVALID')
            if name.endswith('.ps1'):
                if old_run not in text:
                    raise ValueError('TEMPLATE_RUN_BINDING_MISSING')
                text = text.replace(old_run, new_run).replace(old_approval, new_approval)
                if name=='run-once.ps1' and profile=='remote_follow_limited_v1':
                    marker="DrivingBudget=0;Mode='PHASE_BRAKE_ONLY'"
                    if text.count(marker)!=1:raise ValueError('DELIVERY_EXECUTION_SCOPE_MARKER')
                    text=text.replace(marker,"DrivingBudget=1;Mode='REMOTE_FOLLOW_LIMITED'")
                if name=='run-once.ps1' and profile in ('conflict_stop_diagnostic_v1','moving_crossing_stop_v1'):
                    marker="DrivingBudget=0;Mode='PHASE_BRAKE_ONLY'"
                    if text.count(marker)!=1:raise ValueError('DELIVERY_EXECUTION_SCOPE_MARKER')
                    text=text.replace(marker,"DrivingBudget=0;Mode='"+("MOVING_CROSSING_STOP" if profile=="moving_crossing_stop_v1" else "CONFLICT_STOP_DIAGNOSTIC")+"'")
            else:
                anchor = "try:\n    from autonomy.adapters.scenario_live3_process import environment\n"
                if text.count(anchor) != 1:
                    raise ValueError('IMPORT_PROBE_ANCHOR_MISSING')
                text = text.replace(anchor, "try:\n    from m4_live3_delivery import verify_delivery\n"
                                    "    out['delivery_readback']=verify_delivery(Path(__file__).parent)\n"
                                    "    from autonomy.adapters.scenario_live3_process import environment\n")
            data, mode = text.encode('utf-8'), 'UTF8_NO_BOM_LF_GENERATED'
        staged.append((name, path, raw, data, mode))
    # Validate everything before writing any output; never replace an old helper.
    if any((destination / n).exists() for n in (*NAMES, 'delivery-manifest.json')):
        raise ValueError('DELIVERY_DESTINATION_USED')
    manifest = {'run_id': new_run, 'generator': 'scripts/m4_live3_delivery.py',
                'generator_sha256': digest(Path(__file__).read_bytes()), 'files': []}
    for name, path, raw, data, mode in staged:
        target = destination / name
        write_new(target, data)
        if target.read_bytes() != data:
            raise ValueError('DELIVERY_WRITE_READBACK_MISMATCH')
        manifest['files'].append(dict(path=name, source=str(path),
            template_sha256=digest(raw), bytes=len(data), sha256=digest(data), mode=mode,
            generation_arguments={'old_run': old_run, 'new_run': new_run} if mode != 'BYTE_COPY' else {}))
    write_new(destination / 'delivery-manifest.json', json_bytes(manifest))
    return manifest


def write_preparation_metadata(folder, source_manifest):
    """New-folder metadata consumed by run-once/admin; never repair used runs."""
    folder = Path(folder)
    if any((folder/n).exists() for n in ('before.json','preflight-sources.json')):
        raise ValueError('PREPARATION_METADATA_ALREADY_EXISTS')
    write_new(folder/'preflight-sources.json',json_bytes(source_manifest))
    write_new(folder/'before.json',json_bytes({'files':{n:{'sha256':h} for n,h in source_manifest.items()}}))


def verify_preparation_metadata(folder, source_manifest):
    folder = Path(folder)
    if any(not (folder/n).is_file() or (folder/n).is_symlink()
           for n in ('before.json','preflight-sources.json')):
        raise ValueError('PREPARATION_METADATA_MISSING')
    if read_json(folder/'preflight-sources.json') != source_manifest:
        raise ValueError('PREFLIGHT_SOURCES_MISMATCH')
    files=read_json(folder/'before.json').get('files',{})
    if any(files.get(n,{}).get('sha256')!=h for n,h in source_manifest.items()):
        raise ValueError('PREPARATION_BEFORE_HASH_MISMATCH')


def verify_delivery(folder):
    """Windows before any WSL; same raw hashes again through /mnt/c in import probe."""
    folder = Path(folder)
    approval = read_json(folder / 'approval-pending-diagnostics.json')
    raw = (folder / 'delivery-manifest.json').read_bytes()
    if digest(raw) != approval.get('delivery_manifest_sha256'):
        raise ValueError('DELIVERY_MANIFEST_BINDING')
    manifest = json.loads(raw)
    run = approval.get('run_id', '')
    if (not re.fullmatch(r'm4sr-live3-[0-9a-f]{32}', run) or manifest['run_id'] != run or
            approval.get('session_id') != run or approval.get('approval_id') != run.replace('m4sr-', 'm4-') or
            approval.get('execution_authorized') is not True or approval.get('phase_brake_profile') not in (PROFILE,'phase_brake_only_live3_functional_v2','remote_follow_limited_v1','conflict_stop_diagnostic_v1','moving_crossing_stop_v1')):
        raise ValueError('DELIVERY_APPROVAL_BINDING')
    expected_generator = approval['source_manifest'].get('scripts/m4_live3_delivery.py')
    if manifest['generator_sha256'] != expected_generator or digest(Path(__file__).read_bytes()) != expected_generator:
        raise ValueError('DELIVERY_GENERATOR_CHANGED')
    verify_preparation_metadata(folder,approval['source_manifest'])
    entries = manifest['files']
    if len(entries) != len(NAMES) or {v['path'] for v in entries} != set(NAMES):
        raise ValueError('DELIVERY_FILE_SET')
    for v in entries:
        target = folder / v['path']
        if not target.is_file() or target.is_symlink():
            raise ValueError('DELIVERY_REGULAR_FILE_REQUIRED')
        data = target.read_bytes()
        if len(data) != v['bytes'] or digest(data) != v['sha256']:
            raise ValueError('DELIVERY_BYTES_CHANGED:' + v['path'])
        if v['mode'] == 'BYTE_COPY' and digest(data) != v['template_sha256']:
            raise ValueError('COPY_NOT_BYTE_IDENTICAL')
        if v['path'] == 'import-only.bash':
            validate_bash(data)
    return dict(status='PASS', run_id=run, files=len(entries), manifest_sha256=digest(raw),
                path=str(folder.resolve()), contexts=0, participant_creation=0)


def claim_preparation(folder):
    """No automatic retry. Each redelivery needs proved cause and clean prior exit."""
    folder = Path(folder)
    a = read_json(folder / 'approval-pending-diagnostics.json')
    spec = a['preparation_delivery']
    attempt = spec.get('attempt')
    cap, wsl_cap = spec.get('max_attempts'), spec.get('max_wsl_starts')
    if (any(type(v) is not int for v in (attempt, cap, wsl_cap)) or
            not 1 <= attempt <= cap <= 3 or not 1 <= wsl_cap <= 3):
        raise ValueError('DELIVERY_BUDGET_INVALID')
    if folder.name != f'prepare-attempt-{attempt:02d}':
        raise ValueError('DELIVERY_ATTEMPT_DIRECTORY')
    prior_causes = []
    for i in range(1, attempt):
        previous = folder.parent / f'prepare-attempt-{i:02d}'
        claim = read_json(previous / 'delivery-claimed.json')
        if claim['instruction_sha256'] != a['instruction_sha256'] or claim['run_id'] == a['run_id']:
            raise ValueError('RECOVERY_APPROVAL_REUSE_OR_DIFFERENT_INSTRUCTION')
        evidence = read_json(previous / 'delivery-recovery-evidence.json')
        if (evidence.get('cause') not in ('CONFIRMED_HELPER_BYTES', 'CONFIRMED_HELPER_ARGV_PATH') or
                evidence.get('source_fix_scope') != 'DELIVERY_ONLY' or
                evidence.get('focused_checks_pass') is not True or
                evidence.get('owned_prepare_children_remaining') != 0 or
                evidence.get('side_effects_known') is not True or
                evidence.get('source_uncertainty') is not False):
            raise ValueError('RECOVERY_NOT_PROVEN')
        zero_resources = ('uac_apply', 'carla_server', 'sr_runtime', 'ros_context',
                          'inference', 'vehicle_world_commands')
        counts = evidence.get('resource_counts', {})
        if any(type(counts.get(k)) is not int or counts[k] != 0 for k in zero_resources):
            raise ValueError('RECOVERY_RESOURCE_COUNTS_NOT_ZERO')
        if not isinstance(evidence.get('fingerprint'), str) or not evidence['fingerprint']:
            raise ValueError('RECOVERY_FINGERPRINT_MISSING')
        for artifact in evidence['proof_files']:
            proof_path = (previous / artifact['path']).resolve()
            if not proof_path.is_relative_to(previous.resolve()):
                raise ValueError('RECOVERY_PROOF_PATH')
            data = proof_path.read_bytes()
            if digest(data) != artifact['sha256']:
                raise ValueError('RECOVERY_PROOF_CHANGED')
        if not evidence['proof_files']:
            raise ValueError('RECOVERY_PROOF_MISSING')
        result = read_json(previous / 'network-result.json')
        if (result['ActualWrapperExitCode'] is not None or result['HolderExitCode'] != 0 or
                result['HolderHasExited'] is not True or result['FirewallUnchanged'] is not True or
                result['WerAppKeyPresent'] is not False or result['CarlaProcesses'] or result['CarlaConnections']):
            raise ValueError('RECOVERY_RESOURCES_NOT_CLOSED')
        for marker in ('actual-wrapper-invocation.json', 'execution-entered.json', 'uac-apply-consumed.json',
                       'approval.json', 'diagnostics-settings'):
            if (previous / marker).exists():
                raise ValueError('RECOVERY_FORBIDDEN_AFTER_RESOURCE_ENTRY')
        for role in ('peer', 'core'):
            invocation = previous / f'import-{role}-invocation.json'
            if invocation.exists() and read_json(previous / f'import-{role}-exit.json')['HasExited'] is not True:
                raise ValueError('PREPARATION_CHILD_NOT_CLOSED')
        prior_causes.append(evidence['fingerprint'])
    if len(set(prior_causes)) != len(prior_causes):
        raise ValueError('SAME_DELIVERY_FAILURE_RECURRED')
    proof = verify_delivery(folder)
    write_new(folder / 'delivery-claimed.json', json_bytes(dict(proof, attempt=attempt,
              instruction_sha256=a['instruction_sha256'], automatic_retry=False)))
    return proof


def write_uac_notification(folder, notice):
    """After the operator-facing notice only; never grants or repeats UAC.

    Use the exact existing preparation consumer schema, not ad-hoc dictionaries.
    A closed/entered run cannot be released again by this helper.
    """
    from datetime import datetime, timezone
    folder = Path(folder)
    for marker in ('network-result.json','actual-wrapper-invocation.json','execution-entered.json',
                   'uac-apply-consumed.json','holder-exit.json'):
        if (folder/marker).exists():raise ValueError('NOTIFICATION_RUN_CLOSED_OR_ENTERED')
    proof=verify_delivery(folder)
    # R73: notification can be parsed at its final path BEFORE WSL starts.
    # This records the operator notice, not readiness or administrator consent.
    # The production consumer separately requires actual readiness before UAC.
    approval=read_json(folder/'approval-pending-diagnostics.json')
    if not isinstance(notice,str) or not notice.strip():raise ValueError('NOTICE_REQUIRED')
    record=dict(schema='m4.live3.uac-notification.v1',run_id=proof['run_id'],
        approval_id=approval['approval_id'],
        approval_sha256=digest((folder/'approval-pending-diagnostics.json').read_bytes()),
        source_manifest_sha256=digest((folder/'preflight-sources.json').read_bytes()),
        delivery_manifest_sha256=digest((folder/'delivery-manifest.json').read_bytes()),
        record_directory=folder.resolve().as_posix(),utc=datetime.now(timezone.utc).isoformat(),notice=notice)
    write_new(folder/'uac-notification-delivered.json',json_bytes(record))
    if read_json(folder/'uac-notification-delivered.json')!=record:raise ValueError('NOTIFICATION_READBACK')
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--record-directory', required=True)
    parser.add_argument('--claim', action='store_true')
    parser.add_argument('--notify-uac', help='Exact notice already delivered to the user')
    args = parser.parse_args()
    if args.claim and args.notify_uac:parser.error('claim and notification are separate stages')
    result = (write_uac_notification(args.record_directory,args.notify_uac) if args.notify_uac else
              claim_preparation(args.record_directory) if args.claim else verify_delivery(args.record_directory))
    print(json.dumps(result, ensure_ascii=False))

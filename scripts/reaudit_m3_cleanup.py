"""Offline B3B4 cleanup re-audit. Never imports/connects to CARLA.

Read immutable inputs and create a separate result with exclusive creation.
Original FAIL remains FAIL; only the corrected interpretation is reported.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_cleanup_audit import historical_cleanup, HISTORICAL_ADAPTER_SHA256
from autonomy.adapters.m1_session_adapter import compare_snapshots


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def lines(path):return [json.loads(s) for s in path.read_text(encoding='utf-8-sig').splitlines() if s.strip()]


def verify_manifest(root, manifest):
    root=root.resolve();expected={};failures=[]
    for item in manifest:
        name=item['path'].replace('\\','/');path=(root/name).resolve()
        if not path.is_relative_to(root) or name in expected:
            raise ValueError('Unsafe/duplicate evidence path')
        expected[name]=item
        if not path.is_file() or path.stat().st_size!=item['bytes'] or sha(path)!=item['sha256']:
            failures.append(name)
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    return dict(passed=not failures and actual==set(expected),expected_count=len(expected),
                actual_count=len(actual),mismatches=failures,extra=sorted(actual-set(expected)),
                missing=sorted(set(expected)-actual))


def reaudit(root, manifest_path, source_path, server_path):
    manifest=read(manifest_path);preservation=verify_manifest(root,manifest)
    if not preservation['passed']:
        return dict(corrected_cleanup_reaudit='FAIL',corrected_infrastructure_verdict='FAIL',
                    reason='Immutable evidence mismatch; interpretation stopped',preservation=preservation)
    r=read(root/'result.json');post=read(root/'independent-post.json')
    pre=read(root/'preflight.json');server=read(server_path);source_hash=sha(source_path)
    audit=historical_cleanup(r,post,source_hash)
    detections=lines(root/'detections.jsonl');cycles=lines(root/'run/control-cycles.jsonl')
    detector=read(root/'detector-shutdown.json');front=read(root/'front/shutdown.json')
    run=read(root/'run/result.json');cleanup=r['cleanup'];counts=detector['counts']
    ready=[c for c in cycles if c['readiness']['state']=='READY']
    frames=[d['camera_frame'] for d in detections]
    try:restoration=compare_snapshots(pre,post)
    except (KeyError,ValueError,TypeError) as exc:restoration=dict(ok=False,error=str(exc))
    checks=dict(
        original_identity=r['run_id']=='m3b3b4-20260923-single-lead-01' and r['status']=='FAIL',
        original_failure_only_cleanup=[k for k,v in r['checks'].items() if v is not True]==['cleanup'],
        original_no_runtime_errors=r['errors']==[] and run['errors']==[] and r['run']==run,
        executed_source_verified=source_hash==HISTORICAL_ADAPTER_SHA256,
        cleanup=audit['cleanup_verdict']=='PASS',
        entry=r['entry']['passed'] is True,
        sensor_control=bool(ready) and all(c['control']['input_origin']=='SENSOR' and c['control']['applied'] is True for c in ready),
        no_invalid=all(c['readiness']['state'] in ('READY','INITIALIZING') for c in cycles),
        no_gt_fallback_or_stale=run['gt_fallback_count']==run['stale_reuse_count']==0,
        visible_positive_79=len(detections)==79 and all(d['gt']['visibility']=='VISIBLE' and d['positive_observed'] is True and d['candidates'] for d in detections),
        same_frame=frames==sorted(set(frames)) and all(d['camera_frame']==d['gt']['frame'] and d['camera_timestamp_s']==d['gt']['timestamp_s'] for d in detections),
        detector_counts=counts['processed']==counts['success_detected']==79 and counts['failure']==0 and counts['candidate_count']==sum(len(d['candidates']) for d in detections),
        detector_drain=detector['phase']=='DETECTOR_FINISHED' and detector['worker_alive'] is False and detector['failure'] is None and detector['pending_count']==0 and detector['active_frame'] is None,
        sensor_drain=front['errors']==[] and front['summary']['state']=='FINISHED' and front['summary']['failure'] is None and front['summary']['active_callbacks']==front['summary']['queued_packets']==0,
        raw_evidence=r['front']['passed'] is True and r['front']['raw_audit']['passed'] is True,
        collision=run['collisions']==cleanup['collisions']==[] and cleanup['collision_query_ok'] is True,
        intentional_stop=run['status']=='COMPLETED_WINDOW' and run['intentional_stop'] is True and all(run[k]['status']=='PASS' and run[k]['duration_s']>=1 for k in ('sensor_stop','gt_stop')),
        base_cleanup=all(cleanup.get(k) is True for k in ('carla_cleanup_ok','sensor_pipeline_finalization_ok','front_shutdown_ok','world_restoration_ok')) and cleanup['errors']==cleanup['detector_errors']==[],
        restoration=restoration['ok'] is True and r['restoration']['ok'] is True,
        post_baseline=post['map']=='Town02' and post['settings']['synchronous_mode'] is False and post['settings']['fixed_delta_seconds'] is None and post['settings']['no_rendering_mode'] is False,
        post_actor_zero=audit['all_dynamic_actors_absent'] is True,
        server_exit=server['State']=='EXIT_OBSERVED' and server['ExitCode']==0,
        observation_before_server_exit=datetime.fromisoformat(server['CreatedAt'].replace('Z','+00:00'))<datetime.fromisoformat(post['observed_at'])<datetime.fromisoformat(server['ObservedAt']),
        hashes_unchanged=preservation['passed'])
    preservation_after=verify_manifest(root,manifest)
    checks['hashes_unchanged_after']=preservation_after['passed']
    return dict(run_id=r['run_id'],reaudited_at=datetime.now(timezone.utc).isoformat(),
        original_overall_verdict=r['status'],original_cleanup_check='FAIL',
        original_lead_absent=cleanup['lead_absent'],original_runtime_state=run['status'],
        corrected_cleanup_reaudit='PASS' if checks['cleanup'] else 'FAIL',
        corrected_infrastructure_verdict='PASS' if all(checks.values()) else 'FAIL',
        checks=checks,cleanup_evidence=audit,preservation=preservation_after,
        positive_frames=len(detections),candidate_count=sum(len(d['candidates']) for d in detections),
        production_detector_accuracy='NOT_VERIFIED',new_live_cleanup_verification='NOT_RUN',
        actual_reruns=0,server_pid=server['ServerPid'],post_observed_at=post['observed_at'],
        sources={str(p):sha(p) for p in (manifest_path,source_path,server_path)},
        limitation='Lead and child destroy returns inferred from reviewed executed source/error log, not newly measured. Independent post enumerates exact IDs.')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('run','manifest','original-source','server','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if a.output.resolve().is_relative_to(a.run.resolve()):raise ValueError('Output must be outside immutable run')
    result=reaudit(a.run,a.manifest,a.original_source,a.server)
    with a.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    read(a.output)
    print(json.dumps({k:result[k] for k in ('corrected_cleanup_reaudit','corrected_infrastructure_verdict')}))
    return 0 if result['corrected_infrastructure_verdict']=='PASS' else 1


if __name__=='__main__':raise SystemExit(main())

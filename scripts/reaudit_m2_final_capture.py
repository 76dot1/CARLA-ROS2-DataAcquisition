"""Offline-only historical re-audit; original runtime/audit artifacts never written."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from autonomy.final_capture import reconstruct_historical_ledger, audit_final_capture
from autonomy.m2_closed_loop import evaluate_m2, localization_metrics
from autonomy.validation_semantics import compare_records
from analyze_m2_c1_semantics import measurement_paths
from run_m1_direct_recovery import check_evidence


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def lines(path):return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines()]
def changed_files(hashes):
    return [name for name,value in hashes.items()
            if not (ROOT/name.replace('\\','/')).is_file()
            or hashlib.sha256((ROOT/name.replace('\\','/')).read_bytes()).hexdigest()!=value]


def reaudit(run_dir, original_audit, preservation):
    protected=read(preservation)['protected']
    original=read(original_audit)
    # Require provenance for all input raw files AND the prior assessment.
    required=[original_audit,*[p for p in run_dir.rglob('*') if p.is_file()]]
    for path in required:
        if path.relative_to(ROOT).as_posix() not in protected:
            raise ValueError('Input missing from preservation manifest')
    changed=changed_files(protected)
    if changed:raise ValueError(f'Immutable evidence changed: {changed}')
    old_before=read(original_audit.parent/'before.json')['protected']
    historical={k:v for k,v in old_before.items() if k.replace('\\','/').startswith('results/')}
    if changed_files(historical):raise ValueError('Earlier run evidence changed')
    top=read(run_dir/'result.json');run=read(run_dir/'run/result.json')
    cycles=lines(run_dir/'run/control-cycles.jsonl'); samples=lines(run_dir/'run/samples.jsonl')
    shadow=lines(run_dir/'sensors/shadow.jsonl');collector=read(run_dir/'sensors/collector.json')
    metrics=read(run_dir/'localization-metrics.json')
    evaluation=evaluate_m2(samples)
    computed=localization_metrics(shadow,collector,top['cleanup'],top['restoration'],
        run['status']=='COMPLETED',profile='N1',seed=top['condition']['seed'])
    ledger=reconstruct_historical_ledger(run_dir/'run/frames',run['images'])
    last_frame=cycles[-1]['simulation_frame']
    final=audit_final_capture(run_dir/'run/frames',run['images'],ledger,
        last_frame=last_frame,require_final_frame=True)
    evidence=check_evidence(run_dir,run,True)
    checks=dict(original['checks'])
    if original['failed_checks']!=['final_drain_no_extra_bytes']:
        raise ValueError('Unexpected original failures; manual review required')
    del checks['final_drain_no_extra_bytes']
    # A prior live counter did NOT exist. Reconstruct commits from immutable
    # payloads and crosscheck inventory-directed stat and separate glob scan.
    final_frame_bytes=sum(e['bytes'] for e in ledger['entries'] if e['frame']==last_frame)
    checks.update(
        final_capture_consistent=final['status']=='PASS',
        final_budget=final['budget_pass'],
        final_frame_included=final['termination_frame_included'],
        cycle_to_final_explained=run['capture_bytes']+final_frame_bytes==final['final_capture_bytes'],
        final_evidence_rechecked=evidence['image_bytes']==final['final_capture_bytes']
            and evidence['image_count']==final['final_capture_file_count'],
        original_runtime_pass=top['status']=='FIRST_RUN_PASS' and run['status']=='COMPLETED',
        evaluation_recomputed=evaluation['pass'] and not compare_records(top['evaluation'],evaluation,
            numeric_paths=measurement_paths(evaluation)),
        localization_recomputed=not compare_records(metrics,computed,numeric_paths=measurement_paths(metrics)),
        original_hashes_unchanged=not changed_files(protected),
        previous_run_hashes_unchanged=not changed_files(historical))
    return dict(original_runtime_status=top['status'],original_auxiliary_audit=original['status'],
        corrected_semantics_reaudit='PASS' if all(checks.values()) else 'FAIL',
        run_id=run_dir.name,checks=checks,failed_checks=[k for k,v in checks.items() if not v],
        preserved_files=len(protected),historical_evidence_files=len(historical),
        counter_origin='OFFLINE_RECONSTRUCTED_COMPLETED_IMAGE_COMMITS_NOT_LIVE_MEASUREMENT',
        historical_live_final_counter='NOT_RECORDED',
        counter_limit='Replay validates immutable PNG payload lengths; independent inventory stat/glob totals are integrity crosschecks, not independent acquisition-time measurements.',
        capture_bytes_at_last_cycle=run['capture_bytes'],final_drain_reconstructed_bytes=final_frame_bytes,
        final_capture=final,capture_ledger_reconstructed=ledger,
        original_audit_sha256=hashlib.sha256(original_audit.read_bytes()).hexdigest(),
        inherited_checks='Original non-byte checks are retained only after raw logs and original assessment hashes match. Numeric evaluation and evidence are recomputed above.',
        actual_carla_runs=0)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--original-audit',type=Path,required=True)
    p.add_argument('--preservation',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    # Refuse overwrite before any work. Output must live outside the raw run.
    output=a.output.resolve(); run=a.run.resolve()
    if output.exists() or run in output.parents:raise ValueError('Separate NEW output required')
    try:r=reaudit(run,a.original_audit.resolve(),a.preservation.resolve())
    except Exception as exc:
        r=dict(corrected_semantics_reaudit='FAIL',error_type=type(exc).__name__,error=str(exc),actual_carla_runs=0)
    with output.open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2,allow_nan=False)
    assert read(output)==r
    print(json.dumps({k:v for k,v in r.items() if k!='capture_ledger_reconstructed'},ensure_ascii=False,indent=2))
    return 0 if r['corrected_semantics_reaudit']=='PASS' else 1


if __name__=='__main__':raise SystemExit(main())

from pathlib import Path
import json,hashlib,collections
C=Path('results/m3/m3combined-20260930-red-moving-lead-diagnostic-02-checks');R=C.parent/'m3combined-20260930-red-moving-lead-diagnostic-02'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
r=read(R/'result.json');rows=[json.loads(x) for x in (R/'control.jsonl').read_text().splitlines()];ds=read(C/'bundle-analysis.json');d=read(R/'lead-loss/00011696.json');prev=read(R/'lead-loss/00011694.json');leads=read(R/'sensor-lead-observations.json')
span=lambda xs:[min(xs),max(xs)] if xs else None
raw=d['detector']['detection']['raw_detections'];extra=[]
for idx in [0,11,69,30]:
 q=raw[idx];b=q['bbox_xyxy_px'];pts=[p for p in d['association']['points'] if p['pixel_uv'] and b[0]<=p['pixel_uv'][0]<=b[2] and b[1]<=p['pixel_uv'][1]<=b[3]]
 extra.append(dict(index=idx,**q,geometric_points=len(pts),point_depth_range=span([p['raw']['depth_m'] for p in pts]),velocity_range=span([p['raw']['velocity_mps'] for p in pts]),analysis_only=True))
m=read(C/'source-manifest.json');changed=[p for p,h in m.items() if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h]
checks=[]
for x in ds['receipts']:
 receipt=next(z['receipt'] for z in r['lead_loss_evidence']['saved'] if z['frame']==x['frame']);assert receipt['sha256']==x['sha256'] and receipt['bytes_written']==x['bytes'];checks.append(x)
old=read(Path('results/m3/red-lead-loss-diagnostics-20260930/original-record-hashes.json'))
unchanged=all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in old.items())
a=dict(run_id=R.name,actual_runs=1,status='FAIL',layer='CRITICAL_LEAD_OBSERVATION_LOSS',diagnostic_collection='COMPLETE_4_SOURCES',
 primary='4 association candidates: 3 NO_RADAR; candidate30 support4<6; gap/route NOT_EVALUATED',
 upstream_evidence='Full-body-looking raw boxes labeled bench; vehicle truck raw69 confidence0.087856 filtered by0.10; remaining car30 covers upper body. Why detector output changed remains unresolved.',
 failure=r['last_cycle_boundary'],green_to_abort_s=r['last_cycle_boundary']['time']-r['phase_edges'][0]['consume_time'],
 completed_cycles=r['completed_control_cycles'],attempts=r['command_call_attempts'],returns=r['command_call_returns'],modes=dict(collections.Counter(x['control_mode'] for x in rows)),
 lead_age_range=span([x['lead_age_s'] for x in rows if x['lead_age_s'] is not None]),signal_age_range=span([x['source_age_s'] for x in rows if x['source_age_s'] is not None]),
 gap_range=span([x['evaluator_only']['longitudinal_gt_gap_m'] for x in rows]),ego_speed_range=span([x['evaluator_only']['ego_gt_speed_mps'] for x in rows]),lead_speed_range=span([x['evaluator_only']['lead_route_longitudinal_mps'] for x in rows]),ego_margin_range=span([x['ego_line_margin_m'] for x in rows]),
 failed_detector_timing={k:v for k,v in d['detector'].items() if k!='detection'},failed_assembly=leads[-1]['timing'],
 ready_to_assembly_ms=1000*(leads[-1]['timing']['assembly_start_monotonic_s']-d['detector']['produced_monotonic_s']),assembly_ms=1000*(leads[-1]['timing']['assembled_monotonic_s']-leads[-1]['timing']['assembly_start_monotonic_s']),
 raw_bbox_diagnostics=extra,bundles=checks,callback_counts=r['callbacks'],selection_counts=dict(collections.Counter(x['observation']['exists'] for x in leads)),
 cleanup=r['cleanup'],restoration=r['restoration'],post=read(R/'post.json'),server=read(C.parent/(R.name+'-server')/'server-observation.json'),close=read(C/'server-close.json'),
 source_files=len(m),source_changes=changed,original33_records_unchanged=unchanged,total_run_bytes=sum(p.stat().st_size for p in R.rglob('*') if p.is_file()),
 red_function='NOT_EXERCISED; no normal approach/control',next_candidate='Evaluate detector input resolution 384->512 only on saved frames after approval; do not lower support/confidence or add hold. Possible latency/memory/false-positive regression; no implementation or new inference this turn.')
(C/'assessment.json').write_text(json.dumps(a,indent=2,ensure_ascii=False),encoding='utf8')
print(json.dumps({k:a[k] for k in ['green_to_abort_s','completed_cycles','modes','gap_range','ego_speed_range','lead_speed_range','ego_margin_range','ready_to_assembly_ms','assembly_ms','raw_bbox_diagnostics','source_changes','original33_records_unchanged','total_run_bytes']},indent=2))

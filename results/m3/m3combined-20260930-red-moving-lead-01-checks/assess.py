import json,hashlib,collections
from pathlib import Path
C=Path(__file__).parent;R=C.parent/'m3combined-20260930-red-moving-lead-01'
def read(p):return json.loads(p.read_text())
def lines(p):return [json.loads(x) for x in p.read_text().splitlines()]
r=read(R/'result.json');rows=lines(R/'control.jsonl');leads=read(R/'sensor-lead-observations.json')
signal=lines(R/'signal-frames.jsonl');initial=read(R/'lead-initial.json')
last=rows[-1];failed=r['last_cycle_boundary'];f=failed['frame']
def span(seq):
 seq=list(seq)
 return [min(seq),max(seq)] if seq else None
gt=lambda key:[x['evaluator_only'][key] for x in rows]
manifest=read(C/'source-manifest.json')
changed=[p for p,h in manifest.items() if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h]
close=read(C/'server-close.json');server=read(C.parent/'m3combined-20260930-red-moving-lead-01-server/server-observation.json')
timeline=[]
for row in rows[-6:]:
 timeline.append(dict(frame=row['frame'],time=row['time'],phase=row['phase'],signal=row['signal']['state'],
  signal_frame=row['signal']['stamp']['frame'],signal_age=row['source_age_s'],lead_frame=row['lead']['stamp']['frame'],
  lead_age=row['lead_age_s'],lead_exists=row['lead']['exists'],gap=row['lead']['gap_m'],gt_gap=row['evaluator_only']['longitudinal_gt_gap_m'],
  lead_speed=row['evaluator_only']['lead_route_longitudinal_mps'],lead_front=row['evaluator_only']['lead_body_audit']['front_m'],
  ego_gt_speed=row['evaluator_only']['ego_gt_speed_mps'],command_returned=row['command_call']['returned']))
a=dict(run_id=R.name,verdict='FAIL',failure_layer='CRITICAL_LEAD_OBSERVATION_LOSS',actual_runs=1,
 direct_cause='fresh valid sensor result indicated no selected lead; require_observed_lead aborted before normal RED approach',
 selector_loss_subcause='NOT_CONFIRMED: persisted lead records omit candidate rejection diagnostics; no new inference/replay',
 failed_boundary=failed,phase_edges=r['phase_edges'],lead_commands=r['lead_commands'],
 green_to_abort_s=failed['time']-r['phase_edges'][0]['consume_time'],green_to_red_s='NOT_EXERCISED',
 observation_span_to_abort_s=failed['time']-rows[0]['time'],last_completed_frame=last['frame'],
 command_attempts=r['command_call_attempts'],command_returns=r['command_call_returns'],completed_cycles=len(rows),
 modes=dict(collections.Counter(x['control_mode'] for x in rows)),
 lead_displacement_through_last_completed_m=last['evaluator_only']['lead_body_audit']['front_m']-initial['lead_body_audit']['front_m'],
 lead_speed_range_mps=span(gt('lead_route_longitudinal_mps')),ego_gt_speed_range_mps=span(gt('ego_gt_speed_mps')),
 gap_range_m=span(gt('longitudinal_gt_gap_m')),ego_line_margin_range_m=span(x['ego_line_margin_m'] for x in rows),
 min_lead_body_road_s=min(x['evaluator_only']['lead_body_audit']['min_s'] for x in rows),
 min_lead_lane_margin_m=min(x['evaluator_only']['lead_body_audit']['min_lane_margin_m'] for x in rows),
 last_lead_front_m=last['evaluator_only']['lead_body_audit']['front_m'],
 signal_age_range_s=span(x['source_age_s'] for x in rows if x['source_age_s'] is not None),
 lead_age_range_s=span(x['lead_age_s'] for x in rows if x['lead_age_s'] is not None),
 independent_deceleration='NOT_EXERCISED',normal_red_stop='NOT_EXERCISED',planned_brake_phase='NOT_EXERCISED',
 final_post_brake_speed='NOT_RECORDED; last completed pre-abort ego GT speed 0 is STARTUP hold only',
 lead_source_observations=len(leads),lead_exists_counts=dict(collections.Counter(str(x['observation']['exists']) for x in leads)),
 last_lead_observations=leads[-3:],failure_signal=[x for x in signal if x['frame'] in (f-2,f-1,f)],
 timeline=timeline,cleanup_ok=r['cleanup']['ok'],restoration=r['restoration'],post_actors=read(R/'post.json')['actors'],
 server_exit=server['ExitCode'],ports=close['ports'],forced_termination=close['forced_termination'],
 source_changed_since_frozen=changed,raw_bytes=sum(p.stat().st_size for p in R.rglob('*') if p.is_file()),
 callbacks=r['callbacks'],detector_counts=read(R/'detector-shutdown.json')['counts'],
 first_image=r['first_image'],first_image_integrity=r['first_integrity']['passed'],events=r['events'],
 limitations=['No RGB/candidate raw of failed frame: selected evidence only; association-events empty because captured event frame not processed by detector. No synthetic overlay created.',
 'detector-shutdown actual_shadow NOT_RUN is inherited scheduler metadata; actual 318 processed results and callbacks recorded separately.'])
(C/'assessment.json').write_text(json.dumps(a,indent=2,ensure_ascii=False))
print(json.dumps({k:v for k,v in a.items() if k not in ('last_lead_observations','failure_signal','timeline')},indent=2))
print('cleanup keys',r['cleanup'].keys())
print('last lead records',json.dumps(leads[-2:],indent=2))

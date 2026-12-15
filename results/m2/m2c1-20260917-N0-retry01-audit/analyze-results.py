import hashlib,json,math,sys
from pathlib import Path
sys.path.insert(0,'src')
from autonomy.m2_closed_loop import localization_metrics
from autonomy.evaluation import evaluate
from autonomy.capture_evidence import validate_png
p=Path('results/m2/m2c1-20260917-N0-retry01');audit=Path('results/m2/m2c1-20260917-N0-retry01-audit')
read=lambda path:json.loads(path.read_text(encoding='utf-8-sig'))
lines=lambda path:[json.loads(l) for l in path.read_text(encoding='utf-8').splitlines()]
top=read(p/'result.json');run=read(p/'run/result.json');metric=read(p/'localization-metrics.json');after=read(p/'after.json')
rows=lines(p/'sensors/shadow.jsonl');cycles=lines(p/'run/control-cycles.jsonl');samples=lines(p/'run/samples.jsonl');collector=read(p/'sensors/collector.json')
recomputed=localization_metrics(rows,collector,top['cleanup'],top['restoration'],True)
driving=evaluate(samples,20/3.6,0)
assert metric==recomputed and driving==top['evaluation']
ready=[r for r in rows if r['localization']['status']=='READY']
assert len(ready)==425 and len(cycles)==len(rows)==426
assert all(r['control']==c['control'] for r,c in zip(rows,cycles))
assert all(r['control']['input_origin']=='SENSOR' and r['control']['input_ego']==r['localization']['ego'] for r in ready)
assert all(r['control']['command']['throttle']==0 and r['control']['command']['brake']==1 for r in rows if r['localization']['status']!='READY')
last=rows[-1]['control']['route'];last_frame=rows[-1]['simulation_frame']
assert all(r['control']['route']['stopped'] for r in rows[-20:])
hold=[]
for sample in reversed(samples):
 if sample['speed_mps']<=.2 and sample['endpoint_distance_m']<=1 and abs(sample['remaining_m'])<=1:hold.append(sample)
 else:break
hold_span=hold[0]['simulation_seconds']-hold[-1]['simulation_seconds']
inventory=run['images'];images=list((p/'run/frames').glob('*.png'))
assert {f.name for f in images}=={i['file'] for i in inventory} and len(images)==len(inventory)==len({i['file'] for i in inventory})
for f in images:validate_png(f)
size=sum(f.stat().st_size for f in images)
assert size==top['evidence']['image_bytes']==run['capture_bytes'] and size<=200*1024**2
late=[i for i in inventory if i['frame']>last_frame]
assert not late
manifest=read(Path('results/m2/m2c1-recovery-20260917-01/preservation-before.json'))
assert len(manifest)==472 and all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h.lower() for f,h in manifest.items())
pre=read(audit/'pre-run.json')
assert all(hashlib.sha256(Path(f).read_bytes()).hexdigest()==h for f,h in pre['code_hashes'].items())
assert top['status']=='FIRST_RUN_PASS' and not top['errors'] and run['status']=='COMPLETED' and run['sensor_finish']
assert top['cleanup']['ok'] and top['restoration']['ok'] and not any(after['actors'].values())
assert not run['collisions'] and metric['invalid_count']==0 and not run['supervisor_intervention']
artifacts={str(f.relative_to(p)):dict(bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in p.rglob('*') if f.is_file()}
report=dict(run_id=p.name,status='RETRY_PASS',failure_kind=None,errors=[],raw_status=top['status'],raw_status_note='Unchanged entrypoint uses FIRST_RUN_PASS; assessment names this approved retry RETRY_PASS. Raw result is not overwritten.',
 actual_attempts=1,process_exit=read(audit/'process-result.json')['ExitCode'],condition=top['condition'],
 sensor_state=dict(states=metric['states'],invalid_count=metric['invalid_count'],ready_ratio=metric['ready_ratio'],initialization_from_arming_s=top['initialization_from_arming_s'],initialization_from_first_sample_s=metric['initialization_s'],gt_fallback_count=0,gt_supervisor_intervention=False,provenance_ok=top['control_provenance_ok']),
 localization=metric,driving={**driving,'collision_count':0,'gt_stop_sample_count':len(hold),'gt_stop_observed_span_s':hold_span,'sensor_stop_ticks':run['sensor_stop_ticks'],'sensor_stop_cycle_duration_s':run['sensor_stop_ticks']*.05},
 termination=dict(**last,cycle_count=len(rows),zero_based_step=rows[-1]['step'],frame=last_frame,sensor_finish=run['sensor_finish']),
 evidence=dict(**top['evidence'],inventory_count=len(inventory),inventory_matches=True,invalid_png_count=0,budget_bytes=200*1024**2,images_after_termination_frame=len(late),
  loop_capture_after_termination=0,loop_capture_basis='COMPLETED break at 20 stopped cycles; last logged frame equals max image frame; no further drive cycle',
  final_queue_drain_calls=1,final_queue_drain_added_bytes=size-run['capture_bytes'],
  caveat='save_images is called once after cleanup to drain already queued images; this is not an additional sensor tick or capture run. Raw call-count telemetry was not added.'),
 cleanup=top['cleanup'],restoration=top['restoration'],after=after,
 raw_artifacts={name:str(p/name) for name in ('result.json','run/result.json','run/control-cycles.jsonl','run/samples.jsonl','run/frames','sensors/raw-sensors.jsonl','sensors/shadow.jsonl','sensors/collector.json','sensors/sensor-settings.json','localization-metrics.json','before.json','after.json')},
 original_472_hashes_preserved=True,code_config_tests_unchanged=True,repeated_validation='NOT_RUN',
 project_status='M2-C1 N0 retry PASS; repeated sensor closed-loop validation NOT_RUN')
assert report['driving']['gt_stop_observed_span_s']>=.95 and report['driving']['sensor_stop_cycle_duration_s']>=1
(p/'retry-assessment.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
(audit/'raw-artifact-manifest.json').write_text(json.dumps(artifacts,ensure_ascii=False,indent=2),encoding='utf-8')
assert read(p/'retry-assessment.json')==report
print(json.dumps({k:report[k] for k in ('status','sensor_state','driving','termination','evidence')},ensure_ascii=False,indent=2))

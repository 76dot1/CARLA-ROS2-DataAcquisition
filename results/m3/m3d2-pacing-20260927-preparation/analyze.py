import json,hashlib,statistics
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[3]
b=ROOT/'results/m3/m3d2-20260927-stopped-lead-04';out=Path(__file__).parent
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
d=read(b/'result.json');rows=[json.loads(x) for x in (b/'run/evaluation.jsonl').read_text(encoding='utf-8').splitlines()]
ticks=read(b/'front/shutdown.json')['ticks'];start=d['run']['shadow_start'];end=d['run']['shadow_end']
def percentile(a,p):
 a=sorted(a);i=(len(a)-1)*p;lo=int(i);return a[lo]+(a[min(lo+1,len(a)-1)]-a[lo])*(i-lo)
def stats(a):
 return dict(count=len(a),min=min(a),mean=statistics.mean(a),p50=percentile(a,.5),p95=percentile(a,.95),max=max(a)) if a else None
def tick_stats(ts):
 intervals=[(y['exact_tick_timing']['request_monotonic_ns']-x['exact_tick_timing']['request_monotonic_ns']) for x,y in zip(ts,ts[1:])]
 sim=ts[-1]['clock']['timestamp_s']-ts[0]['clock']['timestamp_s'];wall=(ts[-1]['exact_tick_timing']['request_monotonic_ns']-ts[0]['exact_tick_timing']['request_monotonic_ns'])/1e9
 return dict(interval_ms=stats([x/1e6 for x in intervals]),intervals_below_50ms=sum(x<50000000 for x in intervals),simulation_elapsed_s=sim,wall_elapsed_s=wall,real_time_factor=sim/wall)
active=[r for r in rows if r['phase']=='OBSERVATION'];valid=[r for r in active if (r.get('follow') or {}).get('observation_status')=='VALID_LEAD']
def first_stop(who,limit):
 for r in active:
  if r['clock']['timestamp_s']-start['timestamp_s']>=7 and r['lead_evaluation'][who+'_gt_speed_mps']<=limit:
   return dict(frame=r['clock']['frame'],window_s=r['clock']['timestamp_s']-start['timestamp_s'],speed=r['lead_evaluation'][who+'_gt_speed_mps'],behavior=r['follow']['behavior'])
ages=[r['follow']['observation_age_s'] for r in valid]
allfollow=[r for r in rows if r.get('follow')]
counts=Counter(r['follow']['behavior'] for r in active if r.get('follow'))
normal=[r for r in valid if r['clock']['timestamp_s']-start['timestamp_s']>=7]
summary=dict(run_id=d['run_id'],actual_attempts=1,checkpoint='ff78f541a2cfcb7ff6667d6c142ff18998d08127',runtime=d['run']['status'],runtime_checks=d['checks'],all_ticks=tick_stats(ticks),control_ticks=tick_stats([r for r in rows]),observation_ticks=tick_stats([t for t in ticks if start['frame']<=t['frame']<=end['frame']]),initial_gap=d['lead_initial']['bumper_gap_m'],observation_s=d['run']['observation_duration_s'],behavior_counts=dict(counts),processed=d['sensor_lead']['frames'],max_age_s=max(ages),five_tick_count=sum(r['clock']['frame']-r['follow']['observation']['stamp']['frame']==5 for r in valid),six_or_more_tick_count=sum(r['clock']['frame']-r['follow']['observation']['stamp']['frame']>=6 for r in valid),freshness_invalid=sum(r['follow']['observation_status']=='INVALID' for r in allfollow),lead_le_point2=first_stop('lead',.2),lead_zero=first_stop('lead',0),ego_le_point2=first_stop('ego',.2),ego_zero=first_stop('ego',0),estimated_gap=stats([r['follow']['observation']['gap_m'] for r in valid]),gt_gap=stats([r['lead_evaluation']['longitudinal_gt_gap_m'] for r in rows]),final_gt_gap=rows[-1]['lead_evaluation']['longitudinal_gt_gap_m'],target_speed=stats([r['follow']['target']['speed_mps'] for r in valid]),ego_speed=stats([r['lead_evaluation']['ego_gt_speed_mps'] for r in active]),lead_speed=stats([r['lead_evaluation']['lead_gt_speed_mps'] for r in active]),normal_response_hold=d['run']['stopped_lead_response'],finalization_hold=dict(sensor=d['run']['sensor_stop'],gt=d['run']['gt_stop']),collision=len(d['run']['collisions']),gt_fallback=d['run']['gt_fallback_count'],raw=d['front']['raw_audit'],server_exit=read(ROOT/'results/m3/m3d2-20260927-stopped-lead-04-server/server-observation.json')['ExitCode'])
summary['decel_response']=[dict(frame=r['clock']['frame'],window_s=r['clock']['timestamp_s']-start['timestamp_s'],target=r['follow']['target']['speed_mps'],ego=r['lead_evaluation']['ego_gt_speed_mps'],lead=r['lead_evaluation']['lead_gt_speed_mps']) for r in (normal[0],normal[-1])]
# Post-stall examples: exact request intervals, no cycle-start proxies.
obs=[t for t in ticks if start['frame']<=t['frame']<=end['frame']]
i=max(range(1,len(obs)),key=lambda i:obs[i]['exact_tick_timing']['previous_request_interval_ns'])
summary['largest_observation_stall_and_following']=[dict(frame=t['frame'],interval_ms=t['exact_tick_timing']['previous_request_interval_ns']/1e6,request_ns=t['request_monotonic_ns'],simulation_s=t['clock']['timestamp_s']) for t in obs[max(0,i-1):i+5]]
summary['timing_ms']={key:stats(vals) for key,vals in {
 'assembly':[1000*(r['follow']['timing']['assembled_monotonic_s']-r['follow']['timing']['assembly_start_monotonic_s']) for r in valid if r['follow'].get('timing')],
 'ready_to_control':[1000*(r['follow']['timing']['control_consumed_monotonic_s']-r['follow']['timing']['detector_produced_monotonic_s']) for r in valid if r['follow'].get('timing')]
}.items()}
summary['verdict']='PASS' if all(d['checks'].values()) and summary['server_exit']==0 and summary['all_ticks']['intervals_below_50ms']==0 else 'FAIL'
protected=read(out/'protected-before.json');summary['historical_hashes']=dict(count=len(protected),mismatches=[f for f,h in protected.items() if hashlib.sha256((ROOT/f).read_bytes()).hexdigest()!=h])
source=read(out/'source-before.json');summary['source_changed_during_run']=[f for f,h in source.items() if hashlib.sha256((ROOT/f).read_bytes()).hexdigest()!=h]
(out/'final-assessment.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
(out/'run-manifest.json').write_text(json.dumps({str(f.relative_to(ROOT)):hashlib.sha256(f.read_bytes()).hexdigest() for f in b.rglob('*') if f.is_file()},indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in summary.items() if k not in ('runtime_checks','normal_response_hold','finalization_hold')},indent=2))

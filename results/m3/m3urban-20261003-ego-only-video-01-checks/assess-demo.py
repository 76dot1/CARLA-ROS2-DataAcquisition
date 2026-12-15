import json,math,statistics,collections,sys
from pathlib import Path
sys.path.insert(0,'src')
from autonomy.m3_urban_ego import route_from,project_static
from autonomy.types import Point
base=Path('results/m3/m3urban-20261003-ego-only-video-01');out=Path(str(base)+'-checks')
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
lines=lambda p:[json.loads(l) for l in p.read_text(encoding='utf-8-sig').splitlines()]
r=read(base/'result.json');rows=lines(base/'control.jsonl');signals=lines(base/'signal-frames.jsonl');doc=read(Path('config/m3_urban_town02_candidate.json'));route=route_from(doc)
lo,hi=doc['analysis']['junction_route_s'];stats=lambda a:dict(n=len(a),min=min(a) if a else None,mean=statistics.mean(a) if a else None,max=max(a) if a else None)
bidx=next(i for i,x in enumerate(rows) if x['signal_id']=='461');boundary=rows[max(0,bidx-4):bidx+5]
(out/'b-activation-cycles.json').write_text(json.dumps(boundary,indent=2))
firstb=next(x for x in signals if x['signal_id']=='461');validb=next(x for x in signals if x['signal_id']=='461' and x['observation']['stamp']['valid'])
pre=[x for x in rows[:bidx] if x['observation_target']=='461'];assert all(not x['signal']['relevant'] and x['caps'].get('signal') is None and x['green_count']==0 for x in pre)
def hold(ident):
 groups=[];group=[]
 for x in rows:
  okay=x['mode']=='STOP_SIGNAL' and x['signal_id']==ident and x['raw_rgb_color']=='red' and x['sensor_speed_mps']<=.2 and x['evaluation_only']['ego']['speed_mps']<=.2
  if okay:group.append(x)
  elif group:groups.append(group);group=[]
 if group:groups.append(group)
 if not groups:return None
 g=max(groups,key=len)
 return dict(first_frame=g[0]['frame'],last_frame=g[-1]['frame'],duration_s=g[-1]['time']-g[0]['time'],samples=len(g),min_observed_stop_margin_m=min(x['signal']['stop_line_distance_m'] for x in g))
def speed(a):return dict(sensor_kmh=stats([x['sensor_speed_mps']*3.6 for x in a]),gt_kmh=stats([x['evaluation_only']['ego']['speed_mps']*3.6 for x in a]))
turn=[x for x in rows if lo<=x['progress_m']<=hi];exitrow=next(x for x in rows if x['progress_m']>hi)
yaw0=rows[0]['evaluation_only']['ego']['yaw_rad'];yawlast=rows[-1]['evaluation_only']['ego']['yaw_rad'];angle=math.degrees(math.atan2(math.sin(yawlast-yaw0),math.cos(yawlast-yaw0)))
ticks=read(base/'tick-requests.json');interval=[x['previous_request_interval_ns']/1e6 for x in ticks if x.get('previous_request_interval_ns') is not None]
firstcons=rows[bidx];bsource=firstcons['signal']['stamp']['frame'];cached=next(x for x in signals if x['signal_id']=='461' and x['frame']==bsource)
assert cached['produced_monotonic']<=cached['cache_inserted_monotonic']<=firstcons['control_consume_monotonic']
body=read(base/'body-supervision.json');post=read(base/'post.json');shutdown=read(base/'front/shutdown.json');server=read(Path(str(base)+'-server/server-observation.json'))
m=dict(run_id=base.name,verdict='DEMO FUNCTIONAL PASS — VIDEO_CAPTURE_REPRODUCTION',actual_count=1,checkpoint='4613276a88ec9794520aaa08860a603aaa9d2f43',original_result_status=r['status'],server_exit=server['ExitCode'],modes=dict(collections.Counter(x['mode'] for x in rows)),command_attempts=r['command_attempts'],command_returns=r['command_returns'],completed=r['completed_cycles'],frames=[rows[0]['frame'],rows[-1]['frame']],requested_kmh=20,all_speed=speed(rows),straight_speed=speed([x for x in rows if x['progress_m']<lo and x['mode']!='STARTUP']),straight_cruise=speed([x for x in rows if x['progress_m']<lo and x['mode']=='CRUISE']),turn_speed=speed(turn),turn_entry_frame=turn[0]['frame'],turn_entry_sensor_kmh=turn[0]['sensor_speed_mps']*3.6,turn_exit_frame=exitrow['frame'],turn_exit_sensor_kmh=exitrow['sensor_speed_mps']*3.6,final_yaw_change_deg=angle,A_hold=hold('467'),B_hold=hold('461'),A_retire=next(x['frame'] for x in rows if x['retired_signals']==1),B_first_preobservation=firstb,B_first_valid_preobservation=validb,B_precontrol_cycles=len(pre),B_activation=firstcons,B_consumed_signal_record=cached,B_produced_to_consume_ms=(firstcons['control_consume_monotonic']-cached['produced_monotonic'])*1000,B_cache_to_consume_ms=(firstcons['control_consume_monotonic']-cached['cache_inserted_monotonic'])*1000,all_age=stats([x['signal_age_s'] for x in rows if x['signal_age_s'] is not None]),signal_counts=dict(collections.Counter(x['signal_id']+':'+x['observation']['state']+':'+str(x['observation']['stamp']['valid']) for x in signals)),min_body_margin_m=min(x['margin_m'] for x in body),max_abs_gt_lateral_m=max(abs(project_static(route,Point(**x['evaluation_only']['ego']['position'])).lateral) for x in rows),collision=len(r['cleanup']['collisions']),invalid_control=sum(not x['signal']['stamp']['valid'] for x in rows),abort=sum(x['mode']=='ABORT' for x in rows),endpoint='NOT_EXERCISED_B_RED_STOP_COMPLETED',final_progress_m=rows[-1]['progress_m'],final_endpoint_remaining_m=rows[-1]['remaining_m'],final_sensor_speed_mps=rows[-1]['sensor_speed_mps'],final_gt_speed_mps=rows[-1]['evaluation_only']['ego']['speed_mps'],normal_sim_wall_ratio=r['normal_sim_wall_ratio'],elapsed_sim_s=r['elapsed_sim_s'],wall_s=r['wall_s'],tick_interval_ms=stats(interval),tick_under50ms=sum(x<50 for x in interval),callbacks=r['callbacks'],collector=shutdown['summary']['counts'],post_counts={k:len(v) for k,v in post['actors'].items()},cleanup=r['cleanup'],restoration=r['restoration'],binding=[{k:b[k] for k in ('identity','actor_id','group_ids','activate_s','stop_s')} for b in r['binding']['bindings']],first_image=r['first_image'])
assert r['trial_complete'] and r['b_acquired'] and not m['abort'] and not m['collision'] and server['ExitCode']==0

import hashlib
close=read(out/'server-close.json'); client=read(out/'client-exit.json')
manifest=read(out/'source-manifest.json')
changed=[name for name,h in manifest.items() if not Path(name).exists() or hashlib.sha256(Path(name).read_bytes()).hexdigest()!=h]
a_hold=m['A_hold']; b_hold=m['B_hold']
restart=next((x for x in rows if a_hold and x['frame']>a_hold['last_frame'] and x['signal_id']=='467' and x['raw_rgb_color']=='green' and x['green_count']>=2 and x['sensor_speed_mps']>.2 and x['cycle_completed']),None)
sequence=bool(a_hold and a_hold['duration_s']>=1 and restart and exitrow and b_hold and b_hold['duration_s']>=1 and r['b_red_stop']=='OBSERVED_NORMAL_STOP_SIGNAL')
assert not changed and client['exit_code']==0 and close['exited'] and not close['ports'] and r['cleanup']['ok'] and r['restoration']['ok'] and all(v==0 for v in m['post_counts'].values())
m.update(purpose='DEMO / VIDEO_CAPTURE_REPRODUCTION',official_validation='UNCHANGED: m3urban-20261002-ego-only-02',sequence='REPRODUCED' if sequence else 'NOT_REPRODUCED',A_green_restart_frame=restart['frame'] if restart else None,unknown_B_cycles=sum(x['signal_id']=='461' and x['raw_rgb_color']=='unknown' for x in rows),source_hashes_checked=len(manifest),source_changed=changed,runner_exit=client['exit_code'],ports_released=not close['ports'],WM_CLOSE_count=close['close_messages'],forced_termination=close['forced_termination'],window_visible=read(out/'window-visible.json')['visible'],OBS_recording_file='NOT_VERIFIED',screen_fps='NOT_MEASURED',retry=0,model_inference=0,tuning=0)
with (out/'assessment.json').open('x',encoding='utf-8') as f:json.dump(m,f,ensure_ascii=False,indent=2)
print(json.dumps({k:m[k] for k in ['run_id','verdict','sequence','A_hold','A_green_restart_frame','final_yaw_change_deg','B_hold','B_precontrol_cycles','unknown_B_cycles','frames','completed','modes','all_speed','all_age','min_body_margin_m','collision','invalid_control','abort','normal_sim_wall_ratio','post_counts','source_hashes_checked','source_changed','server_exit','runner_exit','ports_released']},ensure_ascii=False,indent=2))
print('B_ACTIVATION',json.dumps({k:firstcons.get(k) for k in ['frame','time','signal_id','cache_actor_id','signal_age_s','raw_rgb_color','produced_monotonic','cache_inserted_monotonic','control_consume_monotonic']}|{'source':firstcons['signal']['stamp']},indent=2))

import json,sys,math,statistics,collections
from pathlib import Path
sys.path.insert(0,'src')
from autonomy.m3_urban_ego import route_from,project_static
from autonomy.types import Point
base=Path('results/m3/m3urban-20261002-ego-only-01'); out=Path(str(base)+'-checks')
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
rows=[json.loads(l) for l in (base/'control.jsonl').read_text().splitlines()]
sig=[json.loads(l) for l in (base/'signal-frames.jsonl').read_text().splitlines()]
doc=read(Path('config/m3_urban_town02_candidate.json')); route=route_from(doc)
lo,hi=doc['analysis']['junction_route_s']
stat=lambda a:dict(n=len(a),min=min(a) if a else None,mean=statistics.mean(a) if a else None,max=max(a) if a else None)
def event(r):return {k:r[k] for k in ('frame','time','mode','signal_id','raw_rgb_color','green_count','retired_signals','progress_m','front_s','remaining_m','signal_age_s','sensor_speed_mps','binding')}
def speeds(rs):return dict(sensor_kmh=stat([r['sensor_speed_mps']*3.6 for r in rs]),gt_kmh=stat([r['evaluation_only']['ego']['speed_mps']*3.6 for r in rs]))
straight=[r for r in rows if r['mode']!='STARTUP' and r['progress_m']<lo];turn=[r for r in rows if lo<=r['progress_m']<=hi]
ticks=read(base/'tick-requests.json'); indexed={t['frame']:t for t in ticks if 'frame'in t}
normal=rows[4:];wall=(indexed[normal[-1]['frame']]['return_monotonic_ns']-indexed[normal[0]['frame']]['return_monotonic_ns'])/1e9
retire=next(r for r in rows if r['retired_signals']==1)
trans=[]
for i,r in enumerate(rows):
 if i==0 or (r['mode'],r['signal_id'],r['raw_rgb_color'])!=(rows[i-1]['mode'],rows[i-1]['signal_id'],rows[i-1]['raw_rgb_color']):trans.append(event(r))
lat=[project_static(route,Point(**r['evaluation_only']['ego']['position'])).lateral for r in rows]
intervals=[t['previous_request_interval_ns']/1e6 for t in ticks if t.get('previous_request_interval_ns') is not None]
a_stops=[r for r in rows if r['mode']=='STOP_SIGNAL' and r['signal_id']=='467' and r['sensor_speed_mps']<=.2 and r['evaluation_only']['ego']['speed_mps']<=.2]
yaw=math.degrees(math.atan2(math.sin(rows[-1]['evaluation_only']['ego']['yaw_rad']-rows[0]['evaluation_only']['ego']['yaw_rad']),math.cos(rows[-1]['evaluation_only']['ego']['yaw_rad']-rows[0]['evaluation_only']['ego']['yaw_rad'])))
m=dict(status='FAIL',actual_count=1,source_head='0d5dee73e12009b3255bcfd6e84f3e332c3d849d',frames=[rows[0]['frame'],rows[-1]['frame']],modes=dict(collections.Counter(r['mode'] for r in rows)),straight_including_signal_stop=speeds(straight),cruise_mode=speeds([r for r in straight if r['mode']=='CRUISE']),turn=speeds(turn),junction_s=[lo,hi],turn_entry=event(turn[0]),turn_exit='NOT_REACHED_BY_EGO_ORIGIN',yaw_change_deg=yaw,maximum_abs_gt_origin_lateral_m=max(map(abs,lat)),min_body_margin_m=min(r['evaluation_only']['whole_body_margin_m'] for r in rows),A_retire=event(retire),A_stop_samples=len(a_stops),A_stop_duration_s=(a_stops[-1]['time']-a_stops[0]['time']) if a_stops else 0,A_min_stop_distance_m=min(r['signal']['stop_line_distance_m'] for r in a_stops) if a_stops else None,source_age=stat([r['signal_age_s'] for r in rows if r['signal_age_s'] is not None]),signal_frames=dict(collections.Counter((r['signal_id']+':'+r['observation']['state']) for r in sig)),last_signals=sig[-3:],last_normal=event(rows[-2]),last_cycle=event(rows[-1]),transitions=trans,tick_interval_ms=stat(intervals),tick_interval_under50ms=sum(v<50 for v in intervals),normal_elapsed_sim_s=normal[-1]['time']-normal[0]['time'],normal_tick_wall_s=wall,normal_tick_sim_wall_ratio=(normal[-1]['time']-normal[0]['time'])/wall,screen_fps='NOT_MEASURED',command= {k:stat([r['command'][k] for r in rows]) for k in ('steer','throttle','brake')},post_actor_counts={k:len(v) for k,v in read(base/'post.json')['actors'].items()},server_exit=read(Path(str(base)+'-server/server-observation.json'))['ExitCode'],source_control_signal_invalid=sum(not r['signal']['stamp']['valid'] for r in rows))
with (out/'assessment.json').open('x',encoding='utf-8') as f:json.dump(m,f,indent=2,allow_nan=False)
print(json.dumps({k:v for k,v in m.items() if k not in ('transitions','last_signals','command')},indent=2))
print('TRANSITIONS',json.dumps(trans));print('LAST SIGNALS',json.dumps(sig[-3:]))

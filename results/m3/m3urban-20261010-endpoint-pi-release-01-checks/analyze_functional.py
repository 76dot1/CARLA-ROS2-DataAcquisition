"""Read saved actual evidence only; never connect to CARLA or alter originals."""
from pathlib import Path
from collections import Counter
import hashlib
import json
import math
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
RUN=HERE.with_name('m3urban-20261010-endpoint-pi-release-01')
SERVER=HERE.with_name('m3urban-20261010-endpoint-pi-release-01-server')
def read(path):return json.loads(path.read_text('utf-8-sig'))
def lines(path):return [json.loads(s) for s in path.read_text('utf-8').splitlines()]
def write(name,data):
    if (HERE/name).exists():
        assert read(HERE/name)==data, 'Existing derived evidence differs: '+name
        return
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(data,f,indent=2,ensure_ascii=False,allow_nan=False)
r=read(RUN/'result.json');rows=lines(RUN/'control.jsonl')
ticks={x['frame']:x for x in lines(RUN/'signal-ticks.jsonl')}
observations={(x['signal_id'],x['frame']):x for x in lines(RUN/'signal-frames.jsonl')}
bodies=read(RUN/'body-supervision.json');plan=read(RUN/'scenario.json')
doc=read(ROOT/plan['route_file'])
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_urban_ego import route_from,project_static
from autonomy.types import Point
route=route_from(doc)
def brief(x):
    if x is None:return None
    p=x['pose_stamp'] or {}
    return dict(frame=x['frame'],time_s=x['time'],elapsed_from_first_control_s=x['time']-rows[0]['time'],
        mode=x['mode'],signal_id=x['signal_id'],source_signal_id=x['source_signal_id'],raw_color=x['raw_rgb_color'],
        source_frame=p.get('frame'),source_timestamp_s=p.get('timestamp_s'),source_age_s=x['signal_age_s'],
        signal=x['signal'],green_count=x['green_count'],retired_signals=x['retired_signals'],
        progress_m=x['progress_m'],front_s=x['front_s'],remaining_m=x['remaining_m'],
        sensor_ego=ticks[x['frame']]['ego'],gt_ego=x['evaluation_only']['ego'],
        caps=x['caps'],target=x['target'],command=x['command'],endpoint=x.get('endpoint_evaluation'))
def first(pred):return next((x for x in rows if pred(x)),None)
def intervals(pred):
    groups=[];current=[]
    for x in rows:
        if pred(x):current.append(x)
        elif current:groups.append(current);current=[]
    if current:groups.append(current)
    return [dict(first=brief(g[0]),last=brief(g[-1]),samples=len(g),duration_s=g[-1]['time']-g[0]['time']) for g in groups]
events={}
for ident,label in [('467','A'),('461','B')]:
    events[label]=dict(
        red_holds=intervals(lambda x:x['signal_id']==ident and x['mode']=='STOP_SIGNAL' and x['raw_rgb_color']=='red' and 'signal' in x['binding'] and 'endpoint' not in x['binding'] and x['sensor_speed_mps']<=.2 and x['evaluation_only']['ego']['speed_mps']<=.2),
        first_green1=brief(first(lambda x:x['signal_id']==ident and x['raw_rgb_color']=='green' and x['green_count']==1)),
        first_green2=brief(first(lambda x:x['signal_id']==ident and x['raw_rgb_color']=='green' and x['green_count']==2)),
        first_relevant=brief(first(lambda x:x['signal_id']==ident)),
        retire=brief(first(lambda x:x['retired_signals']==(1 if label=='A' else 2))))
    holds=events[label]['red_holds']
    after=holds[-1]['last']['frame'] if holds else -1
    events[label]['restart_after_red']=brief(first(lambda x:x['frame']>after and x['signal_id']==ident and x['raw_rgb_color']=='green' and x['green_count']>=2 and x['command']['throttle']>0))
turn=[x for x in rows if doc['analysis']['junction_route_s'][0]<=x['progress_m']<=doc['analysis']['junction_route_s'][1]]
events['turn']=dict(first=brief(turn[0]) if turn else None,last=brief(turn[-1]) if turn else None,sensor_min_kmh=min((x['sensor_speed_mps']*3.6 for x in turn),default=None))
events['endpoint']=dict(first_cap=brief(first(lambda x:x['mode']=='ENDPOINT')),
    first_zero_target=brief(first(lambda x:x.get('endpoint_evaluation',{}).get('normal_endpoint_stop'))),
    hold_start=brief(first(lambda x:x['time']==r.get('endpoint_evaluation',{}).get('hold',{}).get('first_timestamp'))),last=brief(rows[-1]))
events['safety_stops']=[brief(x) for x in rows if x['mode']=='SAFETY_STOP']
write('events-analysis.json',events)
join_errors=[]
for x in rows:
    if x['frame'] not in ticks:join_errors.append(['MISSING_EGO',x['frame']]);continue
    ego=ticks[x['frame']]['ego']
    if ego['stamp']['frame']!=x['frame'] or ego['stamp']['timestamp_s']!=x['time'] or ego['speed_mps']!=x['sensor_speed_mps']:join_errors.append(['EGO_MISMATCH',x['frame']])
    if x['pose_stamp']:
        key=(x['source_signal_id'],x['pose_stamp']['frame']);o=observations.get(key)
        if not o or o['time']!=x['pose_stamp']['timestamp_s'] or o['observation']['state']!=x['raw_rgb_color']:join_errors.append(['SIGNAL_SOURCE_MISMATCH',x['frame'],key])
crossings=[]
front=max(v[0] for v in r['environment']['front_shadow']['bounding_box_corners'])
for i,b in enumerate(r['binding']['bindings']):
    for j,x in enumerate(rows):
        gt=x['evaluation_only']['ego'];p=gt['position'];yaw=gt['yaw_rad']
        s=project_static(route,Point(p['x_m']+front*math.cos(yaw),p['y_m']+front*math.sin(yaw))).s
        if s>b['stop_s']:
            prev=rows[j-1] if j else x
            ok=(x['source_signal_id']==b['identity'] and x['raw_rgb_color']=='green' and x['signal_age_s']<=.25 and prev['green_count']>=2)
            crossings.append(dict(signal=b['identity'],gt_front_s=s,stop_s=b['stop_s'],fresh_green2_evidence=ok,control=brief(x),previous_green_count=prev['green_count']));break
write('crossings-analysis.json',crossings)
sensor_max=max(rows,key=lambda x:x['sensor_speed_mps']);gt_max=max(rows,key=lambda x:x['evaluation_only']['ego']['speed_mps'])
unknown=Counter(x['signal_id'] for x in rows if x['signal']['relevant'] and x['raw_rgb_color']=='unknown')
invalid=sum(not x['signal']['stamp']['valid'] and x['mode']!='STARTUP' for x in rows)
unsafe=[x['frame'] for x in rows if x['mode'] in ('SAFETY_STOP','ABORT') and (x['command']['throttle']!=0 or x['command']['brake']<=0)]
env_after=read(HERE/'environment-after.json');server=read(SERVER/'server-observation.json');receipt=read(HERE/'runner-receipt.json')
source=read(HERE/'source-manifest-before.json');after={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in source}
write('source-manifest-after.json',after)
changes=[k for k in source if source[k]!=after[k]]
summary=dict(run_id=r['run_id'],raw_status=r['status'],actual_count=receipt['runner_invoked'],termination_reason=r['termination_reason'],
    endpoint=r['endpoint_evaluation'],final_sensor=ticks[rows[-1]['frame']]['ego'],final_gt=rows[-1]['evaluation_only']['ego'],
    mode_counts=dict(Counter(x['mode'] for x in rows)),control_invalid=invalid,control_abort=sum(bool(x['abort']) for x in rows),
    relevant_raw_unknown=dict(unknown),safety_stop_causes=dict(Counter(tuple(x['target']['reasons']) for x in rows if x['mode']=='SAFETY_STOP')),
    collisions=len(r['cleanup']['collisions']),fresh_green2_crossings=all(x['fresh_green2_evidence'] for x in crossings) and len(crossings)==2,
    red_violations_observed=sum(not x['fresh_green2_evidence'] for x in crossings),red_violation_scope='Stored RGB source and independent GT-front boundary; dynamic GT signal color was not queried',
    unsafe_continuation_command_frames=unsafe,unsafe_fault_scope='No injected critical fault; existing safe commands checked on observed safety stops',
    maximum_sensor_kmh=sensor_max['sensor_speed_mps']*3.6,maximum_sensor=brief(sensor_max),maximum_gt_kmh=gt_max['evaluation_only']['ego']['speed_mps']*3.6,maximum_gt=brief(gt_max),
    whole_body_min_m=min(x['margin_m'] for x in bodies),body_check_count=len(bodies),negative_body_checks=sum(x['margin_m']<0 for x in bodies),
    yaw_change_deg=math.degrees(math.remainder(rows[-1]['evaluation_only']['ego']['yaw_rad']-rows[0]['evaluation_only']['ego']['yaw_rad'],2*math.pi)),
    command_attempts=r['command_attempts'],command_returns=r['command_returns'],completed_cycles=r['completed_cycles'],
    elapsed_sim_s=r['elapsed_sim_s'],runner_wall_s=r['wall_s'],normal_sim_wall_ratio=r['normal_sim_wall_ratio'],screen_fps=r['screen_fps'],
    runner_exit=receipt['exit_code'],server_exit=server['ExitCode'],ports_free=not env_after['Ports'],carla_process_absent=not env_after['CarlaProcesses'],
    cleanup_ok=r['cleanup']['ok'],restoration_ok=r['restoration']['ok'],errors=r['errors'],secondary_errors=r['secondary_errors'],worker_error=r['worker_error'],
    join_errors=join_errors,source_files=len(source),source_changes=changes,evidence_bytes=sum(p.stat().st_size for p in RUN.rglob('*') if p.is_file()),
    raw_result_sha256=hashlib.sha256((RUN/'result.json').read_bytes()).hexdigest(),scope='Single Town02 ego-only endpoint actual; not M3 completion or speed target verification')
summary['safety_stop_causes']={','.join(k):v for k,v in summary['safety_stop_causes'].items()}
summary['status']='PASS' if (r['status']=='PASS_PENDING_SERVER_EXIT' and summary['runner_exit']==summary['server_exit']==0 and summary['ports_free'] and summary['cleanup_ok'] and summary['restoration_ok'] and summary['fresh_green2_crossings'] and not invalid and not unsafe and not join_errors and not changes and all(any(h['duration_s']>=1 for h in events[label]['red_holds']) for label in ['A','B'])) else 'FAIL_REVIEW_REQUIRED'
write('assessment.json',summary)
print(json.dumps({k:v for k,v in summary.items() if k not in ('maximum_sensor','maximum_gt','final_sensor','final_gt')},indent=2,ensure_ascii=False))

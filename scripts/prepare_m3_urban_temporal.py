import json,math,sys
from pathlib import Path
sys.path.insert(0,'src')
from autonomy.route import Route
from autonomy.types import Point
p=json.loads(Path('config/m3_urban_split_candidate.json').read_text());d=json.loads(Path(p['route_file']).read_text());r=Route([Point(v['x_m'],v['y_m'],v['z_m']) for v in d['route']])
def pose(s):
 q=r.at(s);a=r.at(s-.05);b=r.at(s+.05)
 return dict(x_m=q.x_m,y_m=q.y_m,z_m=q.z_m,yaw_rad=math.atan2(b.y_m-a.y_m,b.x_m-a.x_m))
old=p['setups'][1];setup=dict(name='temporal',ego=old['ego'],route_s=old['route_s'],lead=pose(72),nominal_lead_start_s=72)
p.update(scope='STATIONARY_EGO_MOVING_NPC_COLLECTION',setups=[setup],lead_path=[pose(72+i*.5) for i in range(29)],startup_ticks=30,observation_ticks=400,
 budget_bytes=2*1024**3,selected_offsets=list(range(31,431,2)),images_per_camera=201,
 phases=dict(initial_hold_s=2,motion_max_s=12,final_hold_min_s=6),npc_request_mps=1.,npc_max_mps=2.,brake_at_s=84.,corridor_half_width_m=1.85,
 tracker_policy=dict(position_gate_m=.6,max_path_speed_mps=2.,heading_gate_deg=20.,prediction_hold_s=.30,velocity_estimation=False))
Path('config/m3_urban_temporal_candidate.json').write_text(json.dumps(p,indent=2),encoding='utf-8')
print('config generated')

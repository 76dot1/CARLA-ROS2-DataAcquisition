"""Offline descriptive comparison. Adds no pass thresholds or live control."""
import csv
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.shadow_metrics import distribution

audit=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def lines(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines()]
def describe(values):
    return dict(**distribution(values),stddev_population=statistics.pstdev(values) if values else None)
def command_stats(rows,field):
    v=[r['control']['command'][field] for r in rows]
    dv=[abs(b-a) for a,b in zip(v,v[1:])]
    return dict(values=describe(v),absolute_cycle_change=describe(dv))

ids=['m2c1-20260917-N0-retry02','m2c2-20260917-N0-R2','m2c2-20260917-N0-R3','m2c4-20260917-N1-normal-01']
records=[]
for run_id in ids:
    folder=ROOT/'results/m2'/run_id
    rows=lines(folder/'sensors/shadow.jsonl');samples=lines(folder/'run/samples.jsonl')
    ready=[r for r in rows if r['localization']['status']=='READY']
    cruise_frames={s['frame'] for s in samples if s['elapsed_s']>=5 and abs(s['target_speed_mps']-20/3.6)<1e-6}
    cruise=[r for r in ready if r['simulation_frame'] in cruise_frames]
    near_stop=[r for r in ready if r['gt']['speed_mps']<=.001]
    endpoint_stop=[r for r in near_stop if r['control']['route']['progress_m']>85]
    sensorspeed=lambda data:[r['localization']['ego']['speed_mps'] for r in data]
    signed=[r['control']['command']['throttle']-r['control']['command']['brake'] for r in cruise]
    record=dict(run_id=run_id,ready_count=len(ready),cruise_count=len(cruise),
        throttle=command_stats(cruise,'throttle'),brake=command_stats(cruise,'brake'),
        cruise_accel_brake_sign_reversals=sum(a*b<0 for a,b in zip(signed,signed[1:])),
        gt_near_stationary_sensor_speed=describe(sensorspeed(near_stop)),
        endpoint_near_stationary_sensor_speed=describe(sensorspeed(endpoint_stop)),
        near_stationary_definition='Independent GT speed <=0.001m/s; descriptive subset only, not a completion threshold',
        cruise_definition='Same GT sample mask as existing evaluator: elapsed>=5s, target=20/3.6 within1e-6; commands aligned by same simulation frame',
        comparison_scope='One N1 viability run vs three N0 runs; descriptive, not population significance or a new Gate')
    records.append(record)
    if run_id.startswith('m2c4'):
        by_frame={s['frame']:s for s in samples}
        with (audit/'n1-control-timeline.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f);w.writerow(['frame','elapsed_s','sensor_speed_mps','gt_speed_mps','sensor_x_m','sensor_y_m','gt_x_m','gt_y_m','gt_lateral_m','throttle','brake','steer'])
            for r in ready:
                s=by_frame[r['simulation_frame']];e=r['localization']['ego'];g=r['gt'];c=r['control']['command']
                w.writerow([r['simulation_frame'],s['elapsed_s'],e['speed_mps'],g['speed_mps'],e['position']['x_m'],e['position']['y_m'],g['position']['x_m'],g['position']['y_m'],s['cross_track_m'],c['throttle'],c['brake'],c['steer']])
out=dict(records=records)
(audit/'control-comparison.json').write_text(json.dumps(out,indent=2,allow_nan=False),encoding='utf-8')
print(json.dumps(out,indent=2))

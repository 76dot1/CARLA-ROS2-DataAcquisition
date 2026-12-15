"""Offline descriptive analysis only. No CARLA import, filters, or raw writes."""
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).parent
RUN = ROOT / 'results/m3/m3b2b-20260922-front-empty-geometry-03'
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'src'))
from autonomy.sensor_coordinates import MapGeoReference

def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))

def lines(p):
    return [json.loads(s) for s in p.read_text(encoding='utf-8-sig').splitlines()]

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def write(name, value):
    with (OUT/name).open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')

def table(name, records):
    with (OUT/name).open('x', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)

def stats(v):
    v = sorted(v)
    if not v:
        return {'count': 0}
    def q(p):
        x = p*(len(v)-1); i = math.floor(x)
        return v[i] + (v[min(i+1,len(v)-1)]-v[i])*(x-i)
    return dict(count=len(v), min=min(v), mean=statistics.fmean(v),
                p5=q(.05), p50=q(.5), p95=q(.95), max=max(v), max_abs=max(map(abs,v)))

raw_manifest = read(ROOT/'results/m3/m3b2b-geometry-rerun-20260922-audit/run-manifest.json')
def raw_mismatch():
    return [v['path'] for v in raw_manifest if sha(RUN/v['path']).lower()!=v['sha256'].lower()]
assert not raw_mismatch()
untracked = subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'], cwd=ROOT).decode().split('\0')
write('preservation-before.json',dict(unrelated={p:sha(ROOT/p) for p in untracked if p} | {
    'docs/DAILY_PROGRESS_2026-09-15.md':sha(ROOT/'docs/DAILY_PROGRESS_2026-09-15.md')},
    source={str(p.relative_to(ROOT)):sha(p) for base in ['src','scripts','tests','config'] for p in (ROOT/base).rglob('*')
            if p.is_file() and '__pycache__' not in str(p)}))
packets = [p for p in lines(RUN/'front/packets.jsonl') if p['kind']=='radar']
assert len(packets)==457
assert all(b['stamp']['frame']==a['stamp']['frame']+1 for a,b in zip(packets,packets[1:]))
ticks = {t['frame']:t for t in read(RUN/'front/shutdown.json')['ticks']}
shadow = {p['simulation_frame']:p for p in lines(RUN/'sensors/shadow.jsonl')}
raw_sensors = lines(RUN/'sensors/raw-sensors.jsonl')
gnss = {p['sensor_frame']:p for p in raw_sensors if p['kind']=='gnss'}
geo = MapGeoReference(**read(RUN/'sensors/sensor-settings.json')['georeference'])
packet_rows=[]
for i,p in enumerate(packets,1):
    frame=p['stamp']['frame']; s=shadow.get(frame)
    packet_rows.append(dict(packet_index_1based=i,frame=frame,timestamp_s=p['stamp']['timestamp_s'],
        phase=ticks[frame]['phase'],**stats([d['velocity_mps'] for d in p['detections']]),
        gt_speed_mps=s['gt']['speed_mps'] if s and s.get('gt') else None,
        sensor_speed_mps=s['localization']['ego']['speed_mps'] if s and s['localization']['ego'] else None))
table('packet-velocity.csv',packet_rows)
groups={}
for name,ps in [('first',packets[:1]),('packets_2_to_5',packets[1:5]),('first_20',packets[:20]),
                ('packets_2_to_20',packets[1:20]),('packets_21_to_457',packets[20:]),
                ('packets_2_to_457',packets[1:]),('static_after_first',packets[1:30])]:
    groups[name]=dict(packets=len(ps),**stats([d['velocity_mps'] for p in ps for d in p['detections']]))
# 100 m/s is ONLY the previous report's descriptive tag, never validation/filtering.
tagged=[]
for i,p in enumerate(packets,1):
    for j,d in enumerate(p['detections']):
        if abs(d['velocity_mps'])>100:
            tagged.append(dict(packet_index_1based=i,detection_index_0based=j,
                frame=p['stamp']['frame'],timestamp_s=p['stamp']['timestamp_s'],**d))
table('startup-detections.csv',tagged)
static_gnss=[]
for p in packets[:30]:
    g=gnss[p['stamp']['frame']]; pos=geo.to_project(g['latitude'],g['longitude'],g['altitude'])
    static_gnss.append(dict(frame=g['sensor_frame'],timestamp_s=g['sensor_timestamp_s'],**vars(pos)))
table('static-gnss-position.csv',static_gnss)
xy_speeds=[math.hypot(b['x_m']-a['x_m'],b['y_m']-a['y_m'])/(b['timestamp_s']-a['timestamp_s'])
           for a,b in zip(static_gnss,static_gnss[1:])]
sign_records=[]
for p in packets:
    frame=p['stamp']['frame']; s=shadow.get(frame)
    if not s or not s.get('gt'):continue
    speed=s['gt']['speed_mps']
    for j,d in enumerate(p['detections']):
        factor=math.cos(d['altitude_rad'])*math.cos(d['azimuth_rad'])
        predicted=-speed*factor
        sign_records.append(dict(frame=frame,detection_index=j,gt_speed_mps=speed,
            velocity_mps=d['velocity_mps'],static_straight_proxy_mps=predicted,
            residual_mps=d['velocity_mps']-predicted))
moving=[r for r in sign_records if r['gt_speed_mps']>0]
# >1 m/s avoids near-zero rounding, a descriptive subset, not acceptance gate.
nonzero=[r for r in sign_records if r['gt_speed_mps']>1]
sign={}
for name,rs in [('same_frame_gt_all',sign_records),('ego_gt_speed_positive',moving),('ego_gt_speed_gt_1_diagnostic_only',nonzero)]:
    sign[name]=dict(detections=len(rs),packets=len({r['frame'] for r in rs}),
        negative=sum(r['velocity_mps']<0 for r in rs),zero=sum(r['velocity_mps']==0 for r in rs),
        positive=sum(r['velocity_mps']>0 for r in rs),
        velocity=stats([r['velocity_mps'] for r in rs]),
        absolute_proxy_residual=stats([abs(r['residual_mps']) for r in rs]))
table('radial-sign-comparison.csv',sign_records)
summary=dict(run_id=RUN.name,checkpoint=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip(),
    analyzed_at_kst=datetime.now(timezone(timedelta(hours=9))).isoformat(),actual_runs_this_task=0,
    packets=len(packets),detections=sum(len(p['detections']) for p in packets),
    percentile_method='linear interpolation at p*(n-1), detection-weighted group statistics',groups=groups,
    first20=packet_rows[:20],first=packet_rows[0],last=packet_rows[-1],
    diagnostic_abs_gt_100=dict(threshold_not_a_gate=True,packets=len({d['frame'] for d in tagged}),detections=len(tagged)),
    first_to_second_dt_s=packet_rows[1]['timestamp_s']-packet_rows[0]['timestamp_s'],
    startup_phase=ticks[packets[0]['stamp']['frame']]['phase'],
    radar_measurement_transform='NOT_RECORDED',server_prev_location='NOT_RECORDED',
    first_packet_gt_speed='NOT_RECORDED',first_packet_provider_ego='NOT_CREATED',
    static_gnss_first=static_gnss[0],static_gnss_second=static_gnss[1],
    static_horizontal_gnss_difference_speed=stats(xy_speeds),
    first_logged_gt=dict(frame=min(shadow),gt=shadow[min(shadow)].get('gt')),
    sign=sign,sign_limit='No hit actor IDs / per-hit GT; static-scene hypothesis and scalar forward-speed proxy only',
    raw_hash_files=len(raw_manifest),raw_hash_mismatch=raw_mismatch())
write('summary.json',summary)
print(json.dumps({k:v for k,v in summary.items() if k not in ('first20',)},ensure_ascii=False,indent=2))
print('FIRST20')
for r in packet_rows[:20]:print(r)

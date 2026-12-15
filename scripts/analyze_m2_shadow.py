"""Offline only: phase-wise speed comparison and aligned evaluation CSV."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.shadow_metrics import error_metrics


def analyze(folder,output):
    output.mkdir(parents=True,exist_ok=False)
    inputs=[folder/'sensors/shadow.jsonl',folder/'gt_trial/run/samples.jsonl',folder/'speed-2d-3d.csv']
    rows=[json.loads(line) for line in inputs[0].read_text().splitlines()]
    drive={r['frame']:r for r in map(json.loads,inputs[1].read_text().splitlines())}
    with inputs[2].open() as stream:
        speeds=[{k:float(v) for k,v in row.items()} for row in csv.DictReader(stream)]
    aligned=[]
    for row in rows:
        ego=row['localization']['ego'];gt=row['gt'];frame=row['simulation_frame']
        item=dict(frame=frame,time_s=row['simulation_time_s'],elapsed_s=row['simulation_time_s']-rows[0]['simulation_time_s'],
                  state=row['localization']['status'],gt_x=gt['position']['x_m'],gt_y=gt['position']['y_m'],gt_z=gt['position']['z_m'],
                  gt_speed=gt['speed_mps'],gt_yaw=gt['yaw_rad'],sensor_x=None,sensor_y=None,sensor_z=None,
                  sensor_speed=None,sensor_yaw=None,horizontal_error_m=None,heading_error_rad=None)
        if ego:
            item.update(sensor_x=ego['position']['x_m'],sensor_y=ego['position']['y_m'],sensor_z=ego['position']['z_m'],
                        sensor_speed=ego['speed_mps'],sensor_yaw=ego['yaw_rad'],
                        horizontal_error_m=math.hypot(ego['position']['x_m']-item['gt_x'],ego['position']['y_m']-item['gt_y']),
                        heading_error_rad=(ego['yaw_rad']-item['gt_yaw']+math.pi)%(2*math.pi)-math.pi)
        aligned.append(item)
    with (output/'aligned-shadow.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(aligned[0]));writer.writeheader();writer.writerows(aligned)
    phases={
        'departure_first_5s':lambda r:r['time_s']-rows[0]['simulation_time_s']<=5,
        'endpoint_deceleration':lambda r:(int(r['frame']) in drive and drive[int(r['frame'])]['progress_m']>45
                                             and drive[int(r['frame'])]['target_speed_mps']<20/3.6),
    }
    report=dict(scope='Offline evaluation, no threshold/estimator changes',
        input_sha256={str(p.relative_to(ROOT)) if p.is_absolute() else str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
        gt_speed_definition='Existing M1 snapshot velocity magnitude in 3D; 2D comparison has this same reference',
        lag_definition='Sensor estimate at t versus GT at t-lag; search -3..3 frames, 50ms resolution, same central index set. Not proof of zero sub-frame delay.',
        phases={})
    for phase,selected in phases.items():
        valid=[j for j,r in enumerate(speeds) if selected(r)]
        central=[j for j in valid if 3<=j<len(speeds)-3]
        report['phases'][phase]={}
        for dim in ('2d','3d'):
            field='speed_'+dim
            candidates=[dict(lag_frames=k,**error_metrics(speeds[j][field]-speeds[j-k]['gt_speed'] for j in central)) for k in range(-3,4)] if central else []
            report['phases'][phase][dim]=dict(errors=error_metrics(speeds[j][field]-speeds[j]['gt_speed'] for j in valid),
                lag_candidates=candidates,best_lag_frames=min(candidates,key=lambda c:c['mae'])['lag_frames'] if candidates else None)
    maximum=max(speeds,key=lambda r:abs(r['speed_3d']-r['gt_speed']))
    report['max_speed_error_sample']=maximum
    report['baseline_proposal']='Keep 3D for next controlled comparison provisionally; this zero-noise run alone does not settle 2D/3D choice. No adoption/change made.'
    (output/'phase-speed-comparison.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(analyze(args.input,args.output),allow_nan=False))

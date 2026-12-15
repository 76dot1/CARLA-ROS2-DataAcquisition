"""Offline independent sensor/GT lateral analysis; no CARLA connection."""
import csv
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.route import Route
from autonomy.types import Point
from autonomy.validation_semantics import StopDuration


def profile(points,requested):
    intervals=[];active=[]
    def finish():
        if not active:return
        timer=StopDuration()
        for p in active:timer.update(p['timestamp_s'],p['frame'],True)
        intervals.append(dict(start_elapsed_s=active[0]['elapsed_s'],end_elapsed_s=active[-1]['elapsed_s'],
            duration_s=timer.duration_s,samples=len(active),hold_pass=timer.passed(),last_frame=active[-1]['frame']))
    for p in points:
        if abs(p['lateral_m'])<=.25:
            if active and p['frame']!=active[-1]['frame']+1:finish();active=[]
            active.append(p)
        else:finish();active=[]
    finish()
    qualified=next((w for w in intervals if w['start_elapsed_s']<=5 and w['hold_pass']),None)
    first=intervals[0] if intervals else None
    sign=math.copysign(1.,requested)
    return dict(initial_lateral_m=points[0]['lateral_m'],initial_elapsed_s=points[0]['elapsed_s'],
        first_band_entry_s=first['start_elapsed_s'] if first else None,
        first_band_hold_duration_s=first['duration_s'] if first else None,
        qualifying_interval=qualified,band_held_to_finish=bool(first and first['last_frame']==points[-1]['frame']),
        maximum_absolute_lateral_m=max(abs(p['lateral_m']) for p in points),
        maximum_opposite_direction_m=max(0.,max(-sign*p['lateral_m'] for p in points)),
        lateral_rmse_m=math.sqrt(sum(p['lateral_m']**2 for p in points)/len(points)),
        initial_direction_and_outside_band=points[0]['lateral_m']*sign>.25,
        recovery_pass=qualified is not None,intervals=intervals)


def analyze(cycles,samples,config,arming_timestamp,requested,output):
    route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in config['route']])
    sensor=[];hint=0
    for row in cycles:
        ego=row['localization']['ego']
        if row['localization']['status']!='READY' or ego is None:continue
        projected=route.project(Point(**ego['position']),hint);hint=projected.segment
        stamp=ego['stamp']
        sensor.append(dict(frame=stamp['frame'],timestamp_s=stamp['timestamp_s'],
            elapsed_s=stamp['timestamp_s']-arming_timestamp,lateral_m=projected.lateral))
    gt=[dict(frame=s['frame'],timestamp_s=s['simulation_seconds'],elapsed_s=s['elapsed_s'],lateral_m=s['cross_track_m']) for s in samples]
    assert [p['frame'] for p in sensor]==[p['frame'] for p in gt]
    with output.open('w',newline='',encoding='utf-8') as stream:
        writer=csv.writer(stream);writer.writerow(['frame','sensor_timestamp_s','gt_timestamp_s','elapsed_s','sensor_lateral_m','gt_lateral_m'])
        for a,b in zip(sensor,gt):writer.writerow([a['frame'],a['timestamp_s'],b['timestamp_s'],b['elapsed_s'],a['lateral_m'],b['lateral_m']])
    return dict(requested_offset_m=requested,sensor=profile(sensor,requested),gt=profile(gt,requested),
        criterion='PROJECT INTERNAL, NOT COURSE STANDARD: GT band <=0.25m entered <=5s, contiguous elapsed hold >=1s; existing completion gates unchanged',
        timeline=str(output),maximum_sensor_gt_lateral_difference_m=max(abs(a['lateral_m']-b['lateral_m']) for a,b in zip(sensor,gt)))


if __name__=='__main__':
    def points(values):return [dict(frame=i,timestamp_s=i*.05,elapsed_s=i*.05,lateral_m=v) for i,v in enumerate(values)]
    assert not profile(points([.5]+[.2]*20),.5)['recovery_pass']
    assert profile(points([.5]+[.2]*21),.5)['recovery_pass']
    assert not profile(points([.5]+[.2]*20+[.3]+[.2]*20),.5)['recovery_pass']
    assert not profile(points([.5]*102+[.2]*21),.5)['recovery_pass']
    assert profile(points([-.5]+[-.2]*21),-.5)['initial_direction_and_outside_band']
    assert profile(points([.5,-.1,-.2]),.5)['maximum_opposite_direction_m']==.2
    print('Offline band-analysis checks: 6/6 PASS; no CARLA')

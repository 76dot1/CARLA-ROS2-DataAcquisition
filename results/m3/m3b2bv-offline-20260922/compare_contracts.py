"""Offline before/after contract audit; writes only this new evidence folder."""
from pathlib import Path
import collections
import hashlib
import itertools
import json
import math
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_raw import RadarDetection, radar_detection_error
from autonomy.types import finite

def old_valid(d,a,h,v):
    return (all(map(finite,(d,a,h,v))) and 0<=d<=60 and
            -math.pi<=a<=math.pi and -math.pi/2<=h<=math.pi/2)

def classify(rows):
    counts=collections.Counter()
    examples={}
    for row in rows:
        d,a,h,v=row
        old=old_valid(*row)
        new=radar_detection_error(RadarDetection(*row),60) is None
        if old and new:kind='still_valid'
        elif not old and not new:kind='still_invalid'
        elif not old and new:
            assert all(map(finite,row)) and d>60 and abs(a)<math.pi/2 and abs(h)<math.pi/2
            # Division form B is an independent comparator; tolerance is
            # expressed on the forward axis, so B's allowance must scale by 1/c.
            c=math.cos(h)*math.cos(a)
            assert d<=(60+max(1e-6,8*2**-23*60))/c
            kind='newly_valid_geometry' if d<=60/c else 'newly_valid_rounding_only'
        else:
            assert old and (abs(a)>=math.pi/2 or abs(h)>=math.pi/2)
            kind='newly_invalid_non_forward_ray'
        counts[kind]+=1
        if kind not in ('still_valid','still_invalid'):
            examples.setdefault(kind,dict(depth=d,azimuth=a,altitude=h,velocity=v))
    return dict(total=sum(counts.values()),counts=dict(counts),examples=examples)

values=(None,True,'x',float('nan'),float('inf'),-100.,-math.pi,-math.pi/2,0.,math.pi/2,math.pi,60.,60.001)
original=classify(itertools.product(values,repeat=4))
expanded=classify(itertools.product(
    (-1.,0.,59.,60.,60.00001,60.0001,60.12261199951172,60.3,61.,62.,65.,float('inf')),
    (-math.pi,-math.pi/2,-.26,-.11446261405944824,0.,.11446261405944824,.26,math.pi/2,math.pi),
    (-math.pi/2,-.08,-.0115045215934515,0.,.0115045215934515,.08,math.pi/2),
    (-1000.,0.,1000.,None,float('nan'))))

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

protected=[]
for run,manifest in (
    ('m3b2b-20260922-front-empty-01','m3b2b-20260922-audit/run-original-manifest.json'),
    ('m3b2b-20260922-front-empty-diagnostic-02','m3b2b-diagnostic-rerun-20260922-audit/run-manifest.json')):
    rows=read(ROOT/'results/m3'/manifest)
    bad=[v['path'] for v in rows if sha(ROOT/'results/m3'/run/v['path']).lower()!=v['sha256'].lower()]
    assert not bad
    protected.append(dict(run_id=run,files=len(rows),mismatch=bad))

report=dict(original_grid=original,expanded_grid=expanded,historical_evidence=protected,
            actual_run_count=0,carla_api_calls=0)
with Path(__file__).with_name('contract-comparison.json').open('x',encoding='utf8') as f:
    json.dump(report,f,indent=2,allow_nan=False)
print(json.dumps(report,indent=2,allow_nan=False))

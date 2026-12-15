"""One-run temporal calibration/holdout; frozen plan, no inference or simulator."""
import argparse,json,sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_signal_shadow import hsv_pixels
from autonomy.m3_signal_color import classify
from autonomy.m3_raw_writer import png_from_bgra


def temporal_split(rows):
    result={};segments=[]
    for row in rows:
        if not segments or segments[-1][-1]['label']!=row['label'] or segments[-1][-1]['frame']+1!=row['frame']:
            segments.append([])
        segments[-1].append(row)
    for segment in segments:
        remaining=segment[5:];half=len(remaining)//2
        for row in segment[:5]:result[row['frame']]='transition'
        for n,row in enumerate(remaining):result[row['frame']]='calibration' if n<half else 'holdout'
    return result,segments



def analyze(root,plan_path):
    root=Path(root);out=root/'analysis';out.mkdir(exist_ok=False)
    plan=json.loads(Path(plan_path).read_text());policy=plan['hsv_candidates']
    rows=[json.loads(x) for x in (root/'signal-frames.jsonl').read_text().splitlines()]
    observed=[r for r in rows if r['phase']=='STATIONARY_OBSERVATION']
    split,segments=temporal_split(observed);samples={}
    for r in observed:
        if 'crop' not in r:continue
        raw=(root/'roi'/r['crop']).read_bytes()
        samples[r['frame']]=hsv_pixels([tuple(raw[i:i+3][::-1]) for i in range(0,len(raw),4)])
    def metrics(sat,val,subset):
        confusion={c:Counter() for c in ('RED','YELLOW','GREEN')}
        for r in observed:
            if split[r['frame']]!=subset or r['frame'] not in samples or r['label'] not in confusion:continue
            pred=classify(samples[r['frame']],policy,sat,val);confusion[r['label']][pred]+=1
        recalls=[v.get(c,0)/sum(v.values()) for c,v in confusion.items() if v]
        return dict(confusion={k:dict(v) for k,v in confusion.items()},counts={k:sum(v.values()) for k,v in confusion.items()},
                    balanced_accuracy=sum(recalls)/len(recalls) if recalls else None)
    trials=[]
    for sat in policy['saturation']:
        for val in policy['value']:
            trials.append(dict(saturation=sat,value=val,calibration=metrics(sat,val,'calibration')))
    valid=[t for t in trials if t['calibration']['balanced_accuracy'] is not None]
    chosen=max(valid,key=lambda t:t['calibration']['balanced_accuracy']) if valid else None
    holdout=metrics(chosen['saturation'],chosen['value'],'holdout') if chosen else None
    representatives=[]
    # Display only preselected full images, never change ROI from evaluator/camera GT.
    for color in ('RED','YELLOW','GREEN'):
        r=next((r for r in observed if r['label']==color and 'full_sample' in r and 'crop' in r),None)
        if r is None:continue
        raw=bytearray((root/r['full_sample']).read_bytes());x0,y0,x1,y1=r['roi']
        for x in range(x0,x1):
            for y in (y0,y1-1):raw[4*(y*1280+x):4*(y*1280+x)+4]=bytes((255,0,255,255))
        for y in range(y0,y1):
            for x in (x0,x1-1):raw[4*(y*1280+x):4*(y*1280+x)+4]=bytes((255,0,255,255))
        (out/f'{color}-{r["frame"]}-overlay.png').write_bytes(png_from_bgra(bytes(raw),1280,720))
        crop=(root/'roi'/r['crop']).read_bytes();w=x1-x0;h=y1-y0
        (out/f'{color}-{r["frame"]}-crop.png').write_bytes(png_from_bgra(crop,w,h))
        zoom=b''.join(b''.join(crop[4*(y*w+x):4*(y*w+x)+4]*6 for x in range(w))*6 for y in range(h))
        (out/f'{color}-{r["frame"]}-crop6x.png').write_bytes(png_from_bgra(zoom,w*6,h*6))
        representatives.append(dict(label=color,frame=r['frame'],roi=r['roi'],full_raw=r['full_sample']))
    result=dict(scope='same-run temporal split, not independent scene/run verification',label_scope=plan['label_scope'],
        natural_counts=dict(Counter(r['label'] for r in observed)),roi_status=dict(Counter(r['roi_status'] for r in observed)),
        segments=[dict(label=s[0]['label'],start=s[0]['frame'],end=s[-1]['frame'],count=len(s)) for s in segments],
        split_counts=dict(Counter(split.values())),calibration_candidates=trials,selected=chosen,holdout=holdout,
        sufficient_all_colors=bool(chosen and all(chosen['calibration']['counts'][c]>=10 and holdout['counts'][c]>=10 for c in ('RED','YELLOW','GREEN'))),
        representatives=representatives,visual_alignment='PENDING_HUMAN_IMAGE_REVIEW',production_policy='NOT_VERIFIED')
    (out/'assessment.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('plan');a=p.parse_args();analyze(a.root,a.plan)

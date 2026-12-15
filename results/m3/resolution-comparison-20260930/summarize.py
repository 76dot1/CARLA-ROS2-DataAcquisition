import json,hashlib,math,statistics,csv
from pathlib import Path
C=Path(__file__).parent
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=read(C/'plan.json');summary={'baseline':[],'frames':[],'repeats':{},'evaluation':{},'route_hashes':{},'original_inputs_unchanged':True}
def iou(a,b):
 w=max(0,min(a[2],b[2])-max(a[0],b[0]));h=max(0,min(a[3],b[3])-max(a[1],b[1]));v=w*h
 return v/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-v)
for x in p['images']:
 assert sha(Path(x['rgb'].replace('\\','/')))==x['sha256']
 if 'bundle' in x:assert sha(Path(x['bundle'].replace('\\','/')))==x['bundle_sha256']
 if x['group']=='core':
  old=x['context']['detector']['detection'];new=read(C/('384-complete/'+x['id']+'.json'))['detection']
  a=old['raw_detections'];b=new['raw_detections'];assert len(a)==len(b)
  summary['baseline'].append(dict(frame=x['frame'],raw_exact=a==b,max_score_diff=max(abs(i['confidence']-j['confidence']) for i,j in zip(a,b)),max_bbox_diff=max(abs(u-v) for i,j in zip(a,b) for u,v in zip(i['bbox_xyxy_px'],j['bbox_xyxy_px'])),same_classes=all(i['raw_label']==j['raw_label'] for i,j in zip(a,b))))
 for res in (384,512):
  r=read(C/f'{res}-complete'/(x['id']+'.json'));d=r['detection'];b=r['downstream'];s=b['selection'] if b else None;idx=s['candidate_index'] if s else None
  chosen=d['raw_detections'][idx] if idx is not None else None
  row=dict(id=x['id'],resolution=res,raw=len(d['raw_detections']),vehicle=len(d['candidates']),association=sum(z['confidence']>=.1 for z in d['candidates']),label=chosen['raw_label'] if chosen else None,confidence=chosen['confidence'] if chosen else None,bbox=chosen['bbox_xyxy_px'] if chosen else None,exists=s['observation']['exists'] if s else None,on_route=s['observation']['on_route'] if s else None,gap=s['observation']['gap_m'] if s else None,relative_speed=s['observation']['relative_speed_mps'] if s else None,support=s['diagnostics'].get('supporting_point_count',0) if s else None)
  summary['frames'].append(row)
for res in (384,512):
 reps=read(C/f'{res}-complete/repeats.json');exact=0;sel=0
 for q in reps:
  r=read(C/f'{res}-complete'/(q['id']+'.json'));h=hashlib.sha256(json.dumps(r['detection']['raw_detections'],sort_keys=True).encode()).hexdigest();exact+=q['raw_sha256']==h;sel+=q['selection']==(r['downstream']['selection'] if r['downstream'] else None)
 summary['repeats'][res]=dict(n=60,raw_exact_vs_first=exact,selection_exact_vs_first=sel)
 ev=[]
 for group,run in [('follow','m3d-20260923-follow-sustained-01'),('b4g_control','m3b4g-20260923-sensor-only-lead-01')]:
  base=Path('results/m3')/run;proj={z['frame']:z for z in read(base/'gt-projection.json')}; gt={z['camera_frame']:z for z in [json.loads(l) for l in (base/'sensor-lead-evaluation.jsonl').read_text().splitlines()]}
  oldplan=read(base/'plan.json');h=sha(Path('config/m1_route.json'));assert oldplan['source_hashes']['config/m1_route.json']==h;summary['route_hashes'][run]=h
  for x in p['images']:
   if x['group']!=group:continue
   r=next(z for z in summary['frames'] if z['id']==x['id'] and z['resolution']==res);g=gt[x['frame']];ev.append(dict(id=x['id'],gt_iou=iou(r['bbox'],proj[x['frame']]['bbox']),gap_error=r['gap']-g['gt_gap_m'],relative_speed_error=r['relative_speed']-g['gt_longitudinal_relative_speed_mps']))
 summary['evaluation'][res]=dict(n=len(ev),rows=ev,min_gt_iou=min(z['gt_iou'] for z in ev),iou_ge_07=sum(z['gt_iou']>=.7 for z in ev),gap_mae=statistics.mean(abs(z['gap_error']) for z in ev),gap_max=max(abs(z['gap_error']) for z in ev),relative_speed_mae=statistics.mean(abs(z['relative_speed_error']) for z in ev))
summary['existing_worktree_hash_changes']=[k for k,v in read(C/'before.json').items() if not Path(k).is_file() or sha(Path(k))!=v]
summary['actual_model_calls']=sum(read(C/d/'result.json')['inference_calls'] for d in ['384','384-run','384-complete','512-complete'])
(C/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
with (C/'frame-comparison.csv').open('w',newline='',encoding='utf8') as f:
 w=csv.DictWriter(f,fieldnames=summary['frames'][0].keys());w.writeheader();w.writerows(summary['frames'])
print(json.dumps({k:v for k,v in summary.items() if k!='frames'},indent=2))
print('CORE',json.dumps(summary['frames'][:8],indent=2))

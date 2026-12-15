import json,hashlib,subprocess
from pathlib import Path
C=Path('results/m3/resolution-comparison-20260930');C.mkdir(exist_ok=False)
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
lines=lambda p:[json.loads(x) for x in p.read_text().splitlines()]
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
items=[]
core=Path('results/m3/m3combined-20260930-red-moving-lead-diagnostic-02')
for f in [11690,11692,11694,11696]:
 p=core/'lead-loss'/f'{f:08}.bgra';j=p.with_suffix('.json');d=read(j)
 items.append(dict(id='core-'+str(f),group='core',rgb=str(p),sha256=h(p),frame=f,timestamp=d['rgb']['stamp']['timestamp_s'],config=d['context']['front_configs'],bundle=str(j),bundle_sha256=h(j),scope='FULL_SELECTOR',context=d))
for group,run in [('green','m3combined-20260930-lead-signal-02'),('follow','m3d-20260923-follow-sustained-01'),('b4g_control','m3b4g-20260923-sensor-only-lead-01'),('empty','m3rgb-20260929-empty-road-positive-01')]:
 p=Path('results/m3')/run;cfg=read(p/'front/config.json');configs=[s['config'] for s in cfg['sensors']]
 packets=lines(p/'front/packets.jsonl');rgb={x['stamp']['frame']:x for x in packets if x['kind']=='rgb'};radar={x['stamp']['frame']:x for x in packets if x['kind']=='radar'}
 poses={}
 if (p/'signal-ticks.jsonl').exists():poses={x['frame']:x['ego'] for x in lines(p/'signal-ticks.jsonl') if x['ego']}
 elif (p/'sensor-lead-observations.jsonl').exists():poses={x['camera_frame']:x['sensor_ego'] for x in lines(p/'sensor-lead-observations.jsonl') if 'sensor_ego' in x}
 validity={}
 for name in ['radar-velocity-validity.json','radar-startup-validity.json']:
  if (p/name).exists():validity={x['stamp']['frame']:x for x in read(p/name)}
 candidates=sorted(x for x in (p/'front/images').glob('*.bgra') if x.stat().st_size==3686400 and int(x.stem) in rgb and (group=='empty' or int(x.stem) in poses))
 assert len(candidates)>=4,(group,len(candidates))
 selected=[candidates[round(i*(len(candidates)-1)/3)] for i in range(4)]
 for q in selected:
  f=int(q.stem);context=dict(configs=configs,corners=cfg['bounding_box_corners'],ego=poses.get(f),radar=radar.get(f),validity=validity.get(f),route_file='config/m3_combined_road15_route.json' if group=='green' else 'config/m1_route.json')
  context['route']=read(Path(context['route_file']))['route'];context['route_sha256']=h(Path(context['route_file']))
  items.append(dict(id=group+'-'+str(f),group=group,rgb=str(q),sha256=h(q),frame=f,timestamp=rgb[f]['stamp']['timestamp_s'],config=configs,scope='FULL_SELECTOR' if poses.get(f) and validity.get(f) else 'RGB_ONLY',context=context))
plan=dict(created_before_inference=True,images=items,count=len(items),selection='4core all; other4groups first/one-third/two-thirds/last available full-source with pose when available',resolutions=[384,512],first_runs=1,warmup=10,accuracy_passes=1,normal_benchmark_calls=60,benchmark_order='cycle through fixed 20 images three times; first accuracy output only',false_near_7289='NOT_AVAILABLE: original run BGRA7113/7114/7163..7182; no7289',false_near_7153='NOT_AVAILABLE',carla_runs=0,weights='/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth',weight_sha256='d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d',variable='predict shape only; same Nano resolution384 model construction, shape512 runtime official interpolation',policy='FP32 eager batch1 raw.05 association.10 support6 P10 median unchanged')
(C/'plan.json').write_text(json.dumps(plan,indent=2),encoding='utf8')
s=subprocess.check_output(['git','-c','core.quotepath=false','status','--porcelain=v1','-uall'],text=True,encoding='utf8');(C/'before.json').write_text(json.dumps({x[3:]:h(Path(x[3:])) for x in s.splitlines() if Path(x[3:]).is_file()},indent=2))
print([(x['id'],x['scope']) for x in items])

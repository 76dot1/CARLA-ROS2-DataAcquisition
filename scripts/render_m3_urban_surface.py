import json,time,math,sys
from pathlib import Path
from PIL import Image,ImageDraw
root=Path('results/m3/urban-surface-full-20261001');rows=json.loads((root/'observations.json').read_text());start=time.perf_counter()
for r in rows:
 if (r['setup'],r['frame'],r['direction']) not in [('straight',6037,'front'),('middle',7855,'left')]:continue
 c=next(c for c in r['candidates'] if c['candidate']['raw_detection_index']==0);o=c['observation']
 models=[m for m in o['models'] if m['reason'] is None and m['gap_m'] is not None];m=min(models,key=lambda m:m['score'])
 ps=c['world_points'];xy=[p['world'][:2] for p in ps];xmin=min(p[0] for p in xy)-1;xmax=max(p[0] for p in xy)+1;ymin=min(p[1] for p in xy)-1;ymax=max(p[1] for p in xy)+1
 scale=min(760/(xmax-xmin),600/(ymax-ymin));conv=lambda x,y:(50+(x-xmin)*scale,680-(y-ymin)*scale)
 im=Image.new('RGB',(900,760),'white');d=ImageDraw.Draw(im)
 d.text((10,10),f'{r["setup"]}{r["frame"]}/{r["direction"]} raw-point surface fit; control_valid=False',fill='black')
 d.text((10,28),'green=rear blue=side red=unexplained (retained); NOT actor-hit truth',fill='black')
 for p in ps:
  x,y=conv(*p['world'][:2]);color='green' if p['id'] in m['rear_ids'] else 'blue' if p['id'] in m['side_ids'] else 'red'
  d.ellipse((x-3,y-3,x+3,y+3),fill=color);d.text((x+4,y),str(p['id']),fill=color)
 t=m['parameters'];u=(math.cos(t['heading_rad']),math.sin(t['heading_rad']));v=(-u[1],u[0]);a,b=t['rear_plane'],t['side_plane'];sg=t['side_sign']
 def world(x,y):return (u[0]*x+v[0]*y,u[1]*x+v[1]*y)
 corner=world(a,b)
 d.line([conv(*world(a,b-sg*2.2)),conv(*corner)],fill='darkgreen',width=2)
 d.line([conv(*corner),conv(*world(a+5.5,b))],fill='navy',width=2)
 d.text((10,715),f'gap {o["gap_m"]:.6f}m; route-center assumption; lines use MAX domain, not measured dimensions',fill='black')
 im.save(root/f'{r["setup"]}{r["frame"]}-surface.png')
(root/'plot-cost.json').write_text(json.dumps(dict(png_projection_and_write_s=time.perf_counter()-start)),encoding='utf-8')
print('two derived plots saved')

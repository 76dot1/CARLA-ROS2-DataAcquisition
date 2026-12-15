import json
from pathlib import Path
from PIL import Image,ImageDraw
b=Path('results/m3/m3combined-20260930-lead-signal-02');out=b/'review';out.mkdir(exist_ok=False)
assoc={r['camera_frame']:r for r in json.loads((b/'association-events.json').read_text())}
sig={r['frame']:r for r in map(json.loads,(b/'signal-frames.jsonl').read_text().splitlines())}
lead={r['camera_frame']:r for r in json.loads((b/'sensor-lead-observations.json').read_text())}
index=[]
for path in sorted((b/'events').glob('*.bgra')):
 f=int(path.stem);im=Image.frombytes('RGBA',(1280,720),path.read_bytes(),'raw','BGRA').convert('RGB');d=ImageDraw.Draw(im);s=sig[f]
 if s.get('roi'):d.rectangle(s['roi'],outline='cyan',width=3)
 record=assoc.get(f)
 if record:
  selected=lead[f]['candidate_index'] if f in lead else None
  for c in record['candidates']:
   chosen=c['raw_detection_index']==selected
   d.rectangle(c['bbox_xyxy_px'],outline='yellow' if chosen else 'gray',width=3 if chosen else 1)
  for p in record['points']:
   uv=p.get('pixel_uv')
   if uv and 0<=uv[0]<1280 and 0<=uv[1]<720:
    u,v=uv;d.ellipse((u-2,v-2,u+2,v+2),fill='lime' if p['candidate_indices'] else 'red')
 label=f"Frame {f} | {s['phase']} | RGB signal {s['predicted_color']} | "+('same-frame detector + Radar' if record else 'detector not processed for this frame; ROI only')
 d.rectangle((0,0,1280,24),fill='black');d.text((8,6),label,fill='white')
 im.save(out/f'{f:08d}.png');index.append({'frame':f,'phase':s['phase'],'raw_source':str(path),'same_frame_association_overlay':record is not None,'file':f'{f:08d}.png'})
(out/'index.json').write_text(json.dumps(index,indent=2));print(json.dumps(index,indent=2))

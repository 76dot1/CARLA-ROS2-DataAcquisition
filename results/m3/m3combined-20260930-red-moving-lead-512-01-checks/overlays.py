import json
from pathlib import Path
from PIL import Image,ImageDraw
c=Path(__file__).parent;r=c.parent/'m3combined-20260930-red-moving-lead-512-01';ev={x['frame']:x for x in json.loads((c/'same-source-evaluation.json').read_text())};ass={x['camera_frame']:x for x in json.loads((r/'association-events.json').read_text())}
for f in (12791,13153):
 im=Image.frombytes('RGBA',(1280,720),(r/f'events/{f:08}.bgra').read_bytes(),'raw','BGRA').convert('RGB');d=ImageDraw.Draw(im);x=ev[f];d.rectangle(x['bbox'],outline='lime',width=3);d.rectangle(x['gt_bbox'],outline='yellow',width=2)
 for q in ass[f]['points']:
  if q['pixel_uv']:
   u,v=q['pixel_uv'];d.ellipse((u-2,v-2,u+2,v+2),fill='cyan' if x['candidate'] in q['candidate_indices'] else 'magenta')
 d.text((10,10),f'Source {f}, actual512 / selected lime / GT yellow / same-source Radar',fill='white');im.save(c/f'{f}-overlay.png')
a=json.loads((c/'assessment.json').read_text());print({k:a[k] for k in ['normal_stop_segments','freshness_errors','startup_missing_lead_frames','final_speed','normal_approach_m']})

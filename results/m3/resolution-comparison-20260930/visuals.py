from pathlib import Path
import json,hashlib,inspect
from PIL import Image,ImageDraw
from rfdetr import RFDETRNano
C=Path(__file__).parent;plan=json.loads((C/'plan.json').read_text())
f=inspect.unwrap(RFDETRNano.predict);lines,start=inspect.getsourcelines(f)
(C/'installed-predict.txt').write_text(str(inspect.getfile(f))+'\n'+'\n'.join(f'{i+start}: {l.rstrip()}' for i,l in enumerate(lines)))
for res in (384,512):
 canvas=Image.new('RGB',(1280,5*220),'#101010');draw=ImageDraw.Draw(canvas)
 for i,item in enumerate(plan['images']):
  im=Image.open(C/f'{res}-complete'/(item['id']+'-overlay.png'));im.thumbnail((320,180));x=i%4*320;y=i//4*220;canvas.paste(im,(x,y));draw.text((x+4,y+184),item['id'],fill='white')
 canvas.save(C/f'{res}-contact.png')
 for id in ['core-11696','empty-15795']:
  im=Image.open(C/f'{res}-complete'/(id+'-overlay.png'));im.crop((530,325,745,475)).resize((860,600)).save(C/f'{res}-{id}-detail.png')
print('contact sheets and installed source saved; no inference')

"""Read-only source inspection and lossless view derivatives, no inference."""
import json
from pathlib import Path
import scipy
from PIL import Image
import numpy as np

if __name__=='__main__':
    root=Path('results/m3/m3urban-20261001-split-static-02')
    out=Path('results/m3/urban-image-probe-20261001');out.mkdir(exist_ok=False)
    targets=[('straight',6017,'front'),('entry',6927,'left'),('middle',7855,'left'),('difficult',8790,'left')]
    for setup,frame,direction in targets:
        folder=root/setup/direction/'images'
        entry=next(x for x in map(json.loads,(folder/'inventory.jsonl').read_text().splitlines()) if x['frame']==frame)
        bgr=np.frombuffer((folder/entry['file']).read_bytes(),np.uint8).reshape(720,1280,4)[:,:,:3].copy()
        Image.fromarray(bgr[:,:,::-1]).save(out/f'{setup}-{frame}-{direction}-original.png')
    (out/'environment.json').write_text(json.dumps(dict(opencv='NOT_INSTALLED',grabcut=False,scipy=scipy.__version__,method='scipy.ndimage.watershed_ift',model_inference=0),indent=2))
    print(scipy.__version__)

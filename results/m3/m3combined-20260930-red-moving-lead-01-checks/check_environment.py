import json,sys,hashlib,platform,importlib.metadata,subprocess
from pathlib import Path
import carla,torch,torchvision,rfdetr
p=Path('/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth')
r={'python':sys.version,'executable':sys.executable,'platform':platform.platform(),'carla':importlib.metadata.version('carla'),'carla_module':carla.__file__,'rfdetr':importlib.metadata.version('rfdetr'),'rfdetr_module':rfdetr.__file__,'torch':torch.__version__,'torchvision':torchvision.__version__,'cuda_available':torch.cuda.is_available(),'weights':str(p),'weight_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'gateway':subprocess.check_output(['ip','route','show','default'],text=True).strip(),'client_difference':'Windows Python 3.12.14 signal-only -> existing WSL Python 3.10 perception; no new installation','rhi':'UNVERIFIED / RECORD_ONLY'}
assert r['cuda_available'] and r['weight_sha256']=='d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d'
Path('results/m3/m3combined-20260930-red-moving-lead-01-checks/environment.json').write_text(json.dumps(r,indent=2))
print(json.dumps(r,indent=2))


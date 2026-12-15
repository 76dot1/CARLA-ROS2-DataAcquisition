"""B3B1 preparation only. No model imports or CARLA."""
from pathlib import Path
import json, subprocess, sys, urllib.request, hashlib
from datetime import datetime, timezone, timedelta
OUT=Path(__file__).resolve().parent
def save(name,data):
    (OUT/name).write_text(json.dumps(data,indent=2),encoding='utf-8')
def run(name,args):
    p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    (OUT/name).write_bytes(p.stdout)
    if p.returncode: raise RuntimeError(f'{name}: exit {p.returncode}; see preserved log')
    return p.stdout.decode()
baseline=dict(at=datetime.now(timezone(timedelta(hours=9))).isoformat(),python=sys.version,executable=sys.executable,
 nvidia_smi=run('nvidia-before.log',['/usr/lib/wsl/lib/nvidia-smi']),
 existing_project_freeze=run('existing-project-freeze-before.txt',['/home/taeho/.venvs/carla-project/bin/python','-m','pip','freeze','--all']),
 os_release=Path('/etc/os-release').read_text())
save('environment-before.json',baseline)
url='https://pypi.org/pypi/rfdetr/1.10.1/json'
with urllib.request.urlopen(url,timeout=30) as f: metadata=json.load(f)
save('rfdetr-pypi-1.10.1.json',metadata)
print('RFDETR_METADATA',metadata['info']['version'],metadata['info']['requires_python'],flush=True)
weight='https://storage.googleapis.com/rfdetr/nano_coco/checkpoint_best_regular.pth'
with urllib.request.urlopen(urllib.request.Request(weight,method='HEAD'),timeout=30) as f:
    h=dict(f.headers);size=int(f.headers.get('Content-Length','0'))
save('nano-weight-head.json',dict(source=weight,bytes=size,headers=h))
if not 0<size<=200_000_000: raise RuntimeError('Unexpected Nano weight size')
(OUT/'constraints.txt').write_text('torch==2.10.0+cu128\ntorchvision==0.25.0+cu128\nrfdetr==1.10.1\n')
args=[sys.executable,'-m','pip','--isolated','install','--dry-run','--only-binary=:all:',
 '--report',str(OUT/'pip-plan.json'),'--extra-index-url','https://download.pytorch.org/whl/cu128',
 '-c',str(OUT/'constraints.txt'),'torch==2.10.0+cu128','torchvision==0.25.0+cu128','rfdetr==1.10.1']
run('pip-plan.log',args)
plan=json.loads((OUT/'pip-plan.json').read_text())
packages=[dict(name=e['metadata']['name'],version=e['metadata']['version']) for e in plan['install']]
save('selected-packages.json',packages)
forbidden={'lightning','pytorch-lightning','onnx','onnxruntime','onnxruntime-gpu','tensorrt','rfdetr-plus','peft'}
if any(p['name'].lower().replace('_','-') in forbidden for p in packages):raise RuntimeError('Unexpected extras')
print(json.dumps(dict(weight_bytes=size,packages=packages)))

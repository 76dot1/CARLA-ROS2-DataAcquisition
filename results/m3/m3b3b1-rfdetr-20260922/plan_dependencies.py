"""Dependency plan after exact official Nano artifact metadata inspection."""
from pathlib import Path
import json,sys,subprocess
OUT=Path(__file__).resolve().parent
head=json.loads((OUT/'nano-weight-head.json').read_text())
assert head['bytes']==366287238
assert head['headers']['ETag'].strip('"')=='fb6504cce7fbdc783f7a46991f07639f'
(OUT/'weight-plan-correction.json').write_text(json.dumps(dict(
 initial_step='prepare_env.py',exit_code=1,reason='Our provisional 200MB estimate; no payload downloaded',
 official_nano_bytes=366287238,expected_md5='fb6504cce7fbdc783f7a46991f07639f',
 additional_models=0,policy='Only this exact official Nano artifact; verify length and checksum'),indent=2))
(OUT/'constraints.txt').write_text('torch==2.10.0+cu128\ntorchvision==0.25.0+cu128\nrfdetr==1.10.1\n')
args=[sys.executable,'-m','pip','--isolated','install','--dry-run','--only-binary=:all:',
 '--report',str(OUT/'pip-plan.json'),'--extra-index-url','https://download.pytorch.org/whl/cu128',
 '-c',str(OUT/'constraints.txt'),'torch==2.10.0+cu128','torchvision==0.25.0+cu128','rfdetr==1.10.1']
with (OUT/'pip-plan.log').open('xb') as log:p=subprocess.run(args,stdout=log,stderr=subprocess.STDOUT)
if p.returncode:raise RuntimeError(f'pip planning failed {p.returncode}, preserved log')
plan=json.loads((OUT/'pip-plan.json').read_text())
packages=[dict(name=e['metadata']['name'],version=e['metadata']['version']) for e in plan['install']]
(OUT/'selected-packages.json').write_text(json.dumps(packages,indent=2))
forbidden={'lightning','pytorch-lightning','onnx','onnxruntime','onnxruntime-gpu','tensorrt','rfdetr-plus','peft'}
assert not any(p['name'].lower().replace('_','-') in forbidden for p in packages)
print(json.dumps(packages))

from pathlib import Path
import hashlib,json,subprocess,importlib.metadata as md
O=Path('results/m3/m3b3b1-rfdetr-20260922')
old=subprocess.check_output(['/home/taeho/.venvs/carla-project/bin/python','-m','pip','freeze','--all'],text=True)
(O/'existing-project-freeze-after-all.txt').write_text(old)
before=(O/'existing-project-freeze-before.txt').read_text()
record=dict(existing_project_freeze_unchanged=before.splitlines()==old.splitlines())
assert record['existing_project_freeze_unchanged']
dist=md.distribution('rfdetr');root=Path(dist.locate_file('rfdetr'))
paths=['detr.py','inference.py','config.py','assets/coco_classes.py','assets/model_weights.py','models/weights.py','models/backbone/dinov2.py']
record['installed_rfdetr_source_sha256']={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in paths}
record['metadata']={k:dist.metadata.get(k) for k in ('Name','Version','Requires-Python','License','License-Expression')}
record['requirements']=dist.requires
license_files=[f for f in dist.files if 'license' in str(f).lower()]
record['license_files']=[dict(path=str(f),sha256=hashlib.sha256(Path(dist.locate_file(f)).read_bytes()).hexdigest(),
    head=Path(dist.locate_file(f)).read_text()[:260]) for f in license_files]
packages={d.metadata['Name'].lower().replace('_','-'):d.version for d in md.distributions()}
record['forbidden_extras_present']={k:v for k,v in packages.items() if k in {'lightning','pytorch-lightning','onnx','onnxruntime','onnxruntime-gpu','tensorrt','rfdetr-plus','peft'}}
assert not record['forbidden_extras_present']
record['weight_cache_files']=[p.name for p in Path('/home/taeho/.cache/m3-perception-rfdetr').iterdir()]
assert record['weight_cache_files']==['rf-detr-nano.pth']
with (O/'environment-after.json').open('x') as f:json.dump(record,f,indent=2)
print(json.dumps({k:v for k,v in record.items() if k not in ('requirements','license_files','installed_rfdetr_source_sha256')}))

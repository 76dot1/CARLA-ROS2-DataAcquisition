from pathlib import Path
import hashlib,json,urllib.request,os
from datetime import datetime,timezone
O=Path(__file__).parent
target=Path('/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth')
target.parent.mkdir(parents=True,exist_ok=True)
assert not target.exists()
url='https://storage.googleapis.com/rfdetr/nano_coco/checkpoint_best_regular.pth'
expected=366287238
sha=hashlib.sha256();md5=hashlib.md5();n=0
with urllib.request.urlopen(url,timeout=120) as r,target.with_suffix('.partial').open('xb') as f:
 assert int(r.headers['Content-Length'])==expected
 while chunk:=r.read(1024*1024):
  n+=len(chunk)
  if n>expected:raise RuntimeError('Unexpected weight size')
  sha.update(chunk);md5.update(chunk);f.write(chunk)
 f.flush();os.fsync(f.fileno())
assert n==expected and md5.hexdigest()=='fb6504cce7fbdc783f7a46991f07639f'
target.with_suffix('.partial').rename(target)
record=dict(at=datetime.now(timezone.utc).isoformat(),file=str(target),filename=target.name,url=url,bytes=n,
 sha256=sha.hexdigest(),md5=md5.hexdigest(),license='Apache-2.0',models_downloaded=1,
 license_source='https://github.com/roboflow/rf-detr/blob/e3fc28795f2a4303069c6b72e80431e5ed716030/README.md',
 cache_policy='Explicit path; no automatic other model download permitted')
with (O/'weight.json').open('x') as f:json.dump(record,f,indent=2)
print(json.dumps(record))

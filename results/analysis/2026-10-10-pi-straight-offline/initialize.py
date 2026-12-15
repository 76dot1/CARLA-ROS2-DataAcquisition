"""Scoped backup for the straight PI test task. Exclusive outputs, no actual calls."""
from pathlib import Path
import hashlib,json,shutil,subprocess
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
paths=[p for name in ('src','config','tests','scripts') for p in (ROOT/name).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
paths += [ROOT/p for p in ('AGENTS.md','PROJECT.md','STATUS.md','NEXT_ACTIONS.md','CHATGPT_HANDOFF.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md')]
paths += list((ROOT/'docs').glob('M3_URBAN_*2026-10-10.md'))
backup=HERE/'before-files';backup.mkdir(exist_ok=False)
files={}
for p in sorted(set(paths)):
    n=p.relative_to(ROOT);q=backup/n;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
    files[n.as_posix()]=dict(sha256=sha(p),size=p.stat().st_size)
manifest=ROOT/'results/analysis/2026-10-10-pi-initial-signal-stop/recovery/output-manifest.json'
value=dict(time=datetime.now(timezone.utc).isoformat(),files=files,
    HEAD=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
    branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip(),
    status=subprocess.check_output(['git','status','--porcelain=v1','--untracked-files=all'],cwd=ROOT,text=True),
    staged=subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT,text=True),
    locks=[str(p.relative_to(ROOT)) for p in (ROOT/'.git').rglob('*.lock')],
    previous_recovery_manifest=dict(path=manifest.relative_to(ROOT).as_posix(),sha256=sha(manifest)),
    raw_copy_or_rehash=False,remote_main='NOT_VERIFIED',OneDrive='OUT_OF_SCOPE')
with (HERE/'before.json').open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,ensure_ascii=False)
print(json.dumps(dict(status='COMPLETE_VERIFIED',files=len(files),HEAD=value['HEAD']),ensure_ascii=False))

"""Preserve pre-edit local evidence. No external runtime or network."""
from pathlib import Path
import hashlib,json,subprocess
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,encoding='utf-8')
prior=json.loads((ROOT/'results/analysis/2026-10-10-urban-speed-overshoot/before.json').read_text('utf-8'))
names=set(prior['files'])
for directory in ['src','scripts','config','tests','docs','results/analysis/2026-10-10-urban-speed-overshoot']:
    names.update(p.relative_to(ROOT).as_posix() for p in (ROOT/directory).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
names.update(p.name for p in ROOT.glob('*.md'))
copies=['src/autonomy/controller.py','scripts/run_m3_urban_ego.py','STATUS.md','NEXT_ACTIONS.md','PROJECT.md','CHATGPT_HANDOFF.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']
for name in copies:
    dest=HERE/'originals'/name;dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('xb') as f:f.write((ROOT/name).read_bytes())
receipt=dict(HEAD=git('rev-parse','HEAD').strip(),status=git('status','--porcelain=v1','--untracked-files=all'),staged=git('diff','--cached','--name-only'),locks=[p.relative_to(ROOT).as_posix() for p in (ROOT/'.git').rglob('*.lock')],remote_main='NOT_VERIFIED',files={n:sha(ROOT/n) for n in sorted(names)})
with (HERE/'before.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2,ensure_ascii=False)
print(json.dumps({k:v for k,v in receipt.items() if k not in ['files','status']},ensure_ascii=False));print('files',len(names));print(receipt['status'])

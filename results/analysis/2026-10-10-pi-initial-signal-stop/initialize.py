"""Capture read-only inputs and pre-existing work before offline signal analysis."""
from pathlib import Path
import hashlib, json, subprocess
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]
PREV=ROOT/'results/m3/m3urban-20261010-endpoint-pi-release-01-checks'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,encoding='utf-8')
def save(n,x):
    with (HERE/n).open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False)
prior=read(PREV/'preservation-after.json')
assert git('rev-parse','HEAD').strip()==prior['HEAD']
assert git('status','--porcelain=v1','--untracked-files=all')==prior['status_after']
expected=read(PREV/'before.json')['files']
expected.update({x['path']:x['new_sha256'] for x in prior['documentation_edits']})
expected.update({(PREV/rel).relative_to(ROOT).as_posix():h for rel,h in read(PREV/'output-manifest.json').items()})
expected.update({('results/m3/m3urban-20261010-endpoint-pi-release-01/'+rel):h for rel,h in read(PREV/'raw-evidence-manifest.json').items()})
expected['docs/M3_URBAN_PI_INTEGRAL_RELEASE_ACTUAL_2026-10-10.md']=prior['report_sha256']
errors=[n for n,h in expected.items() if not (ROOT/n).is_file() or sha(ROOT/n)!=h]
assert not errors,errors
names=set(expected)
for d in ['docs','src','scripts','config','tests','results/m3/m3urban-20261010-endpoint-01',
          'results/m3/m3urban-20261010-endpoint-01-checks','results/m3/m3urban-20261010-endpoint-01-server',
          'results/m3/m3urban-20261010-endpoint-pi-release-01','results/m3/m3urban-20261010-endpoint-pi-release-01-checks',
          'results/m3/m3urban-20261010-endpoint-pi-release-01-server']:
    names.update(p.relative_to(ROOT).as_posix() for p in (ROOT/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
save('before.json',dict(HEAD=prior['HEAD'],status=git('status','--porcelain=v1','--untracked-files=all'),staged=git('diff','--cached','--name-only'),
    locks=[p.relative_to(ROOT).as_posix() for p in (ROOT/'.git').rglob('*.lock')],files={n:sha(ROOT/n) for n in sorted(names)},remote_main='NOT_VERIFIED'))
save('input-manifest.json',{n:sha(ROOT/n) for n in sorted(names) if n.startswith(('src/','scripts/','config/','results/m3/m3urban-20261010-endpoint')) or n in (
    'docs/M3_URBAN_PI_INTEGRAL_RELEASE_ACTUAL_2026-10-10.md','docs/M3_URBAN_PI_INTEGRAL_RELEASE_OFFLINE_2026-10-10.md',
    'docs/M3_URBAN_SPEED_OVERSHOOT_ANALYSIS_2026-10-10.md','docs/M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md')})
for n in ['STATUS.md','NEXT_ACTIONS.md','CHATGPT_HANDOFF.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']:
    p=HERE/'documents-before'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
print(json.dumps(dict(status='PASS',previous_receipt_files_verified=len(expected),preserved_files=len(names),HEAD=prior['HEAD'],actual_invocations=0),indent=2))

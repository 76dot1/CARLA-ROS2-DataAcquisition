"""Snapshot existing files and historical evidence before offline revalidation."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,shutil,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];os.chdir(ROOT)
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],encoding='utf-8')
def save(name,value):
 with (HERE/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
names=sorted(set(git('ls-files','-c','-o','--exclude-standard','-z').strip('\0').split('\0')))
files={n:sha(ROOT/n) for n in names if (ROOT/n).is_file()}
docs=['STATUS.md','NEXT_ACTIONS.md','CHATGPT_HANDOFF.md','docs/DEVELOPMENT_LOG.md']
for n in docs:
 p=HERE/'documents-before'/n;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p)
pilot=read(ROOT/'results/m3/m3pi-20261010-straight-pilot-checks/before.json')
evidence=dict(pilot['old_evidence_sha256'])
for dirname in ('results/resume/2026-10-10-baseline-check','results/resume/2026-10-10-endpoint-offline'):
 for p in (ROOT/dirname).rglob('*'):
  if p.is_file():evidence[p.relative_to(ROOT).as_posix()]=sha(p)
for dirname in ('results/m3/m3pi-20261010-straight-pilot-checks','results/m3/m3pi-20261010-straight-baseline-01-checks','results/m3/m3pi-20261010-straight-baseline-01-server'):
 for p in (ROOT/dirname).rglob('*'):
  if p.is_file():evidence[p.relative_to(ROOT).as_posix()]=sha(p)
source={p.relative_to(ROOT).as_posix():sha(p) for base in ('src','scripts','config','tests')
 for p in (ROOT/base).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
different=[n for n,h in pilot['source_manifest'].items() if source.get(n)!=h]
data=dict(time_utc=datetime.now(timezone.utc).isoformat(),HEAD=git('rev-parse','HEAD').strip(),branch=git('branch','--show-current').strip(),
 git_status=git('status','--porcelain=v1','-uall'),staged=git('diff','--cached','--name-only'),
 locks=[p.relative_to(ROOT).as_posix() for p in (ROOT/'.git').rglob('*.lock')],files=files,
 source_sha256=source,old_evidence_sha256=evidence,source_differences_from_previous_pilot=different,
 remote_main='NOT_VERIFIED',OneDrive='OUT_OF_SCOPE',actual_authorized=False)
save('before.json',data)
print(json.dumps(dict(HEAD=data['HEAD'],branch=data['branch'],files=len(files),source_files=len(source),
 historical_evidence_files=len(evidence),source_differences=different,staged=data['staged'],locks=data['locks'],
 modified=sum(x.startswith(' M ') for x in data['git_status'].splitlines()),untracked=sum(x.startswith('?? ') for x in data['git_status'].splitlines())),indent=2))
assert data['HEAD']=='8f9914a86d1f831563b457260b7f434609dbcb03' and not different and not data['staged'] and not data['locks']

"""Read-only content audit; writes only new audit records in this attempt."""
import difflib
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/analysis/2026-10-11-pi-session-repair'
PAIR = ROOT / 'results/m3/m3pi-20261011-straight-pair-04-checks'
DOCS = ['STATUS.md', 'NEXT_ACTIONS.md', 'CHATGPT_HANDOFF.md', 'docs/DEVELOPMENT_LOG.md', 'docs/DECISIONS.md']
ADDED = ['scripts/invoke_m3_pi_session.ps1', 'scripts/m3_pi_session.py', 'scripts/m3_pi_window.ps1', 'tests/test_m3_pi_session.py', 'docs/M3_PI_STRAIGHT_SESSION_REPAIR_ACTUAL_2026-10-11.md']

def read(p):
    return json.loads(p.read_text('utf-8-sig'))

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def git(*args):
    return subprocess.check_output(['git', '-c', 'core.quotepath=false', *args], cwd=ROOT).decode('utf-8')

def compare(manifest):
    missing = [p for p in manifest if not (ROOT / p).is_file()]
    changed = [p for p,h in manifest.items() if p not in missing and sha(ROOT / p) != h]
    return {'count':len(manifest), 'unchanged':len(manifest)-len(missing)-len(changed), 'missing':missing, 'changed':changed}

def write_new(p, x):
    with p.open('x', encoding='utf-8') as f:
        json.dump(x, f, ensure_ascii=False, indent=2)

before = read(OUT / 'before.json')
old = read(ROOT / 'results/m3/m3pi-20261011-straight-pair-03-checks/before.json')
source = compare(before['source'])
frozen = compare(read(PAIR / 'source-manifest-v2.json'))
prior = compare({p:h for p,h in old['evidence_sha256'].items() if p not in DOCS})
raw = compare(read(PAIR / 'raw-manifest.json'))
existing = compare(before['files'])
visible = [p for p in git('ls-files', '-z', '--cached', '--others', '--exclude-standard').split('\0') if p]
untracked = [p for p in git('ls-files', '-z', '--others', '--exclude-standard').split('\0') if p]
status = git('status','--short')
suffixes = {p:(ROOT/p).read_bytes().endswith((OUT/'backup'/p).read_bytes()) for p in DOCS}
staged = git('diff','--cached','--name-only')
locks = [str(p.relative_to(ROOT)) for p in (ROOT/'.git').rglob('*.lock')]
links = re.findall(r'\]\(([^)]+)\)', (ROOT/ADDED[-1]).read_text('utf-8'))
missing_links = [p for p in links if not (ROOT/'docs'/p).exists() and 'preservation-after.json' not in p and 'changes.diff' not in p]
audit = {
    'utc':datetime.now(timezone.utc).isoformat(), 'HEAD_before':before['head'],
    'HEAD_after':git('rev-parse','HEAD').strip(), 'branch':git('branch','--show-current').strip(),
    'git_before':before['status'], 'git_after':status,
    'counts':{'visible_before':len(before['files']),'visible_after':len(visible),
              'tracked_modified_after':sum(1 for s in status.splitlines() if s[:2]==' M'),
              'untracked_files_after':len(untracked),'staged':len(staged.splitlines()),'locks':len(locks)},
    'existing_visible':existing, 'new_visible':sorted(set(visible)-set(before['files'])),
    'source_original_308':source, 'source_actual_312':frozen,
    'prior_evidence_excluding_five_accumulated_docs':prior, 'actual_raw_84':raw,
    'old_document_bytes_preserved_as_suffix':suffixes,
    'missing_report_links':missing_links, 'locks':locks,
    'remote_main':'NOT_VERIFIED','git_mutations':0,
}
ok = (audit['HEAD_before']==audit['HEAD_after'] and not staged and not locks and
      set(existing['changed'])==set(DOCS) and not existing['missing'] and
      set(audit['new_visible'])==set(ADDED) and all(suffixes.values()) and not missing_links and
      all(not v['changed'] and not v['missing'] for v in [source,frozen,prior,raw]))
audit['status']='PASS' if ok else 'REVIEW_REQUIRED'
write_new(OUT/'preservation-after.json',audit)

diff=[]
for p in ADDED:
    diff.extend(difflib.unified_diff([], (ROOT/p).read_text('utf-8').splitlines(True), fromfile='/dev/null', tofile=p))
for p in DOCS:
    diff.extend(difflib.unified_diff((OUT/'backup'/p).read_text('utf-8').splitlines(True), (ROOT/p).read_text('utf-8').splitlines(True),fromfile='before/'+p,tofile='after/'+p))
for p in ['scripts/m3_pi_window.ps1','tests/test_m3_pi_session.py']:
    diff.extend(difflib.unified_diff((PAIR/'execution-sources'/p).read_text('utf-8').splitlines(True),(ROOT/p).read_text('utf-8').splitlines(True),fromfile='v1/'+p,tofile='v2/'+p))
with (OUT/'changes.diff').open('x',encoding='utf-8',newline='\n') as f:
    f.writelines(diff)

files=set()
for base in [PAIR,OUT]+[ROOT/'results/m3'/f'm3pi-20261011-straight-{kind}-{attempt}{suffix}' for kind,attempt in [('baseline','04'),('baseline','05'),('candidate','05')] for suffix in ['','-checks','-server']]:
    if base.is_dir():
        for p in base.rglob('*'):
            if p.is_file(): files.add(p)
files.update(ROOT/p for p in ADDED+DOCS)
write_new(PAIR/'output-manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in sorted(files)})
print(json.dumps({k:audit[k] for k in ['status','counts','new_visible','existing_visible','source_original_308','source_actual_312','prior_evidence_excluding_five_accumulated_docs','actual_raw_84','old_document_bytes_preserved_as_suffix','missing_report_links']},ensure_ascii=False,indent=2))
print('Output manifest:',len(files),'files; excluded its own hash.')
assert ok, 'FINAL_PRESERVATION_REVIEW_REQUIRED'

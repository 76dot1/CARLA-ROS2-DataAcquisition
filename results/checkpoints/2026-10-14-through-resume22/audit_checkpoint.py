"""Read-only project inventory for the approved 2026-10-14 checkpoint.

No simulator, inference, installs, or Git mutations. Outputs go only to this
new checkpoint directory. Extended Windows paths cover Git long-path omissions.
"""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import subprocess
import zipfile

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
REL=OUT.relative_to(ROOT).as_posix()
SETS=json.loads((OUT/'git-sets-before.json').read_text())
TRACKED=set(SETS['tracked']);UNTRACKED=set(SETS['untracked'])
SCAN=Path('\\\\?\\'+str(ROOT)) if os.name=='nt' else ROOT


def classify(name,size):
    p=Path(name);parts=p.parts;ext=p.suffix.lower()
    if name in TRACKED or name in UNTRACKED:return 'GIT_CANDIDATE','Project tracked/untracked source, configuration, tests, documentation'
    if name.startswith('results/dependencies/'):
        return 'EXTERNAL_DEPENDENCY','Pinned upstream ScenarioRunner; restore by repository and exact commit'
    if '__pycache__' in parts or ext in ('.pyc','.pyo'):
        return 'EXCLUDED_WITH_REASON','Regenerable Python cache; preserved locally'
    if name.startswith(('tmp/','results/work_handoff/','results/presentation_handoff/','results/checkpoints/')):
        return 'EXCLUDED_WITH_REASON','Existing temporary/export/checkpoint copy; preserved with hash, not canonical project source'
    if any(x in ('tmp','temp','before','before-documents','restore','session-fixtures','__pycache__')
           or x.startswith(('tmp','before-','saved-source','source-snapshot','prechange','pre-change')) for x in parts):
        return 'EXCLUDED_WITH_REASON','Temporary test fixture or pre-change duplicate; original retained'
    if any(x in ('source','source_snapshot','source-snapshots','backup','backups','after') for x in parts[2:]):
        return 'LOCAL_ONLY_EVIDENCE','Historical source snapshot/backup; current source separately committed'
    if name.startswith('results/'):
        if ext in ('.py','.ps1','.sh','.md','.xosc','.yaml','.yml','.toml','.ini') and size<=2*1024**2:
            return 'GIT_CANDIDATE','Small analysis/reproduction script, configuration or report'
        if ext=='.json' and size<=2*1024**2:
            return 'GIT_CANDIDATE','Small evidence receipt, result or manifest (historical approvals are NOT reusable)'
        if ext in ('.txt','.log','.csv','.tsv','.svg') and size<=256*1024 and name.startswith('results/analysis/'):
            return 'GIT_CANDIDATE','Small analysis or offline verification evidence'
        return 'LOCAL_ONLY_EVIDENCE','Raw sensor data/images/video/logs/dump or large evidence; no verified offsite backup'
    return 'LOCAL_ONLY_EVIDENCE','Existing ignored local project evidence; original retained, not uploaded'


def main():
    rows=[]
    for base,dirs,files in os.walk(SCAN,followlinks=False):
        relative=Path(base).relative_to(SCAN).as_posix()
        dirs[:]=[d for d in dirs if d!='.git' and not Path(base,d).is_symlink()
                 and (Path(relative)/d).as_posix()!=REL]
        for filename in files:
            p=Path(base)/filename;name=p.relative_to(SCAN).as_posix()
            if name.startswith(REL+'/'):continue
            st=p.stat()
            kind,reason=classify(name,st.st_size)
            rows.append({'path':name,'bytes':st.st_size,'mtime_ns':st.st_mtime_ns,
                'git_before':'tracked' if name in TRACKED else 'untracked' if name in UNTRACKED else 'ignored_or_nested',
                'classification':kind,'reason':reason,'backup':'NOT_VERIFIED' if kind not in ('GIT_CANDIDATE',) else 'PENDING_COMMIT'})
    def digest(row):
        try:
            p=SCAN/row['path'];h=hashlib.sha256()
            with p.open('rb') as stream:
                for block in iter(lambda:stream.read(4*1024**2),b''):h.update(block)
            st=p.stat()
            if (st.st_size,st.st_mtime_ns)!=(row['bytes'],row['mtime_ns']):raise RuntimeError('CHANGED_DURING_HASH')
            row['sha256']=h.hexdigest()
        except Exception as exc:row['hash_error']=type(exc).__name__+':'+str(exc)
        return row
    with (OUT/'all-files-before.jsonl').open('x',encoding='utf8') as f,ThreadPoolExecutor(max_workers=4) as pool:
        for i,row in enumerate(pool.map(digest,rows),1):
            f.write(json.dumps(row,ensure_ascii=False)+'\n')
            if i%4000==0:print('Hashed',i,'of',len(rows),flush=True)
    groups=defaultdict(lambda:{'files':0,'bytes':0});errors=[]
    for r in rows:
        key=r['classification'];groups[key]['files']+=1;groups[key]['bytes']+=r['bytes']
        if r.get('hash_error'):errors.append(r)
    print(json.dumps({'groups':dict(groups),'hash_errors':len(errors)},indent=2),flush=True)
    (OUT/'inventory-summary-before.json').write_text(json.dumps({'groups':dict(groups),'errors':errors},indent=2),encoding='utf8')
    # Complete canonical working-tree source snapshot, separate from Git index.
    with zipfile.ZipFile(OUT/'canonical-working-tree-before.zip','x',compression=zipfile.ZIP_DEFLATED) as z:
        for name in sorted(TRACKED|UNTRACKED):
            p=SCAN/name
            if p.is_file():z.write(p,arcname=name)
    actual=json.loads((ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-19/actual-evidence-final-sha256.json').read_text())
    bypath={r['path']:r for r in rows}
    matches={p:bool(p in bypath and bypath[p].get('sha256','').lower()==h.lower()) for p,h in actual.items()}
    assert len(matches)==194 and all(matches.values()),'RESUME19_RAW_HASH_MISMATCH'
    (OUT/'resume19-194-verification.json').write_text(json.dumps(matches,indent=2),encoding='utf8')
    (OUT/'candidate-paths.json').write_text(json.dumps(sorted(r['path'] for r in rows if r['classification']=='GIT_CANDIDATE'),ensure_ascii=False,indent=2),encoding='utf8')
    print('Snapshot saved; resume19 original194 SHA256 verified',flush=True)


if __name__=='__main__':main()

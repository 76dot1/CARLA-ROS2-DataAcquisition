"""Check original working-tree preservation and prepare explicit Git paths."""
import hashlib
import json
import os
from pathlib import Path
import zipfile

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
DEST=ROOT/'docs/checkpoints/2026-10-14'
SCAN=Path('\\\\?\\'+str(ROOT)) if os.name=='nt' else ROOT
allowed={'.gitattributes','CHATGPT_HANDOFF_V2.md','PROJECT.md','STATUS.md','NEXT_ACTIONS.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md'}
rows=[json.loads(s) for s in (OUT/'all-files-before.jsonl').read_text().splitlines()]
unexpected=[];changed=[]
for r in rows:
    p=SCAN/r['path']
    if not p.is_file():unexpected.append({'path':r['path'],'reason':'MISSING'});continue
    st=p.stat()
    if (st.st_size,st.st_mtime_ns)!=(r['bytes'],r['mtime_ns']):
        digest=hashlib.sha256(p.read_bytes()).hexdigest()
        if digest!=r['sha256']:
            changed.append(r['path'])
            if r['path'] not in allowed:unexpected.append({'path':r['path'],'reason':'BYTES_CHANGED'})
history={}
with zipfile.ZipFile(OUT/'canonical-working-tree-before.zip') as z:
    for name in z.namelist():
        old=z.read(name);new=(ROOT/name).read_bytes()
        history[name]=old in new if name in allowed else old==new
assert all(history.values()) and not unexpected,(unexpected,[p for p,v in history.items() if not v])
v1=(ROOT/'CHATGPT_HANDOFF.md').read_bytes()
assert len(v1)==519340 and hashlib.sha256(v1).hexdigest()=='fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94'
original=json.loads((ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-19/actual-evidence-final-sha256.json').read_text())
matches={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==sha for p,sha in original.items()}
assert len(matches)==194 and all(matches.values())
result={'checked_existing_files':len(rows),'unexpected_changes':unexpected,'allowed_document_additions':changed,
    'canonical_originals_preserved':len(history),'v2_original_bytes_contained':history['CHATGPT_HANDOFF_V2.md'],
    'v1_bytes':len(v1),'v1_sha256':hashlib.sha256(v1).hexdigest(),'resume19_rehashed_matches':len(matches),
    'method':'All original files hashed before; all final size/mtime checked, changed metadata rehashed; canonical751 original bytes compared to pre-edit ZIP; resume19 194 rehashed again.',
    'tests':'NOT_RUN'}
(DEST/'preservation-before-stage.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
paths=set(json.loads((OUT/'selected-paths.json').read_text()))
paths.update(p.relative_to(ROOT).as_posix() for p in DEST.iterdir() if p.is_file())
paths.add('docs/GIT_CHECKPOINT_2026-10-14.md')
paths.update(p.relative_to(ROOT).as_posix() for p in OUT.glob('*.py'))
paths.add('docs/checkpoints/2026-10-14/staging-selection.json')
paths=sorted(paths)
(DEST/'staging-selection.json').write_text(json.dumps(paths,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
assert all((ROOT/p).is_file() for p in paths)
assert not any(p.startswith('results/dependencies/') or '/.git/' in p or p.endswith(('.zip','.dmp','.bgra','.zlib')) for p in paths)
(OUT/'stage-paths.nul').write_bytes(b''.join(p.encode('utf8')+b'\0' for p in paths))
print(json.dumps({'preservation':result,'explicit_stage_paths':len(paths)},ensure_ascii=False,indent=2))

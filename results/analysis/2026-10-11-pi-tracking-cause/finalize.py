"""Only audit inputs used by this analysis and accumulated docs; no historical rescan."""
from analyze import *
import re
from datetime import datetime,timezone
inputs=read(HERE/'input-manifest.json');before=read(HERE/'before.json')
changed=[p for p,h in inputs.items() if sha(ROOT/p)!=h]
docs={p:(ROOT/p).read_bytes().endswith((HERE/'before-docs'/p).read_bytes()) for p in before['docs']}
visible=[p for p in subprocess.check_output(['git','ls-files','-z','--cached','--others','--exclude-standard'],cwd=ROOT).decode().split('\0') if p]
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
status=subprocess.check_output(['git','-c','core.quotepath=false','status','--short'],cwd=ROOT).decode()
report=ROOT/'docs/M3_PI_TRACKING_CAUSE_AND_NEXT_POLICY_2026-10-11.md'
links=re.findall(r'\]\(([^)]+)\)',report.read_text('utf-8'))
missing=[p for p in links if not p.startswith('https:') and not (report.parent/p).exists() and 'preservation-after.json' not in p]
new=sorted(set(visible)-set(before['visible']));lost=sorted(set(before['visible'])-set(visible))
old_status=set(before['status'].splitlines());new_status=set(status.splitlines())
ok=not changed and all(docs.values()) and head==before['head'] and not lost and not missing and new==['docs/M3_PI_TRACKING_CAUSE_AND_NEXT_POLICY_2026-10-11.md']
save('preservation-after.json',dict(status='PASS' if ok else 'REVIEW_REQUIRED',utc=datetime.now(timezone.utc).isoformat(),
    input_files=len(inputs),input_changes=changed,old_document_bytes_preserved=docs,head_before=before['head'],head_after=head,
    visible_before=len(before['visible']),visible_after=len(visible),new_visible=new,missing_visible=lost,
    git_status_added=sorted(new_status-old_status),git_status_removed=sorted(old_status-new_status),missing_report_links=missing,
    verification_scope='Used analysis inputs only; no full source/evidence audit',actual=0,policy_implementation=0,commit_push=0,remote_main='NOT_VERIFIED'))
save('visual-review.json',dict(reviewed_selected_pngs=['figures/actual-comparison.png','figures-v3/first-crossing.png'],
    status='SELECTED_FIGURES_READABLE',notes='Other draft rasterizations had partial text rendering; not linked as final figures. Raw data/calculations unchanged.'))
files=[p for p in HERE.rglob('*') if p.is_file()]+[report]+[ROOT/p for p in before['docs']]
save('output-manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in files})
print(json.dumps(dict(status='PASS' if ok else 'REVIEW_REQUIRED',inputs=len(inputs),changes=changed,old_document_bytes=docs,new_visible=new,missing_links=missing),ensure_ascii=False,indent=2))
assert ok

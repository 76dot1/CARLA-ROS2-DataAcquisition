"""Trim only the extra EOF blank line in this recovery's appended doc blocks."""
from pathlib import Path
import hashlib,json,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent.parents[2]
path=HERE/'documentation-edits.json';edits=json.loads(path.read_text('utf-8'));fixed=[]
for item in edits:
    if item['path'] not in ['docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']:continue
    p=ROOT/item['path'];old=p.read_bytes();assert hashlib.sha256(old).hexdigest()==item['new_sha256']
    new=old.rstrip(b'\n')+b'\n';original=(HERE.parent/'documents-before'/item['path']).read_bytes();assert new.startswith(original)
    p.write_bytes(new);fixed.append(dict(path=item['path'],prior_new_sha256=item['new_sha256'],bytes_trimmed=len(old)-len(new)))
    item['new_sha256']=hashlib.sha256(new).hexdigest()
path.write_text(json.dumps(edits,ensure_ascii=False,indent=2),encoding='utf-8')
result=subprocess.run(['git','diff','--check'],cwd=ROOT,encoding='utf-8',capture_output=True)
with (HERE/'diff-check.json').open('x',encoding='utf-8') as f:json.dump(dict(initial_issues=['docs/DECISIONS.md: new blank line at EOF','docs/DEVELOPMENT_LOG.md: new blank line at EOF'],fixes=fixed,final_exit=result.returncode,stdout=result.stdout,stderr=result.stderr),f,ensure_ascii=False,indent=2)
assert result.returncode==0,result.stdout
print('git diff --check exit0; only newly appended EOF blank lines corrected; old bytes preserved')

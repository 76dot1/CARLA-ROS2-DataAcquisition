"""Classify the frozen inventory, select small canonical evidence, flag secrets.
Does not stage/commit or modify project files. Security findings omit values.
"""
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
rows=[json.loads(s) for s in (OUT/'all-files-before.jsonl').read_text().splitlines()]
for r in rows:
    p=Path(r['path']);parts=p.parts
    if r['git_before']!='ignored_or_nested' or r['classification']!='GIT_CANDIDATE':continue
    if any(x in ('snapshot','execution-sources','documents-before','originals','preserved-originals') or 'checkpoint-' in x for x in parts):
        r.update(classification='LOCAL_ONLY_EVIDENCE',reason='Historical exact source snapshot/checkpoint duplicate; current source committed separately')
    elif any(x.startswith(('test_','test-','integration-','cli-')) or x in ('result with space','pair') for x in parts[3:-1]):
        r.update(classification='EXCLUDED_WITH_REASON',reason='Generated test/invocation fixture output; tests and canonical result separately preserved')
    elif p.suffix=='.json' and r['bytes']>256*1024 and p.name not in ('result.json','comparison.json','source-manifest.json','weather-evidence.json','verification-summary.json'):
        r.update(classification='LOCAL_ONLY_EVIDENCE',reason='Large per-frame/derived array or duplicate evidence; retain original and SHA256')

selected=sorted(r['path'] for r in rows if r['classification']=='GIT_CANDIDATE')
findings=[];binary=[]
patterns={
    'PRIVATE_KEY':r'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----',
    'GITHUB_TOKEN':r'\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})\b',
    'AWS_ACCESS_KEY':r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b',
    'OPENAI_STYLE_KEY':r'\bsk-(?:proj-)?[A-Za-z0-9_-]{35,}',
    'BEARER_LITERAL':r'(?i)bearer\s+[A-Za-z0-9._-]{30,}',
    'CREDENTIAL_LITERAL':r'''(?i)(?:password|passwd|api_key|access_token|client_secret)["']?\s*[:=]\s*["'][^"'\n]{8,}["']''',
    'URL_CREDENTIAL':r'https?://[^\s/:]+:[^\s/@]+@',
}
for name in selected:
    p=ROOT/name;data=p.read_bytes()
    if len(data)>40*1024**2:raise ValueError('Oversized Git candidate:'+name)
    if p.name.startswith('.env') and p.name!='.env.example':findings.append({'path':name,'reason':'ENV_FILE'})
    try:text=data.decode('utf-16') if data.startswith((b'\xff\xfe',b'\xfe\xff')) else data.decode('utf-8-sig')
    except UnicodeError:
        binary.append({'path':name,'bytes':len(data)});continue
    for kind,pattern in patterns.items():
        for m in re.finditer(pattern,text):
            findings.append({'path':name,'line':text.count('\n',0,m.start())+1,'reason':kind})

# Explicit file references in documents (not incomplete examples or globs).
byname={r['path']:r for r in rows};refs=[];seen=set()
documents=[ROOT/'CHATGPT_HANDOFF_V2.md',ROOT/'CHATGPT_HANDOFF.md',*[p for p in (ROOT/'docs').rglob('*.md')]]
regex=r'''(?:src|scripts|tests|config|docs|tools|results)/[A-Za-z0-9_./-]+?\.(?:jsonl|json|py|ps1|sh|md|txt|log|csv|tsv|xml|xosc|yaml|yml|toml|ini|png|jpg|jpeg|bgra|zlib|dmp)(?![A-Za-z0-9_])'''
for document in documents:
    text=document.read_text(encoding='utf-8-sig')
    for m in re.finditer(regex,text):
        name=m.group().rstrip('.,;:');key=(str(document.relative_to(ROOT)),name)
        if key in seen:continue
        seen.add(key)
        exists=(ROOT/name).exists()
        refs.append({'document':key[0],'reference':name,'exists':exists,
            'classification':byname.get(name,{}).get('classification','DIRECTORY_REFERENCE' if (ROOT/name).is_dir() else 'HISTORICAL_OR_EXAMPLE_REFERENCE_NOT_RESOLVED')})

# Source/config paths embedded in source/input manifests, including historical
# versions. Existence/coverage, not a claim that current code matches old hashes.
manifest_refs=[]
for r in rows:
    p=ROOT/r['path']
    if p.suffix!='.json' or not any(s in p.name for s in ('manifest','sha256')) or r['bytes']>5*1024**2:continue
    if r['classification'] in ('EXTERNAL_DEPENDENCY','EXCLUDED_WITH_REASON'):continue
    try:data=json.loads(p.read_text(encoding='utf-8-sig'))
    except (ValueError,UnicodeError):continue
    def walk(v):
        if isinstance(v,dict):
            for k,item in v.items():
                if re.match(r'^(src|config|scripts|tests|tools)/',str(k)):
                    manifest_refs.append({'manifest':r['path'],'reference':k,'exists':(ROOT/k).is_file(),
                        'classification':byname.get(k,{}).get('classification','HISTORICAL_REFERENCE_NOT_RESOLVED')})
                walk(item)
        elif isinstance(v,list):
            for item in v:walk(item)
    walk(data)

for name,data in [('selected-paths.json',selected),('security-review.json',{'findings':findings,'binary_candidates':binary,'files_scanned':len(selected)}),
                  ('document-references.json',refs),('manifest-references.json',manifest_refs)]:
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
with (OUT/'classified-before.jsonl').open('w',encoding='utf8') as f:
    for r in rows:f.write(json.dumps(r,ensure_ascii=False)+'\n')
groups=defaultdict(lambda:{'files':0,'bytes':0})
for r in rows:
    groups[r['classification']]['files']+=1;groups[r['classification']]['bytes']+=r['bytes']
print(json.dumps({'groups':dict(groups),'security_findings':len(findings),'binary_candidates':len(binary),
    'explicit_document_references':len(refs),'source_manifest_references':len(manifest_refs),
    'missing_code_references':sorted(set(r['reference'] for r in refs+manifest_refs if not r['exists'] and r['reference'].startswith(('src/','scripts/','tests/','config/','tools/'))))},ensure_ascii=False,indent=2))

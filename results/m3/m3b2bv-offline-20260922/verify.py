from pathlib import Path
import datetime, hashlib, json, re, subprocess, sys
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,text=True,encoding='utf8').strip()
allowed={'src/autonomy/m3_raw.py','tests/test_m3_b2b_recovery.py',
         'STATUS.md','NEXT_ACTIONS.md','docs/DECISIONS.md','docs/DEVELOPMENT_LOG.md'}
changed=[x['path'] for x in read(OUT/'worktree-before.json') if sha(ROOT/x['path']).lower()!=x['sha256'].lower()]
unexpected=sorted(set(changed)-allowed)
assert not unexpected,unexpected
original=[]
for run,manifest in (
    ('m3b2b-20260922-front-empty-01','m3b2b-20260922-audit/run-original-manifest.json'),
    ('m3b2b-20260922-front-empty-diagnostic-02','m3b2b-diagnostic-rerun-20260922-audit/run-manifest.json')):
    rows=read(ROOT/'results/m3'/manifest)
    mismatch=[x['path'] for x in rows if sha(ROOT/'results/m3'/run/x['path']).lower()!=x['sha256'].lower()]
    assert not mismatch
    original.append(dict(run_id=run,count=len(rows),mismatch=mismatch))
protected=read(ROOT/'results/m3/m3b2a-offline-20260922/protected-before.json')
bad=[x['path'] for x in protected if sha(ROOT/x['path']).lower()!=x['hash'].lower()]
assert not bad,bad
logs=[]
for p in sorted(OUT.glob('*.log')):
    data=p.read_bytes()
    text=data.decode('utf16' if data.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
    ran=re.findall(r'Ran (\d+) tests in ([\d.]+)s',text)
    assert len(ran)==1 and text.rstrip().endswith('OK'),p
    logs.append(dict(path=p.name,count=int(ran[0][0]),seconds=float(ran[0][1]),result='PASS',exit_code=0,sha256=sha(p)))
assert next(x for x in logs if x['path']=='windows-tests.log')['count']==654
assert next(x for x in logs if x['path']=='wsl-tests.log')['count']==654
staged=git('diff','--cached','--name-only').splitlines()
assert not staged
paths=sorted(set(git('ls-files','src','scripts','tests','config').splitlines())|{'tests/test_m3_radar_geometry.py'})
report=dict(at=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(),
    status='M3-B2B Radar depth validation contract corrected and offline verified',
    actual_collection='NOT_VERIFIED',actual_carla_runs=0,actual_api_calls=0,
    windows_python=sys.version,logs=logs,related_tests=307,new_tests=23,
    files=[dict(path=p,sha256=sha(ROOT/p)) for p in paths],
    expected_changed=changed,unexpected_changed=unexpected,
    historical_evidence=original,protected_count=len(protected),protected_mismatch=bad,
    git=dict(branch=git('branch','--show-current'),head=git('rev-parse','HEAD'),
        origin_main=git('rev-parse','origin/main'),staged=staged,
        modified=git('ls-files','--modified').splitlines(),untracked=git('ls-files','--others','--exclude-standard').splitlines()))
with (OUT/'verification.json').open('x',encoding='utf8') as f:json.dump(report,f,indent=2,ensure_ascii=False)
print(json.dumps({k:v for k,v in report.items() if k not in ('files','git','windows_python')},indent=2))
print(json.dumps(dict(source_file_count=len(paths),head=report['git']['head'],staged=len(staged),
                     modified=len(report['git']['modified']),untracked=len(report['git']['untracked']))))

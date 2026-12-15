"""Record this authorized pair and freeze existing files; does not launch anything."""
from pathlib import Path
import hashlib,json,subprocess,sys,shutil
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_pi_straight import compare_plans
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,x):
    with p.open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2)
prior=read(ROOT/'results/analysis/2026-10-11-pi-candidate2-offline/preservation-after.json')
assert all(sha(ROOT/p)==h for p,h in prior['source_config_test_hashes'].items())
assert sha(ROOT/'CHATGPT_HANDOFF.md')==prior['v1']['sha256']
files=[p for p in subprocess.check_output(['git','ls-files','-z','--cached','--others','--exclude-standard'],cwd=ROOT).decode().split('\0') if p]
status=subprocess.check_output(['git','-c','core.quotepath=false','status','--short','--untracked-files=all'],cwd=ROOT).decode()
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert head=='8f9914a86d1f831563b457260b7f434609dbcb03'
assert not list((ROOT/'.git').rglob('*.lock'))
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT).strip()
evidence=read(ROOT/'results/analysis/2026-10-11-pi-candidate2-offline/before.json')['evidence']
assert all(sha(ROOT/p)==h for p,h in evidence.items())
save(HERE/'before.json',dict(head=head,status=status,files={p:sha(ROOT/p) for p in files},evidence=evidence,
                            started_utc=datetime.now(timezone.utc).isoformat()))
for p in ['CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']:
    dest=HERE/'before-docs'/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/p).read_bytes())
sources=sorted(p for folder in ['src','config','scripts','tests'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in ('.py','.json','.ps1'))
manifest={p.relative_to(ROOT).as_posix():sha(p) for p in sources}
save(HERE/'source-manifest.json',manifest)
for p in sources:
    dest=HERE/'execution-sources'/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes())
b=read(ROOT/'config/m3_pi_straight_baseline.json');c=read(ROOT/'config/m3_pi_straight_candidate2.json')
pair=compare_plans(b,c)
gate=ROOT/'results/m3/m3pi-20261011-candidate2-baseline-01-checks/completion-gate.json'
for kind,policy in [('baseline','baseline'),('candidate','candidate2')]:
    run='m3pi-20261011-candidate2-'+kind+'-01'
    s=dict(Scope='AUTHORIZED_PI_PILOT',Root=str(ROOT),RunId=run,Policy=policy,
        SourceManifest=str(HERE/'source-manifest.json'),PowerShell='C:/Users/thk0631/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe',
        Python='D:/CARLA/client-check/Scripts/python.exe',UserReady=True,UserReadyText='이번 두 실행을 관찰할 준비가 됐습니다',
        BaselineGate=None if kind=='baseline' else str(gate))
    for k,suffix in [('Checks','-checks'),('Server','-server'),('Raw','')]:
        p=ROOT/'results/m3'/(run+suffix);assert not p.exists(),p;s[k]=str(p)
    Path(s['Checks']).mkdir()
    save(HERE/(kind+'-session.json'),s)
approval=Path('C:/Users/thk0631/.codex/attachments/a50bfe8c-d25f-46a9-b481-64c66a320c68/붙여넣은 텍스트.txt')
save(HERE/'execution-policy.json',dict(approval_path=str(approval),approval_sha256=sha(approval),user_ready=True,
    max_server_starts=3,max_baseline_runners=1,max_candidate2_runners=1,performance_retries=0,
    infrastructure_recovery_limit=1,controller_changes_allowed=False,pair=pair,source_count=len(sources),
    prior_offline_tests=141,repeated_now=False,source_hashes_identical_to_verified=True))
print(json.dumps(dict(status='PREFLIGHT_FILES_PASS',head=head,visible=len(files),sources=len(sources),pair=pair)))

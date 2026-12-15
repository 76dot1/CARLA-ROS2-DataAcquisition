"""Cumulative repository documentation and non-destructive preservation audit."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'src'))
from autonomy.pi_trial_io import write_json_new
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],encoding='utf-8')
before=json.loads((HERE/'before.json').read_text('utf-8'))
docs=['STATUS.md','NEXT_ACTIONS.md','CHATGPT_HANDOFF.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']
common='''# 2026-10-10 직선 PI 파일럿 사전검사 중단 — BLOCKED_PRECHECK / NOT_RUN

이번 최대 Baseline 1회 + Candidate 1회 승인은 공통 검사에서 중단했다. **Baseline 실제 주행 0회 / Candidate 실제 주행 0회**다. 준비용 전용 CARLA 서버 1회 시작 후 첫 `get_server_version()`에서 30초 RPC timeout(exit 1)이 발생했다. 차량·센서 생성/지도 변경/world.tick/runner/양의 throttle은 0회다. Candidate는 `NOT_RUN_BASELINE_GATE_FAILED`, 후보 성능은 NOT_RUN이다. 원인은 NOT_CONFIRMED이며 서버와 검사기의 실행 환경 차이를 우선 진단해야 한다.

303개 소스·설정·테스트 SHA256이 최종 오프라인 검사와 일치하고 설정 차이는 적분 정책 하나다. 기존 528개 고유 테스트 범위/최종35 PASS/저장167명령 회귀는 이전 오프라인 근거이며 이번 재실행이 아니다. 실제 차체·physics·센서 READY·초기조건과 고정 평가창은 미검증/미실행으로 유지한다.

서버 PID8984를 실행파일·생성시각·포트 소유권으로 확인하고 WM_CLOSE 1회로 정상 종료했다. 서버 exit0, 관련 프로세스0/포트 해제 확인. 강제종료·재시도·추가 주행 없음. `src/scripts/config/tests` 변경0, 기존 근거/미커밋 작업/과거 판정 보존. HEAD main `8f9914a86d1f831563b457260b7f434609dbcb03`; 원격 main NOT_VERIFIED, OneDrive OUT_OF_SCOPE.

10/10 Baseline Endpoint PASS와 후보 Urban 기능 PASS/공식 성능 NOT_EVALUATED/종합D를 유지한다. 기본 Controller는 Baseline, Overshoot/신호 ROI OPEN, 곡선 lead RESEARCH/PAUSED, M3 전체·M4·M5 미완료다. 속도·추종·제동 개선 효과에 대한 새 실측 결론은 없다.

**다음 행동 하나:** 차량 주행 없이 새 소유 서버1회 + 동일 호스트 실행 환경에서 읽기 전용 localhost RPC 진단1회 + 정상 종료만 승인할지 검토한다. 자동 반복·설치·제어 수정은 포함하지 않는다. 진단 뒤 직선 주행 재개는 별도 확인한다. 현재 승인으로 자동 재개하지 않는다.

상세: REPORT_LINK. 증거: `results/m3/m3pi-20261010-straight-pilot-checks/final-assessment.json`, `preservation-after.json`; 형식은 새 직선 파일럿 판정이며 과거 Urban 재판정이 아니다.

---

'''
for n in docs:
 original=(HERE/'documents-before'/n).read_bytes()
 if (ROOT/n).read_bytes()!=original:raise RuntimeError('DOCUMENT_CHANGED_BEFORE_APPEND: '+n)
 link='[신규 보고서](M3_PI_STRAIGHT_PILOT_2026-10-10.md)' if n.startswith('docs/') else '[신규 보고서](docs/M3_PI_STRAIGHT_PILOT_2026-10-10.md)'
 (ROOT/n).write_bytes(common.replace('REPORT_LINK',link).encode('utf-8')+original)
unexpected=[];missing=[];changed=[];preserved={}
for n,h in before['all_git_visible_files'].items():
 p=ROOT/n
 if not p.is_file():missing.append(n)
 elif sha(p)!=h:
  changed.append(n)
  if n not in docs:unexpected.append(n)
for n in docs:preserved[n]=(ROOT/n).read_bytes().endswith((HERE/'documents-before'/n).read_bytes())
source_bad=[n for n,h in before['source_manifest'].items() if sha(ROOT/n)!=h]
evidence_bad=[n for n,h in before['old_evidence_sha256'].items() if not (ROOT/n).exists() or sha(ROOT/n)!=h]
after=git('status','--porcelain=v1','-uall');staged=git('diff','--cached','--name-only');locks=[str(p) for p in (ROOT/'.git').rglob('*.lock')]
diff=subprocess.run(['git','diff','--check'],capture_output=True,text=True)
receipt=dict(status='PASS' if not any((unexpected,missing,source_bad,evidence_bad,staged,locks,diff.returncode)) and all(preserved.values()) else 'FAIL',
 recorded_utc=datetime.now(timezone.utc).isoformat(),HEAD=git('rev-parse','HEAD').strip(),branch=git('branch','--show-current').strip(),
 git_before=before['git_status'],git_after=after,
 counts_before={'modified':11,'untracked':116},counts_after=dict(modified=sum(x.startswith(' M ') for x in after.splitlines()),untracked=sum(x.startswith('?? ') for x in after.splitlines())),
 git_visible_files_checked=len(before['all_git_visible_files']),changed=changed,unexpected_changes=unexpected,missing=missing,
 document_original_bytes_preserved=preserved,source_config_test_files_checked=len(before['source_manifest']),source_changes=source_bad,
 old_evidence_files_checked=len(before['old_evidence_sha256']),old_evidence_changes=evidence_bad,
 staged=staged,locks=locks,diff_check_exit_code=diff.returncode,diff_check_output=diff.stdout+diff.stderr,
 actual_driving_runs={'baseline':0,'candidate':0},server_starts=1,source_code_modifications=0,
 remote_main='NOT_VERIFIED',OneDrive='OUT_OF_SCOPE',commit_push_stage=False)
assert receipt['HEAD']==before['HEAD']
write_json_new(HERE/'preservation-after.json',receipt)
roots=[HERE,ROOT/'results/m3/m3pi-20261010-straight-baseline-01-checks',ROOT/'results/m3/m3pi-20261010-straight-baseline-01-server']
paths=[p for base in roots for p in base.rglob('*') if p.is_file()]
paths+=[ROOT/'docs/M3_PI_STRAIGHT_PILOT_2026-10-10.md']
write_json_new(HERE/'output-manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)})
print(json.dumps({k:v for k,v in receipt.items() if k not in ('git_before','git_after')},indent=2))
assert receipt['status']=='PASS'

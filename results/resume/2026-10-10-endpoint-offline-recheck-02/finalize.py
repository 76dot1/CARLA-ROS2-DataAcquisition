"""Accumulate offline recheck results and verify preservation; no runtime use."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,subprocess
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];os.chdir(ROOT)
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],encoding='utf-8')
def save(n,value):
 with (HERE/n).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
before=read(HERE/'before.json');a=read(HERE/'same-29/result.json');b=read(HERE/'endpoint-72/result.json')
assert a['total']==29 and a['passed']==28 and b['total']==72 and b['passed']==71
assert not a['errors'] and not a['failures'] and not b['errors'] and not b['failures']
assert all(v=='PASS' for v in a['old_error_12'].values())
docs=['STATUS.md','NEXT_ACTIONS.md','CHATGPT_HANDOFF.md','docs/DEVELOPMENT_LOG.md']
block='''# 2026-10-10 최신 — Endpoint 현재 구현 오프라인 재검증 완료

사용자가 재요청한 범위는 임시폴더 ERROR12 재확인과 Endpoint 종료 조건 분리의 오프라인 구현·검증까지다. 현재 종료 분리는 이미 구현돼 있어 재구현/되돌리기 없이 새 검사만 수행했다. **동일29개=28PASS/FAIL0/ERROR0/SKIP1, Endpoint 포함72개=71PASS/FAIL0/ERROR0/SKIP1, 각각 exit0.** 29개 ID가 원 로그와 완전 일치하며 과거ERROR12 전부 이번PASS다. 29개는72개에 포함된다. SKIP1은 이전과 같은 명시적 설치 지도 검사다.

프로젝트 내부 새 격리 TEMP/TMP/TMPDIR를 검사 프로세스에만 지정했다. 과거 실패 temp 경로는 없어 정확한 ACL 원인은 여전히 미확정이며 시스템 기본 temp를 복구했다고 주장하지 않는다. Windows 권한·전역환경·OneDrive 설정 변경0. CARLA/ROS2/모델 import를 차단했고 시도0, **이번 서버/Client/주행/추론0**이다.

기본 b_stop은 기존 B RED 종료와 fallback을 보존한다. endpoint는 명시적 전용 설정이며 B 정지만으로 성공하지 않는다. fresh GREEN2/신호 통과 뒤 정상 종점 제동, 센서·GT 각각평면/잔여거리≤0.5m, 속도≤0.2m/s, 연속시각≥1s, 차체·명령 적용·정리/복원을 모두 요구한다. 관련Endpoint22개 테스트PASS. GT 제어 대체, gain/감속/HSV/freshness 변경0. 기능 source/config/test303개 모두 작업 전과 동일하며 새 설계 변경은 없다.

기존10/10 Baseline Endpoint actual PASS와 후보Urban 기능PASS/성능NOT_EVALUATED/종합D,10/2제한PASS·01FAIL,10/3DEMO를 보존한다. 직선PI의RPC precheck BLOCKED/두 주행0회도 그대로이며 이번 재검증으로 해결되지 않았다. 기본Controller는Baseline,overshoot/ROI OPEN,curve lead RESEARCH/PAUSED,M3전체/M4/M5미완료다.

HEAD main `8f9914a86d1f831563b457260b7f434609dbcb03`, 시작modified11/untracked117/staged0/lock0. 원격main NOT_VERIFIED/OneDrive OUT_OF_SCOPE,commit/push/설치/튜닝/Notion0. 기존636개파일·별도증거82개와 과거FAIL/원테스트10개 해시를 대조한다. 문서4개는 이전바이트를 보존해 누적하고 기능파일은 수정하지 않았다.

보고서: REPORT_LINK. 새 검사근거: `results/resume/2026-10-10-endpoint-offline-recheck-02/`의 `same-29/result.json`, `endpoint-72/result.json`, `contract-review.json`, `preservation-after.json`.

**지금 사용자 행동 하나:** 재검증 보고서와 추가actual 단일 시나리오 계획을 검토한다. 기존Endpoint actual이 존재하므로 추가 실행은 별도회귀이며 최초검증으로 되돌리지 않는다. RPC연결·실제지도·센서·차체·새세션/화면 확인은 별도승인 뒤 진행할 선행조건이다. 이번 요청은 RPC진단이나 actual승인이 아니며 자동 후속작업 없이 멈춘다.

---

'''
for n in docs:
 old=(HERE/'documents-before'/n).read_bytes()
 if (ROOT/n).read_bytes()!=old:raise RuntimeError('Concurrent document edit: '+n)
 link='[Endpoint 재검증](M3_URBAN_ENDPOINT_OFFLINE_RECHECK_2026-10-10.md)' if n.startswith('docs/') else '[Endpoint 재검증](docs/M3_URBAN_ENDPOINT_OFFLINE_RECHECK_2026-10-10.md)'
 (ROOT/n).write_bytes(block.replace('REPORT_LINK',link).encode('utf-8')+old)
missing=[n for n in before['files'] if not (ROOT/n).is_file()]
changed=[n for n,h in before['files'].items() if (ROOT/n).is_file() and sha(ROOT/n)!=h]
unexpected=[n for n in changed if n not in docs]
source_changes=[n for n,h in before['source_sha256'].items() if not (ROOT/n).is_file() or sha(ROOT/n)!=h]
old_evidence_changes=[n for n,h in before['old_evidence_sha256'].items() if not (ROOT/n).is_file() or sha(ROOT/n)!=h]
preserved={n:(ROOT/n).read_bytes().endswith((HERE/'documents-before'/n).read_bytes()) for n in docs}
review=read(HERE/'contract-review.json')
fail_changes=[n for n,r in review['historical_fail_and_test_hashes'].items() if sha(ROOT/n)!=r['expected']]
status=git('status','--porcelain=v1','-uall');staged=git('diff','--cached','--name-only')
locks=[p.relative_to(ROOT).as_posix() for p in (ROOT/'.git').rglob('*.lock')]
check=subprocess.run(['git','diff','--check'],capture_output=True,text=True)
receipt=dict(status='PASS' if not any((missing,unexpected,source_changes,old_evidence_changes,fail_changes,staged,locks,check.returncode)) and all(preserved.values()) else 'FAIL',
 time_utc=datetime.now(timezone.utc).isoformat(),HEAD=git('rev-parse','HEAD').strip(),branch=git('branch','--show-current').strip(),
 git_before=before['git_status'],git_after=status,counts_before=dict(modified=11,untracked=117),
 counts_after=dict(modified=sum(x.startswith(' M ') for x in status.splitlines()),untracked=sum(x.startswith('?? ') for x in status.splitlines())),
 existing_files_checked=len(before['files']),changed=changed,unexpected_changes=unexpected,missing=missing,
 source_files_checked=len(before['source_sha256']),source_changes=source_changes,old_evidence_files_checked=len(before['old_evidence_sha256']),
 old_evidence_changes=old_evidence_changes,historical_fail_and_original_tests_checked=len(review['historical_fail_and_test_hashes']),
 historical_fail_or_test_changes=fail_changes,document_original_bytes_preserved=preserved,staged=staged,locks=locks,
 diff_check_exit_code=check.returncode,diff_check_output=check.stdout+check.stderr,
 same29=dict(total=29,passed=28,failures=0,errors=0,skips=1,exit_code=a['exit_code']),
 endpoint72=dict(total=72,passed=71,failures=0,errors=0,skips=1,exit_code=b['exit_code']),
 unique_tests=72,actual_this_task=0,source_modified_this_task=0,remote_main='NOT_VERIFIED',OneDrive='OUT_OF_SCOPE')
assert receipt['HEAD']==before['HEAD']
save('preservation-after.json',receipt)
report=ROOT/'docs/M3_URBAN_ENDPOINT_OFFLINE_RECHECK_2026-10-10.md'
paths=[p for p in HERE.rglob('*') if p.is_file()]+[report]+[ROOT/n for n in docs]
save('output-manifest.json',{p.relative_to(ROOT).as_posix():sha(p) for p in sorted(paths)})
print(json.dumps({k:v for k,v in receipt.items() if k not in ('git_before','git_after','diff_check_output')},ensure_ascii=False,indent=2))
assert receipt['status']=='PASS'

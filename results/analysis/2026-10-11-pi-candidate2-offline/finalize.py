"""Append-only history activation and precise preservation audit; no Git mutations."""
from pathlib import Path
import difflib
import hashlib
import json
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text('utf-8-sig'))
def save(name,x):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2)
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode('utf-8').rstrip('\r\n')

def activate():
    common='''# 2026-10-11 최신 — Candidate 2 오프라인 구현 완료 / 활성 HANDOFF V2

**OFFLINE IMPLEMENTED / CORE CHECKS PASS / actual NOT_RUN·성능 NOT_VERIFIED.** 새 정책 `approach_rise_continuous`를 Controller에 opt-in으로 구현했다. 센서속도·실제 시간 간격의 상승 추세와 목표 오차로 양의 적분 유입·잔량을 연속 억제한다. δ=.5m/s, Tp=.2s, τa=.1s, τI=.75s 한 세트를 고정했다. 기본 Baseline/Candidate1 이름·기존 Kp/Ki·조향·안전·신호·속도제약·종점 기준을 보존했다. 별도 Candidate2 JSON, Runner 진단 기록, 평가기 식별 및 session Policy 연결을 추가했다.

최종 핵심 **141 PASS / FAIL·ERROR·SKIP0 / exit0**(신규15+관련126). 저장된 Baseline549/Candidate1570 총1,119개 명령·stamp·내부적분 및 과거 metric/pair 판정 완전 동일. 최초 신규 수치 비교FAIL1과 Windows cp949 읽기ERROR10은 원본 로그를 남기고 신규 수치 검사/프로세스 UTF-8 옵션으로 해결했다. 기존 테스트·평가 기준 변경0. 새 저장입력 명령 재계산은 C2 실제 속도/MAE 개선 증거가 아니다.

**최신 활성 인계: `CHATGPT_HANDOFF_V2.md`. `CHATGPT_HANDOFF.md`는 V1 과거 이력 보존용**이며 519,340bytes/SHA256 fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94를 유지한다. 앞으로 새 진행 결과는 V2에 기록한다. V1·기존 상태문서 과거 내용·실험 원본을 삭제하지 않았다.

기본 Baseline/후보1 미채택·성능FAIL/양쪽 직선기능PASS, Urban Baseline Endpoint actualPASS/Urban C1종합D, Overshoot·ROI OPEN, CurveLead RESEARCH/PAUSED, M3전체/M4/M5미완료 유지. 최종35km/h는 목표, 현재20은 중간검증이다. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, 원격 main NOT_VERIFIED. 이번 CARLA서버/Client/RPC/주행·추론·설치·commit/push·Notion0.

구현·초기계수·검사·다음actual계획: `docs/M3_PI_CANDIDATE2_OFFLINE_2026-10-11.md`. 근거·최종 보존 대조: `results/analysis/2026-10-11-pi-candidate2-offline/`. 아래 과거 원문은 작성 당시 이력이다.
'''
    next_action='\n다음 한 가지: **별도 새 승인 후** 현 소스를 공통 동결한 fresh Baseline1회→조건 충족 시 Candidate2 1회의20km/h 직선 비교를 검토한다. 두 창의 최고21/GT초과1초/GT도달5초/추종8개/제동·전환·안전·종점 기준은 그대로다. 과거 실제 실행 승인·관찰 답변·source manifest·Baseline을 재사용하지 않는다. 이번에는 실행을 시작하지 않는다.\n'
    decision='\n이번 결정: 기존 분석4절의 연속 가중치/지수 감소를 한 정책으로 구현한다. C2에만 명시적4계수와 schema2를 사용하며 common 비교에서 metadata 버전만 정규화한다. session candidate2도 기존 Baseline gate를 거친다. 후보의 자동 기본값 승격은 없다. V1은 동결, V2를 활성 재개 문서로 운영한다.\n'
    entries={
        'STATUS.md':common+next_action,
        'NEXT_ACTIONS.md':common+next_action,
        'docs/DEVELOPMENT_LOG.md':common+next_action,
        'docs/DECISIONS.md':common+decision,
        'PROJECT.md':'''# 활성 인계 전환 — 2026-10-11

최신 재개 문서는 [CHATGPT_HANDOFF_V2.md](CHATGPT_HANDOFF_V2.md)다. V1 `CHATGPT_HANDOFF.md`는 원문 과거 이력 보존용이며 새 결과를 누적하지 않는다. Candidate2 opt-in 구현·핵심 오프라인141PASS, 기존1,119명령/stamp동일; actual 성능 미검증/기본Baseline 유지. 현재20km/h는 최종35km/h 목표를 향한 중간검증이다. [이번 구현 결과와 실행 대기 계획](docs/M3_PI_CANDIDATE2_OFFLINE_2026-10-11.md). 아래 문서는 작성 당시 내용을 보존한 이력이며 최신 상태는 V2/STATUS/NEXT_ACTIONS 상단을 우선한다.
''',
        'AGENTS.md':'''# 활성 HANDOFF 운영 — 2026-10-11 전환

작업 시작 시 이 규칙과 함께 루트 `CHATGPT_HANDOFF_V2.md`를 최신 활성 인계로 읽고 PROJECT.md/STATUS.md/NEXT_ACTIONS.md 및 실제 파일을 확인한다. `CHATGPT_HANDOFF.md`는 V1 과거 원문 보존용이며 이름 변경·삭제·새 결과 누적을 하지 않는다. 이후 개발 결과와 현재 진행 상태는 V2에 기록하고 필요할 때 V1/원본 보고서를 조회한다. 과거 문서의 실행 승인과 준비 답변을 새 실행 승인으로 재사용하지 않는다.
'''}
    before=read(HERE/'before.json')
    for p,header in entries.items():
        path=ROOT/p;raw=path.read_bytes()
        assert sha(path)==before['files'][p],p
        backup=HERE/'before-files'/p
        if not backup.exists():backup.parent.mkdir(parents=True,exist_ok=True);backup.write_bytes(raw)
        path.write_bytes((header+'\n---\n\n').encode('utf-8')+raw)
    save('document-activation.json',dict(files=list(entries),method='PREPEND_EXISTING_BYTES_UNCHANGED',v1_written=False))

def audit():
    before=read(HERE/'before.json')
    codes=['src/autonomy/controller.py','src/autonomy/m3_pi_straight.py','src/autonomy/m3_pi_metrics.py',
           'scripts/run_m3_pi_straight.py','scripts/m3_pi_session.py','scripts/invoke_m3_pi_session.ps1']
    docs=read(HERE/'document-activation.json')['files']
    intended=set(codes+docs)
    missing=[p for p in before['files'] if not (ROOT/p).is_file()]
    changed=[p for p,h in before['files'].items() if (ROOT/p).is_file() and sha(ROOT/p)!=h]
    evidence_changed=[p for p,h in before['evidence'].items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
    assert not missing and not evidence_changed
    assert set(changed)==intended,(changed,intended)
    for p in docs:assert (ROOT/p).read_bytes().endswith((HERE/'before-files'/p).read_bytes()),p
    assert (ROOT/'CHATGPT_HANDOFF.md').read_bytes()==(HERE/'before-files/CHATGPT_HANDOFF.md').read_bytes()
    head=git('rev-parse','HEAD');assert head==before['head']
    assert not git('diff','--cached','--name-only')
    locks=list((ROOT/'.git').rglob('*.lock'));assert not locks
    visible=[p for p in git('ls-files','-z','--cached','--others','--exclude-standard').split('\0') if p]
    new=sorted(set(visible)-set(before['files']))
    assert new==sorted(['CHATGPT_HANDOFF_V2.md','config/m3_pi_straight_candidate2.json',
                       'docs/M3_PI_CANDIDATE2_OFFLINE_2026-10-11.md','tests/test_controller_approach_integral.py']),new
    linked=[]
    for name in ['CHATGPT_HANDOFF_V2.md','docs/M3_PI_CANDIDATE2_OFFLINE_2026-10-11.md']:
        path=ROOT/name;text=path.read_text('utf-8')
        for link in re.findall(r'\]\(([^)]+)\)',text):
            target=path.parent/link
            # This audit receipt is created after the link check.
            exists=target.exists() or target.resolve()==(HERE/'preservation-after.json').resolve()
            assert exists,(name,link)
            linked.append(dict(document=name,link=link,exists_or_current_receipt=exists))
    # Resolve abbreviated sibling paths in V2's code/config tables explicitly.
    important=['src/autonomy/'+p for p in ['types.py','sensor_contract.py','localization.py','route.py',
      'behavior.py','m3_urban.py','m3_urban_ego.py','controller.py','m3_urban_completion.py',
      'adapters/m3_urban_ego.py','adapters/pi_straight_adapter.py','m3_pi_straight.py','m3_pi_metrics.py','pi_trial_io.py']]
    important += ['scripts/'+p for p in ['run_m3_urban_ego.py','run_m3_pi_straight.py','evaluate_m3_pi_straight.py',
      'start_m1_town02.ps1','invoke_m3_pi_session.ps1','m3_pi_session.py','invoke_m3_pi_preparation.ps1','observe_m3_pi_preparation.ps1','m3_pi_window.ps1']]
    important += ['config/'+p for p in ['m3_pi_straight_baseline.json','m3_pi_straight_candidate.json',
      'm3_pi_straight_candidate2.json','m3_pi_straight_route.json','m3_pi_straight_criteria.json',
      'm3_urban_ego_only.json','m3_urban_ego_endpoint.json','m3_urban_ego_endpoint_pi_release.json']]
    assert all((ROOT/p).is_file() for p in important)
    v2=ROOT/'CHATGPT_HANDOFF_V2.md'
    assert v2.parent==(ROOT/'CHATGPT_HANDOFF.md').parent
    replay=read(HERE/'replay-summary.json');tests=read(HERE/'final-core.json')
    assert replay['legacy_commands_and_stamps']==1119 and replay['command_mismatches']==0
    assert tests['tests']==141 and tests['successful'] and not tests['runtime_imports']
    for p in codes+['tests/test_controller_approach_integral.py','config/m3_pi_straight_candidate2.json']:
        dest=HERE/'verified-files'/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((ROOT/p).read_bytes())
    diff=''.join(''.join(difflib.unified_diff((HERE/'before-files'/p).read_text('utf-8-sig').splitlines(True),
               (ROOT/p).read_text('utf-8-sig').splitlines(True),fromfile='before/'+p,tofile=p)) for p in codes)
    with (HERE/'implementation.diff').open('x',encoding='utf-8') as f:f.write(diff)
    save('preservation-after.json',dict(status='PASS',head=head,staged=0,locks=0,
        before_status=before['status'],after_status=git('-c','core.quotepath=false','status','--short','--untracked-files=all'),
        before_visible=len(before['files']),after_visible=len(visible),intentional_changed=changed,
        missing=missing,unexpected_changed=[],new_files=new,unchanged_existing=len(before['files'])-len(changed),
        selected_actual_evidence_count=len(before['evidence']),selected_actual_evidence_changed=evidence_changed,
        retained_document_old_bytes=docs,v1=dict(bytes=(ROOT/'CHATGPT_HANDOFF.md').stat().st_size,
            sha256=sha(ROOT/'CHATGPT_HANDOFF.md'),byte_identical=True),
        v2=dict(path=str(v2),bytes=v2.stat().st_size,sha256=sha(v2),lines=len(v2.read_text('utf-8').splitlines()),
            same_directory=True,active=True,linked_paths=linked,important_files_checked=important),
        source_config_test_hashes={p:sha(ROOT/p) for p in codes+['tests/test_controller_approach_integral.py','config/m3_pi_straight_candidate2.json']},
        validation=dict(final_core=tests,replay='replay-summary.json',actual='NOT_RUN',remote_main='NOT_VERIFIED')))
    print(json.dumps(dict(status='PASS',changed=len(changed),new=len(new),v1_bytes=(ROOT/'CHATGPT_HANDOFF.md').stat().st_size,
        v2_bytes=v2.stat().st_size,v2_lines=len(v2.read_text('utf-8').splitlines()),links=len(linked),core_files=len(important))))

if __name__=='__main__':
    if sys.argv[1]=='activate':activate()
    elif sys.argv[1]=='audit':audit()
    else:raise ValueError('Unknown action')

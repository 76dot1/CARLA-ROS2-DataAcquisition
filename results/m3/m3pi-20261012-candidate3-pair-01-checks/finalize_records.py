"""Summarize completed actual runs. No CARLA imports, launch or mutation of raw results."""
import hashlib,json,re,subprocess
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):
    with p.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode().rstrip('\r\n')

before=read(HERE/'before.json');sources=read(HERE/'source-manifest.json')
assert all(sha(ROOT/p)==h for p,h in before['files'].items())
assert all(sha(ROOT/p)==h for p,h in before['evidence'].items())
assert all(sha(ROOT/p)==h for p,h in sources.items())
comp=read(HERE/'comparison.json');assert comp['comparison']['reasons']==[]
assert comp['comparison']['status']=='FAIL' and not any(comp['comparison']['tracking_checks'].values())
assert len(list(HERE.glob('server-attempt-*.json')))==2
assert len(list(HERE.glob('runner-attempt-*.json')))==2
data={};rawhash={}
for kind in ['baseline','candidate']:
    rid='m3pi-20261012-candidate3-'+kind+'-01';raw=ROOT/'results/m3'/rid;checks=raw.with_name(rid+'-checks')
    d=read(checks/'diagnostics.json');r=read(raw/'result.json');receipt=read(checks/'runner-receipt.json')
    life=read(checks/'lifecycle.json');console=read(checks/'console-exit.json')
    assert life['Status']=='SERVER_EXIT_PASS' and life['ServerExitCode']==life['SupervisorExitCode']==0
    assert not life['OS']['Processes'] and not life['OS']['Ports']
    assert receipt['exit_code']==console['ExitCode']==0 and not receipt['watchdog_fired']
    assert r['cleanup']['ok'] and not r['cleanup']['collisions'] and r['normal_endpoint']
    assert d['endpoint']['complete'] and d['command_mismatches']==0
    assert not any(d[k] for k in ['safety_stop_cycles','abort_cycles','invalid_commands'])
    assert r['command_attempts']==r['command_returns']==r['completed_cycles']
    data[kind]=dict(run_id=rid,diagnostics=d,result=r,receipt=receipt,lifecycle=life)
    for p in raw.rglob('*'):
        if p.is_file():rawhash[p.relative_to(ROOT).as_posix()]=sha(p)
assert data['baseline']['diagnostics']['supplemental_baseline_gate']=='PASS'
save(HERE/'actual-raw-sha256.json',rawhash)
save(HERE/'final-assessment.json',dict(scope='ACTUAL_CARLA',date_kst='2026-10-12',comparison_validity='PASS',
    baseline_functional='PASS',candidate3_functional='PASS',candidate3_performance='FAIL',
    failed_absolute=[k for k,v in comp['candidate']['absolute_checks'].items() if not v],
    tracking_checks=comp['comparison']['tracking_checks'],server_starts=2,baseline_runs=1,candidate3_runs=1,retries=0,
    raw_status_preserved='FUNCTIONAL_PASS_PENDING_SERVER_EXIT',combined_with='completion-gate.json and lifecycle.json',
    next_decision='STOP_ADDING_INTEGRAL_POLICIES_REVIEW_PI_GAINS_OUTPUT_MAPPING_AND_VEHICLE_RESPONSE',
    default_policy='baseline',runs={k:dict(run_id=v['run_id'],runner=v['receipt'],server_exit=v['lifecycle']['ServerExitCode'],
        functional_gate=v['diagnostics']['gate']['status'],commands_exact=v['diagnostics']['commands_replayed']) for k,v in data.items()}))

rows=[];tracking=[]
for win,label in [('spatial','공간0~40.1m'),('temporal','시간0~15초')]:
    b=comp['baseline']['windows'][win];c=comp['candidate']['windows'][win]
    for title,bv,cv in [
        ('GT 최고 km/h',b['peak_kmh']['gt'],c['peak_kmh']['gt']),('센서 최고 km/h',b['peak_kmh']['sensor'],c['peak_kmh']['sensor']),
        ('GT 20초과 시간 s',b['overspeed_zoh_s']['gt'],c['overspeed_zoh_s']['gt']),
        ('GT 도달 s',b['reach_s']['gt'],c['reach_s']['gt']),('센서 도달 s',b['reach_s']['sensor'],c['reach_s']['sensor'])]:
        rows.append(f'| {label} | {title} | {bv:.6f} | {cv:.6f} |')
    for sense in ['sensor','gt']:
        for stat in ['mae_kmh','rmse_kmh']:
            tracking.append(f"| {win}/{sense}/{stat} | {b['tracking_after_gt_reach'][sense][stat]:.6f} | {c['tracking_after_gt_reach'][sense][stat]:.6f} | FAIL |")
d=data['candidate']['diagnostics'];b=data['baseline']['diagnostics']
events=[]
for label,e in [('최초 억제',d['first_suppression']),('최초 GT목표 초과',d['first_gt_reach']),('최초 센서목표 초과',d['first_sensor_reach']),('GT최고',d['peak_events']['temporal']['gt']),('센서최고',d['peak_events']['temporal']['sensor'])]:
    t=e['trace'];events.append(f"| {label} | {e['relative_s']:.2f} / {e['frame']} | {e['sensor_kmh']:.6f} / {e['gt_kmh']:.6f} | {t['weight']:.6f} | {e['integral_before']:.6f}→{e['integral_after']:.6f} | {t['p_term']:.6f} / {t['i_term']:.6f} | {e['throttle']:.6f} / {e['brake']:.6f} |")
report='''# M3 Candidate 3 — 20km/h 실제 비교 결과

2026-10-12 KST. **비교 유효성 PASS / Baseline·C3 주행 기능·안전·종점·정리 PASS / C3 제어성능 FAIL.** 목표 도달은 회복됐으나 최고속도·초과시간·추종오차를 함께 만족하지 못했다. 적분 정책 추가를 중단하고 PI 이득·출력 변환·차량 응답 분석으로 다음 개발 방향을 전환한다. 이번에는 새 정책·튜닝·추가 주행을 수행하지 않았다.

## 1. 실제 실행

새 `m3pi-20261012-candidate3-baseline-01` 1회 → Baseline 비교조건/안전/자료/종점/서버 종료·포트 해제 게이트 PASS → 새 `m3pi-20261012-candidate3-candidate-01` 1회. 각각 독립 세션과 초기 Controller 상태를 사용했다. 서버 시작2/최대3회, Runner각1/1회, 복구·성능 재시도0회다.

이번 사용자 답변 “이번 두 실행을 관찰할 준비가 됐습니다” 이후 서버를 시작했다. 기존 session/launcher/precheck/cleanup 도구 그대로, CARLA 창과 Runner 콘솔을 표시했다. 준비 대기240초와 실제 RPC 지도/actor0/경로·차체 검사를 각각 통과했다. 인프라 코드 수정도 없었다.

CARLA0.9.16, Python `D:/CARLA/client-check/Scripts/python.exe` 3.12.14, `127.0.0.1:2000`, 연결timeout30초. Town02 road12/lane-1/section0, s25→145, 약120.006m, MKZ2020, N0/seed2042/dt.05, 단일tick/NO_CATCH_UP, lead·모델추론OFF. GNSS/IMU 센서 제어와 GT 평가/별도 안전감독 경계 유지.

C3 `near_target_approach_rise`: δ=.5m/s,Tp=.2s,τa=.1s,τI=.75s. 정책과 해당 명시적 파라미터/schema 메타데이터 외 공통 조건 동일. 기존 Kp/Ki·출력·속도 프로파일·센서·경로·평가기준 변경0. 비교 불일치 사유는[]이며 이전 Baseline을 공식 pair로 재사용하지 않았다.

## 2. 최고속도·도달·초과시간

원점은 첫 정상 양의 throttle 성공 적용 프레임이다. 기존 ZOH(다음 관측까지 직전 상태 유지) 평가와 공간창 종료 상태 제외·시간창15초 절단 규칙을 유지했다.

| 창 | 지표 | 새 Baseline | C3 |
|---|---|---:|---:|
'''+ '\n'.join(rows)+'''

두 창 모두 GT/센서 최고≤21 FAIL, GT 초과시간≤1초 FAIL, GT 최초도달≤5초 PASS. 센서 최초도달4.55초도5초 이내다. 공간창 기간은8.55→8.65초, 도달후 추종 구간4.05→4.15초이며, 시간창은 양쪽 도달후10.50초다.

참고로 별도 C2 실험은 GT최고21.736745/초과1.00초/GT도달7.15초였다. C3는 도달이 회복됐지만 최고·초과시간이 다시 커졌다. **C2–C3는 서로 다른 pair이며 직접 통제된 비교로 주장하지 않는다.** 이번 공식 비교에서 C3 최고는 새 Baseline22.165569보다는 낮지만21상한을 넘는다.

## 3. 추종오차와 진동

GT 최초20 도달 이후 원래 평가창 끝까지의 MAE(평균 절대오차)/RMSE(제곱평균제곱근 오차), 단위km/h. 기존 반올림·비교 연산 그대로이며 8개 모두 악화됐다.

| 추종 기준 | Baseline | C3 | 판정 |
|---|---:|---:|---|
'''+ '\n'.join(tracking)+'''

후기10~15초 고정창도 GT MAE/RMSE1.420584/1.522339→1.595850/1.707420, 센서1.408431/1.510183→1.575945/1.692503으로 악화됐다.

시간창 GT 도달후 미달 체류7.00→7.45초(같은10.5초 중66.67%→70.95%), 최장1.20→1.50초. C3 미달 구간은5.05~6.45,6.95~8.35,8.85~10.35,10.85~12.35,12.85~14.30,14.80~15초다. 초과 보정 이후 반복 회복이 필요했다.

유의미한 직접 가속↔제동은 공간창0→2회, 시간창0→8회다. C3 시간창 전환 시각4.65/6.75/8.65/10.50/10.65/12.45/12.65/14.45초. 1초 반열린 구간 최대2회이므로 기존<4 기준은PASS다. 중간 중립/작은 명령이 있는 전환은 기존 정의대로 제외했으며 8회 자체를 새 실패 기준으로 쓰지 않았다.

센서 목표 경계 통과는 공간6→5회, 시간13→12회로 C3의 두창 모두≤2 기준FAIL. 정의된 불필요 제동은 양쪽0회 PASS. 센서·GT 동시±.5km/h 총ZOH체류.25→.30초, 최장.05→.05초, 관측기준1초 연속 정착은 양쪽NOT_CONFIRMED(기존 진단지표이며 신규필수기준 아님).

## 4. 실제 적분·명령 내부 상태

C3의 아래 내부값은 실제 기록된 `integral_trace`이며559개 전체 명령·trace를 현재 Controller로 재계산해 정확히 일치했다. Baseline549개 명령도 정확히 재현했고 내부 적분은 재구성값이다. **이번 합계1,108개**이며 과거 오프라인1,682재현과 구분한다.

| 사건 | 상대초/frame | 센서/GT km/h | w3 | I 전→저장 | P/I 기여 | throttle/brake |
|---|---|---:|---:|---:|---:|---:|
'''+ '\n'.join(events)+'''

최초 억제1.40초에서 C2식 가중치는1, 근접가중치는.054456이므로 최종w3=.054456이었다. 양의유입을 일부 억제하지만 I는.257236→.276553으로 증가했다. 상승률은3.928773m/s², trial=.277528, 감소량=.000975다. 18.2km/h 이하 조기 억제 제한이 실제로 적용됐다.

최초 GT초과4.50초에는 센서가19.122803km/h여서 P가+.134016이고 I기여+.308309와 합쳐 throttle.442325였다. 다음4.55초에는 GT21.084113km/h, 센서20.941040km/h, 음의P보다 양의I가 커 throttle.142454가 남았다. GT최고8.50초에는 P+I가음수가돼 brake.046707이었다. 최고속도는 억제 개시만 늦추는 것으로 해결되지 않았다.

이 값은 명령 계산과 관측 상태의 관계를 확인한다. 센서 추정 시차, PI 이득, 출력→가감속 변환, 구동/변속 응답의 개별 인과 기여는 아직 분리되지 않았다. 지연·차량 특성의 확정 원인을 새로 추측해 기록하지 않는다.

![같은 실제 pair의 속도·명령·적분](../results/m3/m3pi-20261012-candidate3-pair-01-checks/actual-comparison.png)

## 5. 기능·안전·종점·서버 종료

두 실행 collision/INVALID/ABORT/SAFETY_STOP0, 명령요청/반환/완료549/549/549 및559/559/559. 최소 차체 경계 여유1.076416/1.076794m. 종점 센서·GT 거리각각약.248262/.249044m로허용.5m 이내, 양쪽속도0m/s,21관측·1.0000000149초 연속 정지, 정상명령적용 PASS.

소유actor6개 제거, 센서파이프라인·전방영상 종료, World 설정·날씨·뷰 복원과 actor부재 확인 모두PASS. Runner/콘솔/서버/supervisor 각각 종료0,watchdog0,사후 CARLA관련프로세스·포트0. Baseline전체게이트와추가검사가C3시작전통과했다.

원본 `result.json`의`FUNCTIONAL_PASS_PENDING_SERVER_EXIT`는보존하고, 별도completion-gate/lifecycle영수증을결합한`final-assessment.json`에서최종기능PASS로정리했다. 평가기종료0은평가작업정상완료이지성능PASS가아니다.

## 6. 실행 근거와 보존

- [Baseline 원본](../results/m3/m3pi-20261012-candidate3-baseline-01/result.json), [C3 원본](../results/m3/m3pi-20261012-candidate3-candidate-01/result.json), [공식 비교](../results/m3/m3pi-20261012-candidate3-pair-01-checks/comparison.json), [최종 결합 판정](../results/m3/m3pi-20261012-candidate3-pair-01-checks/final-assessment.json).
- 각raw폴더의control.jsonl/sensor-states.jsonl/scenario.json/front/images/callbacks와원본시각/frame,각`-checks`의runner-receipt/console-exit/server-precheck/server-window-show/lifecycle/diagnostics.json 보존. 창표시영수증은전체화면녹화가아니며 실제front자료와실제로그그래프를별도로확보했다.
- `results/m3/m3pi-20261012-candidate3-pair-01-checks/`의before.json,source-manifest.json,execution-sources/에실행전상태·316개소스/설정/테스트를동결했다. 기존미커밋작업/V1/선택과거실험근거와이번raw는최종preservation-after.json으로대조한다.
- 사용한실제절대argv는각runner-receipt.json에저장했다. 기존`invoke_m3_pi_session.ps1 -Action Prepare/Show/Run/Close -SessionPath ...` 및`m3_pi_session.py precheck/assess --session ...`을재사용했다. Run은사용자가관찰할보이는콘솔,준비supervisor는숨김으로실행했다.
- 실제Runner공통인자: `scripts/run_m3_pi_straight.py --config config/m3_pi_straight_baseline.json|m3_pi_straight_candidate3.json --output <각새raw절대경로> --actual-authorized --host 127.0.0.1 --port 2000 --connect-timeout 30`. 승인된각1회이며위경로에재실행하지않는다.
- 기존평가기`evaluate_m3_pi_straight.py <새Baseline> <새C3> <새pair/comparison.json>` 종료0,기존진단`analyze_run.py baseline/candidate` 각각종료0. 이번제품코드·설정·기준·인프라수정0이므로과거82오프라인테스트전체를반복하지않았다.
- Git HEAD8f9914a86d1f831563b457260b7f434609dbcb03,원격main NOT_VERIFIED. V1원문보존,commit/push없음. 이번소유서버정상종료외다른프로세스종료/설치/전역환경변경없음.

## 7. 최종 개발 결정

C3 절대검사12개중6 PASS/6 FAIL: 두창의최고속도·GT초과시간·센서경계통과실패. 추종8비교도모두FAIL. 도달시간이회복돼도채택불가이며공용기본은Baseline이다.

**적분 정책 후보를 자동으로 더 추가하지 않는다.** 사용자분기C에부합하는도달회복/최고속도재상승양상(과거C2참고)이므로,다음은PI이득·출력변환·차량동역학응답을종합적으로분석한다. 우선저장된이번pair에서센서/GT속도차·명령적용시각·P/I포화/반전과후속가감속응답을정렬하고,계산상명령과차량응답을구분해한개의개선방향을제안하는단계다. 필요자료가현재로그에없으면미확인으로남기고추가수집범위/승인을먼저정한다. 이번에그추가분석·튜닝·Candidate4구현·추가주행을실행하지않았다.

25/30/35km/h확장보류. 최종35는여전히목표이며이번한쌍으로통계적강건성·35안정성을주장하지않는다. 다음실행은별도승인대상이다.
'''
rp=ROOT/'docs/M3_PI_CANDIDATE3_ACTUAL_2026-10-12.md'
with rp.open('x',encoding='utf-8') as f:f.write(report)
summary='''## 2026-10-12 최신 — Candidate 3 실제 비교 완료 / 성능 FAIL

**M3 부분 완료 유지. 새 Baseline1회→게이트PASS→새C3 1회: 비교 유효성PASS, 두주행 기능·안전·종점·정리PASS, C3제어성능FAIL.** Run ID `m3pi-20261012-candidate3-baseline-01` / `m3pi-20261012-candidate3-candidate-01`, 서버2회·재시도0·실행중코드/계수/기준수정0.

- 시간창GT최고22.165569→21.954086km/h,센서22.120976→21.933110:21상한FAIL. GT초과3.50→3.05초:1초FAIL. GT도달4.50→4.50秒(센서4.55):5초PASS。
- 추종8개모두악화. 시간창GT MAE/RMSE1.454916/1.554276→1.632211/1.753673km/h,후기창도악화. 직접가속/제동0→8회(1초최대2로해당기준PASS),센서경계통과13→12회(≤2 FAIL),불필요제동0.
- 첫억제1.40초·센서18.454836km/h,w=.054456. 첫GT초과4.50초I1.712827/throttle.442325,센서초과4.55초I1.590135/throttle.142454. GT최고8.50초I1.363088/brake.046707. 도달후미달7.00→7.45초,1초정착미확인.
- collision/INVALID/ABORT/SAFETY_STOP0,종점거리약.248262/.249044m·양속도0·21관측1초이상정지,cleanup·복원·Runner/서버exit0·포트해제PASS. 새실제명령549+559=1108개정확재현(C3 trace실제기록,Baseline I재구성). 과거82오프라인PASS/1682재현과별도결과다.
- **다음결정: 적분정책추가중단, PI이득·출력변환·차량동역학응답종합분석으로전환.** 새Candidate4·튜닝·추가실행없음. C3미채택,기본Baseline,과거C1/C2 FAIL유지.25→30→35확장보류·미검증. 이번승인실행은완료됐고다음실행은새승인필요.

상세: [실제 비교 결과](REPORT), `results/m3/m3pi-20261012-candidate3-pair-01-checks/comparison.json` 및final-assessment/preservation-after.json. V1원문·기존미커밋·과거원본보존,316소스/설정/테스트불변,HEAD8f9914a86d1f831563b457260b7f434609dbcb03유지,원격main NOT_VERIFIED,commit/push없음. 아래는이전시점기록이다.

---

'''.replace('秒','초').replace('。','.')
docs=['CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']
for name in docs:
    p=ROOT/name;s=summary.replace('REPORT',('' if name.startswith('docs/') else 'docs/')+rp.name).encode('utf-8')
    if name.startswith('docs/'):
        with p.open('ab') as f:f.write(b'\n\n'+s)
    else:p.write_bytes(s+p.read_bytes())
changed=[p for p,h in before['files'].items() if sha(ROOT/p)!=h];assert set(changed)==set(docs)
assert all(sha(ROOT/p)==h for p,h in before['evidence'].items())
assert all(sha(ROOT/p)==h for p,h in rawhash.items())
assert all(sha(ROOT/p)==h for p,h in sources.items())
assert all((HERE/'before-docs'/p).read_bytes() in (ROOT/p).read_bytes() for p in docs)
assert git('rev-parse','HEAD')==before['head'] and not git('diff','--cached','--name-only')
assert not list((ROOT/'.git').rglob('*.lock'))
visible=[p for p in git('ls-files','-z','--cached','--others','--exclude-standard').split('\0') if p]
new=sorted(set(visible)-set(before['files']));assert new==['docs/'+rp.name],new
assert all((rp.parent/link).exists() for link in re.findall(r'\]\(([^)]+)\)',report))
status=git('status','--short','--untracked-files=all')
after=dict(status='PASS',head=before['head'],source_unchanged=len(sources),before_visible=len(before['files']),after_visible=len(visible),
    changed=changed,new=new,unexpected_changes=[],missing_files=[],prior_selected_evidence_unchanged=len(before['evidence']),
    new_raw_unchanged=len(rawhash),old_doc_bytes_preserved=True,v1_bytes=(ROOT/'CHATGPT_HANDOFF.md').stat().st_size,
    v1_sha256=sha(ROOT/'CHATGPT_HANDOFF.md'),v2_bytes=(ROOT/'CHATGPT_HANDOFF_V2.md').stat().st_size,git_status=status,commit_push=False,
    remote_main='NOT_VERIFIED',recorded_utc=datetime.now(timezone.utc).isoformat())
save(HERE/'preservation-after.json',after)
print(json.dumps({k:v for k,v in after.items() if k!='git_status'},ensure_ascii=False,indent=2))

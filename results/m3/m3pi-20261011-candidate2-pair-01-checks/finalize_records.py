"""Offline documentation/preservation only. Never imports CARLA or starts processes except Git reads."""
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PAIR = Path(__file__).resolve().parent
def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p, value):
    with p.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
        f.write('\n')
def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT).decode('utf-8').rstrip('\r\n')

before = read(PAIR/'before.json')
source = read(PAIR/'source-manifest.json')
assert git('rev-parse', 'HEAD') == before['head']
assert all(sha(ROOT/p) == h for p,h in before['files'].items())
assert all(sha(ROOT/p) == h for p,h in before['evidence'].items())
assert all(sha(ROOT/p) == h for p,h in source.items())
comparison = read(PAIR/'comparison.json')
assert comparison['comparison']['status'] == 'FAIL'
assert comparison['comparison']['reasons'] == []
assert not any(comparison['comparison']['tracking_checks'].values())

data = {}
raw_hashes = {}
for kind in ['baseline', 'candidate']:
    rid = 'm3pi-20261011-candidate2-'+kind+'-01'
    raw = ROOT/'results/m3'/rid
    checks = raw.with_name(rid+'-checks')
    d = read(checks/'diagnostics.json')
    receipt = read(checks/'runner-receipt.json')
    lifecycle = read(checks/'lifecycle.json')
    result = read(raw/'result.json')
    assert receipt['exit_code'] == 0 and not receipt['watchdog_fired']
    assert lifecycle['Status'] == 'SERVER_EXIT_PASS'
    assert not lifecycle['OS']['Processes'] and not lifecycle['OS']['Ports']
    assert result['normal_endpoint'] and result['cleanup']['ok']
    assert not result['cleanup']['collisions']
    assert d['endpoint']['complete'] and d['command_mismatches'] == 0
    assert not any(d[k] for k in ['safety_stop_cycles','abort_cycles','invalid_commands'])
    for f in raw.rglob('*'):
        if f.is_file(): raw_hashes[f.relative_to(ROOT).as_posix()] = sha(f)
    timeline = read(checks/'diagnostic-timeline.json')
    first5 = max((x for x in timeline if 0 <= x['relative_s'] <= 5), key=lambda x:x['gt_kmh'])
    w = comparison[kind]['windows']['temporal']
    data[kind] = dict(run_id=rid, functional='PASS', runner=receipt,
        lifecycle_status=lifecycle['Status'], server_exit=lifecycle['ServerExitCode'],
        supervisor_exit=lifecycle['SupervisorExitCode'],
        gate=d['gate']['status'], diagnostic=d, first5_peak=first5,
        below_target_fraction_after_gt_reach=d['below_target_after_gt_reach']['total_s']/w['tracking_after_gt_reach']['gt']['duration_s'])

save(PAIR/'actual-raw-sha256.json', raw_hashes)
save(PAIR/'final-assessment.json', dict(scope='ACTUAL_CARLA', actual_date_kst='2026-10-11',
    recorded_utc=datetime.now(timezone.utc).isoformat(), comparison_validity='PASS',
    baseline_functional='PASS', candidate_functional='PASS', candidate_performance='FAIL',
    failed_absolute_checks=[k for k,v in comparison['candidate']['absolute_checks'].items() if not v],
    tracking_checks=comparison['comparison']['tracking_checks'], server_starts=2,
    baseline_runner_calls=1, candidate_runner_calls=1, retries=0, default_policy='baseline',
    raw_status_preserved='FUNCTIONAL_PASS_PENDING_SERVER_EXIT',
    final_status_basis='Original runner result + independent completion-gate/lifecycle receipts',
    runs={k:{n:v for n,v in d.items() if n!='diagnostic'} for k,d in data.items()}))

rows=[]
for win,label in [('spatial','거리 0~40.1m'),('temporal','시간 0~15s')]:
    b= comparison['baseline']['windows'][win]; c=comparison['candidate']['windows'][win]
    for title, bv, cv in [
        ('GT 최고속도 km/h', b['peak_kmh']['gt'],c['peak_kmh']['gt']),
        ('센서 최고속도 km/h',b['peak_kmh']['sensor'],c['peak_kmh']['sensor']),
        ('GT 20km/h 초과시간 s',b['overspeed_zoh_s']['gt'],c['overspeed_zoh_s']['gt']),
        ('GT 도달시간 s',b['reach_s']['gt'],c['reach_s']['gt']),
        ('센서 도달시간 s',b['reach_s']['sensor'],c['reach_s']['sensor'])]:
        rows.append(f'| {label} | {title} | {bv:.4f} | {cv:.4f} |')
tracking=[]
for win in ['spatial','temporal']:
    for sensor in ['sensor','gt']:
        for stat in ['mae_kmh','rmse_kmh']:
            b=comparison['baseline']['windows'][win]['tracking_after_gt_reach'][sensor][stat]
            c=comparison['candidate']['windows'][win]['tracking_after_gt_reach'][sensor][stat]
            tracking.append(f'| {win} / {sensor} / {stat} | {b:.6f} | {c:.6f} | FAIL |')
report = '''# M3 Candidate 2 — 20km/h 실제 비교시험 결과

실제 실행: 2026-10-11 KST. 분석·기록 마감: 2026-10-12 KST.

**비교 유효성 PASS / 두 실행의 주행 기능·안전·정리 PASS / Candidate 2 제어성능 FAIL.** 최고속도는 낮아졌으나 상한을 넘고 도달시간·추종오차가 악화됐다. 이 결과로 정책을 채택하거나 속도 단계를 확대하지 않는다.

## 1. 실제 실행과 조건

- 새 Baseline `m3pi-20261011-candidate2-baseline-01` → 유효성·안전·종점·서버 종료 게이트 통과 → 새 Candidate 2 `m3pi-20261011-candidate2-candidate-01` 순서로 각 1회 수행했다. 기존 Baseline-05는 공식 비교에 재사용하지 않았다.
- 이번 사용자 답변 “이번 두 실행을 관찰할 준비가 됐습니다” 확인 후 CARLA 화면 및 Runner 콘솔을 표시했다. 각 `-checks/server-window-show.json`과 콘솔 영수증에 표시 상태·소유 PID·종료코드를 보존했다.
- 서버 시작 2/최대3회, Baseline Runner 1/1회, Candidate 2 Runner 1/1회, 재시도 0. 준비 인프라·제어·센서·평가기 코드 수정, 자동 튜닝, 추가 실제 주행 없음.
- CARLA 0.9.16, Windows Python `D:/CARLA/client-check/Scripts/python.exe`, RPC `127.0.0.1:2000`, 연결 제한30초, 기존 canonical Launcher와 session 도구. Town02 road12/lane-1/section0, OpenDRIVE s25→145, 약120.006m, MKZ2020, seed2042, dt0.05초, 단일 tick 소유자, NO_CATCH_UP. 선행차·모델 추론 OFF.
- 새 서버·독립 Controller 상태. 동일한 GNSS/IMU 기반 속도와 기존 안전감독. GT(시뮬레이터 정답)는 평가·별도 안전감독에만 사용했다. 두 plan 비교 불일치 사유는 빈 목록이다.
- 정책만 Baseline → `approach_rise_continuous`, 관련 초기계수 δ=0.5m/s, Tp=0.2s, τa=0.1s, τI=0.75s로 고정. Kp/Ki=0.55/0.18, 제한·종료조건·freshness·평가기준 그대로다.

## 2. 최고속도·도달시간

시간/거리는 첫 정상 양의 throttle이 성공 적용된 동일 프레임 상태가 원점이다. 기존 평가기의 ZOH(다음 관측까지 현재값 유지) 시간 가중, 거리창 종료 상태 제외, 시간창 마지막 구간 절단 규칙을 그대로 썼다.

| 평가창 | 지표 | 새 Baseline | Candidate 2 |
|---|---|---:|---:|
''' + '\n'.join(rows) + '''

Candidate 2의 두 창 모두 GT·센서 최고속도≤21km/h 및 도달시간≤5초를 충족하지 못했다. 시간창 GT 초과시간 원값은 **1.0000000149011612초**이며 기존 평가기의 **1e-6초 허용오차** 안이므로 이 항목은 PASS다. 시간 허용오차를 새로 추가·완화하지 않았다.

최고속도 시점: Baseline 거리창8.05초/시간창9.80초, Candidate 2 거리창7.35초/시간창11.35초. 두 실행 모두 각 창의 센서·GT 최고 시점이 같다.

## 3. 추종·회복·진동

MAE는 평균 절대오차, RMSE는 큰 오차에 더 큰 비중을 주는 제곱평균제곱근 오차다. 기존 기준대로 GT 최초20km/h 도달 뒤부터 각 창 끝까지 비교했다. 단위 km/h.

| 기준 | Baseline | Candidate 2 | 악화 없음 판정 |
|---|---:|---:|---|
''' + '\n'.join(tracking) + '''

8개 비교 모두 FAIL. 도달 지연으로 시간창 추종 구간 길이는10.50→7.85초, 거리창은4.05→1.60초다. 동일 고정 후기10~15초에서도 GT MAE/RMSE가1.420584/1.522339→1.481880/1.583652, 센서가1.408431/1.510183→1.471863/1.574356으로 악화됐다.

| 시간창 추가 진단 | Baseline | Candidate 2 |
|---|---:|---:|
| 최초 GT 도달 이후 GT<20 체류 / 해당 구간 | 7.00/10.50초 (66.67%) | 6.85/7.85초 (87.26%) |
| 위 미달 구간 중 최장 연속 체류 | 1.20초 | 3.55초 |
| 센서·GT 동시±0.5km/h ZOH 총 체류 | 0.25초 | 0.30초 |
| 위 동시 범위 최장 ZOH 구간 | 0.05초 | 0.10초 |
| 관측 기준 연속1초 정착 | NOT_CONFIRMED | NOT_CONFIRMED |
| 유의미한 직접 가속↔제동 전환 | 0회 | 4회 |
| 1초 반열린 구간 안 최대 전환 | 0회 | 2회: 기존 <4 기준 PASS |
| 센서 목표속도 경계 통과 | 13회 | 4회: ≤2 기준 FAIL |
| 정의된 불필요 제동 | 0회 | 0회 |

거리창의 Candidate 2 전환2회/1초 최대2회/경계통과2회는 해당 기준 PASS. 불필요 제동은 두 속도 모두19.5km/h 이하에서 발생한 제동이라는 기존 정의다. 총 미달시간6.85초가7.00초보다 짧다는 이유로 개선이라 해석할 수 없다(비교 구간 길이가 다름). 연속 정착은 진단이며 이번 필수 PASS 게이트로 추가하지 않았다.

## 4. 적분 억제의 실제 기록과 해석

Candidate 2 PI 내부값은 **실제 `integral_trace` 기록**이다. 새563개 명령과 trace를 동일 Controller로 재계산해 모두 정확히 일치했다. Baseline549개 명령도 정확히 재현했으며 그 내부 적분값은 **재구성값**이다. 합계1,112개이며 과거 Baseline/Candidate 1의1,119개 회귀 결과와 다른 자료다. 차량 궤적은 실제 관측이고 재구성으로 새 성능을 예측하지 않았다.

- 최초 억제: 1.15초/frame60651, 센서14.11084km/h, GT14.59260km/h, 필터 상승률7.09656m/s², 억제 가중치w=0.56687. 적분은0→0.03413으로 증가하되 누적량이 억제됐다. 1.20초(센서15.351km/h)에는w=1로 양의 누적 완전 억제와 연속 감소가 발생했다.
- 하강 시 억제 해제도 작동했다. 2.00초에는w=0, 적분0.39240으로 회복한다. 다만 최초5초의 GT 최고는4.65초19.67506km/h에 머물렀고 이때w=1, 적분1.47059→1.37575, throttle0.32979였다.
- 최초 GT 도달7.15초에 적분1.72495→1.61371, 센서 최초 도달7.20초에1.61371→1.49842. 순간0 초기화는 없었다. 7.20초 센서20.86304/GT21.06530km/h임에도 P=-0.13185, I기여=+0.26972이므로 throttle0.13786이 남았다.
- 전환 시점은7.30/7.45/11.35/11.50초. 시간창 최고인11.35초에는센서21.69141/GT21.73675, 적분1.38460→1.27333, P=-0.25841와 I기여+0.22920의 합으로 brake0.02921. 11.50초에는상승률이 약해져w=0, 다시throttle0.03079로 전환했다. 7.65~11.20초에는GT<20이3.55초 이어졌다.

**확인된 사실:** 급격한 적분0 해제는 제거됐지만, 목표보다 낮은 속도에서도 상승률 항 때문에 억제가 활성화된다. 목표 도달 지연과 도달 후 양의 적분 잔량·제동 전환이 함께 관측됐다. 구현 누락이나 정책 전달 실패는 발견되지 않았다.

**원인 가설:** 초기 및 재가속의 조기 억제가 목표 도달·유지 회복을 방해하면서, 남은 적분과 차량 응답은 최고속도 초과를 충분히 막지 못하는 균형 문제다. 한 비교 쌍만으로 각 항의 인과 기여를 분리 입증하지 않았다. 억제를 무조건 강화하면 이미 늦은 도달이 더 악화될 수 있다.

![같은 실제 실행의 속도·제어·적분 진단](../results/m3/m3pi-20261011-candidate2-pair-01-checks/actual-comparison.png)

## 5. 안전·종점·정리

두 실행 collision/INVALID/ABORT/SAFETY_STOP 모두0. 명령 요청/적용 반환/완료는549/549/549 및563/563/563. 최소 차체 경계 여유는1.076416m/1.076910m로 양수다. 종점 거리센서·GT는각각약0.248262m/0.247965m(허용0.5m), 두속도0m/s,21관측에걸쳐1.0000000149초 연속 정지, 정상 종점 명령 적용을 확인했다.

각 실행의 소유 actor6개 정리, 센서/전방영상 종료, World 설정·날씨·뷰 복원 및 actor 부재 확인 PASS. Runner·콘솔·서버·supervisor 종료코드 모두0, watchdog 미발동. 별도 OS 사후 검사에서 CARLA 관련 잔여 프로세스·포트0. Baseline 완료게이트 및 추가검사 통과 후에만 Candidate 2를 실행했다.

원본 `result.json`의 `FUNCTIONAL_PASS_PENDING_SERVER_EXIT`는 덮어쓰지 않았다. 별도 `completion-gate.json`·`lifecycle.json`으로 정상 서버 종료를 확인하고 [최종 결합 판정](../results/m3/m3pi-20261011-candidate2-pair-01-checks/final-assessment.json)에 기능 PASS를 기록했다. 평가기 프로세스 종료0은 평가 완료이며 성능 PASS를 뜻하지 않는다.

## 6. 실행 근거·보존

프로젝트 루트는 `C:/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex`.

- [Baseline 원본](../results/m3/m3pi-20261011-candidate2-baseline-01/result.json), [Candidate 2 원본](../results/m3/m3pi-20261011-candidate2-candidate-01/result.json). 같은폴더의control.jsonl/sensor-states.jsonl/front/images 및 callbacks·packets에 실제 시각·frame과 원본을 보존했다. 창 표시 영수증은 화면 표시 확인 자료이며 녹화 영상은 아니다.
- [불변 평가기 출력](../results/m3/m3pi-20261011-candidate2-pair-01-checks/comparison.json), 각 `-checks/diagnostics.json` 및 `diagnostic-timeline.json`에 추가진단과 출처 구분을 저장했다.
- [세션 Baseline](../results/m3/m3pi-20261011-candidate2-pair-01-checks/baseline-session.json) / [Candidate 2](../results/m3/m3pi-20261011-candidate2-pair-01-checks/candidate-session.json), 각 `-checks/runner-receipt.json`에 실제 절대경로 argv·PID·시작/종료시각을 보존했다. 실행은 기존 `invoke_m3_pi_session.ps1 -Action Prepare/Show/Run/Close -SessionPath ...` 및 `m3_pi_session.py precheck/assess --session ...` 경계를 사용했다.
- 실제 Runner 공통인자: `scripts/run_m3_pi_straight.py --config <baseline 또는 candidate2 JSON> --output <각 새 Run 경로> --actual-authorized --host 127.0.0.1 --port 2000 --connect-timeout 30`. 기존파일 덮어쓰기 재실행 명령이 아니다.
- 오프라인 평가 명령: `D:/CARLA/client-check/Scripts/python.exe -B -X utf8 scripts/evaluate_m3_pi_straight.py results/m3/m3pi-20261011-candidate2-baseline-01 results/m3/m3pi-20261011-candidate2-candidate-01 results/m3/m3pi-20261011-candidate2-pair-01-checks/comparison.json` 종료0. 새 결과 전용 출력이며 다시 같은 경로에 실행하지 않는다. `analyze_run.py baseline` 및 `candidate`도 각각 종료0.
- 사전 OS CIM 읽기는 기본 권한에서 거부돼 동일 읽기를 호스트 권한으로 확인했다. 서버 시작 실패·재시도가 아니며 전역 권한/환경 설정 변경은 없었다.
- [source-manifest.json](../results/m3/m3pi-20261011-candidate2-pair-01-checks/source-manifest.json) 및 execution-sources/에314개 소스·설정·평가기·테스트 해시와 실행시점 복사본 보존. 이번에 제품 코드·설정·테스트를 수정하지 않아 과거141개 전체회귀를 반복하지 않았다. 이번검사는 실제 게이트/평가/명령재현이며 과거141 PASS·1,119재현과 구분한다.
- Git HEAD `8f9914a86d1f831563b457260b7f434609dbcb03` 유지, 원격main NOT_VERIFIED. 기존661파일·선택된과거실험9파일과 시작상태는before.json; 최종대조는preservation-after.json. V1 519340바이트 SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94` 유지. 기존미커밋내용 보존, V2/상태/다음작업/개발일지/결정기록에만 이번결과 누적, 신규보고서1개. Git commit/push 없음.

## 7. 판정과 다음 작업

Candidate 2 절대검사12개 중7 PASS/5 FAIL: 두창 최고속도, 두창 도달시간, 시간창 센서경계통과 실패. 추종오차8개도 모두 FAIL. 주행 기능 PASS를 성능 PASS로 합치지 않는다. 과거 Candidate 1 FAIL은 그대로이며 서로다른비교쌍의 수치로 우열의 통제실험을 주장하지 않는다. 이번한쌍은 통계적강건성 증거가 아니다.

**20km/h 개선을 계속하고25km/h로 확대하지 않는다.** 다음 최소 검토는 목표보다낮은14~19km/h에서의 초기·회복 억제와 목표통과 직전 적분 잔량을 분리 분석하고, 접근 활성화 범위를 제한하는 수정안을 제시하는 것이다. 최고속도 억제 손실 가능성도 함께 검토해야 하며 단순계수강화·자동탐색·새정책 구현은 이번에 하지 않았다. 기존21km/h/1초/5초/8추종/진동/안전기준을 유지한다.

공용 기본 Controller는 Baseline. 후보의 Urban 적용·25/30/35km/h·반복강건성은 미검증이다. 향후20km/h 기준을 충족한 뒤25→30→35 각 단계의 최고속도 허용치·도달시간·정지거리·안전/반복기준을 먼저 확정하고 별도 승인으로 실행한다. 이번 실행 권한은 소진됐으며 다음 실제 실행은 새 승인이 필요하다.
'''
report_path=ROOT/'docs/M3_PI_CANDIDATE2_ACTUAL_2026-10-11.md'
with report_path.open('x',encoding='utf-8',newline='\n') as f: f.write(report)

summary='''## 최신 결과 — 2026-10-12 기록 / 2026-10-11 Candidate 2 actual

**현재 M3 부분 완료. 새 Baseline 1회 + Candidate 2 1회 실제 비교 완료: 비교 유효성 PASS, 두 주행 기능·안전·종점·정리 PASS, Candidate 2 제어성능 FAIL.**

- Run ID: `m3pi-20261011-candidate2-baseline-01` / `m3pi-20261011-candidate2-candidate-01`. 각 새 세션, 서버 총2회, 재시도0. 사용자 이번 관찰 준비 답변을 확인해 실행했으며 과거 승인을 재사용하지 않았다.
- 시간창0~15초 GT 최고22.165569→21.736745km/h, 센서22.120976→21.691411km/h:21상한 FAIL. GT 초과3.50→1.00초는 Candidate 2 PASS(원값1.0000000149초, 기존1e-6초 허용오차).
- GT 도달4.50→7.15초, 센서4.50→7.20초:5초 기준 FAIL. GT 추종 MAE/RMSE1.454916/1.554276→1.478942/1.596559km/h. 거리·시간×센서·GT×MAE·RMSE 총8비교 모두 악화. 후기10~15초 오차도 악화.
- 첫 억제1.15초/센서14.11km/h. 목표 통과 순간 적분0 초기화는 없지만 조기 억제·도달 지연과 잔량·재가속이 공존. 원인 기여는 가설이며 개별 인과 입증 아님. 시간창 직접전환0→4회(1초 최대2, 해당기준 PASS), 센서경계통과13→4회(≤2 FAIL), 연속1초 정착 미확인.
- collision/INVALID/ABORT/SAFETY_STOP0, 종점 두속도0m/s·1초이상·위치/차체경계/적용 PASS. 각 Runner/서버 종료0, 소유actor·센서·설정 정리 PASS, 포트해제 확인.
- 실제 Candidate 2 trace563개 및 Baseline 명령549개, 합계1112개 정확재현. Baseline 내부I는재구성, C2는실제기록과재구성일치. 과거141오프라인PASS/1119회귀는 별도 이력이며 이번 재실행 아님.
- 제품코드·설정·평가기준314파일 불변. 기본정책 Baseline 유지. V1 원문·기존미커밋작업 보존, Git HEAD8f9914a86d1f831563b457260b7f434609dbcb03 유지, 원격main NOT_VERIFIED, commit/push 없음.
- **다음은20km/h 개선 지속**: 초기·회복 구간의 억제와 목표 근처 적분잔량을 분리 분석해 접근 활성화 범위를 제한하는 최소수정안을 검토한다. 아직 수정·튜닝하지 않았다. 25→30→35는각단계기준확정·별도승인 이후이며 현재미검증. 새로운 actual은 새 승인 필요.

상세: [실제 비교 보고서](REPORT_LINK), `results/m3/m3pi-20261011-candidate2-pair-01-checks/comparison.json`, `final-assessment.json`, `preservation-after.json`. 아래 과거 기록의 ‘actual 미검증/승인 대기’는 작성 당시 상태이며 현재 판정은 이 최신 항목을 따른다.

---

'''
for path in ['CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md']:
    p=ROOT/path
    prior=p.read_bytes()
    intro=summary.replace('REPORT_LINK','docs/M3_PI_CANDIDATE2_ACTUAL_2026-10-11.md')
    if path=='CHATGPT_HANDOFF_V2.md': intro='# CHATGPT HANDOFF V2 — 최신 활성 인계\n\n'+intro+'## 아래: 2026-10-11 오프라인 완료 당시 인계 원문 보존\n\n'
    p.write_bytes(intro.encode('utf-8')+prior)
for path in ['docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']:
    p=ROOT/path
    with p.open('ab') as f: f.write(('\n\n'+summary.replace('REPORT_LINK','M3_PI_CANDIDATE2_ACTUAL_2026-10-11.md')).encode('utf-8'))

expected={'CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md'}
changed=[p for p,h in before['files'].items() if sha(ROOT/p)!=h]
assert set(changed)==expected, changed
assert all(sha(ROOT/p)==h for p,h in source.items())
assert all(sha(ROOT/p)==h for p,h in before['evidence'].items())
assert all(sha(ROOT/p)==h for p,h in raw_hashes.items())
old_docs_preserved={p:(PAIR/'before-docs'/p).read_bytes() in (ROOT/p).read_bytes() for p in expected}
assert all(old_docs_preserved.values())
assert git('rev-parse','HEAD')==before['head'] and not git('diff','--cached','--name-only')
locks=[p.relative_to(ROOT).as_posix() for p in (ROOT/'.git').rglob('*.lock')]
assert not locks
visible=[p for p in git('ls-files','--cached','--others','--exclude-standard','-z').split('\0') if p]
new=sorted(set(visible)-set(before['files']))
assert new==['docs/M3_PI_CANDIDATE2_ACTUAL_2026-10-11.md'], new
status=git('status','--short','--untracked-files=all')
after=dict(status='PASS',recorded_utc=datetime.now(timezone.utc).isoformat(),head=before['head'],
    git_status=status, git_tracked_modified=sum(x.startswith(' M ') for x in status.splitlines()),
    git_untracked=sum(x.startswith('?? ') for x in status.splitlines()),
    before_file_count=len(before['files']),after_file_count=len(visible),expected_changed=sorted(expected),
    unexpected_changes=[],missing_files=[],new_visible_files=new,source_unchanged=len(source),
    selected_prior_evidence_unchanged=len(before['evidence']),new_actual_raw_files_unchanged=len(raw_hashes),
    prior_doc_bytes_preserved=old_docs_preserved, v1_bytes=(ROOT/'CHATGPT_HANDOFF.md').stat().st_size,
    v1_sha256=sha(ROOT/'CHATGPT_HANDOFF.md'),v2_bytes=(ROOT/'CHATGPT_HANDOFF_V2.md').stat().st_size,
    locks=locks,staged_files=[],remote_main='NOT_VERIFIED',commit_push=False)
save(PAIR/'preservation-after.json',after)
print(json.dumps({k:v for k,v in after.items() if k!='git_status'},ensure_ascii=False,indent=2))

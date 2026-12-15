# 별도 Town04 Curve Route Smoke Test — 준비 실패

**CURVE SMOKE FAIL / actual driving NOT_RUN. M2 COMPLETE 유지.**

Run ID: `curve-20260921-Town04-N0-01`. 2026-09-21 11:58:52~53 KST 실행 진입1회,차량생성0,제어cycle0,재시도0. 원본 runtime/outer 모두FAIL,process exit1. M2 검증을 다시 열지 않으며 곡선 성능 FAIL로 해석하지 않는다.

## 목적·후보와 선택

사용자 지정 Town04: 첫 곡선 추종의 변수를 줄이고 roundabout/교차로 회전/진출입로를 피하기 위한 선택. 실제 map topology/waypoint 중심선으로 조사했으며 임의 하드코딩 좌표를 사용하지 않았다. 사전 [시험 계획](CURVE_SMOKE_PLAN_2026-09-21.md)에 따라 eligible108개에서 최대곡률이 낮은 서로 다른 차로 후보3개를 비교했다.

| 후보 | road/lane | 길이m | waypoint | 시작→끝 yaw(CARLA deg) | 총heading변화 | max곡률/m | junction |
|---|---|---:|---:|---|---:|---:|---|
| 선택1 | 45/-4 | 127.577730 | 61 | -0.208197→-27.776232 | 27.568035° | 0.00465932 | 없음 |
| 2 | 45/-3 | 127.391003 | 61 | -4.728439→-39.300129 | 34.571690° | 0.00473659 | 없음 |
| 3 | 45/-2 | 125.279144 | 61 | -4.728439→-39.300129 | 34.571690° | 0.00481643 | 없음 |

선택구간 spawn transform: CARLA x=-221.628860,y=435.651886,z=0.5,pitch=roll=0,yaw=-0.208197°. End centerline: x=-98.078751,y=410.834564,z=0,pitch=roll=0,yaw=-27.776232°. Road45/lane-4의 s380..500,차로폭3.5m. 실제차로 길이는 참조road의 s차이120m와 달라127.578m다. 양끝20m 연속차로buffer/단일next,가장 가까운 신호정지점436.002m. 정적지리좌표→local 교차오차 최대1.16e-9m. 이는 동적GNSS측위시험이 아니다.

## 첫 실패와 원인

마지막 성공: fresh→Town04 explicitload1회→독립async/null/rendered/actor0→preflightPASS.

`CarlaAdapter.prepare`가 sync/.05 및 시험날씨를 적용한 다음, 차량을 생성하기 **전** route 지도 일치검사를 수행했다. `m1_adapter.py`의 기존 `get_waypoint(location,project_to_road=False)` 반환 위치와 원래 중심선의 거리가0.15m를 넘으면 `RuntimeError: Route map mismatch`로 중단한다.

실패 후 읽기전용 조사에서61점 중34점이 이 거리조건에 불일치했다. 첫 point index14는 동일road45/lane-4/폭3.5m/비junction이지만 s408.0 요청에 s408.291931 반환,거리0.315054m였다. 차이는 진행방향0.315054m,횡방향-0.000212m로 대부분 종방향이다. 전체 최대거리0.512542m,최대횡차0.000629m.

확정: CARLA waypoint.next 생성점과 get_waypoint 역조회점의 **정적 좌표 왕복검사 불일치**로 prepare가 실패했다. 추정: 곡선 구간의 정적 역투영/샘플링 특성과 기존 유클리드 거리검사 가정의 차이가 관련될 수 있다. CARLA 내부 알고리즘 결함이나 Controller의 route.project 문제로 확정하지 않는다. 새 후보조사는 기존 prepare의 역조회0.15m 검사를 사전에 재현하지 못했다. 이 실제 API 정합성은 순수 오프라인 회귀만으로 검증되지 않았다.

후속 `Invalid or empty capture inventory` 및 samples.jsonl 없음은 준비실패로 촬영/주행이 시작되지 않은 데 따른 2차증상이다. 원본 JSON의 FAIL/오류를 보존한다. 오류를 무시해PASS로 만들지 않는다. 실패 이후 실행코드·경로·기준을 수정하거나 재실행하지 않았다.

## 측정과 증거

| 항목 | 결과 |
|---|---|
| READY / unexpected INVALID | 0 / 미실행 |
| sensor actual control / GT fallback | 제어cycle0 / 0(제어미실행) |
| route completion | NOT_RUN |
| speed MAE, lateral RMSE/max | 미측정 |
| steering abs mean/P95/max/variation | 미측정 |
| endpoint/finalspeed/stopduration | 미측정 |
| collision | 기록이벤트0; 차량생성/충돌센서미실행 |
| PNG/영상 | 0장/없음; 주행 장면을 만들지 않음 |
| result JSON | run/result.json 및 top result.json 정상parse |
| cleanup/settings/weather/spectator | PASS |

정적 후보 상단뷰: `results/curve/curve-20260921-audit/route-candidates.svg` (**실제 주행 영상 아님**).
원본: `results/curve/curve-20260921-Town04-N0-01/` (`result.json`, `run/result.json`, `before.json`, `after.json`, `map-mismatch-diagnosis.json`).
조사: `results/curve/curve-20260921-Town04-survey/` (`fresh.json`, `town04.json`, `topology.json`, `candidates.json`, `selected-route.json`).
분석/해시: `results/curve/curve-20260921-audit/analysis.json`, `artifact-manifest.json`.

## 환경/lifecycle

11:56:42KST 기존CARLA/Pythonclient/포트0. WSL에는 시스템 networkd/unattended Python만 존재. 새PID7260 11:57:25KST 기존canonicallauncher1회. 최초실제지도Town10HD_Opt/async/null/rendered/actor0 → explicitTown04load1회 → Town04 baselinePASS.

실패후 adapter.close 복원 및 별도Observer 11:58:53,11:59:38 모두 Town04/async/null/rendered/vehicle0/walker0/sensor0,weather/spectator복원PASS. Snapshot정보는 각JSON에보존(snapshot id를episodeID로표현하지않음). 11:59:57KST 정상창종료,launcher소유process exit0,포트0. 종료이후CARLA접속0.

## 변경과 검증 범위

지도guard 선택(defaultTown02 유지): `m2_closed_loop.py`, `m1_session_adapter.py`. 신규 시험전용 `curve_survey.py`, `curve_smoke.py`, `run_curve_smoke.py`, `test_curve_smoke.py`. Localization/sensorcontract/Route/lookahead/Controller/속도gain/stopcriterion/센서모델 불변.

신규7/7,Windows376/376,WSL376/376 PASS 후 실제진입. WSL 첫권한제한 시도 E_ACCESSDENIED는 테스트시작전차단이며 승인권한 실행에서376PASS. 실제진입전94개 source/test/config/script hash와 종료후 동일. 읽기전용 사후표시에서 snapshot key 오기재로KeyError가1회 있었고 올바른 `simulation_snapshot` 필드로 재조회파일을 읽었다(API재실행아님). 그림도구matplotlib은없어설치하지않고 정적SVG로작성했다. 이는 실행실패의원인이아니다.

## 다음 판단

M3 진입 전에 Controller/Route 알고리즘 수정이 필요하다는 근거는 아직없다. 곡선 재시험을 원한다면 우선 정적중심선 역조회와 준비검사의 의미를 검토해야 한다. 지금 검사완화/route재선정/tuning/재시도는 하지않는다. M2 COMPLETE 유지, M3 구현미시작. commit/push/Notion0.

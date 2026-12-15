# 2026-10-10 개발 재개 점검과 구현 로드맵

이번 작업은 실제 저장소의 읽기 점검, 허용된 소규모 오프라인 검사 1회, 문서 기록까지다. 아래 구현·actual(실제 CARLA 실행)·설치 일정은 **검토 제안이며 미승인**이다. 과거 승인·FAIL·원본 결과를 재사용하거나 변경하지 않았다.

## 1. 현재 기준과 최신 사용자 지침

- 실제 작업 위치: `C:/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex`. ZIP의 `project/`는 비교용 사본, bundle은 과거 Git 이력, 로컬 `results/`는 원본 증거다. 추출 덮어쓰기·재초기화하지 않았다.
- main / HEAD / local main / 로컬 origin/main: `8f9914a86d1f831563b457260b7f434609dbcb03`. source checkpoint `4613276a88ec9794520aaa08860a603aaa9d2f43`, validation 문서 checkpoint `6468719b17422f3c27cc511a8636a1cff6305159`를 구분한다.
- 시작 시 staged 0, tracked modified 8, untracked 개별 파일 87. 95개 모두 ZIP `project/`와 원바이트가 같았다. 이 집합에서는 인계 이후 새 변경·출처 불명 변경이 발견되지 않았다. 과거 자료도 섞여 있으므로 95개 전체를 다음 구현에 일괄 포함하지 않는다. 진행 중 Git 작업/lock 흔적 없음.
- modified 8: `STATUS.md`, `NEXT_ACTIONS.md`, `docs/DAILY_PROGRESS_2026-09-15.md`, `docs/DECISIONS.md`, `docs/DEVELOPMENT_LOG.md`, `scripts/start_m1_town02.ps1`, `src/autonomy/adapters/m3_signal_adapter.py`, `tests/test_m1_launcher.ps1`.
- 실제 origin 주소는 `https://github.com/thk0631/Programming-Project.git`. 읽기 전용 `ls-remote`는 exit 1 / `getaddrinfo() thread failed to start`. **현재 GitHub main은 NOT_VERIFIED**이며 로컬 추적 참조와 같다고 단정하지 않는다. fetch/push/인증 변경 없음.
- source checkpoint에서 HEAD까지 차이는 문서 11개다. 선택한 실행 의존 파일·설정·테스트·관련 launcher 60개는 10/2 actual manifest와 원바이트 60/60 일치. source checkpoint와 LF 정규화 후 다른 3개는 launcher의 선택적 진단 옵션, 그 테스트, 구형 signal adapter 진단 코드이며 actual 당시에도 존재했다. 구형 `SignalShadowAdapter`는 이번 Urban 성공 실행의 import 경로가 아니다. 선택적 DX11/진단 플래그를 성공 실행 기본값으로 바꾸지 않는다.

사용자는 10/8 발표 후 새 기능·Core·정량 목표를 추가 확정하지 않았다고 설명했다. 이번 대화에서 재확인한 **현재 목표는 2개 대표 환경, 정상 IN_ODD 성공률 90% 이상, 파일럿 후 반복 횟수 확정**이다. 과거 문서의 3환경·99%·환경별100회는 역사적 계획으로만 보존한다. 이번 문서 정리를 발표 이후 신규 범위 변경이나 이미 달성한 성과로 해석하지 않는다.

- A: 도시형 복합 상호작용(신호·선행차·교차차량 양보·제한된 단일 보행자·좌우회전·적당한 교통량).
- B: 다차선 주행(선행차·경로 기반 차선변경·측후방 안전 확인·곡률/속도 변화). 두 환경은 같은 코어를 쓰며 반드시 서로 다른 CARLA 맵일 필요는 없다.
- collision 0 / 적색신호 위반 0 / 중대 센서 고장 이후 불안전한 주행 지속 0은 성공률과 별도 목표다. clear 최대35km/h는 미달성 개발 목표다. 반복 수는 실행시간·분산을 파일럿에서 확인하고 본 평가 전에 고정한다.
- 목적지 기반 경로, lead/signal, 경로 기반 차선변경·측후방 판단, 교차차량 양보, 비신호 횡단보도 단일 보행자 감속/정지/이탈 확인 후 재출발, 목적지 정지, ODD/fault, ROS2 thin wrapper, ScenarioRunner/OpenSCENARIO 최소 실제 연계, 반복평가가 Core다. ODD는 시스템이 다룰 조건의 범위다.
- 동적 재탐색·악천후 확대·공격적 gap acceptance는 확장 후보, LiDAR는 Core 제외. 센서 actor의 정확한 수/배치와 Town15는 미확정이다.
- 발표 직접 피드백의 핵심은 방향에 대한 긍정과 구현량·실제 수행·팀원 능력·약속 이행 확인이다. 전사 화자가 불확실하므로 특정 교수/조교에게 귀속하지 않는다. 다른 팀 질의응답에서 도출한 평가 방향은 사용자 해석이며 공식 신규 필수 요구가 아니다. 원 전사문 자체는 이번 감사에서 독립 확인하지 않았다.
- 10/8 발표가 진행됐다는 사실과 피드백은 사용자 전달 기준이다. 로컬 최신 발표 인계는 10/5 v2/19장 계획이며 최종 제출 PPT·OBS 파일/재생 품질을 새로 확인하지 않았다. 새 발표 자료나 영상을 제작하지 않았다.

## 2. 실행 연결과 실제 구현 범위

현재 성공 경로는 `scripts/run_m3_urban_ego.py:execute`와 `config/m3_urban_ego_only.json`이다. GNSS/IMU → `SensorEgoProvider.update` → `EgoState`, 같은 RGB frame의 pose → HSV 신호 관측/cache → `UrbanEgoControl.step` → `RouteSignals.observe` → `WorldState` → `constrained_target`/`decide` → `Controller.step` → 상속된 `CarlaAdapter.apply_control` 순서다. `apply()` 별칭은 없으며 무제한 Mock으로 메서드를 만들어 통과시키지 않았다.

`UrbanEgoAdapter`는 `SignalControlAdapter`·`NaturalSignalAdapter`·전방 수집 adapter·`M2ControlAdapter`를 거쳐 `CarlaAdapter`를 상속한다. Urban override의 정적 target 등록과 RGB 경로를 확인했으며 정상 동적 신호/lead를 GT로 대체하지 않는다. GT는 별도 평가·차체 corridor 감독·종료 판정에 사용된다.

B 관측은 A retire 후 시작하며 activation 전에는 제어 영향이 없다. 활성화 이후 static/session identity, source frame/time, same-frame pose, freshness를 확인한다. startup 브레이크, 유효 UNKNOWN/GREEN1의 SAFETY_STOP, 관련 관측 실패의 ABORT, 종료 `finally` 브레이크는 별개다. runner는 명령 시도/반환/완료를 구분하고 primary error를 보존하며 brake/close/observer 종료를 각각 시도한다. 이번 12개 오류 때문에 해당 runner 테스트의 새 성공을 주장할 수는 없다.

| 기능 | 코드상 존재하는 범위 | 실제 검증 / 남은 범위 |
|---|---|---|
| 경로 추종·제어 | `route.py:Route.project/at`, `controller.py:Controller.step`, M1/M2 adapter | M1 GT 및 M2 GNSS/IMU 제어는 정의된 범위 완료. Controller는 적분을 제한하는 PI이며 PID가 아님 |
| 출발지/목적지 경로 생성 | 저장된 route JSON 소비, `m3_urban_ego.py:route_from`, `adapters/m3_urban_route.py:validate_urban_route` | 범용 start/destination planner와 lane-change route 실행은 현재 코어에 없음. CARLA 배포의 `global_route_planner.py` 파일 존재만 확인, 통합/실행 미검증 |
| 직선 선행차 | `m3_sensor_lead.py:select_lead`, `m3_combined.py:validate_lead`, `behavior.py:decide` | 제한된 직선 통합 완료. GT 없는 곡선 거리·속도 추정은 RESEARCH/PAUSED |
| 신호 | RGB HSV, target binding, cache, `RouteSignals.observe` | 신호 단독·Combined·Urban 지정 경로의 제한적 actual. 범용 지도/조도 신호 인식 아님 |
| Combined | `adapters/m3_combined_adapter.py:CombinedAdapter`, Combined runner와 RED 변형 | GREEN+정지 lead 384, RED+이동 lead 명시적512 조건의 제한적 actual. Urban 곡선 lead와 동일하지 않음 |
| Urban | `UrbanEgoControl.step`, `UrbanEgoAdapter`, 곡률 제한·2신호 | 10/2 ego-only A→좌회전→B 정지 actual. lead OFF, M3 전체 미완료 |
| 목적지 최종 정지 | `controller.py:endpoint_target`, `m3_urban.py:constrained_target`, runner의 `endpoint_stop` | 감속/판정 코드 존재. 현재 B RED 1초 정지에서 먼저 break하여 endpoint NOT_EXERCISED |
| 측후방·차선변경 | `m3_world.py:AdjacentLaneObservations/LaneRelativeWorldState/assemble_world` | 오프라인 자료 계약/검증만 존재. 실제 측후방 인지·경로 기반 변경 제어 미구현 |
| 교차차량·단일 보행자 | 기존 fresh/validity/속도 제약 구조 재사용 가능 | 전용 관측 계약·충돌구역 점유/이탈 판단·행동 상태와 actual 연결을 확인하지 못함. 신규 구현 필요 |
| ODD·fault | `localization.py`, `sensor_contract.py`, `behavior.py`, signal stale/UNKNOWN, cleanup | 일부 GNSS loss·invalid 중단 실제 검증 존재. 전체 ODD/fault 상태 전이·복구 정책은 미완성 |
| ROS2·ScenarioRunner | 외부 의존을 분리한 adapter 경계, `scripts/doctor.py`의 가용성 조회 코드 | 현재 트리에서 실제 wrapper/node/SR 실행 연계 구현 확인되지 않음. M4 미검증 |
| 반복평가·실패 분석 | 실행별 manifest/result/assessment, 측정·평가 유틸리티 | 기존 제한 실행 근거 존재. 두 환경의 Baseline/Ablation/Proposed 본 평가 M5 미완료 |

`straight_lead_guard`는 곡선 lead를 `CURVED_LEAD_METRICS_NOT_VALIDATED`로 막는다. `CombinedAdapter.evaluate_pair/advance_scenario` 역시 고정 lane/직선 이동 전제가 있어 Urban에 단순 상속·플래그 변경만으로 이식할 수 없다. 현재 `WorldState`에는 ego/lead/signal/route만 들어가며 측후방은 별도 확장 자료형이다. 보행자·교차차량을 lead 한 칸에 억지로 넣지 말고 필요한 관측 계약을 명시해야 한다.

## 3. 보존하는 actual과 이번 검사 결과

공식 `m3urban-20261002-ego-only-02`: A RED 12.100000180s → distinct fresh GREEN2 → 약90.371193° 좌회전 → B RED 1.000000015s. B source5191/age0.050000000745s, B 여유1.997490m, final sensor/GT speed0, 최소 차체 corridor +0.444629m. collision/control INVALID/ABORT0, command825/825/825, server exit0/포트 해제. B 사전관측은 회전이 끝난 뒤 처음 시작한 것이 아니라 A retire 후 회전 중 시작했다.

요청20km/h 대비 sensor max22.019349km/h / GT max22.040094km/h의 overshoot 미해결, B UNKNOWN8cycle과 SAFETY_STOP 존재. endpoint NOT_EXERCISED, curve lead RESEARCH/PAUSED, 30/35km/h·다중 seed/날씨/교통·화면FPS 미검증이다. 원본01 FAIL 유지. 원본02 result의 `PASS_PENDING_SERVER_EXIT`도 그대로이며 최종 LIMITED ACTUAL PASS는 별도 assessment와 server exit0 receipt를 함께 본 판정이다. close-handle의 exit_code null을 0으로 고치지 않는다. 10/3 `m3urban-20261003-ego-only-video-01`은 DEMO/VIDEO_CAPTURE_REPRODUCTION이다.

기존 Windows Python 경로 존재와 Python3.12.14 / carla 배포 메타데이터0.9.16, 서버 exe 존재를 확인했다. CARLA import/서버 시작/Client/world/tick 없음. WSL perception 환경은 이번 ego-only 읽기 점검에 필요하지 않아 다시 시작하거나 확인하지 않았다. raw 폴더 존재와 필요한 작은 결과 파일만 읽었으며 전체 raw 재해시·모델 warm-up/추론을 하지 않았다.

실제 오프라인 명령(프로젝트 루트, 한 환경에서 한 번):

```powershell
& 'D:/CARLA/client-check/Scripts/python.exe' -B -X utf8 'results/resume/2026-10-10-baseline-check/offline_check.py'
```

- exit **1**. import 53개 성공, JSON4개/참조 경로 확인, route213점/109.140007249m, 실제 상속 `apply_control` 계약 확인. 외부 runtime import는 검사 도구에서 차단했다.
- `test_m3_urban_boundary`, `test_m3_urban_ego`, `test_m3_urban`: **29개 = PASS16 / assertion FAIL0 / ERROR12 / SKIP1**. 전체 PASS가 아니다.
- ERROR12는 sandbox의 기본 `AC/Temp/tmp...` 하위 파일 생성/접근/정리에서 `PermissionError (WinError5)`. runner 시작·JSON 저장·실제 adapter 생성·B cache 일부 테스트는 이번 재개 시점 검증 미완료다. 코드 assertion 실패로 원인을 단정하지 않는다.
- SKIP1은 `URBAN_XODR`로 명시 활성화하는 선택적 설치 지도 검사. 지도 자체가 없다는 판정이 아니다.
- 추가 테스트 재실행 없음. 실패 위치 진단만 수행: 감사 폴더 아래 새 디렉터리 두 곳의 작은 파일 생성/읽기는 성공. Windows ACL 근본 원인은 확정하지 않았고 권한/시스템 설정/임시파일 삭제는 하지 않았다. workspace temp로 지정하면 모든 오류가 해결된다는 주장도 아직 할 수 없다.
- 다음 구현에 앞서 **프로젝트 내부 임시 경로를 쓰는 별도 재검사로 ERROR12를 확인**할 것을 제안한다. 이 재검사는 아직 실행하지 않았으며 이번 한 번의 실패 결과를 덮어쓰지 않는다.

증거: `results/resume/2026-10-10-baseline-check/{baseline.json,offline_check.py,tests.log,offline-result.json,permission-diagnostic.json,historical-evidence-read.json}`. baseline은 문서 갱신 전 상태다. 상세 ERROR 목록은 `permission-diagnostic.json`에 있다. 점검 중 일부 추정 경로 조회는 파일 없음으로 끝났고 실제 경로로 확인했다(루트 `CHATGPT_HANDOFF.md`, `urban-live-checkpoint-20261003`, `m3_signal_natural.py`). 이를 제품 실패나 기준점 소실로 세지 않는다.

**결론:** 파일상 성공 기준은 보존돼 있다. 실행 재개 검증은 임시폴더 환경 오류로 일부 미완료이며 actual 준비 완료 판정은 하지 않는다. 기능 코드/config/기존 테스트 수정0, actual0, 모델 추론0, 튜닝0, 설치0, commit0, push0, Notion0. 새 Python 파일은 감사 도구이며 자율주행 기능 변경이 아니다.

## 4. 1단계 세 후보의 비교와 수정 경계

| 후보 | 선행조건과 난도 | 수정/연결 지점 | 완료 판단 제안 |
|---|---|---|---|
| **endpoint 종료 경로 분리: 첫 권장** | 낮음~중간. ERROR12 재확인, 현 route의 B 이후 잔여거리·차체 corridor·종점 정의 확인. 자연 B GREEN 대기시간에 맞는 timeout 검토 | `run_m3_urban_ego.py:execute`의 break/hold/trial_complete/result, 별도 endpoint config(신규 제안), 필요시 작은 종료판정 helper. `endpoint_target`, `UrbanEgoControl.step`, `RouteSignals.observe`는 우선 재사용 | 기존 B-stop 모드 유지. endpoint 모드는 B 정지만으로 성공하지 않고, B fresh GREEN2/통과 후 종점에서 sensor/GT 각각≤0.2m/s를 ≥1s 유지. 종점 거리·corridor·정리 검증 포함. 오프라인 완료와 actual 완료를 별도 표시 |
| 20km/h overshoot | 중간. 저장된 속도/목표/명령/시간열에서 동일 구간 비교, 포화·적분·지연·속도 추정 영향 분리. 원인 확인 전에 gain 변경 금지 | `controller.py:Controller.step`, 필요시 제어 진단 로그; `constrained_target`/곡률 envelope와 연결 검토. `tests/test_m1.py` 및 관련 M2/Urban 회귀 | 변경 전후 동일 조건에서 최대 초과량·정착시간·속도오차·제동 진동 비교. 초과량 감소와 신호/endpoint/곡선/고장 중단 성능 보존. 수치 허용치는 원인 분석 후, 구현/actual 전에 별도 고정 |
| Urban lead 통합 | **높음**. 곡선에서 신뢰 가능한 경로방향 bumper gap·상대속도·관측범위·시각 정합성이 먼저 필요. 현재 paused 연구 재개 승인 별도 | `m3_sensor_lead.py:select_lead`, `m3_combined.py:validate_lead`, `m3_world.py` evidence, `CombinedAdapter.on_front_packet/consume_lead/control_sensor_step`, Urban adapter/control 연결 및 scenario 생성/cleanup | 직선 Combined 회귀 유지, 곡선 센서 관측 기준 통과 후 lead+signal+곡률+endpoint의 최소 속도/모든 이유 보존. stale/누락은 정지/중단. lead 정지·이동·가림과 신호 전환을 실제 경로에서 검증. GT 보정이나 guard 제거만으로 완료 금지 |

### 다음에 승인받을 범위 한 가지: endpoint 종료 경로 분리의 오프라인 구현

1. 목적: B 정상정지와 목적지 도착을 구분해 현재 미검증 경로를 검증 가능하게 만든다. 새로운 인지·센서·gain을 추가하지 않는다.
2. 시작 조건: 기존 ERROR12만 새 로그로 재확인한다. 프로세스 단위 임시 경로를 프로젝트 내부로 제한하고 전역 TEMP/권한 설정은 바꾸지 않는다. 실제 assertion 결함이 드러나면 그 증거를 먼저 보고하고 임의 튜닝으로 통과시키지 않는다.
3. 기본 `m3_urban_ego_only.json`은 보존한다. 제안하는 신규 `config/m3_urban_ego_endpoint.json`에서 종료 목표를 명시한다. 이름/키는 구현 시 확정하며 현재 존재하는 파일로 오인하지 않는다. 누락한 종료 목표는 기존 B-stop 동작으로 호환하고, 알 수 없는 값은 거부한다.
4. `execute`에서 B 정지 관측은 계속 기록하되 endpoint 모드에서는 종료하지 않는다. B의 fresh GREEN2를 확인해 통과한 뒤 신호를 retire하고 endpoint 정지를 완료 조건으로 삼는다. `mode == ENDPOINT` 또는 속도0만으로 도착 성공을 판정하지 않는다. 전체 route 진행과 거리 검증이 필요하다.
5. 제안 위치 기준은 ego 원점의 종점 잔여거리 절댓값≤0.5m이며, 기존 0.25m 감속 여유와 혼동하지 않는다. 이는 새 설계 허용치 제안이지 확정 목표나 검증값이 아니다. sensor 위치와 평가 GT를 각각 기록하고 actual 전에 허용치를 확정한다. 차체 corridor 이탈·충돌·적색 통과·INVALID/ABORT·timeout·cleanup 실패는 성공 처리하지 않는다.
6. 핵심 테스트: 기존 B-stop 결과/기본 config 보존, endpoint 모드의 B RED 조기종료 금지, B GREEN1/UNKNOWN 정지와 fresh GREEN2 진행, A 관측의 B 대체 금지, stale/future/identity mismatch/missing ABORT, 종점 밖 정지/안전정지/timeout의 도착 오판 금지, sensor·GT 둘 다의 연속 정지시간, primary+cleanup 오류 보존. 실제 상속 메서드의 유한 계약을 사용한다.
7. 완료를 두 단계로 나눈다. **오프라인 구현 완료**는 지정 회귀와 새 종료판정 테스트 통과·config/로그 계약 검토까지다. **endpoint actual 완료**는 별도 승인 후 같은 Town02 경로·20km/h·dt0.05·ego-only로 실행하여 A/B 신호와 종점/차체/정리 증거를 확보한 때다. 요청속도20 조건의 기존 overshoot는 별도 미해결로 유지한다.
8. 다음 승인은 위 오프라인 범위에만 요청한다. CARLA actual, 모델 추론, gain/HSV/freshness 튜닝, curve lead 연구, 속도 상향, ROS2/SR 설치, commit/push는 포함하지 않는다.

## 5. 나머지 Core의 구현 계약과 완료 기준

아래 신규 파일명은 설계 제안이며 아직 생성/구현하지 않았다. 모든 관측은 m/m/s/s/rad, 좌표 책임, source/frame/time/validity 및 sensor origin을 보존한다. 대상 없음과 관측 불가를 구분한다.

| Core | 기존 파일/함수와 신규 경계 제안 | 최소 시나리오·완료 기준 |
|---|---|---|
| 전역 경로 | `route.py:Route`, `adapters/route_map_validation.py`, `adapters/m3_urban_route.py`; 신규 `adapters/global_route.py` → 순수 route plan(point·lane·maneuver·destination·map/version) | 도달 가능한 start/destination 생성·추종·종점 정지, 불가능/불연속 경로 거부. CARLA route planner 사용 부분과 직접 개발하는 계약/검증/추종을 구분 |
| 차선변경·측후방 | `m3_world.py:assemble_world`, `behavior.py:decide`, route/Controller 경계; 신규 lane-change 상태기와 센서 producer | 경로상 변경 필요+관측 유효+앞/뒤/측면 공간 충족 시 실행; 뒤차 접근/옆차/가림 때 대기. 요청·준비·이동·완료/중단을 기록, 경로/차체·collision 검사. 관측 없음은 빈 차선 아님 |
| 교차차량 양보 | `m3_world.py` 관측 계약 확장, `constrained_target` 최소속도 합성; 신규 conflict-zone 판단 모듈 | 교차차량 있음/없음/관측 실패 각각, 충돌 구역 진입 전 양보·점유 해제 후 재출발. 객체 위치/속도와 불확실성·coverage 계약 및 zone 정의 먼저 확정 |
| 제한된 보행자 | 신규 pedestrian observation + conflict-zone occupancy/release 상태, behavior/속도제약 연결 | 비신호 횡단보도 단일 보행자만. 충돌 위험 때 정지, 충돌구역 이탈을 유효 관측으로 확인한 뒤 재출발. 일시 미검출을 이탈로 해석하지 않음. 센서 범위/보행자 검출 성능 별도 검증 |
| ODD/fault | `sensor_contract.py`, `localization.py`, `m3_world.py`, `behavior.py`의 실패 의미 보존; 신규 상태 관리자 | IN_ODD/OUT_OF_ODD와 센서 고장·회복/재시작 조건을 사전 정의. 정상/packet loss/stale/센서중단에서 상태·원인·안전정지 로그 검증. 중대 고장 이후 불안전 지속0의 관측 창과 판정 정의 |
| ROS2 thin wrapper | `types.py`/`sensor_contract.py`를 메시지로 변환하는 신규 `adapters/ros2_*`; Python 코어 재사용 | 먼저 왕복 통신·단위·source/frame/time·QoS/지연·stale 검증. 그다음 동일 코어를 실제 제어에 연결. 단순 talker/listener 성공을 자율주행 통합 완료로 세지 않음 |
| ScenarioRunner/OpenSCENARIO | 신규 실행 adapter/전용 runner, 기존 평가·cleanup 계약 연결 | 호환 버전과 지원 OpenSCENARIO 범위 확인, 최소1개 실제 시나리오와 코어 제어·평가 연결. tick 주체1개, 초기조건/actor소유/중단/복원 기록. XML 파싱·설치 성공만으로 완료 금지 |
| 최종 두 환경 평가 | 기존 `evaluation.py`, `validation_semantics.py`, 실행 manifest/assessment; 신규 평가 행렬 | 동일 코어 버전에서 map/route/scenario/config만 변경. 파일럿 뒤 횟수·성공률 분모·IN_ODD·중단/실패 정의·seed 목록·비교구성 고정, 안전사건은 성공률과 별도 보고 |

Baseline은 비교 기준, Ablation은 특정 변경 효과를 분리하는 실험, Proposed는 제안 구현이다. 비교군은 동등한 입력·ODD·초기조건·종료 기준으로 구성해야 한다. 과거 ego-only를 상호작용 시나리오의 동등한 baseline으로 오인하거나 GT 입력과 센서 입력의 차이를 알고리즘 효과로 해석하지 않는다. 안전정지 보호는 임의로 꺼서 비교하지 않는다. 기능별 알고리즘과 주장할 개선 지표가 정해진 뒤 비교군을 승인받는다.

## 6. 회귀·증거 보존과 일정 제안

수정 전 회귀는 해당 기능의 좁은 집합으로 고른다. endpoint에는 이번 Urban3모듈 및 `tests/test_m1.py`의 관련 종점/제어 계약, Controller 변경에는 M1/M2 제어·정지시간·센서 loss, lead 통합에는 `test_m3_sensor_lead.py`, `test_m3_combined*.py`, `test_m3_world.py`, signal/Urban 경계를 포함한다. 이번 작업에서 이 추가 목록을 실행했다는 의미는 아니다.

원본01 FAIL/02 공식PASS/03DEMO와 curve 연구 실패, invocation/config/source manifest, ticks JSONL·RGB/frame metadata·assessment·server receipt·cleanup·실패 traceback을 그대로 유지한다. 새 run은 새 폴더에 만들고 성공했던 원본 위에 결과를 쓰지 않는다. 동일 seed만으로 완전 재현이라 하지 않고 버전/map/weather/spawn/route/센서주기·mount/동기dt/모델입력·weights 식별/시작 신호 조건/실행 로그를 함께 남긴다. 신호의 자연 전환이 달랐으면 조건 차이를 보고한다. 실제 영상은 동일 run 로그와 연결하고 파일 저장/재생까지 확인한다.

12/10은 사용자 지정 **내부 완성 목표**다. 아래는 약9주에 대한 목표 배치이며 달성을 보장하는 일정이 아니다. 모든 구현/실행/설치는 각 단계 승인 후 진행한다.

| 기간 제안 | 작업과 통과 조건 |
|---|---|
| 10/10–10/16 | 재개 ERROR12 해소 확인 → endpoint 오프라인 구현/actual 계획. 저장 로그 overshoot 진단 계획. 외부 도구 버전·OS·Python·CARLA API·tick 책임의 호환성 문서 검토를 이 주에 시작 |
| 10/17–10/23 | 별도 승인된 endpoint actual와 overshoot 원인/개선 검증. ROS2 최소 통신·ScenarioRunner/OpenSCENARIO 최소 actual 가능성을 이 시기까지 확인하는 것을 권장. 불일치가 크면 즉시 대안/일정 재검토, 기존 환경 재설치부터 시작하지 않음 |
| 10/24–11/06 | 곡선 lead의 관측 거리/속도 유효성에 우선 통과 기준 설정, 전역 경로·ODD/fault 계약 정리. 곡선 관측이 막히면 Urban lead/후속 상호작용 완료일을 낙관적으로 유지하지 말고 사용자에게 위험·대안 보고 |
| 11/07–11/20 | 검증된 관측을 바탕으로 차선변경·교차차량·단일 보행자를 기능별 최소 시나리오에서 순차 통합. ROS2/SR 실제 코어 연결 검증. 구현자 외 팀원 실행 기록 확보 |
| 11/21–11/30 | 같은 코어로 A/B 통합, clear 속도 목표의 단계적 검증, Baseline/Ablation/Proposed 구성·파일럿·실패 분석. 반복 횟수/분모/판정 기준을 본 평가 전에 확정 |
| 12/01–12/10 | 기능을 고정하고 최종 반복평가·회귀·팀원별 재현·실패 목록·발표용 동일-run 화면/수치 정리. 미완료는 그대로 보고하고 사용자 동의 없이 Core 축소하지 않음 |

가장 큰 의존관계는 **센서 coverage/시각 정합/상대속도 → 곡선 lead 및 측후방·교차 객체 관측 → 양보/차선변경/보행자 판단 → 두 환경 통합 → 반복평가**다. 센서 개수·배치 미확정은 이 경로에 직접 영향을 준다. endpoint는 작은 범위지만 이 병목을 해결해 주지는 않는다. 두 번째 위험은 외부 도구의 환경 호환성과 tick 중복이며, 세 번째는 최대35km/h에서 제동거리·지연·인식범위가 함께 요구되는 점이다. 초기 기술 점검과 일정 중간 판정이 필요한 이유다.

팀원 이름/역량을 추정하지 않고 **3개 역할**을 제안한다. 역할1은 경로·판단·제어, 역할2는 센서 관측·외부 연계, 역할3은 시나리오·평가·증거를 주담당한다. 실제 인원에 맞춰 배치하되 매 기능마다 구현자/테스트 작성자/코드 검토자를 달리하고 순환한다. endpoint 예시는 역할1 구현→역할3 테스트→역할2 코드 검토·독립 실행이다. 각 팀원은 입력→판단→명령 흐름, 실패 원인1건, 실행/종료 절차를 설명하고 다른 팀원이 만든 기능을 직접 실행한 로그를 남긴다. 역할2에 감당하기 어려운 센서/외부 연계 업무가 몰리면 역할3이 외부 최소 실행을 맡아 분산한다. 공동 저장소의 같은 파일을 동시에 덮어쓰지 않는다.

## 7. 다음 결정

**권장하는 다음 작업은 endpoint 종료 경로 분리의 오프라인 구현 하나다.** ERROR12의 한정 재확인을 선행하고, 보존하는 정책과 신규 완료 기준을 검토한다. 실제 CARLA 실행은 오프라인 결과와 구체적인 실행계획을 보고한 뒤 별도로 승인받는다. 이 문서는 구현 착수 승인이 아니다.

다음 요청 예시: “10/10 로드맵의 endpoint 종료 경로 분리 오프라인 구현을 승인한다. 먼저 프로젝트 내부 임시 경로로 ERROR12를 재확인하고, 기존 B-stop 동작과 성공 설정을 보존해 구현·검증해 줘. CARLA actual·설치·튜닝·commit/push는 시작하지 마.”

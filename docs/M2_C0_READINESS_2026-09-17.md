# M2-C0 Closed-loop Readiness Implementation — 2026-09-17

**M2-C0 closed-loop readiness implemented; actual sensor closed-loop NOT_RUN.**

실제 provider의 수평2D 속도와 최초 invalid에 잠기는 ABORT 경로를 구현했다. 명령 후보를 생성하는 순수 Python 모듈만 있으며 CARLA 접속/actor 생성/명령 적용 기능은 연결하지 않았다. 최종 Windows268/268 PASS. WSL은 요약 명칭 보완 전267/267 PASS, 최종268회귀는 승인서비스 capacity로 실행 전 차단되어 NOT_RUN이다. 따라서 최종 WSL 확인을 남긴 상태다.

## 1. M2-B2 checkpoint

- commit `67cf6a750c32f65d1fb3ac22ce57aed5bdaf9dce`
- message `M2-B2 robustness shadow and entry gate validation`
- 관련16파일, staged +6919/-14. 대부분 기존 실측 증거JSON이며 최대파일193,873bytes. 비밀정보 패턴0, 설치물/venv/PNG/raw 제외. cached diff check/목록/stat/핵심내용 검토 완료.
- checkpoint 직전 Windows228/228(4.511s), WSL228/228(18.559s), exit0. 원격 `0d1e94d`가 조상임을 확인한 뒤 일반 fast-forward push. local/remote main 모두67cf6a7 일치. force 없음.
- STATUS 기존 야간2줄/9월15일daily31줄/기존untracked44개 제외. STATUS 일부만 stage했다. 최초 partial patch는 CRLF 때문에 거부, LF 패치로 index만 반영했다. 패치 생성 후 진단문 출력에는 Windows cp949 UnicodeEncodeError가 있었지만 UTF-8 패치파일 생성은 완료됐고 적용·cached 검증은 성공했다. 작업내용 되돌리기/설정변경 없음.
- 이번 C0 변경은 stage/commit/push하지 않는다. B2 보고서의 당시 미커밋/3D 상태 문장은 역사로 보존한다.

## 2. 2D provider 전환과 과거 보존

`SensorEgoProvider.update()`에서 `math.dist((x,y,z),...) / dt`를 `math.hypot(dx,dy) / dt`로 전환했다. 위치의 z 값은 보존하고 속도 계산에서만 제외한다. 원 측정 timestamp/frame, 장착보정, 유효성 검사, pair 초기화/차분 재초기화 정책은 유지했다.

근거는 B2에서 고도잡음이3D 속도에 양의 편향을 만들었고 현재 Route/Controller가 수평면을 사용하는 것이다. 경사/비행/실제 모든센서에서2D가더정확하다고일반화하지않는다. 필터·Kalman·IMU적분·Controller tuning 없음.

기존3D 기대값을 검사하던 단위테스트1개는 새 계약으로 변경했다(.3m 수평/.4m 고도/.1s →5가 아니라3m/s). 그때의 소스/테스트는 B2 checkpoint에 보존된다. 모든 A/B/B2 raw 결과·보고서·고정Gate는 변경하지 않았다. N0/N1 calibration의 첫6pair씩, GT를 제거한 작은 fixture를 추가했고 기존B2 2D CSV 기대값과9자리 일치를 검사했다. 새로운 holdout 평가나 실제 주행은 아니다.

공유 provider가2D가되면서 미래 Shadow 요약을3D라고잘못표기하지않도록 `speed_baseline_3d` 생성키만 `speed_baseline_provider`로 변경했다. 기존JSON의키/수치는그대로다. 독립적으로계산하는2D/3D비교는유지했다.

## 3. 상태 전이와 stale 금지

```mermaid
flowchart LR
    S[GNSS + IMU] --> L[2D Localization]
    L --> G{Readiness Gate}
    G -->|INITIALIZING| H[출발 금지 / 제동 후보]
    G -->|현재 READY| R[기존 Route + fixed cruise target]
    R --> C[기존 Controller / 명령 후보만 생성]
    G -->|INVALID| A[같은 cycle에 ABORT 고정]
    A --> B[정상 제어 금지 / 제동 후보]
```

`ReadinessGate`는 INITIALIZING/READY/ABORT를 유지하며 INVALID는 같은 cycle의 전이 이벤트로 기록한다. 예: `events=("INVALID","ABORT")`. INVALID인 상태로 한 tick 더 달리는 구조가 아니다.

- 초기화: 새 trial의 arming clock 이후 정상쌍2개가 필요하다. 첫상태INITIALIZING을관측하기전READY도차단한다. Controller에는EgoState를전달하지않고brake 후보만생성한다.
- 초기화 deadline .2s는Gate고정값이며 arming 시각부터 잰다. B2 보고의초기화시간은첫센서쌍부터였다는 차이를명시한다. 초기화중명백한invalid도보수적으로ABORT한다; 단순INITIALIZING대기는허용한다.
- READY: DERIVED EgoState, finite 위치/속도/yaw, 현재frame 및age≤.05s, 원SENSOR출처의이전/현재4개origin,동일pair frame/time를검사한다. worldclock은20Hz연속tick이어야한다(시간표현 반올림 비교에만1e-6s 허용; Gate값변경아님).
- READY 이후 누락/중복/역순/미래/stale/pair불일치/비정상숫자/출처·자료형·좌표오류가1회라도발생하면즉시ABORT. provider/후보생성예외도사유를보존해ABORT한다.
- 마지막정상EgoState를보관하는cache가없다. 이전state에새frame을붙이지않는다. ABORT 이후provider/Controller를다시호출하지않고ABORT를유지한다. 정상센서가돌아와도자동복귀하지않는다.
- 별도 승인된새trial은새provider/Gate/Controller를생성하고다시INITIALIZING부터시작한다. 이정책은첫센서폐루프시험용이며최종자율주행시스템의영구정책이라고주장하지않는다.

## 4. Abort 명령과 dry-run 경계

기존 `m1_adapter.py:emergency_brake()`의 `VehicleControl(brake=1)` 및 `Controller.step()`의stop 경로를읽고동일값 **steer=0, throttle=0, brake=1**을사용했다. 새제동수치를고르지않았다. 공유M1코드를리팩터링하지않고순수 `brake_candidate()`에서프로젝트ControlCommand를생성한다.

clock자체가유효하지않으면제동후보의stamp.valid=False로표시하며sensor신선도를꾸미지않는다. 미래실행adapter는그경우유효EgoState검사를기다리는일반주행경로가아닌기존emergency_brake 경로로처리해야한다. 이번에는물리적제동을확인하지않았다.

`SensorControlDryRun.step(gnss,imu,clock)` 흐름은:

1. provider → Gate.
2. READY일때만 sensor위치로Route projection/동일lookahead(`4+.3*speed`) 및20km/h fixed MotionTarget,기존endpoint_target,Controller 계산.
3. INITIALIZING/ABORT에서는cruise_command=None, ego=None, protective_command만반환.
4. 모든출력applied=False. adapter/Vehicle/apply_control/tick을받거나호출하는인터페이스자체가없다. Behavior/가짜환경관측/GTfallback도없다.

GT observer를변경해도같은센서에대한후보명령은동일하다. Localization/Readiness에GT입력인자가없고GT provider/CARLA를import하지않는다.

## 5. 실제로 검사 가능한 Entry와 첫 실행범위

`m2_entry.assess_entry()`/`scripts/check_m2_entry.py`는 **저장된 독립검증 집계**만 읽는다. GT로계산했던집계수치는과거Entry성능검사의근거이며주행시EgoState/target/Controller에주입되지않는다. Gate통과여부만dry-run arming에사용한다.

고정파일SHA256 `fffc8a598ccaa418ceac958fd524beb4ad36646218dfa6ddfc21bc5c3b5ee044` 확인 후 기존B2 `check_gates()`를재사용한다. source profile/독립seed/표본/finite/필수contract counts/정지구간근거도확인한다. 비어있거나부정확한자료는fail closed한다. 원본JSONbytes나수치는변경하지않았다.

| Entry 항목 | 고정값 |
|---|---|
| position RMSE/P95/max | .01/.02/.05m |
| speed MAE/abs bias/P95/max | .15/.10/.30/.80m/s |
| heading mean/P95/max | .005/.01/.02rad |
| state age / frame difference | ≤.05s / 0 |
| initialization / READY / steady invalid | ≤.2s / ≥99% / 0 |
| contract violations | 0 |

B2에서고정한추가조건(정지추정속도P95≤.25,초기invalid≤.1,저장·정리·복원)도제거하지않았다. 실제정지≤.2m/s 1초는별도Completion 기준이다. `EntryAssessment.scope`도Completion NOT_RUN을명시한다. N0기존증거검사PASS/exit0이며이는새CARLA검증이아니다.

첫실제조건은 `config/m2_c0_scope.json`에고정: **Town02, 기존약90m거의직선, 주변차량0/관련신호0,20km/h,GNSS+IMU,동기20Hz,sensor_tick0,N0,편차0,seed2042**(기존B2 future계획의첫seed). N1은N0반복검증후별도승인까지코드에서Entry거부, N2는제외한다. 기존B2의후속N1 Completion계획은삭제하지않되이번사용자지시에따라첫단계에는적용하지않는다.

실제map/주변actor/신호조건/센서설정확인은미래CARLA진입점에서필요하다. 현재scope파일은운영정책이며실제월드관측PASS가아니다. CARLA 실행용CLI는만들지않았다.

## 6. 오프라인 검증

- 신규 **40개**: 2D평면/고도/정지, N0/N1기록fixture,Entry각수치초과·누락·hash변경, 초기화/READY유지/ABORT,missing/연속missing/duplicate/out-of-order/stale/future/pair/NaN/inf/source/type/좌표오류,clock/초기화timeout,예외/재시작,GT분리,작은yaw변동,명령후보·실제적용불가,요약명칭.
- 최초 신규36/36 PASS → 추가예외/연속결측/새trial검증포함39개 및 전체 **Windows267/267, WSL267/267 PASS**.
- 이후요약명칭1개추가: 최종 **Windows268/268 PASS(4.955s),exit0**. 현재core readiness/provider는WSL267통과시점과동일하다. 최종요약출력변경+신규1개를포함한WSL268은 **NOT_RUN**.
- WSL최종명령은자동승인검토가 `Selected model is at capacity`로실행전거부했다. WSL/테스트/CARLA문제가아니며재시도·우회실행하지않았다. 최종명령실행파일/결과로그는생성되지않았다. 반환메시지를별도작은증거JSON에보존한다.
- 기존M1소스/테스트파일/경로/Controller/평가기준은불변. 전체Windows회귀에기존228개가포함되며,변경한기존테스트는M2속도계약1개뿐이다.

로그: `results/m2/checkpoint-m2b2-{windows,wsl}.log`, `m2c0-new-tests-01.log`, `m2c0-{windows,wsl}-full-01.log`, `m2c0-windows-final.log`, `m2c0-entry-evidence-01/entry-assessment.json`.

## 7. 미검증·다음 작업

실제센서폐루프/물리제동/입력이상중단/부분로그·actor정리연동/센서EgoState종점판정은아직NOT_RUN이다. 단일tick소유권과실제callback순서도미래adapter접합에서확인해야한다. dry-run에서과거목표계산을재사용한것은완주나안정성증명이아니다.

CARLAcompass가accel/gyro잡음의영향을받지않는한계와N2stress FAIL을유지한다. 작은yaw unit검사는유한명령/복귀방향만확인했으며실제heading robustness가아니다. 종점민감도,경사/현실GNSS/곡선/RGB/LiDAR/ROS2/OpenSCENARIO는여전히미검증이다.

**다음 작업1개:** 승인서비스가가능할때변경없는현재코드로WSL전체268회귀만확인한다. 그전후어느경우에도별도승인없이실제센서폐루프를시작하지않는다.

## 8. 변경 파일과 Git 마감

현재 main/HEAD는 B2 checkpoint `67cf6a7`이다. C0는 관련16파일(수정8+신규8)을 로컬에 보존하고 staged0/commit0/push0으로 마감했다.

| 구분 | 파일 | 핵심 변경 |
|---|---|---|
| 수정 | `src/autonomy/localization.py` | 수평2D 속도 |
| 수정 | `src/autonomy/shadow_metrics.py` | 앞으로 생성되는 provider 속도 요약의 잘못된3D 명칭 제거 |
| 수정 | `tests/test_m2_localization.py` | 기존1개 속도 기대값을 새2D 계약으로 전환 |
| 수정 | `PROJECT.md`, `STATUS.md`, `NEXT_ACTIONS.md` | 현재단계/미검증/차단된 다음검증 추가 |
| 수정 | `docs/DECISIONS.md`, `docs/DEVELOPMENT_LOG.md` | 결정 및 실제 수행 이력 누적 |
| 신규 | `src/autonomy/m2_entry.py`, `src/autonomy/m2_readiness.py` | 고정 Entry 검사, readiness/abort, dry-run 후보 |
| 신규 | `scripts/check_m2_entry.py` | 저장된 집계만 읽는 오프라인 CLI |
| 신규 | `config/m2_c0_scope.json` | N0 최초조건과 N1/N2 제한 |
| 신규 | `tests/test_m2_readiness.py`, `tests/fixtures/m2_c0_sensor_pairs.json` | 신규40개와 작은 GT제거 기록 fixture |
| 신규 | 본 보고서, `docs/M2_C0_OFFLINE_EVIDENCE_2026-09-17.json` | 범위/결과/NOT_RUN 구분 |

`git diff --check` PASS. tracked 전체 stat은 **9파일 +101/-8**이며 unrelated daily31줄과 STATUS기존2줄을 포함한다. 이를 뺀 C0 tracked 범위는8파일 +68/-8이며 신규8파일은 `git diff --stat`에 아직 나타나지 않는다. 전체 working tree modified9/untracked52 중 기존untracked44개는 그대로다.

보존 점검: 보호 대상11파일 차분없음, 모든 M1 테스트 차분없음, B2 원본9개 shadow.jsonl의 SHA256이 기존 증거와 일치. C0에서 CARLA 실행·접속·주행, 설치, 시스템설정 변경, Notion 수정은 하지 않았다.

# M4 ScenarioRunner / OpenSCENARIO 최소 연결 — 2026-10-12

**오프라인 인터페이스 구현 및 관련 39검사 PASS, 공식 XSD PASS. 실제 ScenarioRunner/CARLA 통합·센서 생성·주행·충돌회피는 모두 NOT_RUN.** 시나리오 실행 진입점과 차량 명령 적용은 아직 열지 않았다. 기존 ROS2 실제 DDS 5사례 PASS는 유지하며 이번에 재실행하지 않았다.

## 1. 버전과 실행 환경

공식 저장소의 조회 시점에는 0.9.16 이름의 브랜치가 없고 릴리스 태그 `v0.9.16`이 있다. master의 조회 시점 커밋도 같았지만 이동하는 master를 기준으로 하지 않는다.

- 공식 README는 이 릴리스를 CARLA0.9.16 호환으로 명시한다. 단 `CARLA_VER`에는0.9.13이 남아 있고 CLI 버전 표시는 최소지원0.9.14를 사용한다. 따라서 Docker/Jenkins 기본 다운로드 설정을 그대로 사용하지 않으며, 태그만으로 실제 runtime 호환성을 검증했다고 주장하지 않는다.
- 고정 커밋: `94ff3b8af752bad2b9d464ad5105868906aa34c0`.
- 분리된 소스: `results/dependencies/scenario_runner-v0.9.16/` (상위 저장소 ignored; shallow tag checkout). 소스만 받았으며 패키지는 설치하지 않았다.
- Windows `D:/CARLA/client-check/Scripts/python.exe`: CARLA Python API0.9.16 존재. py-trees/xmlschema/numpy/networkx/Shapely/ephem/lxml 없음.
- WSL Ubuntu22.04 Python3.10.12: 알려진 `/opt`, `/home/taeho`, `.venvs` 및 프로젝트 경로에서 기존 ScenarioRunner 설치/소스를 찾지 못했다. 전역 디스크 검색은 하지 않았다. 시스템 Python에 lxml이 있어 XSD 검사에 사용했다.
- 기존 `/home/taeho/.venvs/m3-perception-rfdetr/bin/python`: carla0.9.16, numpy2.2.6, networkx3.4.2. py-trees/xmlschema/Shapely/ephem 없음. `opencv-python` 배포판명은 없음(다른 OpenCV 배포판 유무를 이 결과만으로 단정하지 않음).
- 공식 requirements: py-trees0.8.3, numpy1.24.4, networkx3.4.2, Shapely2.1.1, xmlschema1.0.18, opencv-python4.7.0.72, antlr4 runtime4.10 및 psutil/ephem/tabulate/matplotlib/six/simple-watchdog-timer/graphviz.

**기존 인지 환경에 requirements를 일괄 설치하면 NumPy가 강등된다. 설치하지 않았다.** 다음 환경안은 별도 WSL Python3.10 가상환경 + CARLA API0.9.16 및 동일 CARLA PythonAPI의 agents 경로이다. Windows0.9.16 서버와 연결할 host는 다음 승인 실행에서 재확인한다(과거 IP 고정 재사용 금지). 인지 worker의 기존 환경과 ScenarioRunner 환경 간 자료 전달도 아직 확인해야 한다. 격리 환경 설치·import 호환성·서버 접속은 별도 범위이며 현재 READY가 아니다. ROS2 환경/Windows Python을 수정하지 않았다.

공식 근거(위 커밋에 고정): [지원 요소](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/Docs/openscenario_support.md), [requirements](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/requirements.txt), [실행기](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/scenario_runner.py).

## 2. 단일 시나리오와 실제 배치 근거

산출물:

- `config/scenarios/m4_town02_stationary_lead.xosc`
- `config/scenarios/m4_town02_stationary_lead.json`
- 기존 경로 `config/m1_route.json` 그대로 참조하며 SHA256 고정.

배치 원본은 `results/m3/m3d2-20260927-stopped-lead-04/gt-projection.json`의 frame5455 및 `lead-initial.json`, `result.json`이다. 기존 PASS 범위는 `docs/M3_D2_NO_CATCH_UP_2026-09-27.md`와 preparation/final-assessment에 명시돼 있다.

|항목|새 시나리오 설정과 출처|
|---|---|
|맵/도로/차선|Town02 / road12 / lane−1, 기존90.0086m 경로|
|차량|Ego/lead 모두 vehicle.lincoln.mkz_2020|
|Ego CARLA x,y|136.50137329101562, 105.44943237304688|
|Lead CARLA x,y|121.61172485351562, 105.43930053710938|
|두 차량 yaw|−179.96102905273438도, XML에는 rad 변환|
|spawn z|0.5m: 기존 spawn 코드/실행 기록 재사용. 정착 후 frame5455 z=0.2147564292와 구별|
|간격|기존 정착 후 범퍼9.997270922m, 중심 진행거리14.889651885m, 초기허용오차±0.5m|
|시간|dt0.05s, 관측창18s, seed2042|
|Ego|초기0, 요청 상한20km/h; FOLLOW/종점 제약은 기존 코어 계산|
|Lead|처음부터 목표속도0, 재출발 없음|

좌표 헤더 `CARLA:`를 사용하여 OSC 파서의 별도 y/yaw 반전을 방지한다. 코어 경로는 기존 오른손 좌표계를 유지한다. 차량 BoundingBox는 과거 실제 local corners로 계산했다. 필수 Performance/Axles는 **이 SR 버전이 무시하는 XML 형식용 0값**으로 명시했으며 차량 물리 측정값이 아니다. 실제 물리는 CARLA blueprint를 사용하고 실행 전 다시 검사한다. 조향 geometry2.86046875m/1.2217303432379762rad도 과거 실행값을 연결 설정에 보존했다.

**과거 시험은 선행차15km/h→7초부터 감속→정지였다. 새 시험은 처음부터 정지한 선행차다.** 배치/코어 재사용이지 동일 실험 재현이나 신규 PASS가 아니다. 10m 범퍼 간격 때문에 Ego가20km/h까지 도달할 것을 요구하지 않는다. 최고속도 성능 평가 실험도 아니다. 기존 FOLLOW 목표 잔여속도/creep 한계와 ≤0.2m/s 기준을 보존한다.

## 3. 지원 문법과 실행기 특성

사용 요소는 FileHeader1.0, LogicFile(Town02), Vehicle, WorldPosition/TeleportAction, Init ControllerAction(external_control), SpeedAction(0), Story/Act/Event와 SimulationTimeCondition이다. 공식 지원표 및 parser 구현을 대조했다. 자동주행 ActivateControllerAction, 임의 CustomCommandAction, GT 거리 기반 Ego 속도 명령은 없다. 고정 경로는 프로젝트 JSON에서 코어로 직접 전달한다. 지원되지 않는 Init AssignRouteAction을 넣지 않았다.

Lead는 기본 SR NPC 제어기의 초기 목표0과 명시적인 초기 SpeedAction0을 사용한다. 실제 완전 정지 유지 여부는 다음 시험의 독립 평가 대상이다. Event는18초 이후 speed0을 다시 지정하며 Act에도18초 종료조건을 둔다. 초기 SpeedAction 즉시 완료로 전체 Story가 조기 종료되는 형태를 피했다. **시간 종료는 관측창 종료일 뿐 성공 조건이 아니다.** Storyboard 종료만 신뢰하지 않고 실제 사용되는 Act 종료조건도 명시했다.

`scenario_runner.py`는 `--agent`와 `--openscenario`를 동시에 주면 차단한다. 따라서 일반 route-agent 명령을 제안하지 않는다. Ego에는 공식 `external_control`(자체 명령을 쓰지 않는 controller)을 지정했다. 향후 같은 SR 프로세스의 OSC custom-controller callback에서 이 프로젝트 연결부를 호출하거나 동일 책임의 hook을 구현해야 한다. 그 실시간 hook은 **NOT_READY**이며 현재 파일을 단독 실행하면 프로젝트 Ego 자율주행이 연결되지 않는다.

## 4. 구현된 코어 연결과 소유권 계약

`src/autonomy/adapters/scenario_bridge.py`:

- `load_stationary_lead_bridge`: 실제 JSON의 정책/소유권/실행차단 및 기존 route SHA256을 확인하고 경로·차량 조향 geometry만 코어로 전달한다. Actor 배치/GT 정보는 코어로 넘기지 않는다.
- `ScenarioOwnership.validate`: World/차량/tick=ScenarioRunner, sensor=project_sensor_adapter, dt=.05, 실제명령적용False만 허용.
- `ScenarioCoreBridge.start/observe`: 기존 GNSS/IMU `SensorEgoProvider`가 만든 READY `EgoEstimate` + 기존 RGB/Radar producer의 `LeadSelection` + simulation clock을 받는다. 신규 변환이나 GT 입력 경로 없음.
- source/validity/원본2sensor lineage/current frame/time/연속dt를 검사한다. 기존 `SensorFollowControl.step` → 기존 `Behavior.decide` → `endpoint_target` → 기본 `Controller.step` 재사용. WorldState/MotionTarget/ControlCommand 계약 불변.
- 동일 센서 관측을 반복 사용할 때 lead의 원본 frame/time을 보존하며 기존 .25초 freshness 및 실패정책 유지. Ego는 기존 localization과 같이 현재 frame 자료만 허용.
- 누락 초기에는 기존 전제동 대기, 이후 누락·stale·invalid·GT·tick 역전/누락·core exception은 중단 고정. 새 세션 없이 정상 자동재개 불가. 비정상 최초 clock은 유효 command stamp를 조작하지 않고 None 반환. 모든 결과 `applied=False`; GT/Actor/World/Client 참조나 `apply_control` 호출 없음.
- `register_sensor_cleanup/close`: 자신이 소유한 센서 callback만 역순 정리. 하나가 실패해도 나머지 시도, 실패/미확인 기록, 반복 close 안전. timeout/종료를 성능PASS로 바꾸지 않음. 차량·World 정리는 외부 소유자가 별도 확인해야 함.
- `require_live_integration`: 현재 실제 진입은 명시적으로 NOT_READY 차단.

|책임|소유자와 경계|
|---|---|
|서버 시작·정상 종료/포트|기존 session launcher/supervisor. 과거 실행 승인 재사용 금지|
|맵 로드·spawn·Ego/Lead 제거|ScenarioRunner/CarlaDataProvider. 코어에 Actor를 넘기지 않음|
|sync 설정/tick|ScenarioRunner 초기화와 ScenarioManager 단독. 기존 M3 runner/ROS node의 tick 동시 실행 금지|
|센서 attach/callback/drain/destroy|향후 borrowed-Ego sensor lease. 지금은 자료/cleanup callback 계약만 구현|
|관측 생산|기존 GNSS/IMU provider와 RGB/Radar lead producer. Actor ID/GT pose/velocity 입력 금지|
|Ego 명령|연결부는 proposal만 계산. 미래 OSC callback이 유효성/독립 안전감독 이후 한 곳에서 적용해야 함|
|GT·충돌·차체·거리|별도 평가/안전감독. 센서 판단으로 역류 금지|
|최종 판정|원본 관측/명령/독립 평가/센서정리/차량부재/World 복원/서버종료 모두 확인한 별도 결과|

현재 `M3DetectorAdapter`는 자체 World 준비/차량생성/tick/cleanup을 소유한다. 이것을 그대로 SR 내부에서 시작하면 이중 소유가 된다. **기존 Adapter를 수정하지 않았으며 borrowed-Ego sensor lease 분리가 실제 통합의 남은 작업이다.** SR ScenarioManager의 cleanup은 CarlaDataProvider를 정리하지만, CLI cleanup 일부 호출은 주석 처리돼 있고 원래 설정/날씨/시점의 완전 복원을 보장하지 않는다. 실패 경로 포함 독립 복원/잔여Actor 감사를 재사용해야 한다. 기존 NO_CATCH_UP pacing도 SR tick 경계에는 아직 연결되지 않았다.

## 5. 검사 결과와 실제 검증 한계

근거 `results/analysis/2026-10-12-m4-scenario-offline/`.

- Windows Python: 신규11 + 기존 FOLLOW8 + M1 route/controller9 + Behavior11 = **39 PASS**, exit0. 동일 센서합성 입력4회에 대해 직접 기존 코어 호출과 연결부의 명령/WorldState 동일. 오류/latch/cleanup/clock/geometry/기본 정책 검사 포함.
- WSL 시스템 Python/lxml: **공식 고정 커밋 OpenSCENARIO.xsd로 전체 .xosc 검증 PASS**, 자체 설정/저장 경로 정합 검사 PASS, exit0.
- 공식 `OpenScenarioConfiguration` 생성자는 `_set_carla_town`에서 Client.get_world/load_world 등 RPC를 요구한다. **공식 runtime 파서 직접 실행 NOT_RUN.** lxml+공식XSD 검사를 공식 ScenarioRunner 실행 PASS라고 부르지 않는다. CARLA map projection/Actor spawn/센서 추론/stop 성능/정리 실증도 NOT_RUN.
- 최초 호출: 존재하지 않는 test_controller 지정으로29PASS+1importERROR/exit1. 실제 기존 파일 `test_m1`로 수정 후38PASS, 실제 설정→코어 연결 검사1개 추가 후 최종39PASS. 원본 `tests-first.txt` 보존.
- 최초 XSD 준비 검사: Windows CRLF checkout을 WSL Git 기본 해석이 수정으로 표시하여 차단. 내용 변경은 없었고 검증 명령에만 `core.autocrlf=true`를 적용했다. 전역설정/소스 수정 없이 통과. 존재하지 않는 Controller.reset 호출도 코드 확인 중 새 Controller 인스턴스로 교체하여 기존 API를 유지했다.

재현 명령(프로젝트 루트; 첫 명령은 PowerShell 세션에만 PYTHONPATH=`src;tests` 설정):

```text
D:/CARLA/client-check/Scripts/python.exe -X utf8 -B -m unittest -v test_scenario_bridge test_m3_follow.FollowTests test_m1 test_behavior
wsl -d Ubuntu-22.04 -- python3 -B scripts/check_m4_scenario.py --source results/dependencies/scenario_runner-v0.9.16 --xsd --output results/analysis/2026-10-12-m4-scenario-offline/xsd-validation.json
```

## 6. 다음 단일 actual 계획 — 현재 실행 불가

먼저 별도 승인으로 격리 SR 환경/import 검증, borrowed-Ego 센서 callback, OSC hook, 실제 명령 gate, 독립 안전감독/종료/World 복원 연결을 완료한다. 서버 crash 원인은 UNKNOWN이며 보호 검사를 유지하고 덤프 수집 준비·서버 정상화·새 사용자 실행승인/관찰 준비를 확보한다.

그 이후 **새 세션1회 Town02/Ego정지→front sensor readiness→정지lead 뒤 FOLLOW감속·정지→관측18초 종료**를 제안한다. 위 x/y/yaw/blueprint/간격을 재검사하고 ClearNoon을 명시 설정·기록한다(현재 XML은 날씨를 자체 설정하지 않으므로 session preflight 책임). 준비 중 full brake, GNSS/IMU 및 RGB/Radar fresh 입증 전 가속 금지. 정상 제어 구간 전 initialization clock/state를 새로 만든다. dt.05 단일tick/NO_CATCH_UP, collision/차체/관측신선도/lead실제정지/명령적용을 기록한다.

판정은 실행 전에 고정한다: 정상 FOLLOW에서 실제 전진·감속이 발생하고, 앞차 앞 양의 범퍼간격을 유지하며 센서속도 및 독립GT속도≤.2m/s를 정상 제어 중 연속≥1s 유지; 충돌0·센서/차체/안전위반0·자료완결·명령적용·소유센서/Actor정리·World복원·서버exit0/포트해제. 창 종료 강제제동이나 초기정지를 FOLLOW정지성공으로 세지 않는다. 안전감독의 gap/차체 임계값과 최소 전진 입증값은 기존 코드 근거로 실행 전 확정해야 하며, 현재 비교검사만으로 새 안전기준을 승인한 것은 아니다. timeout에서 stop 증거가 없으면 미완료, 센서/안전위반은 원인별FAIL, 비교/인프라 장애는 INVALID로 분리한다. 재실행 자동화 없음.

V1·기존 실제 원본·M3/M4 미커밋 구현 보존. ROS DDS PASS 유지. Radar actual은 인프라 실패/검출 미평가, 차선변경 CLEAR/EXECUTE NOT_READY, 속도제어 PAUSED/Baseline 기본/C1~C3 FAIL/C4 actual 미검증/overshoot OPEN. 최종 목표 환경A/B·35km/h·IN_ODD90% 불변. commit/push/Notion/설치/CARLA 실행0.

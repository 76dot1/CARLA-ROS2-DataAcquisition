# 시간 연속 표면 수집·대응 — 2026-10-01

## 판정

`m3urban-20261001-temporal-surface-01`: **수집 COMPLETE / 서버 exit0**. Fresh actual 정확히1회, 재실행0. 분석 결론은 **B — 측정은 되지만 단절과 명목 경로 중심 가정의 편향 때문에 연결 불충분**이다. 자율주행/FOLLOW 성공이 아니다. ego는 관측 중 실제 속도0, NPC만 물리적으로 이동했다. 모든 새 관측은 `control_valid=False`, `velocity=None`, 대상 identity 미확정이다. 공식 유효구간0·확정선택0과 이전 성공/실패를 유지한다.

## 사전 고정 조건과 실제 움직임

Town02 기존 canonical urban route(road5→junction188/road224→road8), ego 기존 entry progress59.999995m 고정. NPC 초기 progress72m는 수집용 교차로 내부 배치이며 신호 통과 검증이 아니다. TM에 단일 NPC만 등록, 경로72→86m 지정, 차선변경 금지, physics 유지. 요청1m/s는 `set_desired_speed(...,3.6)`으로 전달한다. [CARLA0.9.16 MotionPlanStage.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/trafficmanager/MotionPlanStage.cpp#L124)의 `/3.6f` 단위 변환을 확인했다. world.tick 소유자는 기존 adapter 하나다. ego autopilot0, 매 tick pose 변경0, 신호 mutation0.

계획: startup30ticks 뒤 initial hold2s / NPC 이동 최대12s / 종료 제동 최소6s. progress84 또는 이동예산 종료 시 제동, progress86·속도2m/s·전차체 경로거리1.85m 감독. local Map/실제 validator로213점·2전환 확인. 이상적 차체의72–86m 최대 lateral1.312295m. 두 센서 중 공통 수평 시야가 없는 위치0/141이나, 이는 실제 반사/검출 보장이 아니다. 2m 제동여유는 계획상의 여유이며 실제 최소 감속 보장이 아니다.

|관측 기준 시각|명령 phase / ticks|실제 lead progress|
|---|---|---|
|0–1.95s|INITIAL_HOLD /40|71.999989→71.999989m|
|2.00–13.95s|MOVE /240|71.999989→79.042536m|
|14.00–19.95s|FINAL_HOLD /120|79.066420→79.066186m|

앞차 실제 이동 약7.066m, 최고속도1.718763m/s. 요청속도와 실제 속도를 동일시하지 않는다. 실제 exact0 최초 종료 hold 시각14.60s. 계획상의84m까지 도달했다고 쓰지 않는다. ego startup 최대0.013390m/s, 관측400ticks에서는0m/s. 앞차 lateral −0.000018→0.380789m: 이전 ±0.25m 중심 prior 밖의 실제 자료가 포함되며 이 사례를 숨기거나 GT로 추정값을 보정하지 않는다.

## 수집 완결성과 lifecycle

기존 front RGB90°/Radar30°1500pps, left yaw−45° RGB90°/Radar80°3500pps, mount·1280×720·20Hz 센서 설정 불변. 기본 renderer/no override, dynamic spectator ON, no-catch-up .05s. PairCapture 생성 seam으로 이번 run에만10Hz 저장/201장·metadata16MiB를 전달했다. 공용200MiB/기본3장 설정은 유지한다. Callback은 복사/admission만 수행하며 PNG/모델/RPC 없음.

|방향|RGB/Radar callback|정상 원본|startup 원본|예정 누락|동일frame Radar+valid sensor pose|
|---|---:|---:|---:|---:|---:|
|front|430/430|200|1|0|200/200|
|left|430/430|200|1|0|200/200|

첫 source1369, 정상1399–1797(정확히2frame 간격), 마지막 tick1798. 관측20s/200시각/400영상이며 독립400장면이 아니다. 최초 BGRA 포함402장, 원본1,481,932,800bytes. RawWriter hash/ledger/audit PASS, queue/저장 오류0. 분석 포함 약1.65GB로2GiB 이하. 센서 ego pose와 evaluator-only transform(pitch/yaw/roll), local bbox, world vertices, 속도/angular velocity/route/lateral을 분리 보존했다.

ego135/lead139, RGB140/142, Radar141/143, GNSS137/IMU138, ego collision136/lead collision144. Collision0, pair drain·owned destroy·actor absence·settings/weather/spectator 복원·독립 post PASS. PID31756 경로/생성시각을 대조하고 WM_CLOSE만 사용했다. close helper 자체 exit code는 null이지만 canonical launcher의 별도 `server-observation.json`에서 **ExitCode0**을 확보했다. 포트2000–2002 비어 있음. 강제종료0. 이전 split-static-02의 비정상 exit 기록은 불변이다.

## 고정 기준선과 causal 대응

`m3_urban_surface.py` 수식/prior/.15m 잔차/면 span.30m/support6/6초기화·120평가 한계는 변경하지 않았다. 원 BGRA402장에 기존 Nano 생성384/predict512/FP32/동일weights를1회 적용했다. 정상400영상의 전체 적격3641후보를 raw→surface 처리하고 baseline 파일을 먼저 닫은 뒤 시간순 대응했다. GT-best 선별이나 GT 추적 입력은 없다.

`SurfaceTrack`은 방향별로 분리된 작은 causal 대응이다. 위치 gate=.6m+2m/s×경과시간, 방향20°, 유지상한.30s를 실행 전 config에 고정했다. 동일 source의 정확히 같은 point 집합만 계산 재사용한다. bbox index/point index를 영속 ID로 사용하지 않는다. 복수 rear 후보 또는 불일치 후보가 남으면 AMBIGUOUS. 이번 자료에서는 AMBIGUOUS0이나 identity 확정은 아니다. 측면 일치 비교는 공통 world anchor에 대한 평면 offset을 사용한다(원점 의존 plane 상수 직접 비교 금지). 이 좌표 불변성 보완은 정책/GT 튜닝이 아니다.

rear가 없으면 side를 기록하거나 제한된 zero-order hold(마지막값 유지)만 PREDICTED로 반환한다. 측면만 볼 때 gap=None이며 rear timestamp를 갱신하지 않는다. `last_full_rear_measurement_time`/`last_any_surface_time`/state time은 별도다. .30s는 진단용 예측한계이고 live .25s freshness를 바꾼 것이 아니다. Front/left를 단일 track으로 병합하지 않았다. 센서 간 identity handoff는 미구현·미검증이며 동시시각 비교만 한다.

## 실제 관측 결과

|방향 /200표본|MEASURED_REAR|SIDE_ONLY|PREDICTED|LOST|실측 gap MAE /max abs|예측 MAE /max abs|
|---|---:|---:|---:|---:|---|---|
|front|70|0|9|121|.047029 / .178500m|.038215 / .084702m|
|left|103|77|7|13|.153884 / .354364m|.135648 / .242690m|

실측 bias front+.045494m/left+.153884m. 정상200시각 중 어느 방향이든 rear150(75%), 둘 다 rear23, 둘 다 rear없음50. 예측16영상은 이150에 합산하지 않았다. 선택된173출력 bbox의 evaluator IoU .737546–.838107, .5미만0: 이번 자료에서 명백한 다른 가까운 bbox 선택 증거는 없지만 actor 정답이 Radar에 있는 것은 아니다. 공식선택0은 유지한다.

방향별 실측 episode front6/left28, 간헐 복귀 front5/left27. 이를 영속 대상 재식별 PASS라고 부르지 않는다. front 마지막 rear=관측8.10s/frame1561, 이후8.20–19.90s 118표본 미측정. left 마지막 rear19.20s/frame1783. 양쪽 rear없는 연속 최대7표본은19.30–19.90s/frame1785–1797(표본 timestamp span .60s; nominal coverage .70s). 그 전 양쪽 결측11.90–12.40s/frame1637–1647은6표본. 전체22개 결측 episode는 assessment에 모두 보존했다. Left 초기0–3.90s에는 rear없고 주로side만 있으며 그때front가rear를 제공했다.

동시 rear23시각의 방향간 gap차 평균.038273m/max.122442m. 이는 방향전환 전후 실제 object identity 연속성 검증이 아니다. 프레임별 기준선의rear수와 대응후실측수가 같으며, tracker가 측정 성공률을 늘렸다고 주장하지 않는다.

실패/편향 사례:
- frame1639/left 후보0 raw24: 측면11–15점이 남지만 rear1–3점/span최대.277m로 기존.30m 조건 미달. SIDE_ONLY, rear값 생성 안 함.
- frame1757/left: gap14.441569m vs 6DoF bbox rear reference14.087205m, **+0.354364m**. actual lateral.380682m. 여러 local fit은 width/route 가정 충돌, 두 fit만 통과했다. 최적화 성공과 정확성을 구분해야 한다.
- frame1797/left raw22: rear3/side13인 해는 SIDE_ROUTE_WIDTH_ASSUMPTION_CONFLICT, 다른 해는 rear span.117m 미달. 마지막 구간은 눈에 차량이 있어도 rear 측정이 없다.
- Left lateral≤.25m 30출력 MAE.100781m, >.25m 73출력 MAE.175707m. 연관은 관측됐지만 lateral만이 오차 원인이라는 인과증명은 아니다.

평가를 두 종류로 보존: 기존 yaw-only `evaluation.json`, 새 기록된 pitch/yaw/roll/local bbox로 만든 `evaluation-6dof.json`. 위 표는 후자다. GT bbox rear center를 같은 Route.project로 비교했고, mesh 표면/차체최단거리는 아니다. GT는 baseline/tracking 저장 뒤에만 평가했다.

## 비용·검사·한계

Nano402회 forward [1,3,512,512]/float32 확인. 입력384기본/모델생성384 불변. detector 처리합15.175788s, 평균37.751ms, 최댓값2.486434s(첫 cold 호출 포함). frozen raw→표면 합16.494120s; 방향별 표본평균 front28.271ms/left54.199ms, 최대247.595/258.980ms. 동일point집합 중복 제외 optimizer1638시도 중85미완료. 해당 모델을 정상해로 승격하지 않았다. causal 대응400회 합.007125s, baseline JSON.584043s, replay 전체18.102599s. 기존 이미지 분석기의 association/JPEG/IO 개별 시간은 **NOT_RECORDED**이며 새 추론을 반복해 채우지 않았다. 추론만의 시간을 전체인지 지연으로 부르지 않는다. CARLA 동시부하 freshness 보장 없음.

검사: Windows 수집경계+기존split10 PASS(실제 Town02준비→spawn 경계, single TM start/stop, progress stop, cleanup 예외, source cadence/원본 writer, default budget); WSL causal4 PASS(timestamp 순서/expiry/동일point 재사용/가까운 대안 보존/side timestamp/실제JSON). 합성 검사는 실제 인지 검증과 구분한다. 새 서버 추가/추가actual/센서변경/튜닝/commit/push/Notion0, staged0.

현재 결론B. 다음 한 가지는 **저장된 시간연속 rear/side로 차체 횡방향 위치를 별도 상태로 식별할 수 있는지 검토**하는 것이다. 명목 route 중심선 고정이 필요한지와 측면-only 동안 rear를 실제로 유지할 근거가 있는지를 확인해야 한다. 이번에 이를 구현하거나 live FOLLOW로 연결하지 않는다. 정지자료의 과거2미출력도 소급 PASS하지 않는다.

## 파일과 재개 정보

- config: `config/m3_urban_temporal_candidate.json`; runner `scripts/run_m3_urban_temporal.py`; adapter `src/autonomy/adapters/m3_urban_temporal.py`.
- 수집 seam: `m3_urban_static.py:create_pair`, `m3_split_collection.py:PairCapture` 명시적 저장예산/offset override.
- 분석: 기존 `analyze_m3_urban_static.py` → `scripts/replay_m3_urban_temporal.py` → `scripts/summarize_m3_temporal.py`; tracking `src/autonomy/m3_urban_temporal.py`.
- run root `results/m3/m3urban-20261001-temporal-surface-01`; 원본 `temporal/{front,left}/images/*.bgra`, inventory; Radar packets/ticks/sensor-configs/actors.
- 파생 영상 `analysis/temporal-front-1399.jpg`, `analysis/temporal-left-1639.jpg`, `analysis/temporal-left-1797.jpg`를 직접 시각 확인했다. 차량이 실제 보인다는 시각평가를 자동 rear식별과 혼동하지 않았다.
- `temporal-analysis/{baseline,tracking}.jsonl`, `evaluation-6dof.json`, `assessment.json`, `scenes.json`, `timeline.png`.
- `...-checks/{source-manifest,geometry,os-preflight,server-close}.json`, tests.log/track-tests.log/analysis.log/replay.log. `...-server/server-observation.json` exit0 원본.
- WSL `/home/taeho/.venvs/m3-perception-rfdetr/bin/python`, 기존 Nano weights SHA d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d. 결과폴더는 exclusive create이므로 같은 명령 재실행 금지. 다음 actual 승인으로 이 문서의 명령/계획을 재사용하지 않는다.

> Current checkpoint status: original actual FAIL; B boundary OFFLINE FIX VERIFIED; corrected actual NOT_RUN. See M3_URBAN_LIVE_CHECKPOINT.md. Below is historical preparation.

# Ego-only 도시주행 live 연결 — 오프라인 준비

**URBAN_EGO_ONLY_LIVE_READY**: 기존 설치 환경에서 첫 실제 시험을 시도할 코드·오프라인 경계 준비가 됐다는 뜻이다. 도시90° 좌회전/두 신호 actual PASS가 아니다. 이번 CARLA server/Client RPC/actual/모델추론/설치/Notion0. 사용자가 화면을 보며 별도 승인하기 전 서버·runner를 시작하지 않는다.

## 연구 checkpoint와 범위

`0d5dee73e12009b3255bcfd6e84f3e332c3d849d` — 기존 main `6cc37db18153d567f232840220f7b2f2a9b4cacc` 위 도시 연구78파일 선별 보존/push. local main=실제 origin/main 확인, staged0. raw RGB/Radar 약1.65GB, results 전체, CHATGPT_HANDOFF, unrelated/autosave/DAILY_PROGRESS, 모델/환경, 이전 signal isolation 및 launcher 실험 변경은 제외했다. 공유 상태 문서는 HEAD에 연구PAUSED 요약만 추가한 별도 index 내용을 사용했고 원 working tree의 과거 구간은 보존했다. 미전송 commit에서 LF 정규화 후 최종 SHA를 확정했으며 raw/소스 기능 변경이 아니다. 최초 push 자동검토는 첨부 승인을 인식하지 못했으나 원문57–58행을 재확인한 후 승인되어 일반 push 완료. force/remote 변경0.

연구코드·보고서는 재현 가능한 범위로 보존했다. 별도 HEAD archive+선별 snapshot에서 raw 없이 Windows 핵심15검사 PASS, WSL urban/image/split12모듈 import와6개 config JSON 로딩 PASS. 연구 전체 replay/추론은 반복하지 않았다. `results/m3/urban-checkpoint-20261002/selection.json`, `selection-manifest.json`, `git-lf-manifest.json`, `snapshot/`에 선별 근거. 경량 결과는 각 M3_URBAN 보고서에 수록; raw를 원격 백업한 것은 아니다.

curve lead perception = **RESEARCH / PAUSED**, oracle-width C, control_valid=False, production FOLLOW 연결 아님. 이를 실패로 재판정하지 않고 core ego-only 시연의 선결조건에서 제외했다. 기존 M2 COMPLETE/앞차 제한적 완료/GREEN384·RED512·사용자 RED512 시연 LIMITED ACTUAL PASS, 과거 FAIL 및 RenderThread exact root cause NOT_CONFIRMED 유지.

## 실제 연결

| 파일 | 연결 |
|---|---|
| `config/m3_urban_ego_only.json` | lead/detector/left sensors 명시 disabled,20km/h,120s 상한,기존HSV 참조 |
| `config/m3_urban_signal_reference.json` | split-static-02의 stop/lamp 전체 정적 기하와 원본 hash. 과거 actor33/44는 재사용하지 않음 |
| `src/autonomy/m3_urban_ego.py` | binding 검증, RouteSignals→WorldState(lead=None)→기존 Behavior/Controller, profile/cap/panel |
| `src/autonomy/adapters/m3_urban_ego.py` | SignalControlAdapter→Natural→B2B lifecycle 재사용, 새 세션 binding, 승인corridor 전체차체 감독, same-frame RGB HSV |
| `scripts/run_m3_urban_ego.py` | 초기 제동→관측 기반 연속주행→B 정상RED정지 또는 endpoint, 명령/판정/실패/cleanup/result |
| `tests/test_m3_urban_ego.py` | 실제 runner/상속 apply_control/저장/실패/target 전환 및 설치지도 경계 |
| `src/autonomy/m3_urban.py` | constrained_target에 기본True 유지 lead_enabled 인자, panel의 명시 DISABLED 표시만 추가 |

이 live 구현 변경은 **미commit/미push**다. checkpoint는 연구 보존만이다. 기존 Controller/Behavior/Localization gain·수식, 직선 P10/median/selector·기본384 및 성공 config는 변경하지 않았다. lead=None과 BehaviorConfig(lead_enabled=False)는 시나리오 기능 비활성화이며 GT 없음→sensor absence라는 가짜 관측이 아니다. RF-DETR/curve estimator/TM/autopilot 호출0. 전방RGB+GNSS/IMU를 사용하고, 전방Radar30°/1500pps는 기존 B2B paired ingress 수명주기를 재사용하기 위해 유지하되 판단에는 입력하지 않는다. 좌측 연구센서0.

## 경로·신호·속도

기존213point/109.140007m: road5/lane1 → XODR467 → road224/lane1/junction188 좌회전 → road8/lane1 → XODR461 → junction76 전 endpoint. 후보 route 원본은 변경하지 않았다. 로컬 설치 Town02.xodr를 carla.Map으로만 로딩하고 live prepare가 호출할 validator를 검사했다. source/export/후보 hash 모두 `953c05f17def231239ffcadba3307628a82d0d335b67b4e29c3098f7aed1dd7d`, canonical오차0/연결2.

새 world에서 get_opendrive_id로 두 actor를 다시 찾고, stop road/lane/s/xyz와 lamp8vertices 전체를 reference와 정확 비교한다. group IDs는 새 값으로 기록한다. missing/ambiguous/기하차이/잘못된route/제동여유 부족은 spawn/주행 전에 차단한다. 정적 binding은 신호색 입력이 아니다. 색/state/timing/freeze setter0, GT 신호색 판단입력0.

| 신호 | 실제 stop의 route s | activation의 front s | 저장기하 기반 activation RGB ROI |
|---|---:|---:|---|
| A /467 |52.318105m|0m|(663,345,669,359)|
| B /461 |104.266655m|83.139992m|(607,330,614,358)|

ROI는 이상적 경로 sensor pose로 투영한 기하 결과이며 실제 색 인식/가림 검증은 NOT_RUN. landmark s를 stop으로 쓰지 않았다. B 활성 시 stop까지21.126663m,20km/h 수식상 요구 `2+v²/4+.25v=11.104938m`보다 크다. 이는 실제 제동 성능 보장이 아니다. B RED 정지 목표는 front102.266655m/origin약99.826753m. endpoint 정지는 origin108.890007m/front약111.329909m로 서로 다르다. 신호 제한·endpoint 제한 및 실제 final target을 각각 기록한다.

RouteSignals는 A만 관련인 동안 A RGB를 요구하고, fresh distinct GREEN2로 실제 front가 A stop을 넘었을 때 retire한다. A retire 후 B activate 전에는 map상 관련 신호 없음이며 A ROI를 요구하지 않는다. B는 자체 새 source/GREEN2부터 시작한다. .25s inclusive freshness 유지; relevant missing/stale는 INVALID/ABORT 안전 경로다. fresh UNKNOWN/첫GREEN1은 기존 Behavior 안전정지이며 정상 RED 정지로 합산하지 않는다.

직선상한20km/h, 곡률 sqrt(1/k) cap 최소10.249946km/h 및 기존1.5m/s² 역방향 braking profile. final=min(요청,곡률,신호,endpoint); gain 조정0. 회전 후에도 다음 신호/endpoint 여유 내에서만 재가속한다.30km/h 제외.

## junction supervisor

prepare는 기존 urban canonical/successor validator를 호출한다. runtime은 모든8개 차체 corner를 승인된 route strip(road5/224/8의 기록된 lane 폭)에 투영해 여유<0이면 ABORT한다. 교차로 바깥의 다른 lane/road 또는 다른 junction은 거부한다. 교차로 안에서는 CARLA 전역 nearest waypoint가 겹치는 connector road200 등을 반환할 수 있어, 그 임의 connector 폭을 사용하지 않고 **승인 road224의 명시적 corridor**로 판정한다. junction 검사를 전부 비활성화하거나 road200을 승인 목록에 추가하지 않았다.

독립 로컬 지도 검사에서 기존 nearest-road equality는 이상적213자세의2D corner852개 중66개를 거부했다. 명시적 corridor와junction188 gate는 이상적213자세에서 모두 통과했고 외부 corner를 거부했다. 이는 동적 steering overshoot 검증이 아니다. GT 차체 위치는 안전감독에만 사용하며 sensor localization을 보정하지 않는다. 외부 차량/보행자/다른 relevant signal도 중단한다.

## 실행·판정·표시

기존20 settling+30 센서 startup 제동과 추가4 control STARTUP cycle을 구분한다. detector warmup은 없고, 다음RED를 기다리는 강제 phase도 없다. 이후 RGB 기반 A RED면 STOP_SIGNAL/정지, GREEN2면 진행·좌회전·B 접근. B RED 정상정지(sensor/GT≤.2m/s 연속≥1s)면 종료하고, GREEN 통과 시 기존 endpoint 정상정지≥1s에서 종료한다. B RED가 없으면 `b_red_stop=NOT_EXERCISED`; B acquisition/handling과 endpoint만 평가한다.120s내 미완료는 실패/미완료로 보존하며 자동재시도0.

기존 panel을 control 반환 후10cycle마다 콘솔에 표시한다. sensor speed/final target km/h, 관련ID/RGB color, 모든cap, 최종제한이유 및 동률, STARTUP/CRUISE/STOP_SIGNAL/TURN/ENDPOINT/ABORT를 실제 계산값으로 표시한다. display 예외는 별도 secondary error이며 명령 불변. 센서 영상에 UI를 그리지 않고 callback에 UI/PNG/RPC를 추가하지 않는다. CARLA spectator 화면과 콘솔 panel은 별도 창이다. 서버 카메라 창에는 새 bbox/HUD가 없다.

단일 tick/기본renderer/no-catch-up/dynamic spectator-follow ON/자연신호 mutation0. source frame/time·pose/age, steering/throttle/brake·시도/반환/완료cycle, GT별도평가, body margin, first raw/주기표본 및 기존200MiB budget을 유지한다. normal simulation/wall ratio는 따로 기록하며 screen FPS는 NOT_MEASURED. ratio 분모가 측정 불가0이면 None으로 남긴다. cleanup/drain/독립post 후 runner 판정은 PASS_PENDING_SERVER_EXIT이며 실제 server exit0/ports receipt를 붙이기 전 최종 actual PASS가 아니다.

## 오프라인 확인

기존 Windows CARLA client Python으로 신규14+관련10 = **24 PASS, exit0**, `results/m3/urban-ego-preparation-20261002/tests-final.log`. 무제한 Mock이 아니라 제한된 actor/world 대역, 실제 runner execute/Controller/상속 apply_control/JSON writer를 사용한다. startup/normal/actuator 실패 primary 보존·cleanup, panel 실패 명령 불변, A→B, stale/missing, cap/B정지-종점 구분, wholegeometry오류·새actorID, 실제 RGB drain의 source/target 분리, real adapter constructor, 설치 local map prepare/corridor를 검사했다. 합성 vehicle 호출 통과는 실제 조향/인지 PASS가 아니다.

초기 테스트에서 native tuple과 JSON list의 직접 비교 fixture3개 실패를 JSON round-trip 비교로 바로잡았다. 빠른 합성 loop에서 monotonic 해상도 때문에 elapsed0이 가능해 정상결과 저장 전 나눗셈 오류1개를 검출했고 ratio None 처리로 수정했다. 제어 정책 변경 아님. 연구 surface/temporal/lateral/oracle 검사·RF-DETR·전체suite는 재실행하지 않았다.

## 다음 사용자 승인 후 실행 절차 — 지금 실행하지 않음

환경: 기존 Windows Python `D:/CARLA/client-check/Scripts/python.exe`, CARLA0.9.16. 모델/weights/WSL perception 환경이 이 ego-only 판단 경로에는 필요하지 않다. canonical launcher `scripts/start_m1_town02.ps1` 기본 인자(override 없이)를 사용한다. 실행마다 새 run/server 디렉터리, source/config manifest, 현재 process/port2000–2002와 저장공간을 확인한다.

1. 사용자 화면 준비 및 fresh actual1회 승인 후 전용 서버를 시작한다. 기본 launcher의 Hidden 창은 해당 새 PID의 경로/UTC생성시각/launcher ownership을 대조한 뒤 기존 OS ShowWindow 방식으로 표시한다. RED512-view-01의 창 표시 receipt는 절차 참고이며 PID/handle은 재사용하지 않는다. 창 표시가 안 되면 runner를 먼저 시작하지 않는다.
2. 사용자가 함께 볼 Windows 터미널에서 아래 runner를 실행한다. 수동운전/두 번째 tick client/추가 spectator loop를 실행하지 않는다.

```powershell
& D:/CARLA/client-check/Scripts/python.exe -u -B scripts/run_m3_urban_ego.py results/m3/<NEW_RUN_ID> --config config/m3_urban_ego_only.json
```

3. runner 터미널 Ctrl+C는 BaseException 경로에서 중단 기록→안전제동→cleanup/post/result를 시도한다. RPC timeout/서버 crash 상황에서 정상 정리를 보장한다는 뜻은 아니다. CARLA 창을 임의로 닫는 것을 중단 방법으로 쓰지 않는다.
4. runner 종료 후 새 전용 서버 identity를 다시 확인하고 기존 WM_CLOSE 정상종료/launcher exit receipt/port release를 확인한다. 잔존하면 보고하며 과거 force-kill 승인을 재사용하지 않는다. 실패 후 수정·재actual 자동 수행0.

미해결 구현 blocker는 현재 확인되지 않았다. 실제 fresh binding, 신호 가시성/HSV 품질,90° steering 및 localization/corridor, latency/서버 정상종료는 **다음 승인된 actual의 검증 항목**이다. 신호 B의 RED 여부는 자연주기에 달려 있어 보장하지 않는다. 연구재개·FOLLOW·새기능 확대 없이 사용자 승인 대기.

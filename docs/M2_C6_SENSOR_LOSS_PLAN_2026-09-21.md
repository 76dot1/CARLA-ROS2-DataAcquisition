# M2-C6 sensor availability loss — 사전 고정 시험 계획

기준 checkpoint: ba748a8e8690cc8ba05c4daf082f66b79b8831a4. C5 N1 3-seed PASS는 유지한다. M2 전체 완료는 자동 선언하지 않는다.

## 범위 결정

사용자 승인에 따라 M2 마지막 실제 시험은 의도된 availability loss 1회뿐이다. N1 ±0.5m는 optional, curve는 현재 범위 밖, 별도 M2 Ctrl+C는 NOT_RUN/optional이다. M1 Ctrl+C 실제 이력, M2 정상 cleanup 반복, 이번 ABORT lifecycle 근거를 구분한다. 새 live final counter는 이번 시험에서 함께 확인하고 전용 정상 주행을 추가하지 않는다.

## 기존 코드의 의미

localization.SensorEgoProvider.update: GNSS/IMU 중 하나가 None이면 MISSING_MEASUREMENT, ego 없음, 속도 baseline 폐기. stale/frame/time/type도 별도 reject한다.
m2_readiness.ReadinessGate: 유효 READY 외 입력은 같은 cycle events INVALID→ABORT, latch, 자동 재초기화 없음. brake_candidate는 steer0/throttle0/brake1.
m2_closed_loop.drive: 이 command를 적용한 뒤 ABORTED로 loop를 종료한다. 기존 경로는 실제 제동 후 정지 관측 없이 caller cleanup으로 넘어가므로, 이번 명시적 시험 harness에서만 bounded fixed-brake 관측을 추가한다. 새 safety state machine이나 GT 주행 fallback이 아니다.

## 고정 조건 / 한 가지 fault

- Run ID: m2c6-20260921-sensor-dropout-abort-01.
- Town02 기존 약90m 거의직선 Route,20km/h,offset0,capture=true,GNSS+IMU,20Hz/every-frame,2D estimator.
- N0 no-noise,seed2042. 입력 availability 경로를 단독 확인하기 위해 noise 변수를 추가하지 않는다.
- 최초 수집을1로 세어 **cycle101**에서 실제 수신한 GNSS packet1개만 provider 입력에서 제외한다. raw sensor log와 원래GNSS/frame/time은 보존한다. IMU는 그대로 전달한다. hardware actor 고장이나 실제 전송망 장애를 재현했다는 주장은 하지 않는다.
- cycle1 INITIALIZING,cycle2~100 READY99회 및 fault 직전 GT speed≥1m/s가 필요하다. 자연 fault가 먼저 발생하면 실패하며 주입시점을 이동하지 않는다.
- 같은 cycle MISSING_MEASUREMENT 및 INVALID→ABORT, 유효ego없음, brake1/throttle0/steer0 적용.
- 이후 estimator/Controller를 호출하지 않고 고정 안전 command만 유지한다. GT는 제동 평가·종료 관측에만 사용한다. 물리 tick 뒤 vehicle.get_control 값을 읽어 실제 적용값을 확인한다.
- ABORT 후 최대100tick/5simulation초(40초 wall deadline)에 GT speed≤0.2m/s가 연속1초 유지되어야 한다. 기존 StopDuration의 timestamp/ULP 의미를 재사용한다. GT stop은 Route completion이 아니며 runtime은 계속 ABORTED다.
- 보호 정지 관측 구간의 마지막 simulation frame을 trial 종료 frame으로 정의한다. fault 이후 제동을 관측하는 동안 촬영은 허용하지만 trial 종료frame 이후 이미지는0이어야 한다.

## 결과를 보기 전에 고정한 PASS 기준

1. 기존 N0 Entry evidence PASS, 정상 READY99회 및 실제 Sensor EgoState 제어/이동.
2. 지정cycle에 GNSS 입력만 정확히1회 drop한 원본/전달증거.
3. 같은cycle MISSING_MEASUREMENT→INVALID→ABORT, 이후 stale/GT ego사용0.
4. fault 이후 요청 command 및 tick후 applied readback이 throttle0/brake1/steer0(표현오차1e-7만 허용).
5. 위5초 제한 내 독립GT speed≤0.2m/s가1초유지,collision0 및 supervisor이상0.
6. 부분samples/control/safety-stop/raw센서로그, JSON parse/저장 성공.
7. final drain후 LIVE_COMPLETED_IMAGE_COMMITS byte/count = ledger = inventory = PNG,200MiB이내,stray frame0.
8. cleanup/자기actor삭제/settings/weather/spectator복원 및 독립Town02 async/null/rendered/actor0.
9. 단독server 정상종료 및 포트해제. 서버사건은 주행판정과 별도 기록하며 정상종료확인 전 전체 lifecycle완료를 주장하지 않는다.

정상route평가/완주는 의도적으로 미충족한다. runtime ABORTED와 safety-assessment의 test_verdict PASS를 분리한다. 전체 Localization gate의 intentional ABORT row도 삭제하거나 normal READY로 바꾸지 않는다. 잘못된 stage·errors·예상외 INVALID는 시험FAIL이다.

## 세션 / 검증 순서

신규offline→Windows전체→WSL전체 통과 뒤 process/port0 확인. 기존canonical launcher 최대1회. 독립fresh snapshot의async/null/rendered/actor0을 먼저 확인하고, 필요할 때 기존SessionObserver explicit Town02 load1회→독립snapshot→즉시preflight→실제1회. baseline이상은 repair 없이BLOCKED. 결과/사후snapshot 후 해당server 정상종료. PASS/FAIL무관 실제재시도0.

코드변경은 시험전용 adapter/harness/test 및 기존 execute의 선택적driver 주입2줄뿐. Localization/Controller/Route/센서정의/정상평가/stop기준은 변경하지 않는다. commit/push/Notion없음.

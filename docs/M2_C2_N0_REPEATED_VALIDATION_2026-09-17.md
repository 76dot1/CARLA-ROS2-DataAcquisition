# M2-C2 N0 sensor closed-loop 반복 검증 — 2026-09-17

**M2-C2 N0 sensor closed-loop repeated validation 3/3 PASS**

이번 작업은 신규 기능 구현이 아니다. 동일 실행 코드·동일 N0 조건으로 R2와 R3를 각각 정확히 1회 실행했고 둘 다 PASS했다. 승인된 기존 retry02를 R1로 포함한다. 이후 주행은 0회이며 M2 전체 완료로 표현하지 않는다.

## 1. R1 보존 및 Git 정책

- 실행 checkpoint main/`77c3523a49637405115e2685adc1b1aacfa2e7c0`을 그대로 유지했다. 문서 보존 commit으로도 HEAD를 바꾸지 않아 세 실행의 기준점을 명확히 했다. 이번 commit/push 0회.
- retry02 상세 보고서, 원본 result/평가 JSON, 235개 원본 파일의 manifest를 다시 읽고 해시를 확인했다. 이전 최초 FAIL472개와 retry01 원본236개도 보존했다. 원본 PNG/raw 로그를 Git에 넣지 않았다.
- 과거 최초 C1 FAIL / retry01 FAIL / retry02 PASS는 다른 실행이다. 과거 판정·증거를 수정하지 않았다.
- 기존 unrelated modified/untracked는 보존. 이번 산출물은 이 보고서, 경량 summary JSON, 현재 상태 문서와 별도 results 디렉터리다.
- checkpoint 당시 Windows/WSL322 PASS의 실행 코드와 현재 코드 SHA256 일치. 변경 없는 코드의 오프라인 suite를 불필요하게 다시 실행하지 않았다.

## 2. 고정 조건 및 실행

CARLA0.9.16, Town02, 기존90.008581m 거의 직선 Route,20km/h,offset0,다른 차량/보행자/관련 신호 없음,GNSS+IMU,N0 no-noise seed2042,synchronous20Hz/dt0.05,every-frame sensor_tick0,2D speed estimator,elapsed stop≥1.0s,capture=true.

같은 서버 PID16000을 R1/R2/R3에서 재사용했다. 서버 시작/재시작/지도 재로드/새 설정 변경 없이 각 run의 기존 동기 실행·복원 경로만 사용했다. R2 준비 때 C약70.15GB/D약142.57GB, Town02/async/rendered/fixed_delta=null/actor0 확인. 기존 고정 CLI와 Ubuntu22.04.5/Python3.10.12를 사용했다.

| 구분 | run ID | 이번 실제 실행 수 | 판정 / exit |
|---|---|---:|---|
| R1 | m2c1-20260917-N0-retry02 | 0 (기존 성공) | PASS / 0 |
| R2 | m2c2-20260917-N0-R2 | 1 | PASS / 0 |
| R3 | m2c2-20260917-N0-R3 | 1 | PASS / 0 |

명령은 각 새 output별로 독립 실행했다:

```powershell
wsl.exe -d Ubuntu-22.04 -u taeho --cd '/mnt/c/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex' --exec /home/taeho/.venvs/carla-project/bin/python -B -X utf8 scripts/run_m2_closed_loop.py --host 172.29.80.1 --output results/m2/m2c2-20260917-N0-R2
wsl.exe -d Ubuntu-22.04 -u taeho --cd '/mnt/c/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex' --exec /home/taeho/.venvs/carla-project/bin/python -B -X utf8 scripts/run_m2_closed_loop.py --host 172.29.80.1 --output results/m2/m2c2-20260917-N0-R3
```

R2 최상위 저장 및 독립 사후 평가가 끝나고 PASS한 뒤에만 R3 준비 검사·실행을 수행했다. runtime enum FIRST_RUN_PASS는 그대로 보존하고 각 offline assessment의 RETRY_PASS를 이 C2 표의 PASS로 표시한다.

## 3. 제어 및 실행 사이 상태 분리 근거

- 세 run 모두 INITIALIZING1(제동 유지), READY426/427=99.765807963%, 이후INVALID0. 현재 센서 frame의 DERIVED EgoState426개가 Route/Controller의 실제 명령 입력으로 사용됨을 control-cycles와 shadow 로그로 확인했다. GT fallback0, stale input 재사용0.
- GT는 센서 명령 적용 이후에 읽어 평가/로그와 기존 ABORT supervisor에만 사용한다. 성공 종료는 센서 타이머만 결정하며 supervisor 개입0.
- 각 run은 새 WSL Python 프로세스로 실행됐다. adapter.prepare에서 새 SensorEgoProvider/ControlTap을 생성하고 drive에서 새 SensorControlDryRun(hint0), sensor_stop/gt_stop, gt_hint0을 만든다. 이전 메모리 상태를 전달하지 않는다.
- R2/R3 첫 cycle은 INITIALIZING/ego없음/route없음/stop count0이고 첫 READY의 projection은 segment0/시작 위치, 정지 count0임을 실제 로그로 확인했다.
- 소유 actor ID: R1 135~139, R2 140~144, R3 145~149. GNSS/IMU ID는 각각138/139,143/144,148/149이며 실제 callback 로그는 해당 run 센서 ID만 포함한다.
- cleanup의 sensor.stop()/destroy 성공 및 errors[] 확인. collector queue/unconsumed/pending0, Python client 정상 exit0, 다음 snapshot에서 sensor actor0이므로 이전 센서 구독/콜백이 다음 run에 이어지지 않았다는 근거를 확보했다. 별도 callback thread 계측을 추가한 것은 아니다.
- R2 after와 R3 준비 snapshot의 settings/weather/map/view 비교 PASS, 위치·각도 차이0, actor0. 설정을 강제로 덮어쓰지 않았다.
- 서버의 전역 frame/time은 계속 증가하는 것이 정상이다. run별 cycle은0부터 시작하고 timer의 시작점은 각 run 자체 sensor timestamp다. 절대 frame/time 차이를 상태 오염으로 오판하지 않는다.

## 4. 세 run 지표 비교

| 지표 | R1 (retry02) | R2 | R3 |
|---|---:|---:|---:|
| 초기화(arming부터, s) | 0.10000000149 | 0.10000000149 | 0.10000000149 |
| 초기화(첫 측정부터, s) | 0.0500000007451 | 0.0500000007451 | 0.0500000007451 |
| READY ratio | 0.997658079625 | 0.997658079625 | 0.997658079625 |
| READY 이후 invalid | 0 | 0 | 0 |
| 위치 RMSE (m) | 8.38497370938e-10 | 8.38497370938e-10 | 8.38497370938e-10 |
| 위치 P95 (m) | 1.34464528425e-09 | 1.34464528425e-09 | 1.34464528425e-09 |
| 위치 max (m) | 1.41545797305e-09 | 1.41545797305e-09 | 1.41545797305e-09 |
| 추정속도 MAE (m/s) | 0.0307702511555 | 0.0307702511555 | 0.0307702511555 |
| 추정속도 bias (m/s) | -0.000785540993112 | -0.000785540993112 | -0.000785540993112 |
| 추정속도 P95 (m/s) | 0.118360610412 | 0.118360610412 | 0.118360610412 |
| 추정속도 max (m/s) | 0.205621716522 | 0.205621716522 | 0.205621716522 |
| heading mean (rad) | 1.61380955792e-07 | 1.61380955792e-07 | 1.61380955792e-07 |
| heading P95 (rad) | 4.08616188219e-07 | 4.08616188219e-07 | 4.08616188219e-07 |
| heading max (rad) | 6.68287293948e-07 | 6.68287293948e-07 | 6.68287293948e-07 |
| 순항속도 MAE (m/s) | 0.394492799193 | 0.394492799193 | 0.394492799193 |
| 횡오차 RMSE (m) | 0.00128876331654 | 0.00128876331654 | 0.00128876331654 |
| 횡오차 max (m) | 0.00411644550731 | 0.00411644550731 | 0.00411644550731 |
| 종점거리 (m) | 0.248092724686 | 0.248092724686 | 0.248092724686 |
| 최종속도 (m/s) | 0 | 0 | 0 |
| 최종 sensor progress (m) | 89.7604896633 | 89.7604896633 | 89.7604896633 |
| 최종 segment | 44 | 44 | 44 |
| 종료 cycle | 427 | 427 | 427 |
| 종료 frame | 17829 | 251576 | 296703 |
| Sensor 정지 duration (s) | 1.0000000149 | 1.0000000149 | 1.0000000149 |
| GT 정지 duration (s) | 1.0000000149 | 1.0000000149 | 1.0000000149 |
| 연속 정지 샘플(진단) | 21 | 21 | 21 |
| PNG / inventory 개수 | 223 | 223 | 223 |
| Evidence bytes | 105231063 | 105816503 | 105841251 |
| collision | 0 | 0 | 0 |
| GT fallback | 0 | 0 | 0 |
| cleanup | PASS | PASS | PASS |
| restoration | PASS | PASS | PASS |
| 잔존 actor | 0 | 0 | 0 |

세 run의 sensor/GT 정지 duration은 각각1.0000000149011612초이며, 샘플 개수21은 진단값이다. 원본 sensor timestamp로 계산한 첫 elapsed 충족 frame이 실제 종료 frame과 일치했다. GT 타이머는 별도 입력·인스턴스이며 이번 N0에서만 같은 수치가 나왔다.

수평 위치·속도·heading은 센서 추정값과 독립 GT를 비교한 지표다. 순항속도 MAE/횡오차/종점은 주행 성능 평가값이다. 서로 다른 speed MAE를 혼동하지 않는다.

## 5. run 간 변동

| 지표 | min | mean | max | population 표준편차 |
|---|---:|---:|---:|---:|
| cruise_speed_mae_mps | 0.394492799193 | 0.394492799193 | 0.394492799193 | 0 |
| speed_mae_mps | 0.0307702511555 | 0.0307702511555 | 0.0307702511555 | 0 |
| lateral_rmse_m | 0.00128876331654 | 0.00128876331654 | 0.00128876331654 | 0 |
| endpoint_distance_m | 0.248092724686 | 0.248092724686 | 0.248092724686 | 0 |
| initialization_s | 0.10000000149 | 0.10000000149 | 0.10000000149 | 0 |
| termination_cycle | 427 | 427 | 427 | 0 |
| position_rmse_m | 8.38497370938e-10 | 8.38497370938e-10 | 8.38497370938e-10 | 0 |
| heading_mean_rad | 1.61380955792e-07 | 1.61380955792e-07 | 1.61380955792e-07 | 0 |
| sensor_stop_duration_s | 1.0000000149 | 1.0000000149 | 1.0000000149 | 0 |
| gt_stop_duration_s | 1.0000000149 | 1.0000000149 | 1.0000000149 | 0 |
| evidence_bytes | 105231063 | 105629605.667 | 105841251 | 281993.272664 |

위 통계는 동일 Windows 오프라인 재계산 방식으로 비교한 수치다. WSL 원본 지표와의 극소 합산 오차는 기존abs1e-15/rel1e-14 정책으로 검증하고, 이산 frame/status/순서에는 exact 비교를 유지했다. 주요 위치·속도·heading·종점·초기화·종료cycle 값은 세 run에서 동일했다. PNG 압축 파일 크기는 달랐으며 그것만으로 성능 실패로 판정하지 않는다.

해석 범위: **CARLA N0 고정 조건에서 동일 sensor closed-loop 코드가 3회 반복 성공했다.** N0는 deterministic/no-noise 통합 조건이다. 현실 GNSS/IMU의 정확도·잡음 강건성이나 모든 서버/경로/환경에서의 재현성을 입증하지 않는다.

## 6. Evidence / JSON / cleanup / restoration

각 run PNG223장=inventory223개,손상·누락·중복 검사PASS,모두200MiB이하. 종료 이후 frame의 이미지0,final queue drain 추가bytes0. 기존 finalizer의 save_images 호출은 기수신 큐 비우기용으로 남아 있으므로 전체 호출이 종료 이후0이라고 표현하지 않는다.

각 top-level JSON 및 run/result.json 저장/parse 성공. sensor_stop/gt_stop 및cleanup/restoration/evidence 보존. runtime FIRST_RUN_PASS와 별도 assessment RETRY_PASS/failure_kind=null을 구분한다. 세 실행 JSON8개씩과 각 assessment를 읽었다.

각 차량+4센서5actor 삭제 PASS,settings/weather/spectator 복원 PASS,잔존 vehicle/sensor/walker0. 각 종료 snapshot은Town02/synchronous=false/fixed_delta=null/no_rendering=false. 추가 주행·API 검증 없이 저장 결과로 마감했다. 서버는 기존 Town02 열람 상태로 유지한다.

## 7. 산출물과 남은 위험

- 결과 원본: results/m2/m2c2-20260917-N0-R2 및 ...-R3.
- 독립 평가/console/exit/preparation: results/m2/m2c2-20260917-N0-audit.
- 비교와통계: 같은audit/comparison.json. 3run 원본해시: three-run-manifest.json.
- 경량 공유후보: docs/M2_C2_N0_SUMMARY_2026-09-17.json (raw/PNG 포함하지 않음).
- 새 파일을 commit/push하지 않았고 Notion도 수정하지 않았다. 실제 추가 실행은 정확히2회, 실패/재시도0,코드/설정파일변경0.
- 센서 폐루프 ±0.5m,N1/N2잡음,fault,Crtl+C,곡선은이번단계미실행이다. M1의GT 기반편차/중단결과를M2센서폐루프검증으로대체해부르지않는다. heading noise한계와N2단순차분stress한계도여전하다.

다음 행동1개: **N0 3/3 결과를 검토하고 다음 센서 폐루프 검증 범위 하나를 결정한다.** 자동확장은하지않는다.

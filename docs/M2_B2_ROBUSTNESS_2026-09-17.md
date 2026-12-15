# M2-B2 Robustness Shadow & Gate Freeze — 2026-09-16~17

**상태: M2-B2 robustness shadow and M2-C entry gate validation 수행 완료. 판정은 CONDITIONAL. M2-C 실제 센서 폐루프 및 M2 전체 완료가 아니다.**

N0/N1의 독립 holdout은 추천 **2D 속도** 기준을 통과했다. 현재 운영 provider는 여전히 3D이므로 2D 선택 구현·회귀 확인과 M2-C 전용 중단 경로가 먼저 필요하다. N2는 위치·속도 기준에 미달하며 현재 단순 estimator의 운영 범위에서 제외한다. 이 범위 구분은 자료 수집 전 [시험 계획](M2_B2_EXPERIMENT_PLAN_2026-09-16.md)에 명시했다.

## 1. 기준점과 보존

- M2-B checkpoint: `0d1e94dd46f37c893f0eff8c71ab89b5ac12b9ab`, `M2-B actual GNSS IMU shadow validation`.
- Windows Python3.12.14 및 WSL Ubuntu22.04.5/Python3.10.12 각각 **216/216 PASS** 후 14개 파일만 commit. cached diff check/목록/stat/핵심 diff 및 secret·크기 검사 완료. 정상 fast-forward push 후 remote main 일치 확인.
- 포함: M2-B adapter 2개, runner의 선택적 adapter 주입, shadow_metrics, 실행/분석/map 스크립트3개, 관련 테스트, 상태/다음행동/결정/개발기록/결과문서·작은JSON. +2970/-2.
- 기존 `docs/DAILY_PROGRESS_2026-09-15.md` 31줄, STATUS 야간2줄, 기존 untracked43개와 야간9/16 일일문서는 제외. M2-B2는 stage/commit/push하지 않는다.
- M0/M1과 M2-A/B 원본/실패 기록은 수정하지 않았다. 아래 기준은 이후 M2-C용이며 M1 과거 합격 기준의 소급 변경이 아니다.

## 2. N0/N1/N2와 실행 계획

N0 명칭은 **deterministic / no-noise integration condition**이며 좌표·시간·코드 연결 확인용이다. 같은 seed가 완전 재현을 보장하지 않으며 현실 센서 정확도로 표현하지 않는다. N1/N2도 실제 장비를 모델링한 값이 아닌 프로젝트 synthetic noise다.

| profile | lat/lon std 각각 degree | Town02 각 수평축 std 근사 m | altitude std m | accel std xyz m/s² | gyro std xyz rad/s |
|---|---:|---:|---:|---:|---:|
| N0 | 0 | 0 | 0 | 0 | 0 |
| N1 low synthetic | 2e-8 | .00222549926 | .02 | .01 | .001 |
| N2 stress synthetic | 2e-7 | .02225499260 | .2 | .1 | .01 |

Raw attribute는 `noise_lat_stddev`, `noise_lon_stddev`, `noise_alt_stddev`, 각 `noise_*_bias=0`, `noise_accel_stddev_x/y/z`, `noise_gyro_stddev_x/y/z`, `noise_gyro_bias_x/y/z=0`, `noise_seed`, `sensor_tick=0.0`이다. 모든 실행 `sensors/sensor-settings.json`에 실제 지원 속성·장착·단위·값을 저장했다. 주어진 std의 local 환산은 Town02 원점 근처 `6378137×.9996×radians(std)`의 1차 근사다.

CARLA0.9.16 공식 [GNSS 구현](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/GnssSensor.cpp), [IMU 구현](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/InertialMeasurementUnit.cpp), [속성 문서](https://carla.readthedocs.io/en/0.9.16/ref_sensors/)를 확인했다. **ComputeCompass에는 accel/gyro 잡음이 적용되지 않는다.** 현재 yaw는 compass에서 얻으므로 N1/N2의 작은 heading 오차는 방향 잡음에 대한 강건성을 증명하지 않는다.

Calibration은 seed42: 기존 N0 정지/Shadow 원본 재사용, 새 N1/N2 각각 정지100tick+GT 제어90m주행1회. Holdout은 seed1042: N0 +.5m, N1 -.5m, N2 0m 각각1회. 새로운 실제 실행은 **정지2회 + GT제어주행5회 = 7회**이며 센서제어0회, 재시도0회다. 한 실행당 약430쌍으로 차분 잡음 특성을 볼 최소 규모이며 통계적 성공률이나 다양한 도로 일반화 근거로는 부족하다.

## 3. Calibration / Holdout 분리와 기준 고정

- Freeze 파일: `config/m2_entry_gates_v1.json`.
- 고정: **2026-09-17 00:03:02.986212 KST**, 첫 holdout 시작00:04:10.200730 이후.
- SHA256: `fffc8a598ccaa418ceac958fd524beb4ad36646218dfa6ddfc21bc5c3b5ee044`.
- Calibration 입력/분석 hash와 seed, 추천 estimator, Entry 및 Completion 기준, 이후 폐루프 시험 seed/조건을 고정했다. 각 holdout 실행 전후 동일 hash 확인, 다른 seed만 허용. Holdout은 새 분석 폴더에 **각1회만 판정**하고 이후 보고서는 저장된 판정을 읽었다. 수치 재조정 없음.
- `result.json`의 `COMPLETED`/`contract_status=PASS`는 수집·GT주행·정리 계약이다. 기존 wrapper의 `performance_gate=NOT_SET`은 그 파일이 성능 판정자가 아니라는 뜻이며, B2 성능 판정은 별도 `...-analysis/metrics.json`의 `entry_evaluation`에 있다. N2 수집 COMPLETED를 Entry PASS로 해석하면 안 된다.

## 4. 실측과 속도 선택

전체 분포·구간별 MAE/bias/P95/max·시각·원본 경로는 [실측 표](M2_B2_MEASUREMENTS_2026-09-17.md), 작은 통합 증거는 [JSON](M2_B2_EVIDENCE_2026-09-17.json)에 보존했다. raw JSONL/PNG는 로컬 `results/m2/`에 유지한다.

| 조건 | 정지 speed MAE 2D / 3D m/s | Calibration 주행 2D / 3D | Holdout 주행 2D / 3D | Holdout 위치 RMSE m |
|---|---:|---:|---:|---:|
| N0 | .000320 / .000039 | .018518 / .018452 | .019052 / .018986 | 8.56224e-10 |
| N1 | .079871 / .404344 | .059226 / .103066 | .066697 / .121658 | .00311392 |
| N2 | .801590 / 4.046634 | .531563 / 2.475066 | .593770 / 2.630597 | .0311385 |

**추천: 2D GNSS 수평 변위 / 실제 GNSS 시간차.** 같은 raw 측정쌍을 사용해 비교했고 고도 잡음이 거리의 크기에 양의 편향을 더하는 것을 확인했다. 2D도 수평 잡음이 20Hz 차분으로 증폭되므로 N2에서는 실패한다. 필터·IMU 적분·융합은 추가하지 않았다. 현재 M2-A provider의 3D 구현은 바꾸지 않았으며, 추천된 계산은 사후 분석에만 있다.

비교 정답은 기존 M1의 3D velocity 크기다. N0 정지 중 차체의 수직 정착 때문에 2D는 작은 음의 bias가 생긴다. 수평면 가정의 한계로 명시하며 GT로 보정하지 않는다. INIT 첫 raw와 다음 READY도 차분에 포함해 이전 M2-B 비교 표보다 표본이1개 많다. 과거 표는 그대로 보존한다.

첫 READY에서 N0 +.5m GT .500000113 / sensor .500000113m, N1 -.5m GT -.500000113 / sensor -.498424418m였다. 위치가 원래 경로 위로 강제 투영되거나 편차가 지워지지 않았다. **복귀 제어는 GT가 수행한 것**이며 센서제어 편차복구 PASS는 아니다.

## 5. 확정 운영 계약

| 항목 | M2-C 준비 정책 | 근거/현재 상태 |
|---|---|---|
| tick / timestep | 단일 주체, synchronous, .05s(20Hz), rendered | B2 전 실행 유지 |
| GNSS/IMU update | sensor_tick=0.0, 매 world frame | B의 .05 예약에서 두 번째 frame 누락, every-frame 후 정상. 내부 timer 원인은 미확정 |
| pair | frame차0, 원 timestamp차0 | 실제 전 실행 일치; 오래된 값을 현재frame으로 재표기 금지 |
| READY | 연속 유효 pair2개 | 첫1개 INITIALIZING, 두 번째 READY |
| age | provider reject 한계 .1s 유지; Entry는≤.05s, frame차0 | 실제 age0; 미래 timestamp/frame 금지 |
| gap | provider pair interval≤.1s 및 연속frame 필수 | frame역행·중복·결측·stale는 정상상태 제공 금지 |
| 결측1회 | EgoState=None, 속도 baseline 폐기 | 오프라인 확인 |
| M2-C 첫 invalid | 정상 target 적용 금지, 제동 요청 후 trial ABORT, GT fallback/자동재개 없음 | **향후 harness 구현 필요, 이번 실제 제동 미검증** |
| 연속결측 | 첫 결측에 이미 ABORT. 별도 새 trial에서만 연속2쌍으로 재초기화 | 실패를 숨기지 않는 보수적 운영 결정 |

모든 정지/주행에서 초기화 약.050000001s, 초기 invalid .05s, READY 이후 invalid0, state age0/frame차0, missing/duplicate/out-of-order/callback error0. READY는 정지99/100=99%, 주행 약99.767%. GNSS/IMU의 실제 간격은 각1frame/~.05s다. tick요청→callback 관측 최대는 전체 약3.852ms로 시뮬레이션/RPC 포함이며 네트워크 편도 지연이나 실제 하드웨어 latency 보장은 아니다.

## 6. Entry Gate — 고정 기준과 결과

값은 machine precision이나 calibration 최대값에 딱 맞추지 않고 cm·소수점 단위의 여유를 둔 설계 예산이다. 안정성을 입증한 물리적 한계가 아니다. N0/N1 제한영역에 적용하며 N2의 미달도 같은 표에 남긴다.

| 항목 | M2-C Entry Gate | 근거 및 여유 | Calibration N0/N1; N2 | Holdout N0/N1; N2 |
|---|---|---|---|---|
| position | RMSE≤.01 / P95≤.02 / max≤.05m | N1 cal RMSE.00319, max.00734. M1 .5m 횡오차보다 훨씬 작게 설정. 종점 민감도는 여전히 위험 | PASS/PASS; FAIL | PASS/PASS; FAIL |
| speed(2D) | MAE≤.15, abs bias≤.10, abs P95≤.30, max≤.80m/s; 정지구간 추정속도P95≤.25 | N1 정지MAE.07987/주행.05923, N0 순간max.50747. 정지 .25는 추정예산이며 실제정지≤.2 기준 완화가 아님 | PASS/PASS; FAIL | PASS/PASS; FAIL |
| heading | mean abs≤.005 / P95≤.01 / max≤.02rad | 고정 소각도 예산. 실제최대 약7e-7rad보다 충분히 넓지만 compass 잡음 없음 | 전부 PASS | 전부 PASS |
| timing | age≤.05s, 미래금지, frame차0, raw 결측·중복·역순·callback오류0 | 20Hz 한 tick age 예산 + 현재frame 계약 | 전부 PASS | 전부 PASS |
| availability | init≤.2s, READY≥99%, 초기 invalid≤.1s, READY후 invalid0 | 관측init.05s보다 여유. 정상 run 공급률과 fault run을 혼합하지 않음 | 전부 PASS | 전부 PASS |
| contract violations | **0** | source/finite/frame/time/초기화/좌표/GT경계. 오프라인 10종 차단과 기존 회귀로 보완 | PASS | PASS |
| evidence/cleanup | 저장·정리·복원 성공 | 성능이 좋아도 운영 실패는 통과시키지 않음 | 전부 PASS | 전부 PASS |

독립 N1 holdout: speed MAE .066697, bias .007451, P95 .159194, max .545593m/s. N2는 RMSE .0311385m, speed MAE .593770/bias .138451/P95 1.355878/max2.087803m/s로 명백히 미달. N2 수치를 좋게 보이게 하는 재평가나 threshold 변경은 하지 않았다.

## 7. Completion Gate — 실제 센서제어 이후만 판정

Freeze JSON의 `completion`은 **FROZEN_PLAN_NOT_RUN**이다. Entry 통과와 별개다.

- 실제 sensor-derived EgoState로 Route/Controller를 제어한다. GT는 평가와 별도 abort 감독만 가능하며 감독 개입 실행은 autonomous PASS가 아니다.
- 정상3회: N0 seed2042, N1 seed2042/3042. 편차2회: N1 seed4042 +.5m, seed5042 -.5m. 모두 아직 실행하지 않았다. 제한된 반복성 증거이지 통계적 신뢰도 주장이나 과목 공식 반복수는 아니다.
- 각 run의 추정 성능은 Entry 숫자도 충족해야 한다. GT 평가의 기존 주행 기준 speed MAE≤.5, lateral RMSE≤.5, endpoint≤1m, speed≤.2m/s 1초, collision0, 기존 기타 lane/peak/recovery 검사와 저장·cleanup·복원도 유지한다.
- ±.5m: 5초 이내 |횡오차|≤.25m 진입 및1초 유지·완주. 별도의 실제 GNSS 누락/IMU 누락 abort와 Ctrl+C 부분기록·cleanup 확인이 필요하다.
- 모든 시도/실패 보존. 폐루프 결과를 보고 기준을 맞추지 않는다. 운영범위 변경이 필요하면 새 버전 계획과 별도 검증으로 분리한다.

## 8. 오류 주입·Controller 민감도

오프라인 10종: GNSS1frame누락, IMU1frame누락,3frame연속누락, duplicate, out-of-order, timestamp지연, future frame, 잘못된source, NaN, inf **모두 기대상태/EgoState=None**, 이후 첫 정상 INITIALIZING→다음 READY. 누락 구간의 큰 위치 점프를 속도에 이어붙이지 않고 새 차분기준을 사용했다. GT observer 변경에도 동일 센서 입력 추정이 불변인 기존 테스트 포함. 실제 이상 입력 제동은 NOT_RUN.

Controller는 수정하지 않고 N0 로그430개 상태에 ±.05m 위치, ±.15m/s 속도, ±.01rad yaw를 넣어 동일한 이전 적분상태로 한 단계 명령 차이만 계산했다. 기록에는 종료 후 drain도 포함한다. GT>1m/s 상태369개에서 +.05m 횡편차의 steer 차이P95 .05480/max.43041, yaw+.01rad 차이P95 .02267/max.06672, 속도+.15m/s throttle 차이max .08385였다. 전체에서는 종점 약.251m/속도.061m/s 부근 steer 차이≈.995, 종점 경계에서 brake 차이1.0까지 관측했다.

따라서 **센서 오차가 현재 Controller가 허용할 것으로 입증된 범위보다 작다고 단정할 수 없다.** 정상 이동 중 반응과 종점 민감도를 분리했고, 안정성/누적 feedback를 검증한 것이 아니다. 종점 정지·재출발 방지·abort는 M2-C 실제 검증의 핵심 위험으로 유지한다.

## 9. 실패·정리·남은 위험

- 새 CARLA 실행7회 모두 수집/GT주행/저장/cleanup/복원 성공, collision0. 최종 Town02, asynchronous(false), fixed_delta=null, rendered(no_rendering=false), 차량/센서 잔존0. 새 주행 PNG 총1124장 로컬 보존. GT 추적 결과가 좋은 N2도 sensor Entry는 FAIL로 분리했다.
- N2 성능 FAIL의 직접 현상은 raw 차분 위치·속도 오차 기준 초과. 분모 .05s와 변위 크기로 잡음이 증폭되는 구조가 원인 설명을 뒷받침한다. 필터 개선이나 재시험 없이 보존했다.
- 보고서 조립용 로컬 스크립트에서 `Point(**route_point)`의 yaw metadata 오류, 이어 Route에 generator를 전달한 오류가 있었다. 좌표 필드 선택과 list로 수정 후 조립 성공. 오류 로그 `results/m2/m2b2-report-build-error-01.txt`, `m2b2-report-build-02.log`, 성공 `m2b2-report-build-03.log` 보존. 주행/평가/Gate/원본 자료에는 영향 없음.
- 현재 provider 3D→추천2D는 아직 미구현. sensor제어 harness와 첫invalid중단은 아직 미구현. compass 잡음·bias/드리프트·비동기 센서·현실 GNSS·곡선/경사·다중 기상·장시간 운전은 미검증. RGB/LiDAR/Behavior/ROS2/OpenSCENARIO/ODD는 범위 밖.
- 모든 실제 제어는 기존 M1 GT 경로. M2ShadowAdapter는 read_ego/apply_control을 상속하고 Localization은 병렬 로그에만 기록한다. SensorEgoProvider에 GT 인자를 넘기지 않으며 2D 값은 오프라인 분석뿐이다. Controller/Route/기존M1adapter/runner/평가/경로config/localization은 M2-B checkpoint 이후 불변.

## 10. 다음 단계와 재현 정보

**최종 판단 CONDITIONAL:** N0/N1에서 2D baseline을 명시적으로 구현·회귀 검증하고 READY/invalid/abort를 강제하는 M2-C 진입점 설계를 먼저 검토한다. 이후 승인된 제한 폐루프에서만 성능을 확인한다. N2는 현 estimator로 NO-GO. 이번 작업에서 M2-C를 자동 실행하지 않는다.

실행 CLI는 기존 `scripts/run_m2_shadow.py`에 profile/seed/dataset/offset/freeze 인자만 추가했다. WSL Ubuntu-22.04, `/home/taeho/.venvs/carla-project/bin/python`, Windows CARLA0.9.16 `172.29.80.1:2000`, Town02. 새 서버 관리 계층이나 설치·Notion 변경 없음. Python3.10/3.12 전체228/228와 신규12개 통과; 실제 실행 exit0. N2의 성능FAIL은 분석결과이며 CLI 수집 종료코드와 혼동하지 않는다.

개별 재분석(새 output만 허용): `scripts/analyze_m2_robustness.py --input <run-folder> --output <new-analysis-folder> --frozen config/m2_entry_gates_v1.json`. 이번 holdout 재판정은 추가 수행하지 않았다. 민감도/오류주입은 `scripts/m2_b2_offline_checks.py --input results/m2/m2b-20260916-shadow-01 --output <new-offline-folder>`이며 CARLA에 접속하지 않는다.

## 11. 최종 파일·Git 점검

main/HEAD/remote main 모두 `0d1e94dd46f37c893f0eff8c71ab89b5ac12b9ab`. B2 staged0, commit/push0. 현재 modified7/untracked54이며 B2 범위는 아래16파일(수정6+신규10)이다.

- 수정6: `STATUS.md`, `NEXT_ACTIONS.md`, `docs/DECISIONS.md`, `docs/DEVELOPMENT_LOG.md`, `scripts/run_m2_shadow.py`, `src/autonomy/adapters/m2_shadow_adapter.py`.
- 신규10: `config/m2_entry_gates_v1.json`, `src/autonomy/shadow_profiles.py`, `src/autonomy/shadow_robustness.py`, `scripts/analyze_m2_robustness.py`, `scripts/m2_b2_offline_checks.py`, `tests/test_m2_robustness.py`, `docs/M2_B2_EXPERIMENT_PLAN_2026-09-16.md`, `docs/M2_B2_ROBUSTNESS_2026-09-17.md`, `docs/M2_B2_MEASUREMENTS_2026-09-17.md`, `docs/M2_B2_EVIDENCE_2026-09-17.json`.
- 그 외 기존 modified `docs/DAILY_PROGRESS_2026-09-15.md`와 STATUS 기존2줄, 기존untracked44개는 그대로 유지. raw/PNG/콘솔로그/로컬보고서조립스크립트는 ignored results에 있고 staged되지 않았다.
- `git diff --check` PASS. tracked diff는 기존daily 포함7파일 +120/-14; untracked는 이 stat에 포함되지 않는다. B2 관련16파일을 추후 따로 검토해야 한다.
- 마지막 회귀 Windows228/228(4.566s), WSL228/228(18.399s), exit0. 로그 `results/m2/m2b2-windows-final-228.log`, `m2b2-wsl-final-228.log`. 보고서 조립 오류 이후 실제주행/holdout평가를 다시 실행하지 않았다.
- Freeze hash 최종 일치. 과거 문서는 본문을 덮어쓰지 않고 최신 요약을 앞에 추가하거나 개발/결정 기록을 뒤에 누적했다.

# M2-B2 robustness shadow and M2-C entry gate validation — 사전 계획

M2-B checkpoint `0d1e94dd46f37c893f0eff8c71ab89b5ac12b9ab`, message `M2-B actual GNSS IMU shadow validation`,14파일 +2970/-2. Windows216/216(5.360s), WSL216/216(20.605s) 재확인 및 cached check/목록/stat/핵심diff 점검 후 정상FFpush, remote일치. 기존STATUS야간2줄·9/15daily31줄·9/16야간daily·기존untracked43파일 제외.

## 시험 전 구분

**Entry:** 출처·시간·frame·초기화·GT분리·좌표 계약 위반0을 요구한다. 제한된 첫 센서제어 시험을 시작할 조건일 뿐 M2완료가 아니다. Shadow오차 분포와 오프라인 민감도로 성능 진입경계도 고정한다.

**Completion:** 실제 sensor closed-loop의 위치·속도·heading·시간·공급률, 실제 경로추종/정지/±편차/중단처리를 별도 시험해야 한다. 이번 실제차량 제어는 계속 기존M1 GT이며 sensor EgoState/2D속도 분석은 제어/종료판정에 들어가지 않는다. 실제 센서제어 NOT_RUN. B2 commit/push/Notion수정 금지.

## 사전 정의 synthetic profiles

공식 CARLA0.9.16 [GNSS 구현](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/GnssSensor.cpp), [IMU 구현](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/InertialMeasurementUnit.cpp), [속성 문서](https://carla.readthedocs.io/en/0.9.16/ref_sensors/) 확인.

| 조건 | lat/lon std 각각(deg) | altitude std(m) | accel std x/y/z(m/s²) | gyro std x/y/z(rad/s) |
|---|---:|---:|---:|---:|
| N0 deterministic / no-noise integration condition | 0 | 0 | 0 | 0 |
| N1 low synthetic noise | 2e-8 | .02 | .01 | .001 |
| N2 stress synthetic noise | 2e-7 | .2 | .1 | .01 |

모든GNSS bias/gyro bias0. noise_seed는calibration42,holdout1042. 두 센서에 같은seed를 명시한다. N0도 완전 결정적 궤적을 보장한다고 주장하지 않는다. 실제 제품센서의 정확도를 재현한 profile이 아니다. 미세 수평잡음도20Hz차분에서 속도오차로 증폭되는 것을 관찰하기 위한 의도적인 작고 큰 synthetic 조건이다. Town02적도원점에서 각축std≈6378137×.9996×π/180×각도std: N1 약.0022255m, N2 약.022255m. 정확한 profile와 raw속성/단위는 `shadow_profiles.specification` 및 각 실행 sensor-settings에 기록한다.

GNSS는lat/lon에degree잡음을 직접 더하고alt에는m잡음을 더한다. IMU의가속도/gyro std와gyro bias는해당출력에만 적용된다. **ComputeCompass는actor전방방향에서 직접 계산하며 accel/gyro noise가 compass에 적용되지 않는다.** 현재 estimator는compass를사용하므로N1/N2에서heading잡음강건성은검증되지않는다. 별도compass잡음속성을 만들어 있는것처럼 쓰지 않는다.

## 최소 실행 설계 — 기준 고정 전/후 분리

Calibration(모든seed42,offset0):
1. N0는기존 `results/m2/m2b-20260916-stationary-02`와`m2b-20260916-shadow-01` 원본재사용.
2. N1정지100tick + 기존90m GT제어주행1회.
3. N2정지100tick + 기존90m GT제어주행1회.

분석: 동일측정쌍2D/3D비교, 정지/출발/순항/감속/종점정지구간 분리,오프라인오류주입/Controller민감도. 이후baseline추천과Entry/Completion threshold를 **freeze JSON에 먼저 저장**하고hash기록. Calibration자료에맞춰holdout을재사용하거나threshold를다시조정하지않는다.

Holdout(seed1042,freeze후에만생성,각1회평가):
- N0주행 +.5m, N1주행 -.5m, N2주행0m.
- N0/N1을최초센서제어의제한된후보운영영역, N2는의도적인stress 경계탐색으로사전구분한다. N2실패를삭제하지않으며N2까지GO라고확대하지않는다.
- 새로운실제실행은cal4 +holdout3=**7회**(정지2·주행5). N0반복재촬영을생략하고각조건한run의수백tick으로분포와증폭특성을본다. 통계적성공률/다양한기상/노이즈모델 일반화 근거로는부족하다.
- 모든주행capture=true,기존M1 Controller/Route/평가수치불변. 성능Gate실패는데이터로보존하되소스수정재시도로좋은결과를선택하지않는다. 실행/cleanup/계약실패시그단계를먼저기록하고원인없이자동재시도하지않는다.

## 운영정책 후보

단일tick주체/synchronous20Hz/fixed_delta=.05/rendered, GNSS와IMU sensor_tick=0.0(매frame),pair frame차이0/timestamp차이0, 연속정상측정쌍2개로초기화. 현재provider max_age=.1/max_pair_interval=.1을유지하되Entry의actual age/frame제한을별도로검토한다. timestamp는원측정값을보존하고최신frame으로재표기하지않는다.

M2-B의누락은**두번째frame**이었다. .05예약에서누락관측→0매frame에서정상화는확인됐으나내부timer원인은미확정이다. 결측1회부터EgoState=None,속도baseline폐기,정상연속2쌍으로재초기화. M2-C에서는결측첫tick부터제어중단/제동요청,연속결측또는재준비미완료시trial ABORTED 정책을제안한다. 실제emergency brake는이번에시험하지않는다.

## 사전 보존

모든raw와실패/결과는새output경로에보존,기존파일덮어쓰기금지. 이번계획은첫N1/N2자료수집전에작성했다. 실측분석뒤 freeze와최종보고를추가하며이계획의수치/seed를소급변경하지않는다.

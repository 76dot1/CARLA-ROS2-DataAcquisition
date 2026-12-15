# M3 Candidate 4 — 상승률 기반 throttle 출력 감쇠

2026-10-12. **최소 구현·핵심 오프라인 검증 완료. 실제 성능 NOT_RUN / NOT_VERIFIED.** 기본 Controller는 Baseline, C1/C2/C3 실제 성능 FAIL 유지. CARLA 서버·Client·RPC·주행, Kp/Ki 변경, 계수 탐색, 설치, commit/push 없음.

## 1. 정책과 정확한 계산

신규 **출력 정책** `near_target_rise_throttle`. 적분 정책은 `baseline` 그대로다. C1/C2/C3와 동시에 적용하는 조합은 거부하며, 기존 정책 선택은 모두 보존한다. Controller 생성에서 명시적 `output_policy`와 `output_parameters`가 있어야 활성화된다.

```
h = current_sensor_timestamp - previous_sensor_timestamp
a_raw = (v_sensor - previous_v_sensor) / h
alpha = 1 - exp(-h / tau)
a_filtered = previous_a_filtered + alpha * (a_raw - previous_a_filtered)
e = v_target - v_sensor
q = clip(1 - e / delta, 0, 1)
g = q*q*(3 - 2*q)
r = max(0, a_filtered)
w = rho * g * r/(r + a0)

# Original PI/integral calculation and storage rule unchanged:
I_trial = clip(I + e*dt, -2, 2)
u_PI = 0.55*e + 0.18*I_trial
if -1 < u_PI < 1: I = I_trial
T0 = clip(u_PI, 0, 1)
T = T0 * (1 - w)
B = clip(-u_PI, 0, 1)
```

위 PI 식에는 원래 목표 하향 초기화·정지·입력 검사 계약이 선행한다. 적분은 원래 인자dt를, 상승률은 실제 timestamp 차이를 사용한다. 첫 관측 및 목표속도 변경 시 상승률0/보정0으로 시작한다. 프레임은 직전+1, h는 .001~.2초이며 호출dt와 차이≤1e−6초를 요구한다. 비정상 clock/dt/비유한 차분은 추세를 초기화하고 PI 상태를 변경하기 전에 예외를 낸다. 실제 Runner는 기존 예외·제동·cleanup 경로를 유지한다. 정지·유효하지 않은 입력·대상점 누락·GT source에는 brake1 및 추세 초기화가 적용된다.

| 초기 계수 | 값 | 선택 이유 |
|---|---:|---|
| δ `approach_width_mps` | .5m/s | C3에서 사용한 목표 근처 폭을 유지. 목표−1.8km/h 이하에는 상승률이 커도 감쇠0; 고정20 숫자로 분기하지 않음 |
| τ `rise_filter_time_s` | .1초 | 기존 센서 추세 필터 시간 유지, 차분 잡음 완화. 필터 지연은 남음 |
| a0 `rise_scale_mps2` | 2m/s² | r=2일 때 상승률 가중치1/2. C3 도달 시 필터1.835, 다음5.088, 최고 시2.839의 크기를 참고한 중간 척도이며 최적값 아님 |
| ρ `max_attenuation` | .5 | 양의 원본 throttle의 최소50%를 남기는 초기 제한. 갑작스러운0 강제 제거 방지, 효과 부족 위험을 감수하는 첫 계수 |

한 세트만 선정했다. w는0~.5로 제한되고 근접·상승 함수는 연속이다. **동일 입력과 동일 Baseline 적분에서 T≥.5T0, 기존 brake 및 조향은 정확히 동일**하다. 감쇠가 새 brake 또는 새로운 출력 부호 통과를 만들지 않는다. 이는 함수와 고정 입력에 대한 성질이며 실제 폐루프 진동이 감소한다는 보장은 아니다. 하강 때 부호 있는 필터 추세가 감소하여 w가0으로 돌아가고, 목표에서 멀어지면 근접 가중치가0이 된다. 따라서 하강 시작 직후에도 필터 잔류로 잠시 감쇠가 남을 수 있다.

## 2. 수정 범위와 기록

| 파일 | 함수·역할 |
|---|---|
| `src/autonomy/throttle_damping.py` 신규 | `validate_output_policy`, `ThrottleDamping.observe/apply/reset`: 출력 보정·추세·진단 |
| `src/autonomy/controller.py` | `Controller.__init__/step/last_output_trace`: 명시적 선택, 기존 PI 이후 적용, 기존 정지/초기화 유지 |
| `src/autonomy/m3_pi_straight.py` | `validate_plan/compare_plans/make_control`: schema3 C4만 출력 선택·계수 차이를 허용, 기존 schema1/2 유지 |
| `scripts/run_m3_pi_straight.py` | `execute/main`: 출력 정책 초기값·매행 `output_trace` 기록, 설정 확인 CLI |
| `src/autonomy/m3_pi_metrics.py` | 기존 후보 여부 판정에 C4 출력 정책만 추가. 평가 수식·기준 불변 |
| `scripts/m3_pi_session.py`, `scripts/invoke_m3_pi_session.ps1` | `candidate4` 식별과 기존 Baseline 게이트 적용; Python/PowerShell 실행 대역으로 확인 |
| `config/m3_pi_straight_candidate4.json` 신규 | 기존 Baseline 시나리오·종료·안전 조건 + 명시적 출력 선택/계수 |
| `tests/test_controller_throttle_damping.py` 신규 | 10개 핵심 테스트, 기존 테스트 원문 불변 |

`output_trace`는 target/sensor속도, e, P/I, 원본PI, 실제dt, raw/필터 상승률, 근접·상승·최종감쇠 가중치, 감쇠전/후 throttle, brake, 활성 여부, 적분 before/used/stored, 원래 PI 저장허용 여부, **감쇠 중 적분 증가 여부**를 남긴다. `throttle_applied`는 Controller가 적용하도록 요청할 값이고, 실제 적용 성공은 행의 `attempted/returned/cycle_completed`로 따로 확인해야 한다. 정지 시 output_trace는 null로 초기화되며 이유·목표·실제 명령은 기존 행에 남는다. GT는 해당 계산에 입력되지 않는다.

## 3. C3 고정 입력에서의 명령 재계산

원본 `results/m3/m3pi-20261012-candidate3-candidate-01/control.jsonl`. 첫 정상 throttle을0초로 정렬. 원본 C3는 **C3 적분**, 아래 재계산 Baseline/C4는 **Baseline 적분**이므로 세 열을 구분한다. C4는 원본 C3 명령에 단순히 배율만 곱한 정책이 아니다.

| 상대초 | 원본 C3 T / B | 동일 저장 입력 Baseline T / B | C4 재계산 T / B | C4 w |
|---:|---:|---:|---:|---:|
| 4.45 | .569583 / 0 | .580840 / 0 | .580483 / 0 | .000615 |
| 4.50 첫GT20 도달 | .442325 / 0 | .462183 / 0 | **.404793 / 0** | .124173 |
| 4.55 | .142454 / 0 | .182045 / 0 | .116707 / 0 | .358909 |
| 8.30 | .593295 / 0 | .618558 / 0 | .618323 / 0 | .000379 |
| 8.35 | .305300 / 0 | .352142 / 0 | .235691 / 0 | .330695 |
| 8.50 원본GT 최고 | 0 / .046707 | .055438 / 0 | **.039175 / 0** | .293360 |
| 8.65 | .017317 / 0 | .132339 / 0 | .132339 / 0 | 0 |

4.50초의 원본 관측은 GT20.015473/센서19.122803km/h, P+.134016/I항+.308309, 다음50ms GT가속+5.936889m/s²다. C4는 같은 입력의 Baseline 양의 출력을12.4173% 줄인다. **8.50초에는 C3의 brake .046707 대신 C4 throttle .039175가 남는다.** 보정이 brake를 약화한 것이 아니라 적분 정책이 C3→Baseline으로 다르기 때문이다. 모든559행에서 C4 brake는 동일 입력 Baseline brake와 정확히 같았다. 이 결과는 최고 억제에 충분할지 아직 모른다는 중요한 한계다.

15초300행 중 감쇠 활성107행, 그중 적분 증가19행, 최대 w .359416, 동일 입력 Baseline 대비 최대 throttle 감소 .116452. 재계산 적분 최대2.0. **원본 GT 궤적은 그대로이며 C4의 실제 최고속도·도달시간·MAE 개선을 뜻하지 않는다.** 원본 최고8.50초는 C4의 최고시점이 아니다. 결과 파일에는 `RECALCULATED_ON_FIXED_C3_SENSOR_INPUT_NOT_ACTUAL_C4`를 표시했다.

## 4. Anti-windup 위험과 완료 경계

기존 anti-windup은 원본u_PI가±1로 포화했을 때 저장을 막으며 I는±2로 제한한다. C4가 그 뒤 throttle을 낮춰도 이 저장 기준을 바꾸지 않았다. **감쇠 중 양의 오차가 지속되면 I가 증가해 효과를 상쇄하거나 감쇠 해제 후 재가속을 키울 수 있다.** 600개 합성 관측의 지속 미달·작은 속도 진동 시험에서 실제로 감쇠 중 적분 증가와 최종I=2를 확인했다. Baseline 적분과 모든 step에서 같고 수치적 발산은 없지만, 이를 새 감쇠에 대한 anti-windup 해결로 부르지 않는다.

출력·적분·제동 계약의 모순 없이 제한된 출력 보정은 구현됐으므로 **오프라인 구현 완료**로 판정한다. 폐루프 안정성·물리적 안전성·성능 PASS는 미검증이다. 실제 비교에서는 감쇠 활성 시간, I 증가·상한 체류, 해제 시 출력 회복과 이후 초과/미달을 확인해야 한다. 이 위험이 실제로 성능을 막는다면 그때 별도 승인으로 감쇠 후 출력까지 고려한 적분 저장 경계 등 최소 구조 변경을 검토한다. 이번에는 적분 동결·역계산·새 적분정책을 추가하지 않았다.

## 5. 핵심 검증 결과

- **최종92 PASS, FAIL/ERROR/SKIP0, exit0**: 신규10 + 기존 관련82. 초기 가속/다른 목표속도, 접근 감쇠, 하강/회복, 연속성·부호경계, 장시간 적분 증가, dt/frame/비유한 속도차분, 목표변경·정지·GT 거부, Runner→Controller→저장→평가기 및 예외 cleanup, 세션 게이트/호출 대역 포함. 새 차량 동역학 모델 없이 명시적 합성 입력 사용.
- 이전 네 정책의 **3,339개 명령/stamp 및 기존 내부 상태 정확 재현**. 작업 전 Controller 사본과 매행 비교했으며 기존 실제6개 metrics도 정확 일치. C2/C3 기록 trace도 일치. 재계산 exit0.
- 최초 신규검사10개 중1 FAIL: 잡음 검사에 앞선 목표변경 시험의4.8→5.8m/s 실제 점프가 섞였던 테스트 입력 오류. 독립 Controller로 잡음 구간을 분리했고 문턱·제품계수는 변경하지 않음.
- 이후92개 검사에서10 ERROR: 기존 테스트의 기본 cp949 읽기로 UTF-8 한국어 경로가 포함된 JSON을 디코딩하지 못함. **기존 테스트 수정·제외 없이** 프로세스의 `-X utf8` 옵션으로 동일92개를 재실행하여 통과. Windows 전역 설정 변경 없음. 최초 실패·오류 로그 유지.

근거: `results/analysis/2026-10-12-pi-candidate4-offline/`의 `c4-initial.log/json`, `c4-related.log/json`, `c4-related-utf8.log/json`, `replay-summary.json`, `fixed-c3-input.json`, `before.json`, `after.json`. 테스트 실행 중 CARLA/torch/rclpy/rfdetr import 차단, 실제 runtime import0.

실행 명령은 `D:/CARLA/client-check/Scripts/python.exe -X utf8 -B results/analysis/2026-10-12-pi-candidate4-offline/run_tests.py c4-related-utf8 test_controller_throttle_damping test_controller_integral_release test_controller_approach_integral test_controller_near_target_integral test_m3_pi_straight test_m3_pi_metrics test_m3_pi_boundaries`. 기존 결과를 덮어쓰지 않도록 재검사할 때는 새 실행 라벨을 사용한다.

## 6. 실제20km/h 시험 준비와 다음 단계

**설정·Runner·후보 평가 연결 준비 완료, 실행 승인 대기.** 실행 기준을 낮추거나 정책을 기본값으로 채택하지 않았다. 별도 승인 후 기존 session 도구로 새 Baseline1회→비교조건/안전/자료/종점/Actor·World·소유서버 종료 게이트→C4 1회를 독립 세션에서 비교한다. 실제 실행 직전 새 source manifest와 독립 Run ID를 만들고 사용자 관찰 준비를 확인해야 한다. 과거 승인·준비 답변은 재사용하지 않는다.

후보 Runner 호출은 `scripts/run_m3_pi_straight.py --config config/m3_pi_straight_candidate4.json --output results/m3/<새-Run-ID> --actual-authorized --host 127.0.0.1 --port 2000 --connect-timeout 30`이며 **이번에는 실행하지 않았다**. 실제로는 기존 `invoke_m3_pi_session.ps1`의 `Policy=candidate4` 경로를 통해 준비·안전·정리 게이트를 적용한다.

최고≤21km/h(센서/GT), GT초과≤1초, 도달≤5초, 추종8개 Baseline 대비 악화없음, 불필요제동·진동·안전·종점/정리 기준 그대로다. 실패해도 자동 계수 조정·추가 실행하지 않는다. 20km/h는 중간검증이며25→30→35는 속도별 기준·승인 이후다. 현재35km/h 성능 미검증.

V1 원문 및 V2 과거 바이트, 기존 설정/테스트·과거 실제 raw·FAIL 보존. V1 SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94`. Git HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`, 원격main NOT_VERIFIED. 기존 미커밋 작업 위에 이번 허용 변경만 누적했다. **추가 구현·튜닝·실제 주행 없이 종료한다.**

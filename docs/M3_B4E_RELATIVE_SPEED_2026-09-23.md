# M3-B4E — minimal relative-speed interpretation offline validation

## 결과와 범위

**M3-B4E minimal relative-speed interpretation offline validation PASS.**

- Temporary Shadow relative-speed estimator: **selected Camera bbox 내부 velocity-eligible Radar raw velocity의 median**. 부호 반전·cosine 보정·filter 없음.
- Temporary Shadow gap operating estimator: **P10 longitudinal clearance**, B4D 승인 그대로 유지.
- Production gap / relative-speed estimator: **NOT_VERIFIED**. 실제 relative-speed Shadow는 **NOT_RUN**.
- 한 직선 run의 같은 데이터에서 비교·선택한 임시안이며 holdout 검증이나 production lead selection이 아니다. 정확한 순간 종방향 GT 속도 벡터는 원본에 저장되지 않았다는 한계가 있다.
- CARLA / inference / Behavior / FOLLOW / Notion 실행 0. B4E 변경은 미commit.

## B4D checkpoint와 역사 보존

`17e3307c9835a89509b15bb5a44dbb6c1e64080a` — `Record M3-B4D corrected gap Shadow validation`, main push 완료 및 원격 SHA 일치 확인.

15개 파일: B4D adapter/runner/analysis 4개, test 1개, 원본 FAIL·corrected PASS 보고서 2개, 경량 assessment/manifest 4개, 상태·누적 기록 4개를 선별했다. STATUS/NEXT/DECISIONS/DEVELOPMENT_LOG에 섞인 기존 B3B5 변경은 부분 stage에서 제외했다. Raw evidence, confidence 분석, autosave 및 unrelated는 포함하지 않았다.

기존 Windows/WSL 976 PASS 및 source-before-run 132개 해시 일치를 확인했다. Checkpoint 직전 `diff --cached --check`의 test 파일 EOF 빈 줄 경고만 제거했다. 실행 의미는 바꾸지 않았고 해당 test는 이번 관련 회귀에도 포함했다.

- [Original B4D FAIL](M3_B4D_ACTUAL_GAP_2026-09-23.md): 6m/s harness guard 오류, ABORTED, 4.6초 partial. 판정 유지.
- [Corrected B4D PASS](M3_B4D_CORRECTED_GAP_2026-09-23.md): 8초 / 79 frame. 판정 유지.
- 원본 FAIL 55/55, corrected PASS 57/57 manifest hash 불변. 기존 result를 rewrite하지 않았다.
- [경량 원본/수정 결과](evidence/m3b4d-20260923/)와 로컬 raw run은 별도로 보존했다.

## 정의 및 canonical source

M3-A `relative_speed_mps = (target velocity - ego velocity) dot ego/lane forward` 의미를 따른다. 느린 앞차는 음수, 빠른 앞차는 양수다. 부호 있는 closing speed는 `-relative_speed`다. 기존 M3-A의 `closing_speed_mps` helper는 위험 계산용 비음수 clamp를 적용하므로 이 signed 진단값과 혼동하지 않으며 변경하지 않았다.

[CARLA 0.9.16 Radar.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Radar.cpp#L179-L189): target GetVelocity에서 Radar CurrentVelocity를 빼고 LOS 단위 방향으로 내적하여 m/s로 반환한다. Radar CurrentVelocity 자체는 L93–98의 센서 위치 backward difference다. 따라서 raw 양수는 멀어짐, 음수는 접근이며 임의 부호 반전이 필요하지 않다. 기존 [B2C 분석](M3_B2C_RADAR_VELOCITY_REVIEW_2026-09-22.md), [B2D eligibility](M3_B2D_RADAR_STARTUP_VALIDITY_2026-09-22.md)를 유지한다.

## 입력과 GT 한계

Source: `results/m3/m3b4d-20260923-single-lead-gap-02/`, processed frame **9026–9182 / 79개**.

Camera/Radar/GT frame과 timestamp를 exact 비교했다. Association raw 3,992점을 원본 Radar packet과 교차 확인하고 저장된 startup 판정도 일치함을 확인했다. GT-best-IoU candidate 선택은 평가에만 사용했다. 해당 bbox 내부 1,029점은 ambiguity를 보존하고 전부 사용했다. UNIQUE-only나 P10 gap 근처 point 필터를 추가하지 않았다.

저장된 `gap_gt_record`와 `run/evaluation.jsonl`에는 속력 크기만 있고 순간 velocity vector가 없다. 다음 두 reference를 **분리**했다.

1. **Same-frame scalar proxy**: `lead_gt_speed_mps - ego_gt_speed_mps`. 이번 직선 조건의 근사 비교값이며 정확한 종방향 벡터 차라고 주장하지 않는다.
2. **GT position-derived longitudinal interval reference**: 연속 GT frame F−1/F의 실제 위치 차를 실제 dt로 나눈 두 속도의 차를 F의 정규화한 ego forward에 투영한다. 0.05초 구간 평균이며 순간 GetVelocity가 아니다. 누락 frame은 latest fallback하지 않는다.

| Reference | 범위 (m/s) | 유효 frame |
|---|---:|---:|
| Scalar speed difference proxy | −1.941983 ~ +4.166174 | 79 |
| Backward-interval longitudinal projection | −1.939079 ~ +4.185792 | 79 |
| Exact instantaneous longitudinal GT | NOT_RECORDED | 0 |

두 reference의 절대 차는 mean 0.036398 / P95 0.129085 / max 0.467477m/s다. 시간 구간과 순간 속도의 차이를 센서 오차와 섞지 않는다. 첫 processed frame9026에서 median 2.818625, scalar 2.818809, interval 3.286286m/s로 reference 차이가 가장 크다. 따라서 interval max error 0.467662도 숨기지 않는다.

## 세 후보 비교

모두 79/79 유효. 단위 m/s. Bias = estimate − reference. P95는 absolute error의 linear percentile이다. 아래는 **scalar proxy 기준**이며 정확한 순간 종방향 GT 기준 표가 아니다.

| 대표값 | Bias | MAE | RMSE | P95 abs error | Max abs error | Max adjacent jump |
|---|---:|---:|---:|---:|---:|---:|
| P10 | −0.629273 | 0.668158 | 1.429404 | 4.115449 | 4.193349 | 4.208352 |
| P25 | −0.038651 | 0.085333 | 0.372029 | 0.143760 | 3.103672 | 2.984143 |
| Median | +0.014241 | **0.033187** | **0.052929** | **0.104485** | **0.207110** | **1.347907** |

별도의 **position-derived interval reference 기준**:

| 대표값 | Bias | MAE | RMSE | P95 abs error | Max abs error |
|---|---:|---:|---:|---:|---:|
| P10 | −0.649881 | 0.655960 | 1.434040 | 4.160933 | 4.181107 |
| P25 | −0.059259 | 0.066469 | 0.373770 | 0.030565 | 3.117959 |
| Median | −0.006368 | **0.013862** | **0.053735** | **0.024244** | **0.467662** |

### 부호·시간 안정성

- Scalar proxy 음수 68 / 양수 11 frame. 세 대표값 모두 두 reference 각각과 부호 **79/79 일치**. Raw 개별 점 전체가 lead 속도와 일치한다는 의미는 아니다.
- 속도가 가장 가까운 processed frame9048: scalar −0.214434 / interval −0.085950 / median −0.077767m/s. 정확한 equal-speed plateau는 확보되지 않았다.
- Median 최대 인접 변화 1.347907m/s는 frame9026→9028이고 scalar reference도 1.346587m/s 변했다. 해당 오차 변화는 0.001321m/s다. Median 전체 max adjacent error jump는 0.205878m/s다.
- P10/P25의 max adjacent error jump는 4.203873 / 3.161269m/s다.
- Frame9154에서 P10 −6.012777, scalar −1.819427m/s. 일부 bbox point가 raw −6.013m/s / depth31.88~40.26m인 반면 lead와 맞는 점들은 약 −1.8465m/s / depth27.78m였다. Frame9130에서도 약 −4.805m/s인 tail과 −0.64m/s 부근 점이 섞였다. 정지 배경 반사와 **일치하는 패턴**이지만 hit actor ID가 없어 물체 종류를 확정하지 않는다. 추가 clustering은 하지 않았다.

### LOS와 startup

- Associated azimuth −0.033364~+0.037417rad, absolute mean/P95/max **0.642251 / 1.554630 / 2.143841°**.
- `cos(altitude)*cos(azimuth)` 0.999048~1.0. 완전히 종방향으로만 움직인다는 가정에서 scalar proxy로 계산한 LOS 차이 mean/P95/max 0.000197/0.000679/0.002243m/s. 이는 실제 모든 횡·수직 운동의 오차 상한이 아니며, 이번 근거로 cosine correction을 추가하지 않았다.
- 전체222 Radar packet: `STARTUP_NO_PREDECESSOR` 1 / eligible221. 첫 frame8993은 detector processed window에 포함되지 않는다.
- 분석 processed79 / bbox points1,029 모두 eligible. Ineligible velocity 사용 **0**. Unit test에서 ineligible 입력은 0m/s를 만들지 않고 unavailable(None)로 제외됨을 확인했다.

## 임시 선택과 다음 actual 경계

**Temporary Shadow relative-speed = median of velocity-eligible raw radial velocities in selected lead candidate bbox.** Gap은 승인된 P10 longitudinal clearance를 그대로 사용한다. 서로 다른 물리량의 대표값이므로 같은 percentile일 필요가 없다.

Median은 두 reference에서 부호가 맞고 낮은 오차·tail 억제·reference 변화에 따른 temporal stability를 보였다. 다만 실제 instantaneous longitudinal GT 부재, GT-best bbox oracle, 한 run에서 선택한 in-sample 평가 한계를 유지한다. Production estimator 또는 일반 각도/횡이동 보장으로 표현하지 않는다.

**추가 offline milestone 없이 actual relative-speed Shadow 1회로 넘어갈 임시 후보는 준비됐다.** 다음 actual에서 같은 frame의 ego/lead velocity **벡터**와 ego forward를 평가 전용으로 저장해 `(v_lead-v_ego)·forward`를 직접 계산해야 한다. 이는 새 estimator/GT fallback이 아니라 누락된 평가 근거 보완이다. 이번에는 adapter에 연결하거나 실제 실행하지 않았다. 별도 승인 후 actual 비교만 하며 FOLLOW는 아직 시작하지 않는다.

## 변경·검증·증거

- 신규 `scripts/analyze_m3_relative_speed.py`: 저장 evidence 전용 분석과 작은 수학 함수. CARLA/model import 없음. GT 선택/참조와 sensor-only radial quantile 입력 분리.
- 신규 `tests/test_m3_relative_speed_analysis.py`: 11개 PASS, exit0. 부호·projection≠magnitude·negative-world-axis·percentile·startup 제외·empty·NaN/Inf·잘못된 axis·timestamp interval·same-frame fallback 금지 검사.
- 관련 회귀 **243/243 PASS, exit0**: 위11 + gap/gap-shadow/radar-camera/single-lead/radar-startup/M3-world/detector-scheduler. 최초 테스트 실패 없음.
- Windows/WSL 전체 재실행은 이번 범위에서 생략. 기존 B4D **976/976 PASS**는 과거 근거이며 B4E 전체 suite 실행으로 표기하지 않는다.
- Production Localization/Controller/Route/association/gap estimator/Behavior 변경 없음. B4D test EOF 빈 줄 제거 외 기존 코드 변경 없음.
- Raw original FAIL / corrected PASS hash 55/55 +57/57 불변. Staged0, B4E 미commit, unrelated 보존.

실행 명령(Windows Python, CARLA/inference 없음):

```text
python -B -m unittest test_m3_relative_speed_analysis -v
python -B scripts/analyze_m3_relative_speed.py --run results/m3/m3b4d-20260923-single-lead-gap-02 --output results/m3/m3b4e-relative-speed-20260923/analysis
python -B -m unittest test_m3_relative_speed_analysis test_m3_gap test_m3_gap_shadow test_m3_radar_camera test_m3_single_lead test_m3_radar_startup test_m3_world test_m3_detector_scheduler -v
```

Local outputs: `results/m3/m3b4e-relative-speed-20260923/analysis/{summary.json,frame-estimates.csv,points.csv}`, `review.json`, `new-tests.log`, `related-tests.log`. `analysis/summary.json`의 기계 집계 `selection=REVIEW_REQUIRED`와 별도로 `review.json` 및 이 보고서에 최종 임시 선택과 한계를 기록했다. Raw result/audit는 변경하지 않았다.

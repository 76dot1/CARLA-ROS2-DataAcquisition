# M3-B4G — frame-local duplicate suppression offline replay

**Duplicate-suppression comparison completed; no effective correction found.**

Temporary corrected Shadow selector = **INSUFFICIENT_EVIDENCE / NOT_SELECTED**.
Corrected actual B4G = **NOT_RUN / not ready**. Original B4G actual **FAIL** 유지.

기존 `m3b4g-20260923-sensor-only-lead-01`의79 processed frame만 재생했다. CARLA 실행/API 접속/새 inference/commit/push/Notion 변경은0이다. Gap=P10 longitudinal clearance와 eligible radial velocity median, confidence0.10, Route relevance, nearest-positive-gap 규칙은 변경하지 않았다.

## 원본과 재생 동일성

원run63개 파일 hash 불변. 기존 overallFAIL 보고서/별도 final assessment, infrastructure20/20PASS, frame7289의−3.832208m 이상치,79/79 observation 및 relative-speed 결과를 그대로 보존한다. 원본 runtime의 infrastructure status와 최종 성능 FAIL 구분도 유지한다.

새 분석 폴더는 `results/m3/m3b4g-20260923-duplicate-replay/`이다. `comparison-02/`에 frame별 candidate census/pairwise IoU/suppression audit/네 규칙 observations/evaluation/comparison을 별도 저장했다. **기존 규칙 재생79/79의 전체 selection 객체가 JSON serialization-aware exact comparison으로 원본과 동일**했다. Same-frame sensor EgoState와 당시 measurement age를 재사용하고 GT는 별도 평가에만 사용했다.

## 후보 중복 정량

Threshold0.10 이후 총1,475 bbox, frame당6~38개(mean18.670886/P9528.2). Confidence min0.100067/mean0.177052/P950.410085/max0.792246. Bbox area min94.424926/mean951.376952/P953626.169281/max8963.353345 px².

전체 후보 쌍14,429개, IoU mean0.112576/P950.661981/max1.0. 모든79frame에 IoU≥0.7 중복 쌍이 존재한다. IoU≥0.3/0.5/0.7 pair 수는 각각1,917/1,170/648이다. 각 candidate의 bbox/confidence/area/P10/support와 모든 pair IoU는 candidate-census에 남겼다.

## Frame7289 문제 후보와 정상 후보

| 항목 | 원 sensor-selected candidate10 | 평가용 GT-best candidate1 |
|---|---:|---:|
| Bbox xyxy(px) | 599.694,326.327,664.066,379.961 | 618.873,375.057,663.978,406.866 |
| Confidence | 0.167716 | 0.310211 |
| Area(px²) | 3452.496437 | 1434.719117 |
| GT bbox IoU | 0.092453 | 0.809212 |
| P10 gap(m) | 22.677373 | 26.526934 |
| Radar support | 5 | 15 |
| GT gap(m) | 26.509581 | 26.509581 |
| Gap error(m) | -3.832208 | +0.017353 |

**두 candidate bbox 사이 IoU는0.047401이다.** 문제candidate10과 *어떤 다른 candidate* 사이의 최대IoU도0.080552(candidate7)에 불과하다. 따라서0.3/0.5/0.7 어느 값에서도 문제 후보는 강한 중복 그룹에 들어가지 않는다. Connected-component식 grouping을 하더라도 해당 threshold에서 연결 edge가0이므로 문제 후보가 singleton으로 남는다. 후보4는 정상candidate1과IoU1.0인 실제 중복이며 제거되지만candidate10은 남는다.

이 결과는 “겹치는 후보가 많다”와 “실패 후보가 높은IoU의 중복이다”가 다른 주장임을 보여준다. Gap/velocity estimator 문제로 재정의하지 않는다. 가까운 Radar 지지를 가진 부정확한 bbox가 nearest-gap 선택에서 승리한 문제는 유지된다.

## 비교한 규칙

- A: 원본 no suppression → 기존 sensor-only nearest positive P10.
- B0.3/B0.5/B0.7: confidence 내림차순, 동률이면 frame-local index 오름차순으로 bbox를 처리한다. 이미 유지한 대표 bbox와 IoU≥threshold인 lower-ranked bbox만 제거한 후 기존 selector에 전달한다.
- 이는 confidence-ordered greedy NMS(중복 상자를 억제하는 방식)이며, suppressed box를 매개로 그룹을 전이적으로 합치지 않는다. 대표 bbox를 합성/확장하지 않고 해당 bbox의 기존 association point 집합을 그대로 유지한다.
- 서로 분리된 객체 간에는 여전히 nearest gap이다. Highest-confidence-only 정책은 비교/채택하지 않았다. GT는 suppression/selector 입력이 아니다.
- 시험한 threshold는 사전 지정0.3/0.5/0.7뿐이다. 결과를 본 뒤 더 낮추거나 다른조건을 추가하지 않았다. Runtime default로 연결하지 않았다.

## 79-frame 결과

모든 규칙에서 valid lead79/validabsence0/invalid0/positive GT overlap79이다.

| 규칙 | gap bias(m) | MAE(m) | RMSE(m) | P95 abs(m) | max abs(m) | max adjacent(m) |
|---|---:|---:|---:|---:|---:|---:|
| Existing | -0.026522 | 0.075827 | 0.432960 | 0.083021 | 3.832208 | 3.951513 |
| NMS0.3 | -0.021081 | 0.075937 | 0.432496 | 0.071404 | 3.832208 | 3.960129 |
| NMS0.5 | -0.022102 | 0.074916 | 0.432441 | 0.071404 | 3.832208 | 3.951513 |
| NMS0.7 | -0.023325 | 0.073693 | 0.432348 | 0.066714 | 3.832208 | 3.951513 |

| 규칙 | GT IoU≥0.3 | ≥0.5 | ≥0.7 | Frame-local index 변화 | 기존과 선택이 달라진frame | 평균 retained bbox |
|---|---:|---:|---:|---:|---:|---:|
| Existing | 71 | 52 | 28 | 72 | 0 | 18.670886 |
| NMS0.3 | 76 | 75 | 75 | 42 | 56 | 8.531646 |
| NMS0.5 | 71 | 56 | 55 | 58 | 37 | 11.341772 |
| NMS0.7 | 71 | 52 | 30 | 70 | 11 | 13.253165 |

제거 bbox 수는0.3→801/0.5→579/0.7→428이다. 후보index는 frame-local detection번호이므로 이 변화 수를 실제 object hopping 횟수라고 해석하지 않는다.

NMS0.3은 bbox IoU 정렬을 가장 많이 개선했지만 **frame7289는 세 경우 모두 candidate10 그대로**,22.677373m/−3.832208m다. 다른78frame 중 abs gap error가 수치적으로 증가한 frame은55/36/10이고 최대 증가량은0.016579/0.016579/0.004926m다. 정상frame을 잃지는 않았지만 모든 정상값이 동일하게 유지된 것도 아니다.

Relative-speed MAE는existing0.033145426, NMS0.3 0.033145320,0.5 0.033145868,0.7 0.033142614m/s로 비슷하다. Median 알고리즘은 동일하며 bbox 선택으로 support 집합만 달라졌다. 원본 relative-speed 측정은 변경하지 않았다.

B4F GT-matched P10 gap MAE0.027558/RMSE0.033897/max0.114139m 수준을 복구하지 못했다. 세 기준 중 일부평균/P95 개선을 근거로 corrected PASS를 선언하지 않는다. 같은run을 calibration한 것이므로 효과가 있었더라도 독립 actual 검증은 별도로 필요하다.

## 코드/테스트와 한계

이번 신규 파일은 `scripts/analyze_m3_lead_duplicates.py`와 `tests/test_m3_lead_duplicates.py`다. 분석 utility 안에만 최소 NMS를 구현했고 production selector/adapter/association/P10/median/Route/Controller는 이번 작업에서 수정하지 않았다.

신규8/8 PASS: 높은confidence대표, 순서독립tie, IoU 경계, 비전이NMS, 별도객체nearest유지, actual7289 낮은overlap한계, GT입력거부/불변, 잘못된threshold거부. 관련275/275 PASS(exit0): 기존sensorlead/B4F/relative-speed/gap/association/single-lead/startup/M3-A/scheduler 포함. 이번 Windows/WSL 전체 suite는 재실행하지 않았다. 직전1011/1011 기록은 과거 근거로만 유지한다.

분석 첫 시도는 Route JSON의 추가 `yaw_rad`를 Point 생성자에 그대로 넘겨 TypeError가 발생했다. 분석utility에서 x/y/z만 명시 전달하도록 수정했고 다음재생은 exit0이었다. 빈 최초output폴더도 삭제하지 않았다. CARLA/selector/estimator 실패와 구분한다.

## 판정과 다음 행동 하나

**Duplicate suppression만으로는 이번 이상치를 고치지 못했다. Temporary corrected selector를 추천하지 않으며 production selector는 NOT_VERIFIED다. Corrected actual1회를 바로 실행할 준비도 되지 않았다.**

다음 행동: **저장된 frame7289에서 낮은-IoU 후보에 혼입된 Radar 지지를 sensor-only로 구분할 최소 선택 기준 하나를 검토한다.** 이번에는bbox크기/중앙거리/confidence상향/temporal smoothing/rangeclamp/tracker/cluster를 추가하지 않았고, 추가구현·실제run은 승인 전 진행하지 않는다. Original B4G FAIL/M2 COMPLETE/기존 B4F PASS를 유지한다.

# M3-B3B5 detector confidence / unmatched candidate 오프라인 분석

**M3-B3B5 detector confidence calibration offline analysis PASS**

**Production detector confidence threshold = NOT_VERIFIED.** 임시 Shadow 후보 추천은 **0.10**이며 설정에는 적용하지 않았다. 이번 CARLA/API/새 inference(모델 추론)/다운로드/association/production 설정 변경은 모두0이다.

## 1. B3B4 checkpoint와 판정 구분

- 코드·테스트11개: `3b72885323d6d558e08b4e09e7d0f566c648479a` — Add M3-B3B4 Shadow runner and corrected cleanup audit.
- Markdown6개: `79fcd294f7eaaea71778b3fb45729a0bbd6cd39b` — Record B3B4 corrected single-lead Shadow validation.
- 두 commit 정상 push 후 local/remote main 일치와 staged0 확인. 새 runner/adapter와 cleanup이 연결된 diff라 코드 commit을 인위적으로 나누지 않았다.
- raw55개/model weights/venv/unrelated53개/과거 evidence 제외.
- Original B3B4 runtime/overall verdict **FAIL**, 내부 observation-window 상태 **COMPLETED_WINDOW**는 별도다.
- Corrected cleanup re-audit **PASS**, infrastructure **CORRECTED PASS**, positive observation **YES**.
- New cleanup verifier actual CARLA **NOT_RUN**, production detector accuracy **NOT_VERIFIED**.
- 원본 보고서/result/manifest/evidence를 수정하지 않았다. [최초 결과](M3_B3B4_SINGLE_LEAD_SHADOW_2026-09-23.md), [재감사](M3_B3B4_CLEANUP_REAUDIT_2026-09-23.md).

## 2. 분석 원본과 범위

`results/m3/m3b3b4-20260923-single-lead-01/detections.jsonl`

- SHA256: `dabf83cc5a4e5584683a8f0fe9997327bda27e231fc46f4226d371ed18c95348`.
- 원본 manifest SHA256: `4db3bd5a68af31cfc31f134b96a03277321a0a5c393cae2bbfc984e5ac87ed31`.
- 기존 actual run: 2026-09-23 01:34:38–01:35:28 KST. 이번 분석은 실제 실행 횟수를 늘리지 않았다.
- GT VISIBLE processed **79frame**, VEHICLE candidate **4,795개**, collection threshold **0.05**.
- 초기 평균 **60.696candidate/frame**. Frame22874–23030, simulation35.214723878–43.014723994s.
- 관측8초는90m Route 완주나 FOLLOW 검증이 아니다.

## 3. 분석 정의

저장된 모든 후보와 동일frame GT IoU(두 bbox의 겹침 비율)를 재사용한다. 길이/순서/frame/time/source/finite score/bbox를 검사한다. 저장된 IoU는 기존 수식으로 교차검증하며 부동소수점 재계산 차이에만 abs/rel1e-12를 허용한다. `IoU >= q`, `confidence >= t` 그룹 경계에는 tolerance를 적용하지 않는다.

- IoU **0.30/0.50/0.70**: 세 가지 분석용 해석이며 production matching threshold를 선택한 것이 아니다.
- matched: 해당 IoU 이상인 모든 lead 후보. 하나의 actor에 여러 bbox/class가 겹칠 수 있으므로 개수는 차량 수나 TP 수가 아니다.
- unmatched: 평가대상인 **앞차 한 대**와 충분히 겹치지 않은 후보. 배경 전체 주석이 없으므로 모두 FP(오검출)라고 부르지 않는다. 동적 actor 수만으로 정적 주차차량/vehicle-like pixel object까지 배제할 수 없다.
- 각frame best-IoU 후보는 동률이면 원본 첫 후보를 택하고 그 후보 자체의 score/class를 기록한다. best IoU가 낮으면 true positive로 간주하지 않는다.
- 나머지 non-best4,716개에는 중복 matched bbox도 포함된다. **non-best와 unmatched는 다르다.** 별도 confidence 분포도 JSON에 저장했다.
- **Lead frame retention**: threshold 후 해당IoU를 만족하는 후보가 하나 이상 남은 VISIBLE frame 수/79. single actor/scenario 내부 지표이며 COCO recall/mAP, precision, 보정된 확률이 아니다.
- confidence0.05 간격으로0.70까지 + 실제최댓값0.7132230997085571을 비교한다. 새 inference/NMS/ROI/filter/class mapping 변경은 없다.
- 분위수는 정렬 후(n−1)q 위치의 선형보간. 빈집단은null이며0/PASS로 바꾸지 않는다.45개 sweep row를 원본에서 독립 집계하고 P95를 statistics.quantiles(inclusive)로 교차검증했다.

## 4. Matched / unmatched confidence 분포

| IoU | population | count | min | P5 | P25 | median | P75 | P95 | max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.3 | matched | 961 | 0.050009 | 0.054031 | 0.073031 | 0.100691 | 0.162567 | 0.415479 | 0.713223 |
| 0.3 | unmatched | 3834 | 0.050014 | 0.051602 | 0.059019 | 0.073696 | 0.100618 | 0.182249 | 0.640019 |
| 0.5 | matched | 456 | 0.050009 | 0.056517 | 0.082210 | 0.136713 | 0.212151 | 0.505746 | 0.713223 |
| 0.5 | unmatched | 4339 | 0.050014 | 0.051696 | 0.059689 | 0.075504 | 0.102849 | 0.185485 | 0.640019 |
| 0.7 | matched | 269 | 0.050269 | 0.056651 | 0.095627 | 0.175642 | 0.267334 | 0.558333 | 0.713223 |
| 0.7 | unmatched | 4526 | 0.050009 | 0.051766 | 0.060136 | 0.076448 | 0.105354 | 0.189447 | 0.640019 |

두 집단의 score는 상당히 겹친다. 세 IoU 기준 모두 unmatched 최대score가0.640019이므로 높은 confidence만으로 앞차 위치가 정확하다고 단정할 수 없다.

79frame의 best IoU: min0.069630 / P5 0.482492 / P25 0.773513 / median0.850357 / P75 0.881251 / P95 0.932673 / max0.942902.

그 best-IoU 후보 자체의 confidence: min0.068165 / P5 0.146227 / P25 0.221837 / median0.415479 / P75 0.502397 / P95 0.626987 / max0.713223.

## 5. Confidence threshold sweep

아래 lead frames의 분모는 모두79이다. 각IoU를 분리한45row CSV에는 retention 비율, unmatched/frame도 저장했다. JSON에는 threshold마다 빠진 모든 frame ID가 있다.

| confidence ≥ | retained | mean/frame | P95/frame | max/frame | lead frames (.3/.5/.7) | unmatched (.3/.5/.7) | zero frames | multiple frames |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.050000 | 4795 | 60.696 | 81.100 | 88 | 78/73/64 | 3834/4339/4526 | 0 | 79 |
| 0.100000 | 1468 | 18.582 | 28.000 | 33 | 78/73/64 | 981/1176/1272 | 0 | 79 |
| 0.150000 | 608 | 7.696 | 12.000 | 14 | 78/72/63 | 335/400/450 | 0 | 78 |
| 0.200000 | 297 | 3.759 | 6.000 | 8 | 72/69/60 | 147/173/190 | 1 | 67 |
| 0.250000 | 165 | 2.089 | 4.000 | 5 | 70/66/58 | 68/79/89 | 6 | 52 |
| 0.300000 | 108 | 1.367 | 3.000 | 3 | 65/63/57 | 35/40/48 | 11 | 34 |
| 0.350000 | 79 | 1.000 | 2.000 | 3 | 56/55/51 | 17/21/26 | 20 | 19 |
| 0.400000 | 64 | 0.810 | 2.000 | 3 | 49/48/45 | 13/15/18 | 27 | 11 |
| 0.450000 | 49 | 0.620 | 2.000 | 2 | 40/39/38 | 9/10/11 | 35 | 5 |
| 0.500000 | 30 | 0.380 | 1.000 | 2 | 25/24/23 | 5/6/7 | 51 | 2 |
| 0.550000 | 17 | 0.215 | 1.000 | 2 | 15/15/15 | 2/2/2 | 63 | 1 |
| 0.600000 | 11 | 0.139 | 1.000 | 2 | 9/9/9 | 2/2/2 | 69 | 1 |
| 0.650000 | 2 | 0.025 | 0.000 | 1 | 2/2/2 | 0/0/0 | 77 | 0 |
| 0.700000 | 1 | 0.013 | 0.000 | 1 | 1/1/1 | 0/0/0 | 78 | 0 |
| 0.713223 | 1 | 0.013 | 0.000 | 1 | 1/1/1 | 0/0/0 | 78 | 0 |

원자료 경로: `results/m3/m3b3b5-calibration-20260923/analysis/analysis.json`, `threshold-sweep.csv`, `frame-series.csv`.
79개frame row 전체에 timestamp/best-IoU score/class/IoU/candidate count/각IoU에서 이용 가능한 최대score를 기록했다.

## 6. 임시 Shadow operating point 추천

**`shadow_candidate_confidence_threshold = 0.10`을 사용자 검토용으로 추천한다. 적용하지 않았다.**

탐색적 선택 원칙은 세 IoU 모두에서 baseline matched-frame **집합**을 유지하는 가장 높은 coarse-grid 값이다.0.10은 유지하지만0.15는0.5/0.7에서22882frame을 추가로 잃는다. 특정 관측score에 맞춰 미세 조정하지 않았다. 새 주행 합격기준이 아니며 기존 합격기준을 변경하지 않는다.

| Diagnostic IoU | Frames retained at0.05 | Frames retained at0.10 | Visible-frame retention | Unmatched at0.10 | Unmatched/frame |
|---|---:|---:|---:|---:|---:|
|0.30|78|78|98.734%|981|12.418|
|0.50|73|73|92.405%|1176|14.886|
|0.70|64|64|81.013%|1272|16.101|

후보 **1,468개**, 기존4,795개 대비 **69.385% 감소**. Mean/P95/max **18.582/28/33 candidate/frame**, zero-frame0, multiple-candidate frame79이다.

**Baseline에서 match 가능했던 frame의100% 유지**와 **전체 VISIBLE frame100% 검출**은 다르다. 위 수치는 같은 calibration run에서 관찰한 결과이며 새run 예상성능 보장이 아니다.

같은79개 연속frame으로 추천과 평가를 했고 holdout/다른배경/positive 반복시험이 없다. unmatched clutter도 아직 크다. 임시 입력량 축소 제안에는 근거가 있지만 production confidence/accuracy는 **NOT_VERIFIED**로 유지한다. Radar association은 설계/오프라인 입력 budget 검토를 시작할 자료가 확보된 것이며, 실제연결 성공이나 실행승인이 아니다.

## 7. Raw class별 결과

| raw class | all count | median score | P95 score | max score | matched .3 | matched .5 | matched .7 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| car | 2768 | 0.083543 | 0.242256 | 0.713223 | 371 | 166 | 94 |
| truck | 1169 | 0.075554 | 0.202194 | 0.361862 | 332 | 161 | 93 |
| bus | 328 | 0.070447 | 0.205060 | 0.333371 | 22 | 15 | 12 |
| motorcycle | 530 | 0.064654 | 0.107698 | 0.201589 | 236 | 114 | 70 |

Frame별 best-IoU class: **car71 / truck7 / motorcycle1 / bus0**. 실제lead는Lincoln MKZ다. truck/motorcycle/bus의 spatial match는 클래스 혼동·중복가설을 보여주며 추가차량을 뜻하지 않는다. VEHICLE mapping은 변경하지 않았다. 모든 class/IoU별 min/P5/P25/median/P75/P95/max는JSON에 보존했다.

## 8. 시간순 특성 및 거리 해석의 한계

아래 시각은 첫 processed frame 기준이며 session 시작/ARMED 시각이 아니다.

| elapsed from first processed(s) | frames | best-IoU score median | best IoU median | GT bbox width mean(px) |
| --- | --- | --- | --- | --- |
| 0–2 | 20 | 0.326636 | 0.874551 | 33.705634 |
| 2–4 | 20 | 0.463333 | 0.863768 | 31.781518 |
| 4–6 | 20 | 0.394222 | 0.815561 | 31.249434 |
| 6–8 | 19 | 0.321134 | 0.757760 | 30.972963 |

- **22996frame**, simulation41.314723969s(첫processed후6.1s): bestIoU **0.069629844**, score **0.200296342**, truck.0.05에서도 세 분석기준 모두 앞차 match가 없다. 기존79/79 positive는 IoU>0이면 관찰로 센 값이므로 이 실패를 가리지 않는다.
- **23002frame**: best-IoU candidate score0.068165496, IoU0.438651083.0.5/0.7에서는 match가 아니다. Retention은 best-IoU 후보의 score만이 아니라 조건에 맞는 **어떤 후보라도** 남는지를 본다.
- 최대 연속processed best-IoU score 하락:23006→23008 **−0.440284**, 다음23008→23010 **+0.457355**.23008 IoU0.466713. 후보/class 자체가 바뀔 수 있어 object tracking confidence 변화라고 부르지 않는다.
- IoU0.5 baseline miss:22948,22968,22994,22996,23002,23008. 최장 연속processed miss는22994–22996 두 샘플이다.
- IoU0.7 baseline miss15frame, 최장연속은23020/23022/23024이다. 빠진 새frame/추정 dropout duration을 만들지 않았다.
- confidence0.15부터22882(첫processed후0.4s)가IoU0.5/0.7에서 추가누락된다.0.20이상은초반/후반추가누락. 모든목록은analysis.json/temporal-summary.json에 기록했다.
- GT bbox 폭은37.43→30.76px로 줄지만, 저장된 동일frame evaluator에는 **per-frame lead distance가 NOT_RECORDED**다. bbox크기를 거리로 바꿔 넣거나 거리-score 인과관계를 측정했다고 하지 않는다. 초기gap29.997m만으로 전체거리시계열을 만들 수 없다.
- 원본사전고정overlay5개는 보존했다. 가장낮은IoU22996은원본rawBGRA저장구간밖이다. 존재하지않는RGB를만들어새overlay로보충하지않았고새영상/추론은없다.79개수치결과는모두분석했다.

## 9. 변경과 테스트

분석전용 `scripts/analyze_m3_confidence.py`, `tests/test_m3_confidence_analysis.py` 추가. Production scheduler/detector/Controller/Localization/Route/config는 그대로다. 원본 manifest를 분석전후 확인하고, 원본run 바깥에 새출력디렉터리만 생성했다.

|Validation|Result|
|---|---:|
|New analysis tests|33/33 PASS, exit0|
|M3 incl.B3B4/B3B2/B3A/B2*/M3-A|516/516 PASS, exit0|
|Windows Python3.12.14 full|914/914 PASS, exit0|
|WSL Ubuntu22.04.5/Python3.10.12 full|914/914 PASS, exit0|
|Independent saved-row cross-check|45/45 sweep rows PASS|
|Original evidence|55/55 hashes unchanged|

테스트는 grouping/경계포함/중복bbox와frame retention구분/unmatched/zero·multiple/분위수/결정성·입력불변/missing·nonfinite·잘못된IoU/동일frame/source/순서·duplicate/FAILED·UNKNOWN입력의명시적거부를검증했다. 테스트실패없음. 신규33+기존881=전체914, 수집/실행/개별OK 일치.

기존결과/새코드 actual 범위를혼동하지않는다. 실제CARLA/API/새inference0. 로그와 sourcehash는 `results/m3/m3b3b5-calibration-20260923/validation.json` 및 인접log에 보존했다. 이번문서/STATUS/NEXT/DECISIONS/DEVELOPMENT_LOG는B3B5기록으로미commit이다.

## 10. 다음 단계 준비 여부

**Radar-camera association의 설계/오프라인 입력량 검토를 위한 자료는 확보했다.** 실제association, Radar projection, gap/relative speed, Behavior는 이번에 구현하지 않았다. 임시0.10이어도평균18.58개후보가남고confidence집단이겹치며, singlelead 한 장면뿐이라production·FP성능으로일반화할수없다. 새cleanup verifier의actual검증도계속NOT_RUN이다.

다음행동하나: **임시 Shadow confidence threshold0.10 추천을 검토한다.** 설정변경·새추론·실제run·association 구현은자동진행하지않는다.

B3B5코드/테스트/분석결과/문서는사용자검토전미commit/미push,staged0. B3B4checkpoint만push했고원본보고서/FAIL/재감사/해시는보존한다. unrelated53보존,Notion변경없음.

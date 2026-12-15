# M3-B4G — point-level route/lane relevance offline replay

**point-level lane relevance insufficient.** Temporary corrected selector 미선정, corrected actual B4G NOT_RUN/보류. `duplicate suppression = rejected as fix` 확정 유지. Original B4G FAIL/M2 COMPLETE/B4F PASS 유지.

## 범위와 기준

기존 `m3b4g-20260923-sensor-only-lead-01`의79frame만 사용했다. CARLA/API/재추론/commit/push/Notion0. 새로운 분석 utility와 tests만 추가했으며 runtime selector/adapter/estimator는 수정하지 않았다. Support-count/coherence gate, NMS, confidence상향, pixel ROI, height gate, tracker, FOLLOW를 넣지 않았다.

정적 Route JSON hash가 actual run의source hash와 동일함을 확인했다. 당시 저장한 map lane width4.0m(half-width±2.0m), 기존 Route.project 검색과 same-frame sensor EgoState, Radar mount를 사용했다. Radar local x/y-right/z-up을 ego-local로 변환하고 sensor EgoState로 프로젝트 x/y-left 좌표에 옮겼다. 각 점의 route lateral 및 finite route distance≤2m, ego 전방/route progress앞 조건을 적용했다. 차선 폭을 줄이거나 허용치를 새로 조정하지 않았다.

표의 lane-center offset은 저장된 route centerline 투영값이다. 이번에 CARLA map을 다시 조회해 개별 점의 road/lane identity를 확인한 것은 아니다. 기존 static lane/path corridor의2D 의미를 그대로 재사용했다. 높이는 기록만 하고 filter로 쓰지 않았다. Filter는 GT bbox/gap/velocity를 받지 않는다. 이후 evaluator만GT를사용한다.

## Frame7289 — 문제점의 실제 위치

22.677373m는 raw point가 아니라5점에서보간된 **P10 추정 gap**이다. 이를 낮춘 raw Radar index0의 depth19.651878m, ego-origin longitudinal22.129597m, front-bumper clearance19.689695m, ego lateral-left−0.763412m, route lane-center offset−0.763361m다. **±2m corridor 내부**이므로 제거되지 않는다. 높이는ego-origin2.162859m이며 이 정보로 새조건을 만들지 않았다.

문제candidate10의5점 중 far-tail index6만제거되어4점이남는다. 정상GT-bestcandidate1의15점도 같은index6이빠져14점이남는다. Raw index는 해당frame의Radar순서이며object ID가아니다.

| Candidate | Point | ego X(m) | ego Y-left(m) | route s(m)/segment | lane offset(m) | depth(m) | radial(m/s) | ±2m corridor |
|---|---:|---:|---:|---|---:|---:|---:|---|
| 10 | 0 | 22.129597 | -0.763412 | 57.608682/28 | -0.763361 | 19.651878 | -5.192366 | IN |
| 10 | 6 | 59.921096 | -2.148039 | 95.391143/44 | -2.181475 | 57.422039 | -5.205516 | OUT |
| 10 | 12 | 30.019790 | -0.201049 | 65.498873/32 | -0.200937 | 27.486708 | -1.041336 | IN |
| 10 | 13 | 29.598793 | 0.484160 | 65.077869/32 | 0.484269 | 27.066059 | -1.041341 | IN |
| 10 | 37 | 29.791313 | -0.565494 | 65.270399/32 | -0.565384 | 27.261148 | -1.041249 | IN |
| 1 | 3 | 28.983976 | 0.079596 | 64.463056/32 | 0.079698 | 26.444235 | -1.041680 | IN |
| 1 | 4 | 29.037096 | 0.375790 | 64.516173/32 | 0.375893 | 26.503839 | -1.041515 | IN |
| 1 | 6 | 59.921096 | -2.148039 | 95.391143/44 | -2.181475 | 57.422039 | -5.205516 | OUT |
| 1 | 7 | 28.960189 | -0.164958 | 64.439272/32 | -0.164856 | 26.421091 | -1.041690 | IN |
| 1 | 9 | 29.004375 | 0.179987 | 64.483454/32 | 0.180089 | 26.465282 | -1.041642 | IN |
| 1 | 13 | 29.598793 | 0.484160 | 65.077869/32 | 0.484269 | 27.066059 | -1.041341 | IN |
| 1 | 19 | 29.223460 | 0.693477 | 64.702534/32 | 0.693581 | 26.696333 | -1.041271 | IN |
| 1 | 26 | 29.008012 | -0.349087 | 64.487096/32 | -0.348985 | 26.470432 | -1.041604 | IN |
| 1 | 29 | 28.953836 | -0.065764 | 64.432917/32 | -0.065663 | 26.414154 | -1.041704 | IN |
| 1 | 31 | 29.247828 | 0.575605 | 64.726903/32 | 0.575710 | 26.715456 | -1.041344 | IN |
| 1 | 34 | 29.106809 | 0.637424 | 64.585883/32 | 0.637527 | 26.574553 | -1.041387 | IN |
| 1 | 37 | 29.791313 | -0.565494 | 65.270399/32 | -0.565384 | 27.261148 | -1.041249 | IN |
| 1 | 39 | 29.271154 | -0.770606 | 64.750243/32 | -0.770501 | 26.744211 | -1.041261 | IN |
| 1 | 43 | 29.250765 | 0.275759 | 64.729843/32 | 0.275863 | 26.716993 | -1.041546 | IN |
| 1 | 46 | 28.976805 | 0.346398 | 64.455882/32 | 0.346500 | 26.439344 | -1.041613 | IN |

Far-tail index6은 lateral−2.181475m이며route종점밖으로도나가므로기존finite route조건에서도제외된다. Nearhit19.689695m는그대로남아 P10 보간순위가0.4→0.3으로변한다. 그결과22.677373→21.930454m로더낮아진다. 이는P10알고리즘변경이아니라support집합변경의영향이다.

## 전체79frame 비교 — 두 규칙만

Baseline79/79 전체selection이원본과serialization-aware exact일치했다. 모든Camera후보/association/frame/time/measurement age는그대로두고점집합만filter했다. Filter후P10 gap과eligible radial median은기존함수를그대로사용했다.

| 규칙 | valid/absence/invalid | GT overlap | IoU≥.3/.5/.7 | bias(m) | MAE(m) | RMSE(m) | P95(m) | max(m) |
|---|---|---|---|---:|---:|---:|---:|---:|
| Baseline | 79/0/0 | 79 | 71/52/28 | -0.026522 | 0.075827 | 0.432960 | 0.083021 | 3.832208 |
| Point lane | 79/0/0 | 78 | 70/51/27 | -0.118732 | 0.165463 | 0.889480 | 0.084302 | 6.435956 |

| 규칙 | selected point min/mean/max | gap max adjacent(m) | relative-speed MAE(m/s) | selected GT IoU mean |
|---|---|---:|---:|---:|
| Baseline | 3/9.936709/20 | 3.951513 | 0.033145 | 0.595989 |
| Point lane | 1/9.797468/20 | 6.618166 | 0.083390 | 0.586642 |

총3,992 Radar point-frame 중1,941제거/2,051유지. Camera bbox에하나이상포함된unique point-frame1,166 중98제거/1,068유지. 겹치는bbox membership을중복합산하지않은수치다. Bbox point제거는frame당min0/mean1.240506/P954/max7. Frame별전체/box제거수와최종선택support수는per-frame-counts/selection-changes에보존했다.

Frame7289: candidate10 유지, GTIoU0.092453 그대로. Filter후gap21.930454m, GT26.509581m, error−4.579127m. **Corrected 아님**.

## 다른 정상frame 영향

다른78frame 중7153에서gapabs error가약0.101330→6.435956m로악화했다. Filter후candidate31, support1개, GTIoU0.0을선택했다. 기존candidate8에서선택이바뀌며새outlier가발생했고전체maxerror가6.435956m가되었다. 나머지77frame에는gapabs error증가가없다(계산비교1e-12m수치범위). 단이결과로다른정확도나모든후보상태가동일하다고주장하지않는다.

이단일점후보를제외하기위해support-count threshold를이번작업에서추가하지않았다. 평가결과에맞춰차선폭/threshold를줄이지않았다. Original gap/relative-speed결과를overwrite하지않았다.

## 코드·검증·보존

이번생성: `scripts/analyze_m3_point_lane.py`, `tests/test_m3_point_lane.py`, 이보고서와최신상태문서. 분석전용point_lane은기존Route/project·좌표변환을재사용하며production경로미연결이다.

신규5개포함관련133/133 PASS(exit0): 실제nearhit가4m lane안임, 경계/외부, yaw/mount변환, 전후방/route종점, GT입력금지 및기존sensorlead/gap/association/M3-A. Windows/WSL전체는재실행하지않았다. 단위PASS는필터교정효과PASS를뜻하지않는다.

근거폴더: `results/m3/m3b4g-20260923-point-lane-replay/comparison/`. point-audit.json(전Radar점),frame7289-points.csv(5+15 membership20행),baseline/point_lane observations/evaluation,comparison.json,per-frame-counts,selection-changes 별도저장. Originalrun63개hash불변,기존파일보존. Commit/push/stage없음.

## 판정과 다음 행동 하나

**point-level lane relevance insufficient.** Temporary filtered selector는추천하지않는다. Production은NOT_VERIFIED,corrected actual준비는계속보류한다.

다음하나: **저장B4G evidence에서 minimum Radar support/coherence gate 하나를검토한다.** 이번에는구현하지않았다. CARLA/FOLLOW/추가규칙은자동진행하지않는다.

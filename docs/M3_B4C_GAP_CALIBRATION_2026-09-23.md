# M3-B4C minimal gap offline calibration — 2026-09-23

## 판정과 범위

**INSUFFICIENT_EVIDENCE: same-frame GT bumper gap 0/79.** Sensor clearance 계산과 네 대표값 비교 기반은 offline verified지만 정확도 calibration 및 temporary estimator 선택은 미완료다. B4B actual association PASS, M2 COMPLETE, curve 1회 PASS는 유지한다. 이번 작업 CARLA/API/actor/새 RF-DETR inference=0, Notion=0. relative speed/TTC/FOLLOW/production lead selection은 구현하지 않았다.

B4B checkpoint `2f5faef37a4fa2067418d92bc0d04d95b5f57146`, `Record M3-B4B actual Radar-camera association Shadow`를 commit/push했고 당시 local/remote main 일치와 staged0을 확인했다. 코드 변경이 없었으므로 상태문서4개, B4B 보고서1개, 경량 summary/integrity/manifest3개만 포함했다. Raw/unrelated/B3B5 별도 변경은 제외했다. 아래 B4C 변경은 미commit/미push다.

## 입력과 누락 근거

원본 `results/m3/m3b4b-20260923-single-lead-01`의 processed79frame(19398–19554)만 분석했다. `gt-projection.json`의 best positive-IoU Camera candidate 선택은 평가용 oracle이며 production 선택이 아니다. 동일 frame/time Camera/Radar만 사용했다.

`src/autonomy/adapters/m3_detector_adapter.py:95`의 `on_tick_snapshot()`은 lead world vertices를 잠시 계산하나 저장하는 `gt_frames`에는 2D bbox/visible/road-lane/speed magnitude만 있다. `:117`의 `check_initial_lead()`만 initial body-to-body gap을 저장한다. `lead-initial.json`의 29.99727337318245m는 frame19394/time6.715588636696339s의 초기값이며 processed79frame의 GT가 아니다. `run/evaluation.jsonl`에도 lead 3D pose가 없다. 전체 JSON/JSONL key inventory를 별도 보존했다. 속도 적분, 2D bbox 역추정, 초기값 반복으로 GT를 만들지 않았다.

## 정의

GT reference (평가 전용): 같은 simulation frame에서 ego forward unit vector u로 bbox world vertices를 투영하여 `min(lead·u) - max(ego·u)`. 기존 initial gap과 동일한 bumper-to-bumper 종방향 정의다. Route arc-length 차이나 차량 중심 간 거리가 아니다.

Sensor clearance: `p_ego = R_radar_to_ego * p_radar + t_radar_to_ego`, `clearance = p_ego.x - max(ego_local_bbox.x)`. 기존 polar→Cartesian 결과와 기존 rigid transform 함수를 재사용했다. 기록된 8개 ego bbox vertices의 front x=2.439901828765869m, Radar mount x=2.5399018287658692m, mount rotation=0이다. 따라서 이 run에서는 `depth*cos(altitude)*cos(azimuth)+0.10000000000000009m`가 된다. 임의 0.1m 상수가 아니라 저장된 mount/bbox에서 도출한 값이다. Rigid attachment이므로 world pose는 상대 변환에서 상쇄된다. 현재 frame의 world transform을 새로 측정했다고 주장하지 않는다.

`ShadowGap`: gap_m / gap_valid / supporting_radar_point_count / ambiguity_present / source_camera_frame / source_radar_frame / invalid reason. 빈 입력은 invalid, frame mismatch는 invalid, 음수는 clamp하지 않고 invalid. Estimator는 명시 인자이며 default/production estimator는 없다. Quantile은 `(n-1)*q` 선형 보간이다.

## 네 후보의 결과

단위 m. 아래 분포는 **예측 clearance 자체**이며 error가 아니다. Bias/MAE/RMSE/P95/max error는 모두 GT 부재로 null이다.

| 후보 | valid | GT reference | bias | MAE | RMSE | P95 abs error | max abs error | 예측 min / mean / max | 최대 인접 변화 |
|---|---:|---:|---|---|---|---|---|---|---:|
| minimum | 79 | 0 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 30.476994 / 35.930540 / 37.299342 | 0.992263 |
| P10 | 79 | 0 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 30.486478 / 35.949087 / 37.303059 | 0.575922 |
| P25 | 79 | 0 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 30.517254 / 35.972276 / 37.326679 | 0.586312 |
| median | 79 | 0 | 미측정 | 미측정 | 미측정 | 미측정 | 미측정 | 30.575255 / 36.039670 / 37.365294 | 0.736247 |

인접 processed frame 간격은 약0.1s이다. minimum 최대 변화0.992263m(frame19426→19428), P10 0.575922m(19400→19402), P25 0.586312m(19400→19402), median0.736247m(19412→19414). 실제 gap 변화와 estimator jump를 분리할 GT가 없어 이를 모두 오차/불안정으로 단정하지 않는다. P10의 최대 변화가 더 작다는 사실만으로 accuracy 우위를 주장하지 않는다.

## Ambiguity와 far tail

GT-matched bbox 내부824점 중822AMBIGUOUS/2UNIQUE. 모든 bbox 점을 쓰면79/79frame 유효, UNIQUE-only는1/79frame만 유효하다. UNIQUE-only 네 후보값은36.817159/36.836217/36.864805/36.912451m이며 시간변화/정확도 판단은 불가능하다. 선택된 bbox 내부 점은 다른 bbox와 겹친다는 이유로 버리지 않고 ambiguity flag를 보존했다.

Frame19446의 clearance min35.795184 / P10 35.823256 / P25 35.852161 / median36.049465 / max59.835557m. 정렬된 인접 point 최대 간격21.442584m, max-minus-median23.786092m이다. 전체79frame의 max-minus-median mean3.885446/P95 14.482425/max23.786092m. 먼 배경/다른 surface 혼입 가능성을 보여주지만 어느 점이 실제 lead surface인지 GT로 확정할 수 없다. Nearest-side 대표값과 far-tail을 구분하여 기록했으며 clustering을 구현하지 않았다. Raw depth mean을 gap으로 사용하지 않았다.

## 검증과 원본 보존

- 신규 gap/geometry/평가 helper18/18 PASS, exit0.
- M3 관련570/570 PASS, exit0.
- Windows 전체968/968 PASS (Python3.12.14), exit0.
- WSL 전체968/968 PASS, exit0. 최초 sandbox WSL 접근은 E_ACCESSDENIED로 테스트가 시작되지 않았다. 권한 확장 후 offline suite를 실행했으며 최초 접근 오류 로그도 보존했다.
- B4B 원본57/57, B3B4 원본55/55, unrelated53/53 hash 불변. 기존 source/config/tests/scripts 파일 해시 불변; 신규3개만 추가했다.
- 이 시험은 계산 단위검증이며 실제 gap accuracy/actual live gap Shadow 검증이 아니다. 새 코드의 actual integration=NOT_RUN.

변경: `src/autonomy/m3_gap.py`, `scripts/analyze_m3_gap.py`, `tests/test_m3_gap.py`, 본 보고서, STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG. 기존 Localization/Controller/Route/detector/bbox/threshold/B2D velocity rule은 변경하지 않았다.

로컬 근거: `results/m3/m3b4c-gap-20260923/analysis-final/{summary.json,frame-estimates.csv,points.csv,tail-diagnostics.csv}`, `evidence-field-inventory.json`, `integrity.json`, `validation.json`, 각 테스트 로그. 최초 분석 output도 삭제하지 않았다.

## 다음 행동 하나

**동일 frame GT bumper gap의 평가 전용 기록을 최소 추가하는 actual single-lead gap Shadow 계획을 검토한다.** 현재 근거만으로 임시 estimator 하나를 정확도 기반 선정하여 바로 실행하는 것은 권하지 않는다. 추가 복원/복잡한 offline milestone 없이 다음 승인 범위에서 same-frame GT 기록과 네 후보 비교를 함께 확보할 수 있다. 이번에는 adapter 변경/actual 실행을 하지 않았으며 production estimator가 아니다.

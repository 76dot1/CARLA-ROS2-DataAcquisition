# 차폭만 정확하다고 가정한 평가 대조 — 결론 C

## 결정과 범위

차폭만 바꿔도 기존 큰 위치 오류가 남고, 동일 표본의 평균 오차는 악화했다. 사용자가 정한 중단 조건에 따라 **자동 RGB 후면/폭 관측기와 형상 유지 구현은 수행하지 않았다**. 다음 우선순위는 선택된 rear/side 면과 공통 heading의 일관성이다. 폭 범위·mask threshold·예측시간을 조정하는 후속 작업은 제안하지 않는다.

입력은 `results/m3/m3urban-20261001-temporal-surface-01`과 `results/m3/urban-lateral-20261001`이다. 정상200시각/400영상은 같은20초의 두 방향 자료이며 독립200시험이 아니다. 기존 baseline, surface fitting, detector 출력, 원본은 변경하지 않았다. 결과는 별도 `results/m3/urban-oracle-width-20261001/{records,summary}.json`에 보존했다.

## 구현과 GT 격리

`scripts/diagnose_m3_oracle_width.py`는 evaluator 전용이다. 저장 상태의 선택 sensor/candidate/model identity를 먼저 고정하고, 기존 face 수/score 순서 및 same-frame side donor 변환을 재현한다. 원 point IDs, heading, rear offset a, side offset b, sign을 보존한다. 기존 width로 원 xy가 1e-7m 이내 재구성되고 heading이 일치하는지 확인한 뒤 **width만** 저장 bbox 값 1.8367133140563965m로 바꾼다. GT로 후보나 표면을 재선택하지 않는다.

공통 단위축 u/v에서 `u·r=a`, `v·r+sign*w/2=b`, 따라서 `r=u*a+v*(b-sign*w/2)`이다. 차폭 변화는 v 방향 위치만 바꾸며 u 방향 후면 offset이나 heading을 고치지 않는다. rear-center를 같은 Route.project로 투영하여 gap/lateral을 비교한다. actor origin lateral과 혼용하지 않는다. GT rear-center는 기존과 같은 저장6DoF pose와 bbox local rear-center로 계산한다.

이 가상 대조는 **ORACLE_WIDTH_DIAGNOSTIC**이며 GT width/reference를 사용한다. 기존 sensor-only/제어 GT입력0 기록을 이 대조에 적용하지 않는다. 저장 bbox 폭이 Radar 근사 표면 사이의 유효 폭과 같다는 보장은 없다. 이 결과는 완벽한 영상 폭 관측기의 성능 예측도 아니다.

## A/B/C 비교

| 구분 | 계산 | 상태 |
|---|---|---|
| A | 기존 free-lateral 출력 | 불변 baseline |
| B | 현재 두 면과 heading 고정, 평가 bbox 폭만 대입 | 164/200 평가 |
| C | 실제 자동 영상 경계와 형상 유지 | NOT_RUN: 대조의 이득 미확인으로 중단 |

36시각은 미평가: 현재 side 없는 rear1(frame1441), SIDE_PARTIAL23, PREDICTED11, AMBIGUOUS1(frame1493). 오래된 면을 현재 측정으로 대입하지 않았다. 아래 수치는 A/B에서 동일한164표본이다. 기존 rear165 전체 통계와 표본 수가 다르다.

| 동일164표본 | A baseline | B oracle width |
|---|---:|---:|
| gap bias / MAE (m) | +0.104490 / 0.104490 | +0.125980 / 0.125980 |
| gap 최대 절대오차 (m) | 0.317219 | 0.329476 |
| rear-center lateral bias (m) | +0.050605 | -0.068128 |
| lateral MAE (m) | 0.082967 | 0.100005 |
| lateral 최대 절대오차 (m) | 0.515493 | 0.525397 |

gap 개선4/악화159/동일1, lateral 개선63/악화101/동일0, 각각 미평가36. 방향은 고정했으므로 방향 개선은 없다.

| frame / 선택 sensor,candidate,model | gap 오차 A→B (m) | lateral 오차 A→B (m) | 고정 heading 오차 |
|---|---:|---:|---:|
| 1513 / 143,0,1 | +0.185796→+0.182236 | +0.515493→+0.308793 | -11.756019° |
| 1757 / 143,0,0 | +0.162479→+0.175643 | +0.257142→+0.083338 | -3.590883° |
| 1771 / 143,0,5 | +0.182920→+0.251029 | -0.278617→-0.525397 | +9.799228° |

1513은 lateral이 일부 개선되어도0.309m가 남는다. 1757은 lateral 개선과 gap 악화가 함께 발생한다. 1771은 둘 다 악화한다. 1513/1757의 기존 파생 overlay `analysis/temporal-left-1513.jpg`, `analysis/temporal-left-1757.jpg`를 사람이 확인했다. 이는 시각 진단이며 새 자동 후면 경계 추출 성공이 아니다.

## 폭으로 해결되지 않는 잔차

평가 rear-center를 선택 면에 대입한 잔차는 다음과 같다.

| frame | u·r_ref-a (m) | v·r_ref+sign*w_GT/2-b (m) |
|---|---:|---:|
| 1513 | -0.179698 | -0.299456 |
| 1757 | -0.181440 | -0.069834 |
| 1771 | -0.089437 | +0.576602 |

164표본에서 첫 잔차 절대평균0.107361m/최대0.286663m, 0.15m 초과32개; 둘째 절대평균0.115321m/최대0.576602m, 초과46개다. 이는 **bbox 기반 평가 참조와 선택 표면 모델의 일관성 잔차**이며 원 Radar fitting point residual과 다르다. 실제 mesh/범퍼, 평면화, sensor pose, 공통 heading/면 선택이 기여할 수 있다. 어느 하나를 정확한 물리적 원인으로 확정하지 않는다. 다만 폭만 바꾸는 것으로 해결되지 않는 불일치는 확인됐다.

## 검사·비용·보존

기존 WSL `/home/taeho/.venvs/m3-perception-rfdetr/bin/python`에서 `python -m unittest tests.test_m3_oracle_width -v`: **4 PASS, exit0**. 직선 width 영향, 회전/부호, 오래된 면 미사용과 현재 두 면 요구, invalid width 및 실제 JSON 저장/재로딩을 검사했다. 대조 script 실행도 exit0. 전체 tracker replay, surface fitting, RF-DETR 추론은 실행하지 않았다.

200행 계산 루프0.059134s, records JSON 저장0.013866s. 입력 읽기/초기화 및 기존 detector·surface·state 생성 비용을 포함한 전체 인지 지연이 아니다. 기존 상태 갱신 평균72.2ms/최대280.3ms는 detector/surface fitting 제외 비용이며 그대로 남는다. 기존 surface 최대약259ms와 최적화 미완료 한계도 유지한다.

기존 `control_valid=False`, `velocity=None`, `width_identified=False`, `identity_confirmed=False`, 공식 유효구간0/확정선택0을 유지한다. 실제 영상 형상 관측 수·재획득·형상 유지 성능은 NOT_RUN이다. actual/모델추론/설치/live/commit/push/Notion0, staged0. 기존 성공/실패와 unrelated 변경을 보존한다.

**최종 C: 폭을 알아도 표면·방향 모델의 불일치가 주요하게 남음.** 다음 검토 하나는 현재 선택된 rear/side의 면 종류와 공통 방향을 독립 근거로 판별하는 관측 조건이다. 이번 작업에서는 이를 새로 구현하거나 추가 수집하지 않았다.

# Town04 Curve Smoke checkpoint

**CURVE SMOKE PASS — actual CARLA curved-road closed-loop validation completed once**

**M2 COMPLETE 유지.** 별도 확장 시험이며 M3 구현은 시작하지 않았다.

## 보존한 순서

| 단계 | 판정과 근거 |
|---|---|
| 최초 `curve-20260921-Town04-N0-01` | 차량 생성 전 route-map preflight FAIL/BLOCKED, control cycles0, actual driving NOT_RUN. [원래 보고서](CURVE_SMOKE_RESULT_2026-09-21.md) 보존 |
| 정적 분석 | 61/61 same road/lane. 최대 Euclidean/along-track 약0.512542m, cross-track0.000650m, heading0.136822°. [분석](CURVE_ROUTE_MAP_ANALYSIS_2026-09-21.md) |
| 검사 의미 개선 | 저장된 road/lane/s의 canonical lane centre와 비교. 위치0.15m 유지. [사전 계획](CURVE_CANONICAL_PREFLIGHT_2026-09-21.md) |
| 별도 실제 `curve-20260921-Town04-N0-02` | N0 실제1회 PASS. [상세 보고서](CURVE_SMOKE_RETRY_2026-09-21.md) |

최초 FAIL을 PASS로 덮어쓰지 않았다. 이 checkpoint는 새 주행이나 테스트를 실행하지 않고 기존 코드·로그·결과·해시를 검토한 보존 작업이다.

## 실제 성공 수치

| 항목 | 값 |
|---|---|
| Map / Route | Town04 / road45 / lane-4 / 61 points |
| Length / heading change | 127.578m / 27.568° |
| Condition | CARLA0.9.16, N0, seed2042,20km/h,offset0,GNSS+IMU,20Hz/every-frame |
| INITIALIZING / READY / INVALID | 1 / 564 / 0 |
| GT fallback | 0 |
| Cruise speed MAE | 0.392691m/s |
| Lateral RMSE / max | 0.017424 / 0.025765m |
| Steering abs mean / P95 / max | 0.008410 / 0.012268 / 0.016978 (정규화 명령) |
| Progress / endpoint | 127.329652 / 0.248094m |
| Final GT speed | 0.000141m/s |
| Sensor / GT stop duration | 각각1.000000015s |
| Collision | 0 |
| PNG / inventory | 292 / 292 |
| Final bytes | 125,533,392; live counter/ledger/inventory/PNG 일치 |
| Cleanup / restoration | PASS |
| Final world | Town04 / async / null / rendered / actor0 |
| Server exit | 0 |

**Existing Route / Controller / Localization completed one actual mild curved-road run without tuning.**

**Sharper curves, repeated curve validation, N1 curve, intersection turns, roundabout remain unverified.** 일반 곡선 능력 전체 검증이나 현실 차량 안전 보장이 아니다.

## 선별 commit 범위

첫 commit: `1aa201d77878f09cd1e6db50ce6437792675b568` — `Generalize route-map validation for curved routes`.

| 분류 | 포함/제외 |
|---|---|
| A. 코드/테스트9개 | m1_adapter, route_map_validation, m1_session_adapter의 명시적 지도 선택, m2_closed_loop의 지도 인자, curve_survey, curve_smoke, run_curve_smoke, test_curve_smoke, test_route_map_validation |
| B. 문서/경량 evidence | 최초차단·분석·계획·실제PASS·checkpoint 보고서, 상태/다음작업/개발/결정기록, 온보딩의 오래된 곡선 문구, 아래 JSON/CSV/SVG |
| C. 제외 | results 전체,292PNG,raw GNSS/IMU·control/GT JSONL,기존M1/C1/unrelated/autosave 문서·PowerShell 파일 |

검토 시 기존 22/22·29/29·143/143·Windows/WSL398/398 PASS 로그와 현재96개 source/test/config/script hash가 일치했다. staged 검사에서 발견된 `test_curve_smoke.py` EOF 빈 줄만 제거했다. 전후 Python AST(파싱된 코드 구조)는 동일하며 테스트를 재실행하지 않았다. 해당 예외의 전후 해시는 [검증 증거](evidence/curve-town04-2026-09-21/validation-evidence.json)에 기록한다. Production 알고리즘 변경 없음; 기존 M2 acceptance와 N0/N1 정의 불변.

작업 시작 시 M2 보호 원본2,452개 및 curve 과거/성공 원본323개 해시를 확인했다. 실제 파일과 source는 원래 실행 시점의 해시를 보존하며 line-ending 정규화된 Git blob 해시와 혼동하지 않는다.

## 경량 근거

- [결과 요약 JSON](evidence/curve-town04-2026-09-21/summary.json)
- [원본 해시 manifest](evidence/curve-town04-2026-09-21/artifact-manifest.json)
- [기존 테스트·source 해시 및 EOF 정리 근거](evidence/curve-town04-2026-09-21/validation-evidence.json)
- [선정 경로 원본 사본](evidence/curve-town04-2026-09-21/selected-route.json)
- [61점 정적 오차 CSV](evidence/curve-town04-2026-09-21/point-errors.csv)
- [후보 경로 도식](evidence/curve-town04-2026-09-21/route-candidates.svg)
- [선정 경로와 실제 GT 궤적](evidence/curve-town04-2026-09-21/route-actual-overview.svg)

PNG와 raw log는 로컬 `results/curve/`에 그대로 있으며 Git에 넣지 않았다. 이번에는 Notion을 수정하지 않았다. 다음 기술 작업은 **M3 신호·전방차량 Perception/Behavior 최소 범위 설계**다. 추가curve/N1/roundabout 주행이나 M3 구현을 시작하지 않는다.

# Curve Route Smoke Test — 실행 전 고정 계획

M2 COMPLETE를 유지하는 별도 확장 시범시험. M3 구현이나 M2 재개가 아니다.

- CARLA0.9.16 / Town04 / N0 / seed2042 / 20km/h / offset0 / GNSS+IMU / 동기20Hz / every-frame / capture=true.
- fresh server 최대1회, explicit Town04 load 최대1회, 실제 sensor closed-loop **1회**. 예상 밖 baseline은 repair 없이 BLOCKED. 실패/성공 후 추가 주행 없음.
- 기존 Route projection/lookahead, Controller/gain, Localization/2D speed, sensor contract, elapsed stop>=1s,200MiB budget을 그대로 사용한다. 변경은 실행 지도 guard의 명시적 선택(default Town02) 및 별도 정적 지도 조사/시험 진입점이다.

## 결과 관측 전 후보 선택 규칙

실제 `Map.generate_waypoints/get_topology` 및 `Waypoint.next`의 차로 중심선을 사용한다. 좌표를 수작업 지정하지 않는다. 약120m(2m 간격60구간)를 조사하며 80..150m, 총 heading25..120도, 최대곡률<=0.02/m(반경50m 이상), 같은 road/lane, 비junction, 단일 next 경로, 양끝20m 연속 buffer, 차로폭>=3.5m, 경사절댓값<=2도, 신호정지점20m 이상 이격을 요구한다. heading 순변화가 총변화의95% 이상인 단순 단방향 곡선을 고른다.

최대곡률이 낮은 순, heading45도에 가까운 순, road/lane/s 순으로 정렬한 서로 다른 road/lane 후보2~3개를 비교한다. 첫 후보를 선택한다. map 정적 georeference 변환을 시작/중간/끝에서 지도 자체 지리좌표와 교차검증한다(동적 ego GT 보정 없음).

## 사전 판정

Sensor 실제 제어/GT fallback0/READY 이후 invalid0, sensor-derived route completion, sensor와 독립GT의 endpoint<=1m 및 speed<=0.2m/s 연속1s, 충돌0, 차량 차로경계 여유>=0, 기존감독 |lateral|<=1m, 오류0, evidence/final accounting/cleanup/restoration PASS를 요구한다.

명백한 반복 좌우 발산은 |lateral|>0.25m인 유의한 횡오차가 반대 부호로4회 이상 바뀌는 경우로 사전 정의한다. 추후 영상도 함께 확인한다. 곡선 결과를 보고 이 기준을 변경하지 않는다. 이는 시범시험의 운영 판정이며 수업 공식 기준이나 기존 M2 완료 기준의 변경이 아니다.

정량 출력: route completion, lateral RMSE/max, |steering| mean/P95/max, cycle-to-cycle |delta steering|, speed MAE(전체 명령목표 대비/순항20km/h 대비 분리), endpoint/finalspeed, collision. 기존 직선 evaluation은 참고값으로 분리한다. Town02 N0 Entry 증거는 기존 준비계약 근거일 뿐 Town04 성능 증거가 아니다.

## 증거와 종료

run ID `curve-20260921-Town04-N0-01`. 새 results/curve 하위에 조사/서버/실행을 분리한다. 연속 chase PNG와 가능하면 작은 MP4, 정적 route top-down plot을 보존한다. 종료 후 독립 snapshot 및 이번 server 정상 종료/port release 확인. 원본과 기존 결과 불변. commit/push/Notion 금지.

API 근거: https://carla.readthedocs.io/en/0.9.16/python_api/ (Map/Waypoint static centerline API).

# Town04 curve — canonical static preflight / one-run plan

2026-09-21. M2 COMPLETE 유지. 기존 첫 curve 결과와 61개 원본 경로점은 수정하지 않는다. 이번 actual run ID는 `curve-20260921-Town04-N0-02`이며 정확히 1회만 허용한다.

## 실제 실행 전 고정한 검사 의미

기존 `CarlaAdapter.prepare`는 모든 경로점에서 `get_waypoint(location, project_to_road=False)`의 반환 중심점과 3D Euclidean 거리 <=0.15m를 요구했다. 같은 곡선 차선의 종방향 역조회 sampling 차이도 경로오류로 취급했다.

새 검사는 저장된 road/lane/s로 `get_waypoint_xodr`를 조회한다. identity/비junction/차로폭, 같은 s의 위치와 heading을 검증한다. **위치 0.15m, 차로폭 0.05m는 그대로**다. s round-trip 허용오차 1e-6m와 heading 0.001rad는 저장된 정적 지도 pose의 일치 기준이며 실제 주행 추종오차 기준이 아니다. heading은 ±π wrap을 적용한다. 작은 직렬화 오차를 허용하면서 방향이 잘못된 route를 거부하기 위한 값이며 새 주행 결과를 보기 전에 고정한다.

nearest lookup은 도로/차선 identity, 비junction, 차로폭 검사를 계속 수행한다. 반환 위치와 원본의 거리/along/cross/heading 차이는 별도 diagnostic으로 남기며 종방향 sampling 차이만으로 거부하지 않는다. canonical 위치 비교는 높이를 포함하며 의미 있는 횡방향 오류도 거부한다. 중복/역순 주소, 존재하지 않는 s, partial-s/NaN/inf metadata를 거부하고 임의 fallback하지 않는다. 모든 점에 s가 없는 legacy route만 기존 nearest 거리 검사를 유지한다. 기존 신호 경계 8m guard도 유지한다.

구현 범위: `m1_adapter.py`의 정적 검사 호출, `route_map_validation.py`, 독립 unit tests. Localization/Controller/Route projection/lookahead/speed/stop/센서 정의 변경 없음. API: [CARLA 0.9.16 Map](https://carla.readthedocs.io/en/0.9.16/python_api/#carlamap).

## 주행 전 절차와 판정 고정

신규/관련/Windows/WSL 오프라인 회귀가 모두 PASS하고, 설치된 Town02/Town04 OpenDRIVE의 offline `carla.Map`에서도 원본 경로가 PASS한 뒤에만 서버를 시작한다. 이 정적 분석은 서버 API 접속이나 실제 센서 검증이 아니다.

기존 [curve smoke 계획](CURVE_SMOKE_PLAN_2026-09-21.md)의 주행 기준을 그대로 사용한다. road45/lane-4/s380..500 원본61점, 127.577730m, N0/seed2042/20km/h/offset0/20Hz/every-frame/capture. 센서 실제제어, GT fallback0, READY 후invalid0, route완주, sensor/GT endpoint<=1m 및 speed<=0.2m/s 연속1s, collision0, 차로경계여유>=0, 기존감독 |lateral|<=1m, |lateral|>0.25m 유의한 부호반전4회미만, evidence/200MiB/cleanup/restoration/actor0/server정상종료를 요구한다. 정량 지표는 기존 계획과 동일하며 결과에 맞춰 threshold를 변경하지 않는다.

fresh process/port0 → 기존 canonical launcher 최대1회 → 최초 독립 snapshot → 필요시 explicit Town04 load 최대1회 → 독립 async/null/rendered/actor0 → 즉시 기존 preflight → actual run1회 → close/독립post → 이번server종료. 예상 밖 baseline은 repair 없이 BLOCKED. 실패/성공 모두 추가 실행0. commit/push/Notion0.

## 증거

새 감사자료: `results/curve/curve-20260921-canonical-preflight-audit/`. 시작상태/기존20개 curve 원본 SHA/기존94개 실행source SHA/기존미커밋파일 SHA를 `before.json`에 보존했다. 테스트/정적지도 검사/실제 실행 결과는 별도 파일로 누적한다. 기존 첫 FAIL, M2 과거 성공/실패, map 분석 자료는 그대로 유지한다.

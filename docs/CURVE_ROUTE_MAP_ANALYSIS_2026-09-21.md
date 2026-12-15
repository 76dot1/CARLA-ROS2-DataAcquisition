# Town04 road45 / lane-4 정적 역조회 분석 — 구현·재주행 없음

**판정: route geometry itself appears valid; existing Euclidean preflight is overly strict for this curved-route round trip.**

현재 자료에서는 실제 횡방향 경로 이탈이 아니라 역조회가 반환한 진행방향 위치 차이가 주된 원인이다. 일반 곡선의 안전성이나 실제 Controller 추종 성공까지 입증한 것은 아니다. 최초 기록은 `CURVE SMOKE BLOCKED/FAIL at route-map preflight; actual driving NOT_RUN`으로 유지한다. M2 COMPLETE 불변.

## 분석 범위와 증거 수준

원본 `results/curve/curve-20260921-Town04-N0-01/map-mismatch-diagnosis.json`에는61개 역조회 위치/road/lane/s가 있지만 반환yaw는 없었다. 설치된 `D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town04.xodr`를 WSL Python3.10.12/CARLA0.9.16의 **오프라인 `carla.Map('Town04',opendrive)`**로 읽어 yaw를 보충했다. Client/server/world/tick/actor/settings API는 사용하지 않았다. 서버기동·CARLA연결·실제주행0. 회귀테스트도 실행하지 않았다.

OpenDRIVE SHA256: `4dddd1560ab7812b0e89cd4a523d8b6f2b93947eafb496d9eeb83cc772116c85`.
오프라인역조회61개 위치가 기존 실제서버저장 위치와 **최대차이0m**로 일치했다. 새yaw는 당시로그의직접관측이 아니라 같은설치지도/동일역조회위치에서 복원한 값임을 구별한다.

## 1. 기존 route-map gate 구현

`src/autonomy/adapters/m1_adapter.py:75~81`:

1. config.route의 모든 점(이번61점)을 순회한다.
2. 프로젝트좌표 `(x_m,y_m,z_m)`를 CARLA `(x_m,-y_m,z_m)`로 변환한다.
3. `map.get_waypoint(loc,project_to_road=False)` 호출. lane_type은 생략하여 API기본값Driving이다. 저장된s로 정확히주소조회하는 것이 아니다.
4. 반환None, junction, 다른road/lane, 위치거리>0.15m, 차로폭차>0.05m 중 하나라도 있으면 차단한다.
5. 82행에서 별도로 신호정지점8m 이내를 차단한다.

0.15m는 `wp.transform.location.distance(loc)`, 즉 **sqrt(dx²+dy²+dz²)**에 적용된다. 이번61점은모두dz=0이므로 숫자는sqrt(dx²+dy²)와같다. 횡방향성분만의제한이아니다. CARLA의 project_to_road=False는 원래입력좌표를반환하는옵션이아니다. road위에있으면중심선waypoint를반환하고도로밖이면None인조회다.

이 검사는 source상 settings/weather적용뒤,차량spawn전실행된다. 이번원인분석에서 순서를 바꾸지않았다.

## 2. 0.15m의 원래 목적

Git상 이 조건은 `c9ca5d5911b29b2323f18b3c79f614fb42ef0069`(2026-09-14 M1 direct recovery known-good)에이미있으며이후변경되지않았다. 당시검증은Town02 road12/lane-1 약90.0086m,heading변화약0.2458도의거의직선이었다.

`docs/M1_MINIMUM_PLAN.md:16,25`에는 원래 완만한굽은구간도목표로하고 지도중심선/도로차로/방향/폭 확인을요구한다. 따라서 작성자의의도를 "직선전용"이었다고단정하지않는다. 다만 **0.15m 숫자의선정근거나일반곡선왕복조회에대한검증기록은찾지못했다.** 확인되는역할은 저장route와현재map의정합성 sanity check(기본오류검사)이며,검증범위는기존거의직선이다.

## 3. route point 생성 방식

`src/autonomy/adapters/curve_survey.py:11~15,38~55`: generate_waypoints(20)에서시작후 `Waypoint.next(2)`60회,각Waypoint.transform을그대로저장한다. y와yaw부호만프로젝트좌표로변환한다. topology는후보조사자료로저장했지만그끝점을직선보간해route를만들지않았다. 별도좌표interpolation/resampling없음.

61점은 road45/lane-4/s380,382,...,500. `get_waypoint_xodr(45,-4,stored_s)`와위치/yaw를대조하면 **최대차이0m/0도**다. 따라서 경로점자체가 잘못보간된중심선이라는가설은이자료에서지지되지않는다.

프로젝트 Route는이점들을polyline(선분경로)으로연결한다. 별도로 각선분중점과동일s중점의map정확좌표차이를계산했다: 평균0.0023315m/P950.0027336m/최대0.0125479m. 이는점사이근사에대한진단이며 원래61점역조회실패원인이아니다. 최대중점차에는직선→원호경계가포함된다.

## 4~7. 61점 오차 분해

벡터 d=역조회위치−원래route점, θ=**역조회waypoint yaw**(CARLA평면좌표). along=dx cosθ+dy sinθ, cross=−dx sinθ+dy cosθ. cross의양수는CARLA평면의(-sinθ,cosθ)법선방향이며 절댓값으로비교한다. heading차는±180도로wrap한다. P95는0.95×(n−1)위치에서선형보간. 모든통계는절댓값기준이다.

| 지표 | mean | P95 | max |
|---|---:|---:|---:|
| Euclidean m | 0.206231956 | 0.512509017 | 0.512542158 |
| Along-track m | 0.206231831 | 0.512508638 | 0.512541801 |
| Cross-track m | 0.000175959 | 0.000604465 | 0.000650083 |
| Heading difference deg | 0.054593496 | 0.136817932 | 0.136822224 |

최대 횡차는 약0.65mm다. 기존 gate는61점 중34점을 거리조건만으로 실패 처리했다.

## 8. 0.315054m 지점과 실제 최대점

**정정: 0.315054m는 최초 실패점이며 최대값이 아니다.** 원본61점 최대는0.512542m다. 기존자료를 고치지 않고 이 분석에서 구분한다.

| 항목 | 최초 실패(index14) | 최대점(index22) |
|---|---:|---:|
| requested s | 408.0 | 424.0 |
| returned s | 408.291931152 | 424.474915981 |
| dx m | 0.314971924 | 0.509780884 |
| dy m | -0.007202148 | -0.053131104 |
| dz m | 0 | 0 |
| Euclidean m | 0.315054255 | 0.512542158 |
| along m | +0.315054156 | +0.512541801 |
| cross m | +0.000250072 | +0.000604465 |
| route yaw deg | -1.271270633 | -5.880828857 |
| returned yaw deg | -1.355375171 | -6.017651081 |
| heading 차이 deg | -0.084104538 | -0.136822224 |
| road/lane | 45/-4 | 45/-4 |

원본 CARLA float거리0.3150542676과 이번 double재계산0.3150542552의 차이는 약1.24e-8m다. 좌표자체는 완전히일치하며 데이터변경이아니다. 앞선보고의분해는 route쪽접선이므로 cross부호/값이다르지만,이번에는요청대로 **반환waypoint접선**으로통일했다.

## 9. lane identity

61/61에서 expected road45/lane-4 일치, junction0,dz0,폭3.5m. 다른road/lane으로투영된점은없다. 동일identity와위치차를독립확인했다.

## 10. 곡률과의 관계 및 원인 범위

OpenDRIVE road45는 이번s범위에서 s404.310019037828에 직선→arc경계가있다. index0..12의13점은line,index13..60의48점은arc다. arc의실제lane곡률은약0.004659/m다.

| group | n | Euclidean mean/P95/max m | cross mean/max m |
|---|---:|---|---|
| line | 13 | 0.008106 / 0.052115 / 0.052124 | 0.00000353 / 0.00002985 |
| arc | 48 | 0.259891 / 0.512512 / 0.512542 | 0.00022266 / 0.00065008 |

전체점의곡률과거리차 Pearson r≈0.5687. 곡선부분에큰along차가모이지만,arc안곡률이거의일정해도차이는반복변동한다. "곡률이커질수록항상오차가커진다"고결론내리지않는다.

CARLA0.9.16공식 Map.cpp는R-tree(공간검색구조)에근사선분을저장하고,가까운선분상의거리에서GetNext를호출해waypoint를반환한다. GetNext는road의s를증가시키는구현이다. 이것은연속곡선의엄밀한최근접해를보장하는것이아니며,이번같은lane내along차이와부합한다. 이번에는CARLA내부에서선택한R-tree선분을계측하지않았으므로 각점의내부선분선택까지실증했다고하지않는다.

## 11. A/B/C 비교

| 안 | 장점 | 문제/위험 | 판단 |
|---|---|---|---|
| A: 거리0.15→0.5 등 | 변경줄수가적음 | 횡방향잘못된경로도허용가능. 최대0.512542이므로0.5로도실패. 결과에맞춘임계값조정위험 | 비추천 |
| B: Waypoint.next로재생성 | 지도유래좌표사용 | 현재이미그방식. 재생성만으로같은역조회차가남음. 역조회결과로반복snap하면route/start/length변경 | 불필요 |
| C: identity/cross/heading분리 | along sampling차와실제횡이탈구분 | cross만보면같은직선상의큰s오류를놓칠수있음. s/순서/높이/연속성/지도버전도필요 | 추천 |

## 12. 추천 최소 수정안 — 미구현

Route/Controller는유지하고 adapter의 **정적route validity검사만** 대상으로한다.

1. 기존nonjunction/road/lane/width/signal경계검사를유지한다.
2. 이미저장된road/lane/s를이용하는 `get_waypoint_xodr`로같은기하학적주소를대조한다. 이에대한원래route위치/yaw,s순서/연결성/높이를확인하여같은lane상의큰종방향오류도놓치지않는다.
3. get_waypoint역조회에는identity/cross/heading판정과along차별도로그를적용한다. along차를무조건무시하지않는다.
4. lateral/heading구체임계값은이번최대거리차에맞춰올리지않고,검사목적에따른독립계약으로구현전확정한다. 기존0.15m점간검사를유지한다면,역조회의다른s가아닌 **같은stored s의map점**에적용하는후보가있다.
5. wrong lane,yaw반전,횡변위,s/순서변조,높이불일치,실곡선일치를오프라인검증하고M1/M2회귀를확인한다. 이번에는구현/테스트하지않았다.

## 13. 같은 route의 재시험 가능 여부

같은61점을유지한재시험에는기하학적근거가있다. **현재미수정gate로는재시험하면안된다.** 정적검사수정의승인·오프라인회귀·실행전preflight후별도승인1회시험으로진행하는것을제안한다. 이번에는재주행/threshold변경/route재생성/Controller tuning/commit/push/Notion0.

## 저장 위치·참고

- `results/curve/curve-20260921-map-analysis/point-errors.csv`:61점전체dx/dy/dz,거리,along/cross,yaw,identity,곡률.
- 같은위치 `summary.json`, `group-summary.json`, `point-errors.json`, `analyze_offline.py`, `analysis.log`, `error-components.svg`.
- 기존source/config/tests/scripts와원본survey/run파일의before/after해시를같은위치에기록한다. 과거결과status/데이터는덮어쓰지않는다.
- [CARLA0.9.16 Map.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/road/Map.cpp#L153): GetClosestWaypointOnRoad/GetWaypoint,595행이후GetNext,952행이후CreateRtree.
- [CARLA0.9.16 Python API](https://carla.readthedocs.io/en/0.9.16/python_api/#carlamap): Map/Waypoint/Location.

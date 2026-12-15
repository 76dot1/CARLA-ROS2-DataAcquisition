# 자유 횡위치·부분 표면 갱신 — 오프라인 2026-10-01

## 결론 B

시간 정보를 사용해 일부 gap 오류와 centered 가정의 탈락은 줄였지만 **중심·폭·방향의 모호성이 크게 남는다**. 새 실제 상태 출력까지 구현·평가했다. 검토 문서만 작성한 결과가 아니다. 모든 출력 `control_valid=False`, velocity=None, width_identified=False, identity_confirmed=False. 기존 temporal-surface-01 수집 COMPLETE/분석B, rear150/200 및 이전 결과는 불변이다. Actual/모델추론/설치/센서변경/live/commit/push/Notion 모두0. staged0.

입력은 `results/m3/m3urban-20261001-temporal-surface-01` 정상200시각/400영상/단일20초 움직임이다. 서로 독립200실험이 아니다. 저장 전체 적격후보·원point·same-frame sensor ego pose와 표면 fit를 재사용했다. RF-DETR402회·surface 최적화·pose격자는 다시 실행하지 않았다. GT는 새200시각 출력과 cost 파일을 닫은 뒤 평가에서만 접근했다. 원 ticks 파일의 evaluator 필드는 추정기로 전달하지 않았다.

## 상태와 관측식

내부 기준은 world x/y-left의 **후면중심 r=(x,y)**. actor origin이나 차체중심이 아니다. 상태는 수치 후면중심 대안, heading, width 대안, route s/lateral, last_rear_time/last_side_time/state_time을 가진다. 속도는 미식별(None); 작은 운동모델은 위치의 마지막값 유지와 최대2m/s 이동가능 반경이다. side 부분 갱신 때도 plane-parallel 위치는 과거 정보에만 의존한다. rear 없는 좌표 출력은 기존과 같은 .30s까지만 허용하며 live .25s 정책은 불변이다.

u=(cosθ,sinθ), v=(-sinθ,cosθ):

- rear plane: **u·r=a**
- visible side plane: **v·r+sign·w/2=b**
- rear+side의 Jacobian은 2×3, rank2. `δr=−sign·v·δw/2`가 같은 두 면을 설명한다. 이 미식별 관계를 공분산 축소로 숨기지 않았다.
- 측면은 중심 횡위치 그 자체가 아니다. 회전 중 u/v는 route 축과 다르므로 측면 갱신도 path gap에 영향을 줄 수 있다.

차폭 상한2.2m, 길이4–5.5m, .15m 평면오차 가정은 유지한다. 폭 하한은 채택 rear점의 실제 폭 span/측면 offset과 기존 오차 가정으로 얻는다. actual GT 차량 크기로 좁히지 않는다. 폭 구간 끝/중간3개(후면만이면 중심 위치 끝/중간까지 최대9개)를 출력용 수치 대안으로 전개한다. road 차로 반폭2m+기존 오차.15m에 대해 길이4/5.5m의 차체 표본을 검사한다. ±.25를 .4로 넓히는 방식을 쓰지 않았다. 이는 연속 swept-body 증명이나 가능한 자세 전체 탐색이 아니다. 미검사 폭/자세를 불가능으로 배제하지 않는다.

대표값은 남은 수치 대안의 가운데 항목이며 **실측 차폭/후면중심 확정값이 아니다**. 경계에서 일부 대안이 탈락하면 대표가 비대칭일 수 있다. 형태의 시간불변성까지 식별한 모델도 아니다: 매 rear에서 폭 대안을 다시 구성하고, side-only에서는 이전 폭 대안을 유지한다. 이 제한은 현재 B 판정의 일부다.

## 실제 surface 재검증과 대응

`src/autonomy/m3_urban_lateral.py`의 observations/initial_family/LateralTrack:

- raw sensor origin·azimuth/altitude/depth를 기존 rebuild로 다시 변환한다. 같은 source/point ID를 검증하고, 기존 저장 fit의 plane·잔차·가시성·면별 support를 사용한다.
- optimizer 미완료, support<6, 가까운 미설명점, 원점 반대편 비가시면, .15m 초과 잔차/가시성 실패를 유지한다. 한 면당6점으로 바꾸지 않는다.
- `SIDE_ROUTE_WIDTH_ASSUMPTION_CONFLICT`는 더 이상 route중심 고정으로 판정하지 않는다. 대신 자유 중심/폭 대안의 실제 support 폭·유한 면·도로 차체 조건을 검사한다. 원래 reason도 surface-inputs에 남긴다.
- 동일 sensor/source의 동일 point집합만 중복 계산을 피한다. 다른 센서 support는 합산하지 않는다.
- 각 후보의 local fit들을 보존하고 면 식별 수 우선/같으면 기존 residual score로 임시 대표를 고른다. 대안 gap 범위를 별도로 남기며, 최저 점수 해를 유일해로 부르지 않는다.
- 양 센서는 heading20° 이내, 공통 world anchor에서 동일 면 offset 차이≤.30m(2×.15), 차체 크기로 설명 가능한 표면 patch일 때만 잠정 대응한다. gap 유사성만으로 합치지 않는다. translation invariant 비교다.
- 공유 ego/model 오차 때문에 역분산 평균/독립 공분산 축소를 하지 않는다. 한 주요 관측을 갱신에 쓰고 다른 센서는 일치 확인을 한다. rear-only와 side-only가 일치하면 공통 방향으로 면을 연결할 수 있다.
- 과거 family와 .6m+2m/s×dt, heading20° gate를 사용한다. side 갱신은 법선 성분만 바꾸고, rear 시각은 보존한다. 상충 후보가 남으면 AMBIGUOUS. local bbox 번호는 추적 ID가 아니다. track_id1–4는 정보 단절 후 재초기화된 **잠정 구간 번호**다.

이 정보만으로 동일 actor 정체성/영속 폭이 증명되지는 않는다. 같은 방향 local 대안 사이 heading/폭 차이가 여전히 남고, 대표 선택이 오차를 만들 수 있다.

## 한 번의 고정 replay 결과

정책/source manifest를 먼저 저장하고 전체200시각을 한 번 처리했다. 이후 GT 오차를 보고 기준·폭·시간한계를 튜닝하지 않았다. 추가 계산은 저장 선택면의 centered 대조와 평가뿐이다.

|새 상태|시각 수|숫자 출력|gap MAE /max abs m|rear-center lateral MAE /max abs m|heading MAE /max abs °|
|---|---:|---:|---|---|---|
|REAR_UPDATE|165|165|.104034 / .317219|.083074 / .515493|2.917106 /11.756019|
|SIDE_PARTIAL|23|23|.088898 / .151168|.064337 / .205543|2.185395 /8.891972|
|PREDICTED|11|11|.089443 / .223088|.053365 / .205543|1.952905 /4.978004|
|AMBIGUOUS|1|0|미출력|미출력|미출력|
|LOST|0|0|—|—|—|

숫자199/200을 rear측정199나 제어유효199로 세지 않는다. rear165는 새 자유상태의 현재 면에 의한 갱신 수이며 기존150/200을 덮어쓰지 않는다. centered로 탈락했던 fit의 재검토와 source선택 차이가 포함되므로 15증가 전체를 tracking 효과라고 부르지 않는다. 모든200시각에서 폭/identity 미식별을 유지한다.

두 센서가 잠정 일치한62시각; frame1493은 front/left 후보0의 면 기하 상충으로 AMBIGUOUS·출력없음. 새로운 실제 물체2개가 있다고 단정하지 않는다. 3시각 연속 rear미갱신 최대(frame1639/1641/1643, timestamp span.20s/명목.30s)가 있었고 side/예측으로 구분했다. track 재초기화4구간이며 재획득 신뢰성 검증은 아니다.

## 지정 사례와 기준점 차이

이전 최대 .381m는 **actor origin lateral**이었다. 이번 동일 200시각 GT rear-center lateral 범위는 **−.334172~+.351731m**이며 actor origin 범위 −.000018~+.380774m와 다르다. 기록된 pitch/yaw/roll과 local bbox로 rear-center를 만든 뒤 같은 route 투영으로 비교했다. bbox reference이지 mesh 최단거리 정답은 아니다.

|구간/사례|새 결과|핵심 근거/한계|
|---|---|---|
|0–3.90s|rear35/side5, MAE .065769m|front rear와left side를 공통 좌표에서 비교. 모든 시각을 rear로 채우지 않음|
|front 마지막 rear 이후8.2–19.9s|rear89/side18/pred11|left 관측과 이전 정보 이용; 영속 identity 확정 아님|
|11.9–12.4s 기존 양쪽 결측6시각|rear2/side3/pred1, MAE .136884m|centered 탈락면 재검토로 rear 일부 회복, 나머지 부분/예측 그대로|
|frame1757|gap14.249684 vsref14.087205 →+.162479m|기존+.354364보다 작지만 rear lateral .608036 vs .350894 →+.257142m|
|19.3–19.9s 기존 결측7시각|rear2/side2/pred3, MAE .061856m|.70s 예측연장 아님. 새 rear 시점 사이에만 제한적 부분/예측|

frame1757 동일 면을 설명하는 폭.776220 /1.488110 /2.2m의 후면 lateral은 .962964 /.608036 /.253054m다. gap 표본14.222801–14.290729m가 모두 실제 reference14.087205보다 높다. 좁아 보이는 gap family조차 보장구간이 아님을 보여준다. 다른 local fit까지 포함한 대안 범위14.187665–14.498446m도 정답 포함을 보장하지 않는다.

frame1513은 오히려 악화: 이전 gap오차+.054325m → 새+.185796m; rear lateral 실제−.037857 vs 추정+.477637m, 오차+.515493m, 방향오차−11.756°. actor-origin lateral+.195672m와 비교해 오류를 작게 보이지 않는다. frame1731 새rear gap+.317219m는 이전 미출력으로, 미출력 회복을 정확도 개선이라고 일괄 표현할 수 없다.

수치 width family 폭 평균1.118860m/max1.888153m. 차폭과 중심의 미식별성이 크게 남는다. 작은 gap 오차만으로 평면 위치/형상이 식별됐다고 부르지 않는다.

## 기존/동일면 대조

- 기존 front우선/없으면left 실측 baseline와 새 출력이 모두 있는149시각: 기존MAE .113975/max.354364 → 새MAE .098780/max.253353m. **선택/대응 차이도 포함**된다.
- 동일 새 선택 표면에서 route중심 제약만 다시 적용한 작은 대조: rear165 중 centered로 계산가능105, 나머지60은 centered 조건 불성립. 공통105에서 centered MAE **.087913** /max.270571 → free **.087777** /max.253353m. 전체 큰 개선 주장은 근거가 없다.
- 주관측 방향 변경9회. gap 변화의 절대최대.151317m; 같은 시각 실제 reference 변화 제거 후 오차변화 절대최대.070151m. transition-evaluation에 모두 기록. 카메라 간 물체 identity handoff가 증명된 것은 아니다.

## 비용·검사

원point 재구성/저장면 재검증 .158859s, 새 상태/대안 도로 투영14.439978s(200시각 평균72.200ms, 최대280.336ms), 파일쓰기 .300802s, 전체 replay14.996633s. 이는 저장 detector/fit 이후 비용이다. 기존 surface fitting 합16.494120s/max258.980ms, 1638초기화 중85미완료, 기존 Nano 비용은 별도 의존성으로 남는다. CARLA 동시부하 real-time/freshness 검증은 아니다.

WSL 신규7+기존SurfaceTrack4 =11 PASS. 독립 직선 식/rank, side parallel 미식별/재등장, width-center 다중조합, 가까운 별도면/센서상충, 원점이동/90°부호, source순서, 미래변경 prefix불변, rear timestamp보존, centered 탈락의 raw재검증/near미설명점거부, 실제JSON/GT없는 입력을 확인했다. 전체suite/재추론/actual0. 기존 코드·raw·표면/track baseline은 변경하지 않았다.

## 다음 결정

**B**. Live 연결을 막는 것은 숫자 출력 빈도만이 아니다: 차폭–rear-center gauge(같은 면을 설명하는 다중조합), 잘못된 local heading 해, 부분관측 중 이동/identity 미식별과 계산지연이다. 예측시간이나 lateral 범위를 늘려 해결하지 않는다.

다음 필요한 정보 하나는 **센서에서 관측한 rear의 좌우 끝점/전체 폭 근거**다. 같은 측면 offset에 대해 center와width를 분리하려면 한 개의 독립적인 폭/반대쪽 경계 제약이 필요하다. 단순 detector bbox 폭은 가림·원근·부분bbox 때문에 곧바로 실측 폭이 아니다. 이번에는 해당 기능을 구현하거나 새 actual을 승인받은 것으로 처리하지 않는다.

코드: `src/autonomy/m3_urban_lateral.py`, `scripts/replay_m3_urban_lateral.py`, `scripts/evaluate_m3_urban_lateral.py`, `scripts/compare_m3_lateral_constraint.py`, `tests/test_m3_urban_lateral.py`.
새 결과: `results/m3/urban-lateral-20261001/{policy.json,surface-inputs.jsonl,observations.jsonl,evaluation.json,summary.json,constraint-comparison.json,constraint-summary.json,transition-evaluation.json,cost.json}`. Checks/source manifest와11검사 log는 `results/m3/urban-lateral-20261001-checks/`.

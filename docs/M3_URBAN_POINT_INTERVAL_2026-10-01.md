# 도시주행 점군 선별·조건부 간격구간 — 2026-10-01

**결론 B: 계산은 가능하지만 제어에 너무 불확실.** 실제 계산/replay 완료. 추가 CARLA actual0, 모델추론0, 센서변경0, live FOLLOW 연결0, commit/push/Notion0. 기존 split-static-01 FAIL, split-static-02 수집완료 및 서버 exit−1073741510(exit0 미충족)을 그대로 보존한다.

## 입력·기존 분기

저장 analysis/samples.jsonl에는 detector 전체출력과 각 적격 bbox의 raw point ID/값/ego좌표가 있다. eligible index 집합과 support 계산 후보 집합의 동일성을 검사했다. GT-best만 남은 자료가 아니다. 정상20 images=5배치×2시각×2방향, 동일-frame scene10개/독립배치5개. Startup10개는 plan.json에 제외목록으로 기록했다. 188개 vehicle/confidence≥.10 후보를 전부 처리했다. raw.05/class mapping/support6 불변.

각 방향 raw Radar packet/frame/time과 저장 point를 자기 센서 extrinsic으로 재구성하여 비교했다. front/left support 합산0. 센서 기반 ego pose만 사용하고 모든후보 계산과 sensor-only 선택 이후 GT평가를 추가했다. 현재시각으로 timestamp를 갱신하지 않았다.

기존 surface()는 모든 bbox점에 unique_projection을 호출하며 한 점이라도 corridor 밖이면 후보 전체를 즉시 거부한다. 전역 최근접 거리>2m, endpoint clipping, 떨어진 branch의 근접 tie를 각각 검사한다. 그 뒤 support6/positive progress/5.5m extent를 확인한다. 기존 baseline188개: SURFACE_NOT_REAR8 / SUPPORT_BELOW_6 156 / OUTSIDE_ROUTE_CORRIDOR24. 저장 dict와 완전일치 assert PASS. 원본 INVALID는 수정하지 않았다. replay에는 최초실패 이후 점까지 projection s/lateral/distance/segment/unclipped_u/reason과 원ID/world좌표를 남겼다.

## 선택한 한 가지 구현과 가정

도시 분석 전용 m3_urban_points.py: **경로를 따라 놓인 차체 외곽 가설(point-envelope)**. config/m3_urban_point_selection.json의 기준은 GT오차 replay 전에 고정했다.

- 물리차체 길이4.0–5.5m, 폭≤2.2m의 제한된 sedan prior.
- 중심의 경로 이탈≤.25m, heading은 해당 route tangent±10°.
- point+sensor-pose 평면오차≤.15m라는 미보정 가정. 검증된 센서 정확도 아님.
- center cell≤.25m, 각 cell은 한 route segment 안. corridor half-width2m/support6 유지.
- cell 위치/heading 가능성을 포함하도록 rectangle을 팽창시킨 바깥 근사로 호환점 집합을 만든다. 측면점을 rear가 아니라는 이유로 버리지 않는다.
- 최대support 하나 대신 서로 포함되지 않는 maximal 집합 모두를 보존. 여러 support6 집합이면 MULTIPLE_BODY_HYPOTHESES. 작은 가까운 잔여점이면 UNRESOLVED_NEARER_SUPPORT. 먼 소수점도 별도가설/제거이유/원ID 보존.
- bbox 후보 선택은 가장가까운 유효구간이 다른구간과 엄격히 분리될 때만 허용. overlapping intervals/해결되지 않은 후보/다른bbox의 가까운 support5를 무시하고 먼 후보를 고르지 않는다. GT IoU나 최대support/추가confidence 순위 없음.

바깥 rectangle 호환은 **정확한 한 차체 pose가 모든점을 설명한다는 충분조건이 아니다**. 평면 필요조건만 검사하고 z는 finite만 검사한다. 위치·회전 상관을 풀지 않아 가능성을 과대포함한다. 동일 actor 반사 증명도 아니다. corridor 밖점 제거는 현재경로 support 제외이며 주변장애물 없음 판정이 아니다. 잘못된 branch/endpoint는 filter로 숨기지 않고 거부한다.

## 거리 정의·구간 계산

surface clearance=P10(반사점 path s−sensor ego 앞범퍼중심 path s). rear gap/차체 최단거리와 다르다. interval 대상은 **앞차 뒷범퍼중심의 경로 투영 s−ego 앞범퍼중심의 경로 투영 s**다. 차체전체 점유span이나 최단차체거리로 주장하지 않는다. gap_m=None, velocity=UNOBSERVABLE/None, follow_ready=False.

기존5.5m를 곡선 arc-length 상한으로 쓰지 않았다. 이번5.5는 물리길이 상한이다. 각center cell·길이·heading·offset·오차가 허용하는 rear-center 위치를 disk로 바깥감싼다. p의 route거리가 d이고 q가 p의 반경r 안이면 q의 최근접 route점은 p에서 d+2r 이내라는 삼각부등식으로 route 선분-원 교차를 계산한다. 곡률 cosine 나눗셈이나 전방X 이름변경이 아니다. 여러 route branch/endpoint 가능성이 남으면 거부한다.

모든 가능한 cell의 rear 구간은 합집합외곽으로 남기고 ego front오차도 구간으로 뺀다. 대안가설을 교집합해 좁히지 않는다. 분석용 유용성 기준은 폭≤5.5m(최대차체길이 하나)로 사전고정했다. production/safety threshold가 아니며 GT결과에 맞춰 좁히지 않았다.

## 전체 결과

- Sensor-only 확정선택0/20: AMBIGUOUS10, INVALID10. valid absence로 표현하지 않는다.
- 188후보 중 support부족171, 계산구간17은 모두 INTERVAL_TOO_WIDE. 유효구간0.
- corridor-only 진단: SURFACE_NOT_REAR15 / SUPPORT_BELOW_6 171 / MIXED_SUPPORT_EXTENT2. corridor통과를 단일차체증명으로 부르지 않는다.
- 제거기록41회는 모두 OUTSIDE_ROUTE_CORRIDOR. 중복bbox의 동일point가 포함돼 고유물리점41개라는 뜻이 아니다. **이번 실제자료에서 새차체검사가 corridor 내부점을 추가제거한 사례는 없다.** 안쪽 먼배경·작은가까운점군의 위험경계는 합성검증만 했다.
- 외곽구간17/17이 근사참조 포함, lower>reference0. 그러나 폭7.623527–12.536564m, 하한보수성3.239677–8.152713m. 무효구간의 포함률이지 selector 성공률이 아니다.
- difficult8790의 낮은IoU bbox index8/41(.168/.149)도 support9/8로 남고 [11.847,24.384]m를 만든다. 부분bbox 대안문제 미해결. 확정선택0이므로 실제 false-near/먼배경 선택0이나 올바른선택 성공도0.
- 직선/진출도 더넓어졌다: straight6017 기존[5.887,7.304]→새[2.293,11.577]m. 공용직선코드는 불변이며 새처리가 더좋다고 주장하지 않는다.

아래 support/interval은 **GT-best 사후진단 열**이다. sensor-only selection은 별도이며 전부 미확정. 모든188후보의 상세표는 all-candidates.csv, 원점·가설은 replay.jsonl이다.

|setup/frame/direction|sensor-only selection|GT-best diagnostic only|support raw→adopted|baseline|new reason|interval m|reference / contains|
|---|---|---|---|---|---|---|---|
|straight/6017/front|AMBIGUOUS:None|13|53→53|SURFACE_NOT_REAR|INTERVAL_TOO_WIDE|[2.293, 11.577]|7.300 / True|
|straight/6037/front|AMBIGUOUS:None|14|45→45|SURFACE_NOT_REAR|INTERVAL_TOO_WIDE|[0.626, 11.577]|7.300 / True|
|straight/6017/left|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.300 / None|
|straight/6037/left|INVALID:None|15|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.300 / None|
|entry/6927/front|INVALID:None|0|4→0|OUTSIDE_ROUTE_CORRIDOR|SUPPORT_BELOW_6|-|11.387 / None|
|entry/6947/front|INVALID:None|0|4→0|OUTSIDE_ROUTE_CORRIDOR|SUPPORT_BELOW_6|-|11.387 / None|
|entry/6927/left|AMBIGUOUS:None|0|26→24|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[5.862, 15.934]|11.387 / True|
|entry/6947/left|AMBIGUOUS:None|0|20→19|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[5.199, 15.934]|11.387 / True|
|middle/7855/front|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.382 / None|
|middle/7875/front|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.382 / None|
|middle/7855/left|AMBIGUOUS:None|0|66→61|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[0.795, 11.945]|7.382 / True|
|middle/7875/left|AMBIGUOUS:None|0|70→68|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[1.256, 11.945]|7.382 / True|
|difficult/8790/front|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|20.000 / None|
|difficult/8810/front|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|20.000 / None|
|difficult/8790/left|AMBIGUOUS:None|0|41→39|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[15.214, 24.217]|20.000 / True|
|difficult/8810/left|AMBIGUOUS:None|11|48→47|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[16.76, 24.384]|20.000 / True|
|exit/9704/front|AMBIGUOUS:None|0|53→53|SURFACE_NOT_REAR|INTERVAL_TOO_WIDE|[2.293, 11.577]|7.300 / True|
|exit/9724/front|AMBIGUOUS:None|21|45→45|SURFACE_NOT_REAR|INTERVAL_TOO_WIDE|[0.626, 11.577]|7.300 / True|
|exit/9704/left|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.300 / None|
|exit/9724/left|INVALID:None|17|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.300 / None|

## 평가와 검증 범위

참조는 명목gap 대신 저장된 각frame ego/lead yaw·position·평가bbox location/extent로 앞/뒷범퍼중심을 만들고 같은 route projection으로 계산했다. straight7.300002 / entry11.386998 / middle7.382165 / difficult19.999985 / exit7.300001m. pitch/roll 미저장으로 exact6DoF 오차는 미정량. Radar hit actor나 정확한mesh 반사면 정답도 없다. 따라서17개포함이 일반적 안전bound 증명이 아니다.

기존 WSL Ubuntu-22.04 /home/taeho/.venvs/m3-perception-rfdetr/bin/python에서 최종 **29/29 PASS**(신규15+기존측정14),exit0. 최초신규12검사와 중복합산하지 않는다. corridor밖배경/안쪽먼배경/작은가까운+큰먼점군/두차체/side-only/support5·6/identity·frame·좌표·branch/길이로설명불가/독립L자s=30+y/해석적원교차/후보중첩/가까운별도support5/누락속도/실제exclusive JSON writer·재로딩/default불변을 검사했다. 합성입력은 역산기와별개 직교좌표로 작성했다. 실제인지성능 PASS가 아니다.

첫 replay 실행은 Python경로 /home/tae 오타로 실행전exit1. /home/taeho 기존환경으로 바로잡았으며 renderer/data 실패아님. 최종replay exit0. 문서생성 첫 시도도 Windows 기본문자셋의 TABLE 읽기오류로 쓰기전 중단되어 UTF-8 명시로 수정했다. 실제결과/모델재추론과 무관하다. 원본실행manifest13파일 불변확인. 전체suite/영상재추론/새sweep/대용량재해시 없음.

## 결정과 다음 한 작업

**B**: rear 위치를 제한할 차체자세·표면 정보부족과 외곽근사 보수성이 겹쳐 제어에는 너무넓다. 다음은 저장자료에서 정확한 차체가능pose 제약으로 외곽근사 보수성과 실제관측부족을 분리하는 한 작업으로 좁힌다. 근거없이 heading/오차/차체prior를 줄이지 않는다. 이동actual/tracker/속도추정/Controller/live FOLLOW 준비완료가 아니다.

static-bindings.json의467→actor33,461→actor44는 해당세션값이며 새세션 재대응필요. RGB신호/live binding PASS로 승격하지 않는다. 기존서버exit0 미충족은 별도보존하고 이번분석을 위한 새서버0.

산출물: config/m3_urban_point_selection.json, src/autonomy/m3_urban_points.py, scripts/replay_m3_urban_points.py, tests/test_m3_urban_points.py. 최종 results/m3/urban-point-replay-final-20261001/의 plan/replay/summary/TABLE/all-candidates/receipt. 중간 replay와 WSL tests.log는 results/m3/urban-point-replay-20261001/에 보존. 원본수집디렉터리에는 쓰지 않았다.

# road15 RED + moving lead — 최소 오프라인 준비 / 2026-09-30

기준 `471bf103610304c0f7cc41d445372a1e00e27396`. 기존 GREEN 통합 LIMITED ACTUAL PASS와 과거 FAIL 유지. 새 서버/Client/RPC/actor/tick/추론0, commit/push/Notion0.

**GEOMETRY: FEASIBLE** (등록 차체·경로·제동 가정 범위). **TIMING: FEASIBLE_WITH_ASSUMPTIONS**. **OFFLINE CONNECTION: VERIFIED**. **ACTUAL: NOT_RUN**. 준비 완료는 actual 성공/보장 또는 실행 승인이라는 뜻이 아니다.

## 선택한 단일 시나리오

정지 ego와 기존 초기8m gap/lead pose에서 자연 비GREEN→fresh distinct GREEN2를 관측하고 lead1m/s 출발. 관측된 다음 fresh RED에서 ego 정상 제어를 해제하고 lead0.2m/s로 전환, 그 후16s 이동하고 brake1로 종료한다. ego 요청상한2m/s, Behavior/Controller/Localization/P10/median/support6/HSV/freshness.25/센서/lifecycle/pacer/renderer는 그대로다. 모든 준비 hold는 STARTUP이며 정상 RED 정지에 합산하지 않는다. Lead 정지 후 양 차량의 기존≤.2m/s≥1s 확인까지 관측하며 최대120s.

GREEN2부터 다음RED까지12.5~13.25s 범위 밖이면 scenario assumptions FAIL/안전중단. 이 값은 자연GREEN10s+YELLOW3s와 센서 경계 지연에 근거한 **새 scenario 시간창**이며 freshness를 바꾼 것이 아니다. GT색/미래전환시각은 ego 입력에 사용하지 않는다. 현재 sample이 fresh RGB RED인 뒤에만 ego 출발한다. 녹색동안 lead의 선통과는 evaluator에서 따로 확인하고, 선을 아직 넘지 않았는데 RED가 되면 PASS하지 않는다.

## 좌표·차체·도로 근거

설치 Town02.xodr SHA256 `953c05f17def231239ffcadba3307628a82d0d335b67b4e29c3098f7aed1dd7d`와 local carla.Map만 사용. stop s11.7158635, road15/+1 진행은 감소s, junction242 경계s0. 진행축 기준 선이전 front 음수/선이후 양수, ego distance d는 선이전 양수. 경로 누적거리 q는 ego초기중심0에서 진행방향 증가한다. s, q, 범퍼 위치는 혼용하지 않는다.

차체는 성공run의 실제8개 corner(길이4.892382m, 폭1.836713m)를 사용했다. Lead 초기중심s20.823481, 앞범퍼 선전6.670862m/뒷범퍼 선전11.563255m. Lead 고정yaw90.077835°와 차선변화를 반영해0.05m 이동마다 전체8corner의 road15/lane1/nonjunction와 lane 여유 검사. 최대계획 이동16.45m=13.25×1+16×.2, 추가제동예산.25m를 더한16.70m에서도 전체차체 road15 유지(도로끝까지 최소 약1.683m). 검사범위의 횡방향 최소여유1.054m. 등록 허용범위 rear≥−11.8m/front≤10.5m, 차체corner road s/lane margin≥.25m. 중심만 검사하지 않는다.

실제 성공lead 요청1m/s의 마지막 이동속도.954044m/s, 제동후추가이동.022049m를 참고했다. 이번.2m/s 제동을 실제검증한 것은 아니며 .25m는 보수적 **계획 예산**이다. runtime은 움직이는차의 front+.25≤10.5를 감독하고 초과시안전중단한다. 빠른 실제속도/지연으로 예산을 넘으면 계획실패이며 감독을 완화하지 않는다.

Ego config/m3_combined_road15_route.json은 byte변경0. 누적길이19.0664m, 종점중심은 선전2.9367m. 인지 route만 기존 prefix전부+road15/+1 canonical s1까지 확장한다. 이 확장은 ego tracking/endpoint/실제주행허용을 넓히지 않는다. Whole-dict prefix, road/lane/section/nonjunction/order/connectivity, 기존 전체route gate를 runtime loader 뒤에 검사. Local 검사는 등록된 stop1개를 사용했고 다른 신호의 전부열거는 이후 fresh runtime에서 기존 gate가 담당한다.

## 상대 시간표 — 계획값, 실제 주행 결과 아님

t=lead 출발(GREEN2)0, 다음RED r≈t13. ego front는 선전 음수, cap열은 lead/signal/endpoint/최종(m/s). 표의 위치는 요청속도 명목 lead와 **기존 신호단독 실제 ego 궤적을 대입한 비교**다. 예측용 GT로 runtime 제어를 보정하지 않는다.

| 단계 | 상대 시각/trigger | ego front | lead front / rear | gap | lead front→road 끝 | cap / 실제 제어 구분 |
|---|---|---:|---:|---:|---:|---|
| lead 출발 | t0, 비GREEN→fresh GREEN2 | −19.563 | −6.671 / −11.563 | 8.000 | 18.387 | 준비 hold0; 정상cap평가 미사용 |
| lead 선통과 | t≈6.671 (실제.954라면≈6.99) | −19.563 | 0 / −4.892 | 14.671 | 11.716 | ego 준비hold0 |
| ego 출발·lead 저속전환 | fresh RED, r0 (t≈13) | −19.563 | 6.329 / 1.437 | 21.000 | 5.387 | 2 / 2 / 2 / 2 |
| RED 독립감속 개입 | r≈9.80 | −2.955 | 8.289 / 3.397 | 6.352 | 3.427 | 2 / 1.955 / 2 / 1.955 |
| ego 연속정지hold 완료 | r≈11.85 | −1.998 | 8.699 / 3.807 | 5.804 | 3.017 | 1.870 / 0 / 1.937 / 0 |
| lead 이동 종료·제동 | r16 | −1.998 | 9.529 / 4.637 | 6.634 | 2.187 | 2 / 0 / 1.937 / 0 |
| 양차 종료hold | r≥17, 실제 정지 확인 | 약−1.998 | 제동coast별도측정 | 별도측정 | 별도측정 | 정상RED정지 유지; exact0요구추가없음 |

Ego 정지의 첫≤.2 crossing 약r10.15는 일시 crossing이며 연속1s hold 완료r11.85와 구분한다. Nominal에서는 앞차가 움직이고 ego>.2인 독립감속 표본19개=.95s, 정지hold완료 후lead이동여유4.15s다. 기존관측RED창32.25s라면 r17 종료까지15.25s 여유지만 다음 세션 같은창을 보장하지 않는다. RED가 먼저 끝나면 UNKNOWN/green brake로 성공을 대신하지 않고 종료한다.

## 소수 후보와 불확실성

Slow .1/.2/.3m/s만 비교. .1은 공간은넓지만 앞차제한이 더오래개입하고 저장궤적과목표속도가달라진다. .3은 preRED13.25s+16s+제동.25의 총이동18.30m로 승인body범위초과. .2를 선택했다.

명목.2에서는 기존 신호단독 궤적에 실제 SignalControl/Behavior/Controller를 적용한 target차이0이다. 궤적을1/2초 늦춘 가정에도 hold완료12.85/13.85s로 lead종료16s전이다. 그러나 실제lead .954m/s를 적용하면 목표속도차이최대.118726m/s, 더보수적인 fast12.5s×.95/slow.15/ego2s지연 조합에서는.596726m/s이다. 후자의 고정궤적상독립감속은r12.55부터.30s만 남는다. **이 경우 원래ego궤적이그대로나온다고볼수없다.** 명목실현가능성과모델오차여유를분리하며 general real-time/동역학보장없음.

추가 단순 선형plant 식별 시도는 brake 계수 부호가 비물리적이고 residual RMSE1.514m/s²라 채택하지 않았다(plant-fit.json). 새모델/필터/튜닝으로 확대하지 않음. 최종TIMING은조건부로만평가하며 actual에서 lead실제진행/감속/시야/지연을측정해야한다.

## 시야·관측 실패

기존카메라기하와차체로340개저장궤적표본을확인: lead/lamp ROI340/340, leadcorner최대방위각8.731°, lamp8corner ray의lead cuboid가림0. 이는정적직선·차체상자근사이며 실제RGB빛/픽셀가림·Radar반사6점·detector검출성능보장이아니다. 새 inference 없음.

RED 전용 require_observed_lead는 source/freshness/coverage검사에 더해 exists/on_route를필수로요구한다. 기존selector의valid absence를고치지않고, 이한대존재시험에서는가림/경로이탈/support부족/후보소실을 RED_EXPERIMENT_LEAD_UNOBSERVED로구분한다. GREEN 출발후 missing/stale/UNKNOWN은중단·finally안전제동·FAIL보존. GT대입/lead비활성/CRUISE대체없음. critical상실의안전정지는정상RED성과에합산하지않는다.

## 구현·오프라인 경계

신규파일만 추가: config/m3_combined_red_scenario.json, config/m3_combined_red_perception_route.json, src/autonomy/m3_combined_red.py, src/autonomy/adapters/m3_combined_red_adapter.py, scripts/run_m3_combined_red.py, scripts/prepare_m3_combined_red.py, tests/test_m3_combined_red.py. 기존 GREEN runner/adapter/설정과공용Behavior/Controller/selector변경0.

RED subclass는전체차체감독/소유lead phase순서/정적인지route만연결한다. 기존ego선.25/gap.5/collision/예상밖actor/기본road15lane1검사는유지한다. GREEN기본lead 선전감독은기존파일그대로이며 RED에서만 승인corridor로대체했다. Existing B2B/Natural lifecycle와상속apply_control유지.

신규10 + 관련회귀 총75개 고유test PASS(exit0, Windows로컬). 실제execute startup/normal·상속명령변환·JSONL/result·최하위명령예외/FAIL·cleanup, phase2GREEN/12.5~13.25/16초종료, 부재/stale/support, 인지route분리, JSONroundtrip/fullgate/잘못된identity/order거부, 전체body경계를검증했다. scripted sensor/actor이지 실제인지성능검증아님. LocalMapTests는설치carla와Town02.xodr, bodytest/분석은로컬원본evidence가필요함; 그외핵심은CARLA서버없이실행. 전체suite/WSL/actual없음.

최초실패는테스트대역에서다른클래스의super()포함메서드를붙인TypeError, 이후메모리Enum/tuple과JSON재로드dict직접비교assertion이었다. 테스트대역/비교만정정했고원로그유지. 처음numpy가없는것을확인후설치하지않고표준Python으로참고분석했으며비물리적fit는불채택.

## 다음 actual 전 조건과 재개 위치

별도승인후에만 새runID/freshserver/process-port0/정적target·전체gate·natural timing·실제차체·budget 확인. 실제RGB앞차/Lamp/support유지와제동은NOT_VERIFIED. Source manifest고정, 이전run덮어쓰기금지. 후보는현재준비범위내동작만하므로조건부족이면FAIL/BLOCKED보존, 자동속도/감독변경·교차로확장·재시도금지.

Offline 재현: `PYTHONPATH=src;tests`로 `python -B -m unittest test_m3_combined_red test_m3_combined_runner test_m3_combined test_m3_signal_control test_m3_signal_natural test_m3_sensor_lead`; local-map/config/기록계산은 `python -B scripts/prepare_m3_combined_red.py`(새RED후보만재생성,기존GREEN불변). 실제runner위치는scripts/run_m3_combined_red.py이며기존WSL perception/weights필요. 이번에는실행하지않았다.

근거: results/m3/combined-red-offline-20260930/{feasibility.json,preparation-final.txt,regression-final.txt,test-inventory.json,tests-first.txt,tests-diagnostic.txt,tests-second.txt,tests-third.txt,plant-fit.json}. Raw원본/results과unrelated보존,staged0.

**다음 행동 하나:** 조건부계획의속도/시간·관측한계를검토하고, 이config로fresh actual최대1회를별도승인할지결정한다.

---
## 교정 이력 — 직전 설계 원문 (현재 실행값 아님)

# RED + 움직이는 앞차 — 최소 범위 재검토 (2026-09-30)

**DESIGN ONLY / 구현·actual 미승인.** 기준 main `471bf103610304c0f7cc41d445372a1e00e27396`. 기존 GREEN+정지앞차 보호/재출발 LIMITED ACTUAL PASS 유지, RED+움직이는앞차 OFFLINE_ONLY. 이번에는 source/config 변경·CARLA/API·추론·테스트·commit/push 없음.

## 목표와 추천 범위

앞차가 이전 자연 GREEN에서 먼저 이동하고 ego가 다음 RED에서 정상 STOP_SIGNAL로 감속·정지한다. 첫 후보는 **ego 기존 route 유지 + lead의 road15/lane1 정지선 이후 짧은 선행 이동**이다. 실제 junction 진입은 아직 필요조건이 아니므로 우선 범위에서 제외한다. 시간·시야 조건이 이 범위에서 성립하지 않으면 실행을 보류하고 junction 직진을 별도 승인받는다. 기존 배치의 1m/s×2.5s 재실행은 추천하지 않는다.

## 지도와 기하 — 이전 메모의 교정

저장 근거와 같은 설치 Town02.xodr를 XML로만 읽었다(CARLA import/Client 없음). SHA256 `953c05f17def231239ffcadba3307628a82d0d335b67b4e29c3098f7aed1dd7d`. road15/lane+1은 감소 s 진행, 정지선 s=11.7158635, road 끝 s=0에서 junction242와 연결된다. 따라서 **정지선 통과 ≠ junction 진입**. 이전 “약5.892m 선행이면 교차로 진입 필수” 표현은 지나치게 넓었다. 다만 정지선 통과 자체는 기존 lead 정지선 전 유지 범위의 확대다.

직선 근사에서 ego 선 여유 d, lead front의 선 이후 거리 f이면 gap=d+f−4.892m. 기존 신호 cap=sqrt(4·max(0,d−2)); 요청2m/s보다 작아지는 곳은 d<3m. d=2에서 gap≥3이면 f≥5.892m, lead cap을 요청2m/s까지 비제한적으로 두려면 gap≥6 즉 f≥8.892m다. f≈9~10m는 정적 기하상 road15 끝11.716m보다 앞이므로 junction 전에 남길 수 있는 후보 구간이다. 이는 exact spawn/이동시간 확정이나 실제 안전성 검증이 아니다. 차체 전체·정지거리·경로 곡률을 포함한 경계 재검증이 필요하다.

ego route 종점 중심은 선 약2.936737m 전이다. 실제 성공 로그에서 endpoint remaining≈d−0.496828m. d=2일 때 endpoint cap≈1.939m/s이고 signal cap=0이므로 ego route를 우선 연장할 이유는 없다. d=2~3에서 signal cap이 endpoint cap보다 낮은지 매 cycle 확인한다. ego 선 여유 기존 .25m safety는 유지하며 정상 신호 정지 목표는 기존 buffer2m, 정지 판정은 sensor/GT≤.2m/s≥1s를 유지한다. exact0 요구 추가 없음.

## 자연 주기와 이동 순서 — 아직 고정 못한 조건

신호 mutation0. 현재 fresh GREEN2와 HSV를 그대로 사용하여 먼저 lead 출발, ego는 명시적 scenario 대기 후 정상 접근으로 전환한다. 대기 cycle은 STOP_SIGNAL 성과에서 제외한다. GREEN의 일부만 남은 상태를 새 GREEN 시작으로 오인하지 말고 fresh 비GREEN→distinct GREEN2 경계를 관측한다. GT색/elapsed phase로 ego 명령을 만들지 않는다.

기존 등록기록은 green10/yellow3/red2s지만 group [34,35,36]의 관측 RED는 실제 run에서 최소23.85s 지속됐다. 단일 red_s=2를 전체 ego RED창으로 가정하지 않는다. 동일 actor ID/시작 phase도 새 세션에 재사용하지 않는다. 기존 초기 lead front는 선6.671m 전이며 1m/s 그대로면 선 통과 약6.671s, f=8.892 도달 약15.563s, f=10 도달 약16.671s(가속 무시). ego 초기 d≈19.563→d3 이동은 요청2m/s 기준 최소8.282s이며 실제 가속/FOLLOW로 더 길다.

따라서 lead1m/s와 ego2m/s를 우선 유지하되, ego release 시각·lead 종료시각을 지금 임의 확정하지 않는다. 다음 준비에서는 저장된 가감속 근거와 local-map 경로로 **fresh RED + lead 실제 이동 + signal cap 지배 + 정상 정지 hold**의 겹침 시간을 먼저 입증하고 값 하나로 고정해야 한다. 부족하면 속도/gain 조정으로 통과시키지 않고 범위 재승인을 요청한다. 최대120sim초/200MiB는 유지 후보이며 자연주기 대기까지 포함한 예산 확인이 필요하다.

## 필요한 최소 변경 (이번에는 구현하지 않음)

- 별도 RED scenario 설정/phase: 기존 GREEN 정지앞차2초 보호→2.5초이동 성공조건을 재사용하지 않는다. 기존 성공 config/runner 동작 보존.
- runner의 lead 선여유≤.25 ABORT만 승인된 lead 이동구간 경계 검사로 대체 필요. ego 선여유/gap/collision/freshness safety는 유지. 단순 삭제 금지.
- lead는 road15/lane1 유지하므로 현 road/lane identity 검사를 우선 유지한다. existing constant-velocity 직진이 승인된 centerline/차체 corridor를 벗어나지 않는지 확인. steering 없는 경로를 junction 통과에 그대로 쓰지 않는다.
- **인지용 route 범위 보완 필요**: 현재 selector는 ego의 짧은 finite route에 P10 대표점을 투영하고 q.distance≤lane half-width로 검사한다. 선 이후 lead를 이 route 그대로 판정하면 종점 밖 거리 때문에 valid absence가 될 수 있다. ego control route는 유지하고 동일 정적 lane의 인지 corridor만 선 이후까지 제공할 최소 연결을 검토한다. P10/median/support6/selector 수식 변경 아님. GT로 on_route를 보정하지 않는다.
- 최소 회귀 범위: 분리된 control/perception route, lead가 선 이후에도 정상 후보로 남음, RED cap 단독 지배, 기존 GREEN 보호, missing/stale의 안전경로, 첫-cycle/명령·실패저장. 오늘 테스트를 실행하지 않았으므로 이 변경은 검증 전이다.

## 가림·상실과 합격 근거

현재 select_lead는 유효한 Camera/Radar인데 적격 후보가 없으면 valid absence를 반환한다. support<6/route rejection/가림도 이 결과가 될 수 있어 “실제로 앞차가 없음”의 증명이 아니다. missing Radar·invalid·stale는 validate_lead/SignalControl에서 armed 이후 ABORT 유지. 신호 ROI 밖은 invalid/ABORT, 이미지 UNKNOWN은 정상 신호판단 정지 대체근거로 쓰지 않는다.

첫 시험은 critical RED 구간에 lead가 시야·인지 corridor 안에 있고 sensor observation이 유효한 경우만 목표로 한다. GT/evaluator로 가림·상실·잘못된 후보를 확인하되 ego 입력을 보정하지 않는다. 상실이 있어도 RED 정지는 별도 기록할 수 있으나 **RED+움직이는 관측앞차 통합 PASS로 대체하지 않는다**. tracker/가림 복구/GT absence 주입은 추가하지 않는다.

필수 증거: 두 source frame/time/age, fresh RGB RED, 유효 lead/gap/relative speed, signal/lead/endpoint effective cap과 최종 이유, NORMAL STOP_SIGNAL 명령 시도/반환/완료, ego 실제 감속·정지와 양의 선여유, 같은 판별 구간의 lead 실제 이동. signal cap이 lead·endpoint cap보다 **엄격히 작아야** 원인을 분리할 수 있다(동률로 결론 금지). startup/UNKNOWN/ABORT/endpoint 정지는 제외하고 기존 cleanup/복원/exit/원본저장도 필요하다.

## junction 대안과 재개 조건

road15 내부 시간창이 부족할 때만 대안: road15/lane1 → junction242 road277/lane1(contact end, 감소s, length18m, planView 모두 line) → road14/lane1(contact end). 다른 연결 road245는 곡선이며 첫 후보에서 제외한다. 이 내용은 XODR topology 확인일 뿐 lane-centerline 실제주행 검증이 아니다. junction 진입/통과·lead steering/경로·교차교통·신호 관련성·가림/범위이탈·새 허용 road/lane 목록은 모두 별도 확대 승인 대상이다.

**판정: 최소 설계 방향 결정, actual READY 아님.** 부족 조건은 lead 승인 corridor의 canonical 점/차체 한계, 인지 route 분리 연결, 자연주기와 ego release/lead 이동·hold 시간창, 실제시야/ROI/support 및 예산이다.
**다음 시작 문장:** “road15 안에서 앞차의 정지선 이후 선행 이동과 ego의 다음 RED 정지를 만드는 최소 scenario 준비 범위를 승인하고, 기하·시간·관측 조건이 성립하는지 오프라인으로 확인한다. Actual은 별도 승인한다.”

# RED lead-loss diagnostic actual — FAIL / 진단 bundle 확보 및 분석 완료

Run `m3combined-20260930-red-moving-lead-diagnostic-02`, fresh actual **1회**, 자동 재시도0. main `471bf103610304c0f7cc41d445372a1e00e27396` + 승인된 진단 소스. 이번 production/config/test 수정0, 정책 tuning0, commit/push/Notion0, staged0. 실행 전212개 source/config/test SHA256 고정 및 종료후 전부 불변. 기존 Windows/WSL208 PASS 로그 확인, 동일 전체 집합 재실행 안 함. 원본 red-moving-lead-01 FAIL 및 그 JSON/JSONL33개 hash 불변. 기존 M2·앞차·신호단독·GREEN 통합 제한적 PASS 유지. M3 전체 완료 아님.

## 실제 timeline와 판정

- 새 전용 PID17120, executable D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe, 생성UTC2026-09-30T05:36:04.8619714Z. 기본launcher/renderer override없음, RHI UNVERIFIED RECORD_ONLY. 독립baseline Town02 async/null/rendered/actor0 PASS. 기존 WSL perception환경/weights, B2B Natural lifecycle, spectatorON/no-catch-up/자연신호 mutation0 유지.
- config는 이전 actual과 byte hash동일. road15/lane1, gap8m, ego상한2m/s, FAST1m/s→RED SLOW.2m/s/16s제동 계획 불변. support6/confidence.10/P10/median/freshness inclusive.25/GREEN2/상실ABORT 불변.
- GREEN2 source11620/47.013079681s → consume11621/47.063079681s에 FAST 시작.
- 실패 source11696/50.813079737s → control11697/50.863079738s, cycle536, phase LEAD_GREEN. GREEN2 consume 후 **3.800000057s**. 같은번호·6초 실패를 기대하지 않았으며 새session이다.
- 실패 observation age **0.050000000745s**, stamp/coverage valid, detector SUCCESS/nonempty, 최종 exists=false/on_route=false. 기존 RED_EXPERIMENT_LEAD_UNOBSERVED로 command 시도 전 안전중단. **freshness/renderer/RED 제어 실패 아님**.
- command 시도536/반환536/완료536, STARTUP536/NORMAL0. RED 접근·독립cap 지배·정상감속·정지·SLOW16s예정제동 = NOT_EXERCISED. EgoGT속도0이며 startup hold를 RED정지로 인정하지 않는다. GTgap8.000000–11.677314m, ego정지선여유19.563262m, lead GT종방향속도0–1.045852m/s.

## bundle 완결성과 실제 route

진단 defaultON 실제 확인. 실패11696/직전valid11694/이전11692·11690 전체4source BGRA+JSON 저장. 각 RGB3,686,400bytes, 원본 SHA256과writer receipt 전부일치. source/control을 혼동하지 않았고 source10419 원본의 소급복원도 아님. metadata가 source별512KiB미만이며 missing/secondary/scheduler observer/association sink error 모두0. peak RGB payload14,745,600bytes, eviction264회. 직전valid는보호, 실패pin 우선순위 유지. Python전체RSS/실시간 보장은아님. 기존대표이미지재배정 안에서 run전체119,826,695bytes <200MiB. 첫원본 저장·정상event도유지.

실제 selector가 기록한 확장인지route35points/32.719038593m/hash `0509aebe1a99b8c73436847d40c522b18783660aec767644adc8c14ce1315c9b`; 제어route19.066435095m/hash `86f42b14f3407b657418679c3b30299d315f1630ab71aac821a8f2ee053eb19b`. lane half width2m. Bundle에 실제 points/config/sensor/Camera-Radar-pose동일source시각 보존. max_age3.2s는기존Shadowhistory한계이며 실제controlfreshness.25s를대체하지않는다.

## 실제 후보표와 직접 원인

|source|raw출력|vehicle후보(.05)|association(.10)|전체Radar|최종|
|---|---:|---:|---:|---:|---|
|11690|206|31|7|57|선택성공|
|11692|209|42|12|62|선택성공|
|11694|232|48|13|47|candidate0 선택/support27|
|11696|219|31|4|49|적격0/valid absence|

실패source11696 실제 selector branches:

|frame-local index|class/confidence|bbox xyxy(px)|실제support|첫탈락|
|---|---|---|---:|---|
|26|car/.144294|621.549,359.904,642.106,372.947|0|NO_RADAR|
|29|car/.137740|612.288,358.627,629.951,372.631|0|NO_RADAR|
|30|car/.136312|602.081,382.194,683.295,413.039|4<6|INSUFFICIENT_SUPPORT|
|45|car/.107999|616.410,364.644,636.211,375.605|0|NO_RADAR|

4개 후보 모두 gap/relative speed/route projection은 NOT_EVALUATED. route rejection0. Candidate30 원 point refs24/25/35/48, geometry valid/velocity eligible, ambiguity false. Depth11.681468–13.075420m, radial.952425–.953507m/s. 기준 변경 없음.

직전11694 선택candidate0: confidence.383228, bbox594.989,385.433,684.571,454.101, support27, P10gap11.594917m, median.953123m/s. route lateral−.084756m/distance.084756m ≤2m, 모두PASS. 같은 index를 영속 물체ID로 해석하지 않는다.

### 입력이 발생한 원인: 확인된 범위

두 source의 전체 RGB를 실제로 열었다. 앞차는 모두 중앙 앞에 보이며 명확한 전체 가림은 관측되지 않았다. 실패 car30은 차체 상부만 감싸며 다수의 하부 Radar 투영점은 bbox 밖이었다.

저장 raw 출력에서는 차체 전체에 가까운 상자가 **bench**로 분류됐다: raw0 confidence .544455/raw11 .205430. vehicle class mapping 대상이 아니다. 같은 상자의 **truck raw69 confidence .087856**은 vehicle 후보이지만 association .10 미만으로 제외됐다. raw0/69의 bbox595.589,393.791,683.985,453.847에는 동일frame 기하 분석으로29 Radar점이 들어간다. depth11.581748–12.342041m, radial .951217–.954070m/s. 이 계산은 분석용이며 부적격 후보를 runtime 판단에 되넣지 않았다. 전체 Radar49점을 candidate30 support4와 혼동하지 않는다.

A. **직접 원인 확정**: class/confidence 통과4개 bbox의 support0/0/4/0으로 적격후보0이 됐고 기존 안전중단이 작동했다.
B. **상위 원인 관측**: 전체 차체 상자의 class/confidence 및 남은 car bbox 범위가 변했다. 단순 Radar 전체 부족이나 route 길이 문제가 아니다. 모델이 왜 이런 출력을 냈는지(입력 축소/외관/도메인 차이 등)는 NOT_CONFIRMED. 과거10419도 같은 원인이었다고 단정하지 않는다.

## 동일 config replay와 영상

4source 모두 저장 VehicleShadowResult부터 실제 production association을 다시 실행하여 filter trace/association 완전 일치. 그 결과로 SensorLeadFrame을 구성하고 실제 selector 반환값/전체trace도 완전 일치했다. GT입력0/새 RF-DETR 추론0. 원 Radar값은 같은frame association의 raw detection을 원래 순서로 복원했으며 arrival monotonic은 이 순수 계산에서 사용하지 않는다. Replay clock은 valid의 기록 measurement_age와 실패control-source차로 구성했고 측정stamp는 바꾸지 않았다. 별도 selector를 구현하지 않았다.

로컬원본: `results/m3/m3combined-20260930-red-moving-lead-diagnostic-02/lead-loss/00011696.bgra`, `00011694.bgra` 및 동일이름 JSON 포함4source.
파생영상: `results/m3/m3combined-20260930-red-moving-lead-diagnostic-02-checks/11696-original.png`, `11694-original.png`, 각각 `-overlay.png`/`-detail.png`. 각 영상에는 해당source의 bbox/Radar만 표시했다. cyan=bbox내부, magenta=외부. 원BGRA 불변, GTbbox 대입없음. 전체표·hash는 bundle-analysis.json/assessment.json. Windows 분석환경에 Pillow가 없어 기존 WSL 환경으로 처리했으며 설치0. 분석스크립트 최초 constructor 인자 순서 오류를 수정한 뒤 offline replay완료; actual 실패와 별개다.

## 진단 처리시간과 종료

실패frame scheduler enqueue→start 약 .057ms, processing25.895ms(backend내22.578ms), publication age0. result ready→assembly시작13.802ms, assembly4.788ms(진단직렬화 포함구간, 단독 내역 미측정). 실패관측age .050s; 전체control 최대lead age .200000003s/signal age .050000001s. freshness 초과가 아니다. ON/OFF actual비교는 하지 않았으므로 진단부하0 또는 일반실시간 보장을 주장하지 않는다.

RGB/Radar callbacks각567, lead observations268중267exists/1absence. 기존 안전제동→cleanup→bundle쓰기. collision0,8개 owned actors destroy/absencePASS, unexpected0, front/detector drain오류0, settings/weather/spectator복원PASS, 독립post Town02/async/null/rendered/actor0. 14:37:49.918KST identity 재확인 후 전용PID17120의3개window에 정상WM_CLOSE1batch, 강제종료0. supervisor14:37:51.273에 **exit0** 확인. 새Process handle의 exitnull과 구분한다. OS최종 CARLA프로세스0, ports2000–2002 listener0.

## 다음 최소 후보 하나 — 미구현·미실행

**저장 source를 이용한 detector 입력 해상도384→512 단독 비교**를 다음 후보로 제안한다. 전체 차체의 vehicle class/confidence를 유지하지 못한 입력을 확인했으므로 support완화나 absence무시 대신 detector bbox의 개선 가능성을 먼저 평가한다. 효과는 미확인이다. 부작용은 추론시간·GPU메모리 증가, freshness .25s 제약 악화, false positive/bbox 변동이다. 별도 승인 후 동일weights/이미지/threshold로 class·bbox·support와 latency를 비교하고 기존 false-near 회귀도 확인해야 한다. 이번에는 채택·구현·새 추론·재actual 모두 하지 않았다.

승인 actual1회를 소진했고 추가actual0. 안전종료 완료, 잔존서버 없음. 다음 행동은 이 한 가지 후보의 오프라인 비교 범위를 검토하는 것이다. 자동 진행하지 않는다.

---


from pathlib import Path
import json,hashlib
C=Path('results/m3/m3combined-20260930-red-moving-lead-diagnostic-02-checks');a=json.loads((C/'assessment.json').read_text());frames=json.loads((C/'bundle-analysis.json').read_text())['frames']
t='''# RED lead-loss diagnostic actual — FAIL / 진단 bundle 확보 및 분석 완료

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

全4候補 gap/relative speed/route projection = NOT_EVALUATED。route rejection0。Candidate30原point refs24/25/35/48、geometry valid/velocity eligible、ambiguity false。Depth11.681468–13.075420m、radial.952425–.953507m/s。基準変更なし。

直前11694の選択candidate0はconfidence.383228、bbox594.989,385.433,684.571,454.101、support27、P10gap11.594917m、median.953123m/s。route lateral−.084756m/distance.084756m ≤2m、判定全PASS。同じindexを永続物体IDとは見なさない。

### 入力がそうなった理由：確認できた範囲

実際に両sourceの全RGBを開いて確認した。前車は両方で中央前方に見え、遮蔽物による明確な全車体消失は見られない。11696で残ったcar30は車体上部のみを囲み、主要な車体下部のRadar投影はbbox外だった。

保存raw出力では車体全体に近いboxが **bench** と分類された: raw0 confidence.544455 / raw11 .205430。vehicle class mapping対象外。ほぼ同じboxの **truck raw69 confidence.087856** はvehicle候補だがassociation.10未満で除外。raw0と69のbox595.589,393.791,683.985,453.847には、同frame幾何分析で29Radar点、depth11.581748–12.342041m/radial.951217–.954070m/sが存在した。これは**分析のみ**で不適格候補を選択に戻していない。全Radar49点をcandidate30のsupport4点と混同しない。

A. **直接原因確定**: class/confidenceを通過した4boxに対するsupport0/0/4/0で適格候補0となり、既存安全中断が作動。
B. **上流原因の観測**: 全体boxのclass/confidenceと残存carboxの範囲が変わっており、単純なRadar全体不足やroute短さでは説明しない。なぜモデルがこの出力になったか（入力縮小・外観・ドメイン差等）はNOT_CONFIRMED。過去10419にも同じ原因だったとは断定しない。

## 同一config replay・画像

4source全てで保存VehicleShadowResultから**実production association**を再実行し、filter trace/association完全一致。その結果からSensorLeadFrameを組み直し、実selector返り値と全trace完全一致。GT入力0/新RF-DETR推論0。原Radar値は同frameassociationのraw detectionを元順序で復元、arrival monotonicはこの純粋association計算には使われない。Replay clockはvalidの記録measurement_ageと失敗control-source差から再構成（sim測定stampは不変）。診断用別selectorなし。

ローカル原本: `results/m3/m3combined-20260930-red-moving-lead-diagnostic-02/lead-loss/00011696.bgra` と00011694.bgra、同名JSON（4source）。
派生資料: `results/m3/m3combined-20260930-red-moving-lead-diagnostic-02-checks/11696-original.png`, `11694-original.png`, 各 `-overlay.png`/`-detail.png`。各画像にそのsourceのboxとRadarだけを描画。cyan=bbox内、magenta=外、原BGRA不変。GTbox代入なし。完全な表とhash: bundle-analysis.json/assessment.json。分析時Windows環境のPillow無しは既存WSL環境で処理、インストール0。分析スクリプト初回のconstructor引数順序エラーは修正してoffline replay完了、actual失敗とは別。

## 診断負荷と終了

失敗frame scheduler enqueue→start約.057ms、処理25.895ms（backend内22.578ms）、publication時age0。result ready→assembly開始13.802ms、assembly4.788ms（診断serializeも含む区間、内訳単独未計測）。失敗observation age.050s、全control最大lead age.200000003s/signal age.050000001s。遅延限界超過ではない。診断ON/OFF actual比較はしていないので負荷0・一般実時間保証とはしない。

RGB/Radar callbacks各567、lead observations268中267exists/1absence。既存安全ブレーキ→cleanup→bundle書込。collision0、8owned actors destroy/absencePASS、unexpected0、front/detector drainエラー0、settings/weather/spectator復元PASS、独立post Town02/async/null/rendered/actor0。14:37:49.918KST identity再照合後専用PID17120の3windowへ正常WM_CLOSE1batch、forced0。supervisor14:37:51.273に**exit0**。新Process handleのexitnullとは区別。OS最終CARLAprocess0/ports2000–2002 listener0。

## 次の最小候補ひとつ（未実装・未実行）

**保存sourceだけを使った detector入力解像度384→512の単独比較**を候補とする。今回、車体全体のvehicle class/confidenceが維持できなかったため、support低下やabsence無視より先に観測boxの改善可能性を確認する。効果は未確認。副作用は推論時間/GPUメモリ増加、freshness.25s制約悪化、false positive/box変動。別途承認後に同一weights・同一画像・同じ閾値でclass/box/support復帰とlatencyを比較し、既存false-near回帰も確認する必要がある。現時点で採用せず、support/confidence緩和・tracker・再actualは行わない。

今回承認のactual1回を消費し、追加actual0。安全終了済み、残存サーバーなし。次の学生行動は、この一候補のオフライン比較範囲を検討すること。自動実行しない。

---

'''
# Keep Korean handoff; replace accidentally bilingual draft passages with explicit Korean.
t=t.replace('全4候補 gap/relative speed/route projection = NOT_EVALUATED。route rejection0。Candidate30原point refs24/25/35/48、geometry valid/velocity eligible、ambiguity false。Depth11.681468–13.075420m、radial.952425–.953507m/s。基準変更なし。','4개 후보 모두 gap/relative speed/route projection은 NOT_EVALUATED. route rejection0. Candidate30 원 point refs24/25/35/48, geometry valid/velocity eligible, ambiguity false. Depth11.681468–13.075420m, radial.952425–.953507m/s. 기준 변경 없음.').replace('直前11694の選択candidate0はconfidence.383228、bbox594.989,385.433,684.571,454.101、support27、P10gap11.594917m、median.953123m/s。route lateral−.084756m/distance.084756m ≤2m、判定全PASS。同じindexを永続物体IDとは見なさない。','직전11694 선택candidate0: confidence.383228, bbox594.989,385.433,684.571,454.101, support27, P10gap11.594917m, median.953123m/s. route lateral−.084756m/distance.084756m ≤2m, 모두PASS. 같은 index를 영속 물체ID로 해석하지 않는다.')
# Remaining narrative translated below is Korean in final handoff.
t=t.replace('入力がそうなった理由：確認できた範囲','입력이 발생한 원인: 확인된 범위').replace('実際に両sourceの全RGBを開いて確認した。前車は両方で中央前方に見え、遮蔽物による明確な全車体消失は見られない。11696で残ったcar30は車体上部のみを囲み、主要な車体下部のRadar投影はbbox外だった。','두 source의 전체 RGB를 실제로 열었다. 앞차는 모두 중앙 앞에 보이며 명확한 전체 가림은 관측되지 않았다. 실패 car30은 차체 상부만 감싸며 다수의 하부 Radar 투영점은 bbox 밖이었다.')
# write report first, retain all historical handoff
(C/'DIAGNOSTIC_REPORT.md').write_text(t,encoding='utf8')
p=Path('CHATGPT_HANDOFF.md');p.write_text(t+p.read_text(encoding='utf8'),encoding='utf8')

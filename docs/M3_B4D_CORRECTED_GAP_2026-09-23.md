# M3-B4D corrected actual gap Shadow — 2026-09-23

**M3-B4D CORRECTED ACTUAL GAP SHADOW PASS.** Corrected actual1회/추가재시도0. M2 COMPLETE/B4B PASS 유지. Original gap-01 FAIL은그대로보존한다. Infrastructure PASS와temporary estimator추천은분리한다. Production gap/relative speed/FOLLOW는미검증이다.

## 6m/s guard 검토와 최소 수정

정확한도입위치: `src/autonomy/adapters/m3_detector_adapter.py`의 `gap_safety_violation()`에있던 `or gt['ego_gt_speed_mps'] > 6`; 호출은 `src/autonomy/m3_detector_run.py:70`에서currentcycle감독및ABORT로연결됐다. 이는M2/B4B의기존safety requirement가아니라직전B4D준비때추가한harness제약이었다. 목표20km/h=5.555556m/s이나B4BactualGTmax6.109466965m/s, M2N0정상retry02/C2R2/R3모두max6.122784464m/s다. 목표속도와hardupperbound를혼동했다.

이번에는6.2/6.5/7.0등으로교체하지않고해당speedpredicate만제거했다. `gap<=12m`감독은유지했고기존collision/lane/sensor/timeout/cleanup을변경하지않았다. Runnermetadata에서upperbound는null로표시하고잘못된6m/s/제동가정preflight를nominalkinematics로교체했다. 초기허용최소29.5m−(20−15)/3.6×8=**18.388889m**, 기존gap감독12m보다여유6.388889m. 이는명령속도기반사전참고계산이며실제속도보장은아니다.

변경source는**adapter, runner script, 관련test의3개파일만**직전B4D대비달라졌다. 호출측drive_shadow, GT기록, gap module/analysis script, association, detector/confidence,RGB/Radar설정,controller/route/localization,ego20/lead15,initial30m/window8s는그대로다. Related102/102, Windows·WSL976/976PASS exit0. 이번회귀실패0. 별도offline milestone/framework/commit/push/Notion없음.

## Historical FAIL 보존

`m3b4d-20260923-single-lead-gap-01`는runtimeABORTED/overallFAIL,frame15701에서6.028864m/s-trigger,4.600000069s/45frame부분관측으로보존. Cleanup/serverexit정상기록과부분estimatormetrics를덮어쓰지않았다. 원run55개+부분분석6개+원보고서1개=**62개hash불변**. 새run/analysis/report는별도경로다.

## Corrected 실제 실행

Run **m3b4d-20260923-single-lead-gap-02**. Town02/same-laneMKZ2020/ego20-lead15kmh/N0seed2042/ClearNoon/Camera20Hz/detectornominal10Hz/association0.10/raw0.05/관측8s고정. GTは평가/기존감독전용이며association・gap입력に사용하지않는다. 사후GT-bestCamera bbox선택은평가oracle이고productionleadselection아니다.

Freshprocess/port0확인→canonicalserverPID11188(12:29:30.722KST)1회시작→최초Town10HD_Opt/async/null/rendered/actor0→explicitTown02load1회→independentTown02async/null/rendered/actor0→preflight→sync0.05→run→close→독립post12:31:03.643Town02async/null/rendered/actor0. Snapshotidentifier/frame/timestamp보존. Savedmountpreview에서전방도로/lead가보이고차체가림없음을직접확인했다.

Observation **8.000000119s**(161tick timestamp endpoints). INITIALIZING1/READY191/INVALID0/GTfallback0/stalereuse0. Processed79/same-frameRadar79/GT79/associationSUCCESS79/missing0. 모든네후보79개유효. 예정8초와고정overlay5개완료. 원runtime18/18checksPASS/runnerexit0.

## 실제 gap / 속도

관측구간initial **29.997273373m**, final **26.182461089m**, min **26.182461089m**, max **33.373402662m**. 시작가속때lead가먼저이동해gap이증가한뒤감소했고초기대비마지막gap은약3.815m줄었다. 관측종료이후정지/cleanup전마지막GTgap은별도로**26.043799690m**다.

EgoGTspeed min0/max**6.109466965m/s**, leadmin0/max**4.167502704m/s**. 첫관측timestamp는leadconstantvelocity적용전의0을포함한다. 명령15km/h를매sample의실측값으로대체하지않았다. Speed>6만으로중단하지않고기존gap감독선에는도달하지않았다.

## 완결79frame error metrics

단위m, error=estimate−same-frameGT. Rawdepth가아닌ego-front-bumper에서Radarhit까지의longitudinalclearance. 기존B4C수식/quantile/point포함규칙그대로. GT는원recordedforward기반bumpergap;별도정규화재계산은forwardnorm을곱해abs1e−9m로검산한다(정규화유무차이max1.641753e−6m). 원본값변경없음.

| 후보 | valid | bias | MAE | RMSE | P95 abs | max abs | 최대인접gap변화 | 최대인접error변화 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| minimum |79| 0.007141 | 0.026699 | 0.089734 | 0.051682 | 0.772536 | 1.201775 | 0.786979 |
| P10 |79| 0.027550 | 0.027550 | 0.033880 | 0.064769 | 0.114139 | 0.430310 | 0.078786 |
| P25 |79| 0.046027 | 0.046027 | 0.055903 | 0.108579 | 0.216553 | 0.444253 | 0.169944 |
| median |79| 0.112867 | 0.112867 | 0.158638 | 0.391539 | 0.684943 | 0.601859 | 0.503569 |

Minimum의실제반례: frame9030,GT31.155211791m/estimate30.382676007m/error−0.772535784m. 선택bboxIoU0.875801/support15. 그안의가장가까운점30.382676m과다음점31.174223m사이에간격이있다. 어떤surface반사인지확정하지않았으며해당frame/point를제외하거나clustering하지않았다. 따라서첫FAIL의45frame부분결과만으로minimum을선택했을경우놓칠문제다. Minimummaxjump**1.201774813m**, errorjumpmax0.786978715m. P10maxjump0.430310249m/errorjumpmax0.078786175m.

### 실제 존재한 거리 bin

20–25m는관측되지않아표에만들지않았다. 25–30m32frame,30m이상47frame.

| 후보 | GT gap bin m | frames | bias | MAE | RMSE | P95 abs | max abs |
|---|---|---:|---:|---:|---:|---:|---:|
| minimum | 25–30 | 32 | 0.012622 | 0.012622 | 0.016299 | 0.036268 | 0.048973 |
| minimum | 30–∞ | 47 | 0.003410 | 0.036284 | 0.115558 | 0.054481 | 0.772536 |
| P10 | 25–30 | 32 | 0.021470 | 0.021470 | 0.023821 | 0.039904 | 0.056123 |
| P10 | 30–∞ | 47 | 0.031690 | 0.031690 | 0.039282 | 0.080076 | 0.114139 |
| P25 | 25–30 | 32 | 0.033912 | 0.033912 | 0.036382 | 0.060275 | 0.065876 |
| P25 | 30–∞ | 47 | 0.054276 | 0.054276 | 0.065967 | 0.132811 | 0.216553 |
| median | 25–30 | 32 | 0.089521 | 0.089521 | 0.104189 | 0.164608 | 0.318648 |
| median | 30–∞ | 47 | 0.128763 | 0.128763 | 0.186841 | 0.450259 | 0.684943 |

## Temporary estimator 해석

**Minimum 채택은 보류. Temporary Shadow 후보 추천은 P10 longitudinal clearance.** P10MAE0.027550m는minimum0.026699m와약0.000851m차이지만,RMSE0.033880vs0.089734m/maxerror0.114139vs0.772536m/errorjumpmax0.078786vs0.786979m로큰오차와시간축안정성에서우세하다. P25/median보다도MAE/RMSE/tail이낮다. 단minimum의P95/bias는더작으므로모든지표에서P10우세라고표현하지않는다. InfrastructurePASS에새accuracythreshold를맞춘것이아니라완결데이터사후후보비교다.

이는이번N0single-lead79frame/GT-bestbbox에한정한**추천**이며productionestimator승인/holdout/새조건성능보장아니다. Runtime/defaultestimator설정변경없음,controller/FOLLOW에연결없음. Minimum예외를숨기지않고그대로보존한다.

## Point / velocity evidence

Associated **1,029point**, frame당min6/mean13.025316/P9518.1/max22. **1,029/1,029 AMBIGUOUS(100%)**, UNIQUE0. 선택bbox내기하학적으로유효한점모두사용하고overlapflag유지. B2Dstartupeligible전79packet/1029point. Rawradialvelocitymin−6.111827/mean−0.733566/P953.893435/max4.167319m/s보존. 상대속도변환/TTC/LeadVehicleObservation/FOLLOW없음. 속도부호/반사체혼입/ego운동투영해석은다음단계에서검토할위험이다.

## Safety / lifecycle / evidence

Collision0. 관측종료후intentionalbrake,Sensorstop**1.000000015s**/GTstop**1.050000016s**PASS,finalGTspeed**0.000336836m/s**. FrontRGB/Radar222pairs/accepted222each,rejected0. Detector/sensordrain/workerquiescencePASS. Raw22BGRA **81,100,800bytes**, livecounter=ledger=inventory=actual/hash/budgetPASS. 전체원run57files**100,295,274bytes**(200MiB이내). TopresultJSONparse/고정overlay5개PASS.

Destroy action/currentenumeration/independentexactowned8개absencePASS,settings/weather/spectatorrestorationPASS. PostTown02/async/null/rendered/actor0. 12:31:43정상WM_CLOSE요청→12:31:44.560serverexit0;12:32:15잔존process/port0. 이후CARLAAPI0. 정상종료이며실험실패가아니다.

원FAIL62/새run57/unrelated53hash불변,run전후sourcehash동일. 기존staged0/HEAD2852c7b유지. 새자료/수정은미commit/미push. 최종근거 `results/m3/m3b4d-corrected-20260923/{plan.json,known-good-speed.json,final-assessment.json,integrity.json,run-original-manifest.json,analysis/}`. 원run결과의RUNTIME_PASS_PENDING_SERVER_EXIT는원본그대로두고별도finalassessment에serverexit0및gap비교를합쳐최종PASS기록.

## 다음 행동 하나

**P10을임시Shadow후보로두고저장된동일frame Radar radial velocity와GT속도로relative-speed부호·투영관계를검토한다.** 추가offline framework/actualrun없이relative-speed단계로진행가능한근거는확보됐다. 다만이번에는relative-speed구현/변환을하지않았으며자동착수하지않는다.

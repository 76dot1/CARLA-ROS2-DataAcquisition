# M3-B4D actual single-lead gap Shadow — 2026-09-23

**M3-B4D ACTUAL GAP SHADOW FAIL. Runtime ABORTED. Actual attempts=1, automatic retry=0.**

## 직접 원인과 책임 범위

이번 harness에 새로 추가한 evaluation-only 안전 감독의 ego speed 상한 **6m/s**가 frame15701에서 실제 **6.028863942m/s**를 감지하여 `GAP_SHADOW_SAFETY_SUPERVISOR`로 중단했다. 당시 실제 gap30.255255450m로 gap<=12m 조건은 아니었다. Sensor INVALID/association 실패/collision이 원인이 아니다.

사후 기존 B4B 원본과 대조하니 정상 성공 run에서도 최대ego GTspeed **6.109466965m/s**, 6m/s초과7cycle이었다. 사전 nominal 접근량/제동여유 계산을 위한 6m/s bound를 새 hard abort로 연결하면서 기존 정상 과도응답 기록을 확인하지 못한 **이번 실행 준비/harness 조건 오류**다. Controller/Localization 성능 실패로 분류하지 않는다. 이 감독 조건은 기존 B4B에 없었다. 결과 후 threshold 변경/코드 수정/actual 재시도는 하지 않았다.

목표8s 중 **4.600000069s**만관측, expected 약79 대신45processedframe. Full window/intentionalstop/고정5overlay 조건 미충족으로 runtime overallFAIL 유지. Brake 요청/cleanup은 수행했으나 별도 연속정지1s 관측은 없으므로 실제 정지PASS라고 기록하지 않는다.

## Checkpoint / 최소 연결 / 사전 검증

B4C checkpoint **2852c7b3cb614a722d70c55a7881239b1edf88e9** (`Add offline lead-gap calibration foundation`) main push/localremote일치/staged0. 포함8개: gap module/analysis/tests/report, STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG의B4C부분. Raw/unrelated/B3B5제외.

B4D는 optional `gap_shadow` mode: lead15km/h, snapshot단위 GT ego/lead transform·world bbox8vertices·ego forward·범퍼 support plane 위치·longitudinal gap·실제속도 기록. GT는 평가/안전감독 전용이며 sensor cruise/association/estimator 입력으로 전달하지 않는다. 기존 기본mode는lead20과 GT기록범위 유지. Localization/Controller/Route/bbox/threshold/B2D rule 변경0. Gap 후보 계산은 저장된 actual association에 대해 사후 수행했으며 online FOLLOW가 아니다.

신규8개 포함 관련102/102 PASS, Windows·WSL각976/976 PASS exit0. 최초관련102중2error는 test fixture의 SimulationClock 인자 순서가 뒤바뀌어frame1.0을조회한문제였다. Keyword인자로테스트만수정; 원실패로그보존. Offline PASS는 새6m/s운영조건이 실제실험에 적절하다는 증거가 아니었다.

사전 plan.json: Town02/ego-leadMKZ2020/same lane/N0seed2042/ClearNoon/ego20-lead15kmh/initial30m/8s. Camera20Hz/detectornominal10Hz/association0.10/raw0.05고정. Nominal closure11.111111m. 허용initial최소29.5m, ego6m/s, lead4.166667m/s, braking2m/s²가정, reaction0.05s로 보수계산한잔여5.533333m>=5m. 이는가정기반이며실제제동성능보장이아니다. 새runtime감독gap<=12m 또는ego>6m/s로freeze했으며이번속도bound가실패원인이다.

## 실제 세션 / 보존

Run **m3b4d-20260923-single-lead-gap-01**. 전용PID10112,12:02:44.656KST시작. Windowsprojectprocess/port0, WSLprojectclient0(기존systemPython2개제외), canonicallauncher1회. Freshobserver12:04:10 Town10HD_Opt/async/null/rendered/actor0 → explicitTown02load1회 →12:04:13독립Town02async/null/rendered/actor0 →preflight→prepare sync0.05. Camera mountpreview직접시각확인후기존reviewgate통과. 새설치/모델변경/재시작0.

INITIALIZING1/READY93/unexpectedINVALID0/GTfallback0/stalereuse0/collision0. Observationstartframe15609/time6.050718084s, abortframe15701/time10.650718153s. 초기gap29.997273373m →최대33.373402662m→마지막30.255255450m. 출발가속구간에서는lead가먼저이동하여gap이증가했고이후감소했으나초기보다작아진구간까지도달하지못했다. EgoGTspeed0~6.028863942m/s; lead0~4.167502704m/s(첫샘플은constant-velocity적용전0포함). 명령속도를실제속도로간주하지않는다.

Processed45frame15611~15699, same-frameRadar45/45/GT45/45, associationSUCCESS45, missing0. GTbestpositive-IoU Camera candidate내부의모든geometryvalidpoint를평가용으로사용했다. Productionleadselection은아니다.

## 부분 데이터 정확도 (m)

아래는 **FAIL run에서 확보한부분45frame**의측정이며8s성공결과가아니다. Error=estimate−GT. 분포최적화를위해point/threshold/quantile정의변경없음.

| 후보 | valid | bias | MAE | RMSE | P95 abs | max abs | 최대인접gap변화 | 최대인접error변화 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| minimum |45| 0.019951 | 0.019951 | 0.025612 | 0.052585 | 0.078689 | 0.428571 | 0.063329 |
| P10 |45| 0.031844 | 0.031844 | 0.039725 | 0.082688 | 0.114139 | 0.436846 | 0.078786 |
| P25 |45| 0.054141 | 0.054141 | 0.066245 | 0.132974 | 0.216553 | 0.446018 | 0.169944 |
| median |45| 0.137635 | 0.137635 | 0.201333 | 0.518724 | 0.684943 | 0.764339 | 0.503569 |

ProcessedGT range **30.327458~33.368908m**. 실제존재하는bin은 **30m이상45frame**뿐이므로bin별오차는위표와같다. 20–25/25–30m데이터를만들지않았다. Minimum의최대gapjump0.428571m일때GTchange0.417914m이므로그전체가estimator오차는아니다. Minimum errorjumpmax0.063329m, median0.503569m.

Minimum은부분자료에서네error지표와maxerrorjump가가장작은유력후보다. 그러나계획한관측/거리범위가확보되지않아 **temporary estimator=INSUFFICIENT_EVIDENCE**, production=NOT_VERIFIED 유지. 이결과만으로relative-speedactual단계완료/준비PASS로넘기지않는다.

## Points / velocity / 수치 비교

선택bbox529점, count/frame min6/mean11.755556/P9516/max20. **529/529AMBIGUOUS(100%)**, UNIQUE0. 겹침을이유로폐기하지않고flag유지. Associatedraw radial velocity min−5.635463/mean0.018952/P954.166827/max4.167319m/s. 모든45packet/529pointstartupeligible;이는B2D계약통과이며relative-speed정확도보장아님. 원tuple/validity보존, relative_speed/TTC변환없음.

GT평가축은CARLA ego forward. 기록된canonicalgap은float32forward성분으로계산됐고기존offlinehelper는축을정규화한다. 두계산차이최대1.641753e−6m. 별도partialaudit는 `normalized_gap * ||recorded_forward|| == recorded_gap`을abs1e−9m로검증하고error계산에는원본recordedGT를사용했다. 원본값을rewrite하지않았다. 기존analysis-script의정규화GT직접일치가정은향후공용재사용전정리대상이며이번actual소스는변경하지않았다.

## Evidence / lifecycle

Originalruntime/resultFAIL/runABORTED/runnerexit1보존. Front124RGB/124Radar/124pairs, reject0. Raw22BGRA **81,100,800bytes**, livecounter=ledger=inventory=actual/hashPASS; finaldrain/no-stray/budgetPASS. DetectorFINISHED/worker0/associationdrainPASS. 조기중단으로고정5overlay전체완성은FAIL. 실제확보된preview/overlay는원run에보존했다.

Cleanup action/currentenumeration/independentexactowned8개absencePASS. Settings/weather/spectatorrestorationPASS. 12:05:08.960독립post Town02/async/null/rendered/vehicle0/walker0/sensor0, snapshotmetadata기록. 12:06:15정상WM_CLOSE→12:06:17.076serverexit0,12:08:08잔존Windowsprocess/port0. 서버종료후CARLAAPI0.

B4D 원55files **92,832,917bytes** manifest, B4B57/B3B4 55/unrelated53hash불변. 주행전후sourcehash일치. 새postanalysis는원run밖 `results/m3/m3b4d-gap-20260923/partial-analysis/`에저장. JSONparsePASS. 추가run/Notion/결과commit/push0.

## 다음 행동 하나

**이번에 추가한6m/s safety supervisor가기존정상속도과도응답을차단한harness조건을검토한다.** 자동수정·재실행·새offline milestone은시작하지않는다. Relative-speed분석용raw/eligibility는확보됐지만현재8s시험FAIL을먼저정리한뒤진행여부를결정한다. M2 COMPLETE/B4B PASS는유지한다.

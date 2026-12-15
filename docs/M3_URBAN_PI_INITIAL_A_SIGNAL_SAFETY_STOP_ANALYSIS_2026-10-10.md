# M3 Urban PI 후보 1 — 초기 A 신호 안전정지 분석 및 전원 종료 후 복구

## 결론과 판정 경계

**이번 원인 분석은 B — 부분 확인(PARTIALLY_CONFIRMED)이다.** 13개 제어 표본의 직접 원인과 신호→판단→제어 연결은 모두 확인했다. 원본 RGB UNKNOWN 10개와 정상 GREEN1 확인 대기 3개다. UNKNOWN 9개 고유 source 중 4개에는 같은 시각의 원본 BGRA가 있어 ROI 안의 녹색 지지량 부족을 재현했다. 나머지 5개 source는 픽셀이 없어 더 깊은 영상 원인은 NOT_VERIFIED다.

**기존 actual 판정은 기능 PASS / PI 공식 성능 NOT_EVALUATED / 종합 D를 유지한다.** 이번 B는 원인 분석의 완성도이며 실제 주행 결과를 B 또는 PASS로 재판정한 것이 아니다. 후보는 기본값 미채택, Controller 기본은 Baseline, overshoot OPEN이다.

직접 원인은 ‘13번 멈춘 숫자’가 아니라 그 명령들이 **첫 정상 throttle부터 경로0–40.1m까지 연속 정상 CRUISE라는 고정 평가조건을 분할한 것**이다. 첫 GREEN1 한 표본만으로도 최초 비교 구간이 끊겼다. 안전 표본을 버리거나 시작점을 옮겨 이어 붙이지 않았다. 실제 최고 GT21.668653km/h, 목표 도달5.95초, MAE/RMSE 악화도 유지한다.

## 전원 종료 이후 복구

사용자가 Windows/Codex 전원 종료를 알린 뒤 먼저 현재 파일과 Git을 읽었다. 전원 종료의 정확한 시각·Windows 이벤트 로그·클라우드 동기화 완료는 확인하지 않았다. 과거 CARLA 종료 receipt를 이번 재시작 증거로 쓰지 않았다.

- 현재 branch `main`, HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`. 복구 시작 modified11/untracked98/staged0/lock0. 실제 원격 main은 NOT_VERIFIED다.
- 기존 분석 폴더에는 **57파일**이 있었다. 각각 크기·최종수정 UTC·SHA256을 [복구 전 목록](../results/analysis/2026-10-10-pi-initial-signal-stop/recovery/analysis-files-before.json)에 기록했다. 기존 분석 전 manifest의 **1,103파일은 모두 같은 해시**였다. 누락·손상·임시/0byte 파일 발견0, JSON19개 완전 파싱, Python 구문 검사 통과다.
- 기존 PNG12개(4개 그래프+8개 문맥 crop), PDF4개, SVG4개를 끝까지 읽어 확인했다. [그림 검증](../results/analysis/2026-10-10-pi-initial-signal-stop/recovery/asset-validation.json)의 **20개 자산/4개 그림을 재사용**했다. 재계산·재생성0이다.
- 최초 프로세스 조회는 제한 권한 CIM 접근 오류(exit1)였다. 읽기 권한으로 재확인한 21:09:22 KST에는 Python/CARLA0, TCP2000–2002에 PID0/상태11(TIME_WAIT)의 종료 대기 연결만 관측됐다. 임의 종료하지 않았다. 21:10:56 KST의 새 [환경 기록](../results/analysis/2026-10-10-pi-initial-signal-stop/recovery/environment-current.json)은 Python/CARLA0, 해당TCP/UDP0이다. 과거 연결의 출처는 추정하지 않았다.
- 최종 보고서는 존재하지 않았고 저장된 실험 설계안도 없었다. 이 두 문서 작업과 상태 누적·종료 감사를 이번 재개 후 완성했다. 이전 계산을 덮어쓰지 않았다.

|단계|복구 시 실제 상태|이번 조치|
|---|---|---|
|입력 해시·13표본·source/pose/freshness|COMPLETE_VERIFIED|기존 파일·원본 대조|
|신호/Behavior/Controller 재구성|COMPLETE_VERIFIED|저장된 검증·시계열·스크립트 확인, 재실행0|
|후보 입력→Baseline 명령 대조|COMPLETE_VERIFIED|저장된 명령을 원본과 대조, 재구성 재실행0|
|ROI/HSV·픽셀·구간/궤적 통계|COMPLETE_VERIFIED|기존 결과 사용; 원인 미확정 범위는 유지|
|그림 A/B/C/D|COMPLETE_VERIFIED|파일 decode·입력 경로 확인 후 재사용|
|최종 보고서·저장된 실험 설계|NOT_STARTED|이번에 작성|
|상태문서 누적·최종 보존 감사|NOT_STARTED|이번에 완료|
|전원 종료로 인한 손상|확인된 항목 없음|손상을 가정한 복구·삭제·덮어쓰기 없음|

[복구 검증 결과](../results/analysis/2026-10-10-pi-initial-signal-stop/recovery/saved-work-verification.json) 참조. 과거 stdout 로그에는 프로세스 종료 코드 전용 receipt가 없다. 대화의 당시 도구 응답은 최종 분석·추가진단·그림·source검사에 exit0을 기록했지만, 누락된 파일 필드에 과거 exit0을 새로 채워 넣지 않았다. 복구 검사는 별도 새 실행/exit0이다.

`analysis-run-01/02/03.log`는 분석도구 작성 중 JSON의 tuple/list 표현 및 SimulationClock 타입·인수 순서 오류를 보존한 기록이다. 실제 주행 실패나 전원 종료 손상이 아니다. `plots-run-01.log`는 차트 API 속성 오류이며 뒤의02에서 해결됐다. `analysis-run-04.log`의 `replayed_fields:19`는 메타데이터 오기이고, 실제 비교 목록과 현재 validation은16이다. 모두 삭제·수정 없이 보존했다. 이번 복구에서는 해당 분석 스크립트를 다시 실행하지 않았다.

## 입력과 증거 범위

Baseline=`m3urban-20261010-endpoint-01`, Candidate=`m3urban-20261010-endpoint-pi-release-01`. CARLA0.9.16/Town02/20km/h/ego-only/Endpoint 실제 원본을 읽었다. 전체 경로·SHA256은 [입력 목록](../results/analysis/2026-10-10-pi-initial-signal-stop/input-manifest.json)에 있다. 핵심 원본 해시는 다음과 같다.

|원본 경로|SHA256|
|---|---|
|results/m3/m3urban-20261010-endpoint-01/control.jsonl|a279dfbdfda6f1a76d4d565dada41be4bd57b84832b7b964123109374e548c5d|
|results/m3/m3urban-20261010-endpoint-01/signal-frames.jsonl|62a823825dba97deaea1a800299777635a31efaf130ac68539881264964deb57|
|results/m3/m3urban-20261010-endpoint-01/signal-ticks.jsonl|d911d2d43fafe5b49d414870a3576d643a0a500fad00419da3f3b7fe8c2a07d4|
|results/m3/m3urban-20261010-endpoint-01/tick-requests.json|db76b0a4cdaa13d29f76f9d98925e8fc986033d690a583b1b6907534ca5978d1|
|results/m3/m3urban-20261010-endpoint-pi-release-01/control.jsonl|0e13105a1e9a6852b96f4570a7a4d4d09a6081b5d2588e8930af4c52165a1eed|
|results/m3/m3urban-20261010-endpoint-pi-release-01/signal-frames.jsonl|4d9f2f00d8e3e0876f98520310d408d27a52bccdc6285afea60b9352aa8153ad|
|results/m3/m3urban-20261010-endpoint-pi-release-01/signal-ticks.jsonl|e706abc13f22e81e193e381c7eb2ffd29311c3f59af9e87ea0c255de7598cbab|
|results/m3/m3urban-20261010-endpoint-pi-release-01/tick-requests.json|8d5e815168263e994fd4c8e83ba588785fa353b7a573b3e1c7e6c5689cd2b60f|

추가 입력은 두 실행의 `registered-targets.json`, `scenario.json`, `result.json`, sensor settings·raw GNSS/IMU, front packets/callbacks/BGRA inventory, 과거 고정 평가파일·분석결과, 현재 소스와 지정된 기존 보고서다. 센서 raw와 RGB packet은 초기 source chain을 검증했고, 전구간 신호/제어 재구성에는 저장된 센서 EgoState를 사용했다. 이번에 GNSS 측위 전체를 새로 재생했다고 표현하지 않는다.

없는 자료는 source35244 및35256–35260의 원본 픽셀, 정확한 rendered camera pitch/roll, 독립 GT 신호색·phase elapsed다. `signal-ticks.jsonl`의 모든 label은 `UNLABELED / RGB_ONLY_NO_GT_COLOR_QUERY`다. GT 차량 속도는 평가용으로 사용했으며 GT 신호를 센서 관측으로 바꾸지 않았다. 후속 시각의 이미지로 누락 source를 대신하지 않았다.

## 13개 표본의 전체 대응

G1=`GREEN1_CONFIRMATION_WAIT`, U=`RGB_VALID_UNKNOWN`. `OBSERVATION_INVALID_OR_MISSING`, `OTHER_CONFIRMED_REASON`, `NOT_VERIFIED`로 분류된 초기 표본은0이다. 다만 영상 배경 원인의 미확정은 아래에 별도로 남긴다.

|Control|제어시각(s)|RGB source|RGB시각(s)|Age(s)|원RGB|GREEN count|분류|
|---|---|---|---|---|---|---|---|
|35245|78.508678265|35244|78.458678264|0.050000001|GREEN|1|G1|
|35257|79.108678274|35256|79.058678273|0.050000001|UNKNOWN|0|U|
|35258|79.158678275|35257|79.108678274|0.050000001|UNKNOWN|0|U|
|35259|79.208678275|35258|79.158678275|0.050000001|UNKNOWN|0|U|
|35260|79.258678276|35259|79.208678275|0.050000001|UNKNOWN|0|U|
|35261|79.308678277|35260|79.258678276|0.050000001|UNKNOWN|0|U|
|35262|79.358678278|35261|79.308678277|0.050000001|GREEN|1|G1|
|35275|80.008678287|35274|79.958678287|0.050000001|UNKNOWN|0|U|
|35276|80.058678288|35275|80.008678287|0.050000001|UNKNOWN|0|U|
|35277|80.108678289|35276|80.058678288|0.050000001|UNKNOWN|0|U|
|35278|80.158678290|35277|80.108678289|0.050000001|UNKNOWN|0|U|
|35279|80.208678290|35277|80.108678289|0.100000001|UNKNOWN|0|U|
|35280|80.258678291|35279|80.208678290|0.050000001|GREEN|1|G1|

|Control|ROI [x0,y0,x1,y1)|R/Y/G 픽셀|같은 source BGRA|센서 km/h|GT km/h|진행 s(m)|
|---|---|---|---|---|---|---|
|35245|[663, 347, 669, 362]|0/0/6|없음|0.000000|0.001152|0.000000|
|35257|[663, 347, 669, 362]|0/0/0|없음|9.784426|10.255198|0.769669|
|35258|[663, 347, 669, 362]|0/0/0|없음|10.944033|11.290644|0.921669|
|35259|[663, 347, 669, 362]|0/0/0|없음|11.601564|11.718299|1.082802|
|35260|[663, 347, 669, 362]|0/0/0|없음|11.590579|11.498938|1.243782|
|35261|[663, 347, 670, 362]|0/0/0|없음|11.110475|10.940717|1.398094|
|35262|[663, 347, 670, 362]|0/0/3|있음|10.410097|10.181566|1.542679|
|35275|[664, 346, 671, 362]|0/0/1|있음|16.287782|16.677776|3.490693|
|35276|[664, 346, 671, 362]|0/0/0|있음|17.213380|17.458808|3.729768|
|35277|[664, 346, 671, 362]|0/0/0|있음|17.552858|17.532266|3.973557|
|35278|[665, 346, 671, 362]|0/0/0|있음|17.168885|16.955568|4.212014|
|35279|[665, 346, 671, 362]|0/0/0|있음|16.317445|16.015256|4.438645|
|35280|[665, 346, 671, 362]|0/0/4|있음|15.280886|14.951016|4.650880|

**13개 모두 공통으로 실제 확인한 값:** 관측 대상 A/static XODR467/session actor33, cache target467/actor33. RGB 및 pose는 같은 source frame/time, raw valid=true/error=null, ROI in-bounds, 기존 freshness 통과. 최종 TrafficSignalObservation은 relevant=true/state=unknown/valid=true이고 Behavior는 EMERGENCY_STOP, mode는 SAFETY_STOP, MotionTarget0m/s·stop_required=true·target point=None, throttle0/brake1, attempted/returned/cycle_completed=true다. 직접 reason은 전부 `unknown_or_invalid_signal`, binding은 `safety`와 해당 reason이다. G1의 원RGB가 GREEN이라는 사실을 최종 UNKNOWN과 혼동하지 않는다.

표에 없는 정밀 원값, source/cache/consume 단조시각, 원본/최종 observation 전체, RouteProgress의 front_s/remaining_m, 모든 cap·reason은 [13표본 전체 JSON](../results/analysis/2026-10-10-pi-initial-signal-stop/initial-13-samples.json)에 있다. 표의 속도·진행·시각은 반올림 표시이며 JSON이 정밀 원값이다. 이름 `RGB_VALID_UNKNOWN` 등은 분석 범주이고 원본 reason과1:1 대응하지 않는다.

### 3개 연속 명령 구간

|제어 frame|표본|첫/끝시각 span(s)|명목 표본×0.05(s)|다음 명령까지 ZOH(s)|
|---|---|---|---|---|
|35245–35245|1|0.000000000|0.05|0.050000001|
|35257–35262|6|0.250000004|0.30|0.300000004|
|35275–35280|6|0.250000004|0.30|0.300000004|

ZOH는 해당 명령이 다음 기록 시각까지 유지된다고 집계하는 방식이다. 총0.650000009686초이며, 첫/끝 timestamp의 span 합은0.500000007451초다. 실제 차량이 정지해 있던 시간·소실된 가속시간·목표 도달 지연과 같지 않다. 13회는 제어 표본 수, 별개의 정지 사건은3구간이다.

## Source 수신·소비·GREEN2 계약

[원측정 연결 검사](../results/analysis/2026-10-10-pi-initial-signal-stop/source-chain-validation.json)에서 초기13개 제어가 사용하는12개 고유 RGB source를 packet(sensor139/1280×720/BGRA8/3,686,400bytes/PAIRED/valid), ENQUEUED callback, 같은 frame/time의 GNSS·IMU, tick 요청과 연결했다. arrival≤enqueue≤collector consume≤signal produced≤cache insert≤control consume의 기록 순서가 유지된다. 실제 픽셀이 현재 저장됐는지와 당시 정상 payload를 받았는지는 구분한다.

source35277은 control35278/35279에서 반복 소비됐다. 두 번째 age0.100000001490초는 기존0.25초 freshness 이내다. source35278의 raw GREEN은 signal 기록에는 있으나 control에는 소비되지 않았다.

|사건|단조시각(s)|의미|
|---|---:|---|
|source35277 cache|25561.171|UNKNOWN 결과 저장|
|control35278 소비|25561.171|source35277 사용|
|control35279 소비|25561.187|source35277 재사용|
|source35278·35279 cache|각25561.234|기록 순서대로 GREEN 저장, 최신값은35279|
|control35280 소비|25561.234|source35279를 첫 fresh GREEN으로 소비|
|control35281 소비|후속 기록|source35280으로 GREEN2 성립|

같은 단조시각으로 반올림된 내부 세부 순서는 로그 행 순서와 코드에 기대며 더 미세한 지연을 만들어내지 않는다. 이 경우 UNKNOWN 명령1개가 더 유지된 사실은 확인된다. 그러나 다른 scheduling에서 얼마나 빨리 가속했을지는 미검증이다. [cache 대응](../results/analysis/2026-10-10-pi-initial-signal-stop/cache-transition.json).

코드 분기는 다음 순서다.

1. `UrbanEgoAdapter.drain_observer()` → `signal_sample()`: static target/같은 source 센서 pose로 ROI를 투영하고 기존 HSV로 raw observation 생성·cache. error가 없으면 색상UNKNOWN도 valid다.
2. `UrbanEgoControl.step()`: target/actor/pose/ROI/error 정합 검사 후 `RouteSignals.observe()` 호출.
3. `RouteSignals.observe()`: 새로운 fresh source만 GREEN count에 반영. UNKNOWN이면0으로 reset, 첫 GREEN이면1. count<2인 GREEN은 제어용 UNKNOWN으로 매핑한다. 동일 source 반복으로 count를 추가하지 않는다.
4. `constrained_target()` → `Behavior.decide()`: relevant UNKNOWN → `unknown_or_invalid_signal` 정지 목표. GREEN1과 rawUNKNOWN의 reason 문자열이 같은 이유다.
5. `Controller.step()`: stop_required 경로에서 integral=0, throttle0/brake1 반환. 후보 전용 적분 해제 분기보다 앞에 있는 공통 정지 경로다.

관련 소스는 [신호 분류](../src/autonomy/m3_signal_color.py), [ROI/픽셀](../src/autonomy/m3_signal_shadow.py), [관측 생성](../src/autonomy/m3_signal_control.py), [GREEN2](../src/autonomy/m3_urban.py), [Urban 연결](../src/autonomy/m3_urban_ego.py), [Behavior](../src/autonomy/behavior.py), [Controller](../src/autonomy/controller.py)다. 이번에 변경하지 않았다.

## RGB·ROI·HSV 원인

기존 정책은 H: RED330–30°, YELLOW30.001–65°, GREEN65.001–170°; S≥0.5/V≥0.3, 최소1픽셀 **및** ROI 비율≥0.01이다. 정확히 한 색만 기준을 통과할 때 그 색이며, 0색 또는 복수색이면 UNKNOWN이다. ROI가 영상 안에 있다는 valid 판정은 실제 켜진 전구를 ROI가 모두 포함한다는 보증이 아니다.

- source35256–35260: R/Y/G=0/0/0, 면적90픽셀(마지막105). 지원색0이므로 UNKNOWN임은 **CONFIRMED**. 픽셀이 없으므로 어두움·채도·영상 위치·실제 신호 전환 중 어느 것이 지원량을 없앴는지는 NOT_VERIFIED다. 전후35255 GREEN2픽셀→35261 GREEN3픽셀만 확인된다.
- source35274: 면적112, R/Y/G=0/0/1. GREEN1픽셀은 HSV 자체를 통과했지만1/112=0.008928571<0.01이다. **최소 비율 미달 CONFIRMED**, 복수색 충돌이 아니다.
- source35275/35276: 면적112, 세 색0. source35277: 면적96, 세 색0. 저장된 같은 source BGRA에서 기존 함수로 동일 결과를 재현했다. ROI 안에는GREEN hue 픽셀 자체도0이었다. 따라서 이 구간을 단순히 S/V threshold가 너무 높았다고 단정할 수 없다.
- 같은 source의 ROI 밖12픽셀 문맥을 읽었을 때 source35274는 ROI 안1/밖6개,35275–35277은 안0/밖7개의 기존GREEN 조건 충족 픽셀이 있었다. 녹색 전구 영역이 y362–364이고 ROI 하단은 **y362 미포함**이다. source35273→35274→35275에서 ROI 안GREEN4→1→0, 이후35278→35279에서2→4로 복귀한다. 같은 영상의 전구와 ROI 경계 어긋남은 확인됐고, 이 문맥값을 제어 입력으로 넣거나 ROI를 넓혀 재판정하지 않았다.

UNKNOWN 10개 제어 중 이미지로 검증 가능한 것은5개 제어/4개 source다. 35277의 반복소비를 두 이미지로 세지 않는다. source35278은GREEN이지만 소비되지 않았으므로 GREEN2를 소급 성립시키지 않는다. 같은 원본을 재분류한 전체 유효 저장이미지는Baseline26/Candidate25개이며 모두 기존 통계·색상과 같았다. [픽셀 진단](../results/analysis/2026-10-10-pi-initial-signal-stop/pixel-diagnostics.json), [같은 시각의 공간 문맥](../results/analysis/2026-10-10-pi-initial-signal-stop/same-frame-spatial-context.json).

![그림 A — 신호·GREEN count·안전정지](../results/analysis/2026-10-10-pi-initial-signal-stop/figures/figure_A_signal_timeline.png)

![그림 D — 같은 source의 실제 픽셀과 원래 ROI](../results/analysis/2026-10-10-pi-initial-signal-stop/figures/figure_D_same_source_roi.png)

그림 D는 원본 BGRA를 같은 시각에서 잘라 최근접 확대하고 원래 ROI를 표시한 **분석용 파생 이미지**다. 새 장면이나 원본 영상이 아니다. 전체 연속 영상은 없다.

## 확인된 원인과 가설

|주장|판정|근거와 한계|
|---|---|---|
|G1 세 표본은 정상 GREEN2 대기|CONFIRMED|rawGREEN/count1→최종UNKNOWN→정지; 별도freshGREEN에서재개|
|첫 G1은 관측 RED→GREEN 변경과 관련|CONFIRMED(관측), 자연 위상 원인 SUPPORTED_HYPOTHESIS|source35243 RED→35244 GREEN. 독립GT주기/elapsed 없음|
|초기UNKNOWN은 모두 실제 신호가YELLOW/RED가 된 때문|저장영상이 있는 구간에서는 REJECTED; 전체GT단정은 NOT_VERIFIED|같은 frame 녹색 전구가ROI아래 존재, 초기 R/Y 지원0|
|세 번째 구간은ROI 내 녹색 지원부족|CONFIRMED|same-frame 픽셀·원래HSV·ROI로 통계 재현|
|ROI 투영과 렌더링된 전구 위치가 어긋남|해당 저장 구간 CONFIRMED|영상 내ROI하단 밖녹색 전구; source/pose시간오류는없음|
|차체 pitch/roll 또는 렌더링 때문에 어긋남|SUPPORTED_HYPOTHESIS|현재 camera_points는yaw/위치만 쓰고평평한카메라가정. 실제rendered회전로그가없어기여량미확정|
|첫UNKNOWN도 같은공간원인|SUPPORTED_HYPOTHESIS|작은ROI·지원량감소패턴유사, 해당5source픽셀없음|
|stale/누락/다른신호혼합이13표본원인|REJECTED(이13표본의저장계약범위)|source/actor/pose/cache/fresh검사모두통과|
|적분 해제가초기안전정지를직접발생시킴|REJECTED(명령수준)|첫정책명령차이35355,모든초기13표본은그이전|
|HSV 알고리즘전반의결함 또는문제없음|NOT_VERIFIED|보수적UNKNOWN과정지는계약대로이나ROI표적포함품질문제가존재|

## 전체 안전정지와 초기13의 관계

|실행|신호|raw 관측|raw valid UNKNOWN|raw invalid|UNKNOWN 안전명령|GREEN1 안전명령|
|---|---|---|---|---|---|---|
|Baseline|A|714|2|1|2|2|
|Baseline|B|903|37|133|19|1|
|Candidate|A|978|14|1|15|6|
|Candidate|B|902|28|133|8|1|

Candidate 전체30=A UNKNOWN15+GREEN1 6+B UNKNOWN8+GREEN1 1. 초기13은A UNKNOWN10+GREEN1 3이고, **나머지A는8(UNKNOWN5+GREEN1 3)**, B는9다. A 전체21을초기13으로 부르지 않는다. source원관측수와control명령수는 합산하지 않는다.

Baseline A의UNKNOWN2는 출발초기가 아니라 정지선부근GREEN재출발 뒤 약48m에서 R/G복수지원으로 생겼다(source59517–59518). Candidate 초기UNKNOWN은약0.77–4.44m에서 지원량부족이다. Candidate의나머지A UNKNOWN5는뒤의황색접근/정지후재출발중 복수색지원과 관련된다. 서로다른접근위치·ROI크기·색상변화구간을빈도만비교해후보의인지성능악화라고부르지 않는다. B는통계만확인하고원인심화분석하지 않았다. B의raw invalid133은사전관측/ROI범위등이며모두controlSAFETY_STOP가아니다.

## Baseline과 Candidate의 출발·신호 차이

|관측 사건|Baseline|Candidate|
|---|---|---|
|최초 raw A|58817 invalid / 다음 58818 YELLOW|35202 invalid / 다음 35203 RED|
|첫 정상 throttle|58851 / t45.453907002, raw YELLOW|35236 / t78.058678258, raw RED|
|첫 후속 색상 변경|source 58857 RED(+0.30s)|source 35244 GREEN(+0.40s)|
|최초 GREEN2 소비|59504 / t78.103907488(+32.65s)|35246 / t78.558678266(+0.50s)|
|A 정지 뒤 GREEN2|59504|36152 / t123.858678941|
|A 관련성 종료|59531 / t79.453907508(+34.00s)|36180 / t125.258678962(+47.20s)|

두 실행의 첫 pose(자기 위치와 자세)·요청속도·경로는 같지만 **출발 시 관측된 신호 이력은 이미 달랐다**. 초기 RED/YELLOW에서도 정지선이 멀어 기존 신호 속도 cap(상한)이 20km/h보다 높으면 CRUISE할 수 있다. 이번에는 색상 변경 뒤 GREEN1 확인 대기가 정지 목표를 만들었다. 이는 적색 정지선 통과를 허용한 동작이 아니다.

독립 GT 색상·위상 시간 기록이 없어 ‘자연 신호 주기의 위상이 정확히 몇 초 달랐다’고 계산할 수 없다. 최초 관측 색상 변경과 A 정지 후 GREEN2 같은 사건을 기준으로만 정렬한다. 두 실행의 절대 simulation time(시뮬레이션 시간)이나 frame을 같은 주행 상태로 간주하지 않는다. 첫 throttle을 기준으로 한 아래 관측값 대조 역시 인과 효과의 추정은 아니다.

|첫 throttle 후(s)|Baseline 진행(m)|Candidate 진행(m)|Baseline GT(km/h)|Candidate GT(km/h)|
|---|---|---|---|---|
|0.00|0.000000|0.000000|0.000000|0.000000|
|0.45|0.000000|0.000000|0.001152|0.001152|
|1.05|0.962471|0.769669|12.187746|10.255198|
|1.95|5.274819|3.490693|17.985719|16.677776|
|2.25|6.773736|4.847901|17.946842|13.839695|
|4.50|18.220759|15.667086|20.025945|18.402740|
|5.95|26.037204|23.135684|18.386113|20.781756|
|6.05|26.551555|23.732844|18.582419|21.668653|

## PI 상태와 명령 재구성

기존 `analyze.py`는 CARLA/rclpy/torch/rfdetr import를 차단하고 순수 모듈만 호출했다. 저장된 source를 자료형이 지정된 observation으로 복원하고, `UrbanEgoControl.step()`의 16개 필드(신호·GREEN count·진행·cap·target·mode·command 등)를 실제 JSON과 대조했다. Baseline 1,691행과 Candidate 1,956행에서 차이 0, source 연결 오류 0이었다. 각 STARTUP 4개를 제외한 Controller 호출은 1,687+1,952=3,639개다. 유효 ROI 재투영도 1,483+1,746=3,229개가 일치했다. 이는 **과거 입력 재생 검사**이며 새 actual이 아니다. [검증 결과](../results/analysis/2026-10-10-pi-initial-signal-stop/validation.json).

첫 번째와 두 번째 정지 구간 직전의 저장 적분은 0이었다. 초기 출력 포화로 적분 저장이 억제됐기 때문이다. 세 번째 구간 직전인 35274에서 적분이 0.152227562까지 누적됐지만, 35275의 공통 stop 분기에서 0으로 초기화됐다. 13개 표본을 처리한 직후의 적분은 모두 0이다. 복귀 frame 35246/35263은 적분 0·throttle 1, 35281은 적분 0→0.080756274·throttle 0.902855144다. 적분과 P/I는 직접 로그가 아닌 재구성 값이며, 실제 속도와 명령은 관측값이다.

후보 입력을 Baseline Controller에 공급한 **open-loop 명령 대조(저장된 차량 궤적을 고정한 비교)**에서, 35355 이전 119개 Controller 호출의 steer/throttle/brake/stamp가 원본과 동일하다. 전체 정책 명령 차이는 90개이며 최초 차이는 35355다. 첫 차이에서 후보는 저장 적분 1.853172615를 해제해 throttle 0/brake 0.010586362를 계산한다. 같은 입력의 Baseline은 throttle 0.322984708/brake 0을 계산한다. **초기 안전정지 13표본 이후에야 정책 차이가 나타났다.**

Candidate frame 35355에 해당하는 각 실행의 첫 throttle+5.95초 시점에, 경로 진행은 이미 Baseline 26.037204m/Candidate 23.135684m, GT 속도는 18.386113/20.781756km/h였다. 따라서 서로 다른 궤적의 신호·속도·적분 상태를 정책 효과와 구분해야 한다. 이 명령 대조로 Baseline을 실제 재주행했을 때의 속도나 최고값을 예측하지 않는다. [후보 시계열/명령 대조](../results/analysis/2026-10-10-pi-initial-signal-stop/candidate-series.json), [궤적 대조](../results/analysis/2026-10-10-pi-initial-signal-stop/trajectory-alignment.json).

![그림 B — 초기 속도와 명령·적분](../results/analysis/2026-10-10-pi-initial-signal-stop/figures/figure_B_speed_command_integral.png)

## 공식 비교가 불완전해진 정확한 이유

첫 throttle은 35236/t78.058678258, 첫 안전정지는 35245/t78.508678265다. 최초 연속 CRUISE는 9표본으로, 관측 구간은 0.400000006초, 다음 안전 명령까지는 0.450000007초이며 진행은 약 0m다. 이후 정상 구간은 첫 throttle 기준 +0.50–1.05초, +1.35–1.95초, +2.25–9.30초로 분리된다. 마지막 구간은 이미 s=4.847901m/GT 13.839695km/h에서 시작하므로 ‘출발 0부터 동일한 40.1m 구간’을 대체하지 못한다.

Baseline은 171표본/s=0–40.057888m였고, 다음 s=40.334171m까지 8.550000127초로 초기 공간 구간을 포괄했다. **안전정지 13개가 존재한다는 사실 자체가 배제 이유는 아니다. 발생 위치·시점·목표속도 0 전환이 사전 연속성 조건을 깨뜨렸다.** 재정렬·안전 표본 제거·사후 평가창 변경은 하지 않았다. 고정 평가 파일은 기존 actual checks의 원본 해시를 유지한다.

최초 PI 해제/GT 20km/h 도달은 35355(+5.950000089초), GT 최고속도는 35357(+6.050000090초)에서 관측됐다. 참고 비교에서 Baseline→Candidate의 GT 최고속도는 22.040094→21.668653km/h, 센서는 22.019349→21.666138km/h다. 초기 초과 ZOH는 1.85→0.40초, 전체 초과는 1.85→0.80초, 도달시간은 4.50→5.95초, MAE는 1.396892→1.914301, RMSE는 1.514676→2.119610km/h다. **관측 성능 미달과 통제된 인과 비교의 미성립은 동시에 존재한다.** 제동 명령 ZOH 0.65초를 도달시간 차이 1.45초의 원인 기여량으로 간주해 빼거나 더하지 않는다.

![그림 C — 실제 궤적과 연속 비교구간](../results/analysis/2026-10-10-pi-initial-signal-stop/figures/figure_C_comparison_eligibility.png)

그림의 속도·위치는 실제 표본점이며, 명령은 ZOH, 적분은 재구성 값으로 명시했다. 새 측정값을 보간하지 않았다. PDF/SVG도 같은 이름으로 보존한다.

## 다음 비교실험 설계 — 제안만, 미구현·미실행

**추천은 B: 같은 Town02의 신호 없는 직선에서 속도 응답을 분리하고, Urban Endpoint로 통합 회귀를 별도 수행한다.** 대표 평가환경 A 도시형/B 다차선의 범위를 변경하거나 세 번째 대표 환경을 추가하는 것이 아니다. 제어 알고리즘 검사용 시험조건이다.

|항목|A. 기존 Urban 자연 신호|B. 전용 직선+Urban 회귀|
|---|---|---|
|재사용|기존 runner/config 대부분 재사용|동일 차량/센서/Controller/명령·cleanup 재사용. 별도 시험 route/설정·최소 연결 코드 필요|
|통제 가능|지도·차량·시드·출발 pose·정책·dt|왼쪽 항목+신호/교차로 비개입과 일정한 목표속도 평가창|
|통제 한계|자연 위상·RGB 처리 지연·GREEN1 개입은 통제 보장 불가|센서·구동기 초기 상태/실행 일정·물리 응답 차이는 계속 검사 필요|
|PI 단독 효과 분리|연속 평가창이 성립한 쌍에 한해 제한 비교. 선택 편향 위험|목표·경로 cap 간섭을 사전 제거하면 더 공정|
|첫 파일럿 실행 부담|최소 2회이나 유효 쌍은 0일 수 있음|새 Baseline 1회+Candidate 1회=2회. 채택 전 Urban 회귀 별도 최소 1회|
|벽시계 시간|신호 대기·미평가 run으로 증가 가능|직선 주행은 짧을 수 있으나 새 실행의 벽시계 시간은 미측정. 준비 비용 존재|
|구현 부담|작음. 인지 문제 수정 없이 유효 평가창을 보장하지 못함|route/계약 검사 추가 부담 있음. Controller/HSV 튜닝 불필요|
|공정성/재현성|모든 시도·신호 조건·미평가 분모 공개 필수|동일 조건 manifest와 쌍 비교, 후속 반복으로 재현성 확인|
|Urban 회귀|해당 실행에서 동시에 관측. 자연 이벤트가 발생하지 않을 수 있음|속도시험 통과와 독립. 신호/회전/Endpoint 유지는 반드시 별도 검증|

### A를 유지할 경우의 사전 규칙

첫 throttle 기준 0–40.1m/target 20km/h/연속 CRUISE를 그대로 고정한다. GREEN2/UNKNOWN 등이 중간에 개입하면 제어 평가창은 NOT_EVALUATED이며, 기능·안전 결과는 별도로 판정한다. 자연 신호를 조작하거나 GREEN을 기다린 뒤 유리한 시점에 출발시키거나 시작점을 사후 이동하지 않는다. 신호색/초기 센서 상태를 공변량(결과에 영향을 줄 수 있는 함께 기록할 조건)으로 남길 수 있지만, GT 위상의 완전한 동일성은 보장하지 못한다.

파일럿은 **1쌍(각 1회)처럼 시도 수를 승인 전에 고정**하고, 미평가이면 유효 쌍 0/1을 보고한다. 성공 평가창이 나올 때까지 재시도하지 않는다. 본평가 횟수 N은 파일럿 실행시간·분산을 확인한 뒤, 본평가 실행 전에 확정한다. 사전 차단/실제 시도/유효 쌍/성능 FAIL/안전 FAIL/미평가 수를 모두 공개하며, 성공률 분모에서 실행 실패를 조용히 빼지 않는다. 반복 시 BC/CB 순서를 미리 균형 있게 배치한다.

### 추천 B의 구체적인 초안

1. **오프라인 준비:** 같은 Town02에서 신호/교차로/차선변경/선행차가 평가창에 개입하지 않는 직선을 선정한다. 위치·도로 ID·길이는 아직 NOT_VERIFIED이며 새 설정은 작성하지 않았다. 단순히 현재 A 신호를 무시하는 방법은 금지한다. 정적 route/corridor에서 유효한 신호가 없음을 검증하고 source/valid/time 계약을 유지한다.
2. **평가창:** 최초 정상 적용 throttle>0 시점을 t0로 삼고, 경로 0–40.1m를 고정하며 최종 target 20km/h를 전 구간에서 확인한다. Endpoint 감속은 평가창 밖에서 시작해야 한다. 현재 종점 cap 식을 기준으로 평가창 끝 40.1m에서 남은 길이가 최소 약 10.538066m이어야 20km/h를 제한하지 않는다. 따라서 **60m 이상 직선**은 선정 후보 조건일 뿐, 현재 지도에 적합한 구간이 있다는 검증 결과는 아니다. 길이/경사/곡률/도로 폭/차체 경계를 오프라인으로 확인한다.
3. **쌍 조건 고정:** CARLA 0.9.16, lincoln.mkz_2020, 20km/h, GNSS/IMU N0와 기존 센서 속도, 기존 PI gain/출력/조향, dt=0.05/no-catch-up, 같은 map hash/route/pose/weather/seed, 동일 센서 준비·STARTUP 절차와 초기화 상태를 manifest로 고정한다. 정책 키만 Baseline/후보로 다르게 한다. 같은 시드만으로 같은 궤적을 보증하지 않는다.
4. **실행 준비 gate(통과 조건) 초안:** t0에서 양쪽 속도≤0.2m/s, 각 위치의 spawn 거리≤0.05m/차이≤0.05m, yaw 차이≤0.5°/속도 차이≤0.05m/s, READY·fresh·same-frame, 다른 actor 없음, 신호/곡률/endpoint cap 비개입을 요구한다. 이는 **새 시험의 검토용 사전조건**이며 기존 주행의 안전기준을 수정하는 것이 아니다. 수치는 실제 실행 승인 전에 확정하고 결과를 본 뒤 완화하지 않는다.
5. **평가지표:** 이번 후보의 기존 검토 기준인 GT/센서 peak≤21km/h, GT>20 ZOH≤1초, 최초 GT≥20km/h 도달시각−t0≤5초, 불필요한 제동 0, 직접 전환 1초 창<4/센서 초과 episode 경계≤2를 새 실험계획에 명시한다. MAE/RMSE는 새 쌍의 Baseline 대비 각각 소수 6자리에서 악화되지 않을 것을 제안하며, 이 비교 정의는 두 run 전에 고정한다. 이전 Baseline 1회의 1.396892/1.514676은 참고값으로 병기하고 과거 판정은 수정하지 않는다.
6. **판정 시점/실패:** source/actor/설정/기하 gate 실패는 주행 전 BLOCKED다. 실행 중 안전사건·invalid·timeout/cleanup 실패는 실행 FAIL로 보존한다. 정상 경로인데 GT 20km/h에 도달하지 못하면 도달 FAIL/tracking 미정의로 표시하고, 미평가를 이유로 숨기지 않는다. 예기치 않은 제약이 평가창을 끊으면 그 시점에 연속성 실패를 고정 기록하고 원인을 구분한다. 계획한 평가창을 바꾸지 않으며, 모든 run에 전체 peak·안전사건을 남긴다.
7. **실행 횟수:** 최초 파일럿은 새 Baseline 1회+Candidate 1회=고정 1쌍을 제안한다. 기존 Urban 원본을 새 직선 Baseline으로 대용하지 않는다. 둘 중 하나가 실패/미평가여도 자동 보충하지 않는다. 파일럿 한 쌍은 통계적 우월성·최종 90% 성공률의 증거가 아니다. 본평가 쌍 수 N은 파일럿 시간·분산 검토 뒤 별도 실행 승인 전에 고정하며, 쌍별 차이와 전체 시도 분모를 함께 보고한다.

새 직선 Baseline은 사용자 추가 승인이 필요하며 이번에는 실행 0회다. 정확한 벽시계 시간도 NOT_MEASURED다. Baseline/Candidate 정책 키만 바뀌었는지 검사하고 두 run의 원본을 각각 독립 보존한다. 예상하지 못한 차이가 있으면 단순 차분을 정책의 인과 효과로 해석하지 않는다.

### Urban Endpoint 별도 회귀

속도시험에서 채택 가능성이 확인돼도 기존 Urban 기능 보존은 별도로 검증한다. 후속 승인 시 기존 213점/Town02/20km/h/ego-only/자연 신호 조건을 유지하고 정책만 후보로 명시한다. 검증 순서는 A RED에서 양쪽 속도≤0.2m/s를 1초 이상 유지→fresh GREEN2→재출발→약 90° 좌회전→B RED에서 같은 정지 조건→GREEN2/B 통과→Endpoint다. 종점의 각 평면거리≤0.5m·잔여 절댓값≤0.5m·양쪽 속도≤0.2m/s를 1초 이상 유지, 차체의 승인 corridor(기존 평가 여유≥0.4m), 정상 명령 적용·collision/관측 적색위반/INVALID/ABORT 0, cleanup/복원/runner·server exit 0/포트 해제 기준을 유지한다.

자연 RED가 발생하지 않으면 해당 항목은 NOT_EXERCISED이며 통합 PASS로 판정할 수 없다. 실패 후 자동 재실행도 하지 않는다. A/B 신호와 기능시험을 분리한다고 GREEN2/UNKNOWN 안전정책을 완화하지 않는다. 기존 후보 actual 기능 PASS는 원본으로 보존할 결과이며, 새 시험조건의 속도성능 PASS를 대용하지 않는다.

## 수행·보존 및 다음 승인 하나

복구 후 기존 analysis/details/plots/verify_sources를 다시 실행하지 않았다. `recovery/audit_saved.py`, `audit_assets.py`는 새 무결성 검사이며 각각 exit 0이다. 새 보고서 작성과 문서 누적·최종 감사를 수행했다. 실제 명령은 `D:/CARLA/client-check/Scripts/python.exe -B -X utf8`로 분석자료를 검사하고, 기존 번들 Python으로 이미지 디코딩을 검사한 것이다. 이번 CARLA 서버/클라이언트/tick/actual은 0회이며, 추론/설치/기능 코드·설정 수정/튜닝/commit/push/Notion 갱신도 하지 않았다.

[최종 보존 감사](../results/analysis/2026-10-10-pi-initial-signal-stop/recovery/preservation-after.json)에서 기존 1,103개 파일과 복구 전 분석 57개 파일을 대조한다. 승인된 5개 문서의 누적 외에는 변경이 없고, 각 문서의 이전 원문 전체를 보존한다. 기존 소스·설정·테스트·raw·보고서·고정 평가기준은 그대로다. 과거 FAIL·10/2 제한 PASS·10/3 DEMO·10/10 Baseline Endpoint PASS·후보 offline A/actual 기능 PASS·종합 D를 유지한다. M0/M1/M2의 정의된 범위 완료, M3 전체/M4/M5 미완료, curve lead RESEARCH/PAUSED도 유지한다. 35km/h는 미달성 목표이고, 대표 환경은 A/B 2개다. 정상 IN_ODD 성공률 90%는 최종 목표이며 본 반복 횟수는 파일럿 이후 확정한다.

**다음 승인 요청 하나:** 추천 B의 **신호 없는 직선 PI 비교시험을 위한 오프라인 시나리오·설정·검증 구현**이다. 포함 범위는 지도 정적 선정/신호 비개입·cap 비개입 gate, 동일 조건 manifest, 평가지표·실패 분류의 오프라인 검사, 기존 기능 회귀다. Controller/Behavior/HSV/GREEN2/freshness 정책 변경·튜닝·CARLA 접속/주행·설치는 제외한다. 최소 완료 기준은 정적 기하와 입력/출력 계약 검증, 두 정책의 차이가 한 키인지 확인, 빈 결과/미도달/신호 개입의 FAIL·미평가 구분, 기존 증거 보존이다. actual Baseline/Candidate 쌍과 Urban 회귀의 실행 승인은 이 구현 결과를 검토한 뒤 별도로 받는다. **이번에는 이 설계안까지만 작성하고 멈춘다.**

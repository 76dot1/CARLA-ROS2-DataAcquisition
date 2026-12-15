# M3 Urban PI 후보 1 — 실제 1회 결과

## 최종 판정

**종합 D — BLOCKED / NOT_EXERCISED: 실제 실행은 1회 완료했으나, 필수 속도 비교 구간이 확보되지 않아 효과 검증 불완전.** 실행 전 차단(BLOCKED_PRECHECK)이 아니다.

- **실제 주행 기능: PASS.** A/B RED 정지·GREEN2 재출발·좌회전·Endpoint 연속정지·안전감독·명령 적용·정리·복원·서버 정상 종료를 확인했다.
- **PI 비교 성능: NOT_EVALUATED / NOT_COMPARABLE.** 실행 전에 고정한 ‘첫 정상 throttle부터 연속된 초기 CRUISE’에 A 신호 안전정지가 개입했다. 비교 시작점을 뒤로 옮기거나 안전정지 표본을 제거해 합격시키지 않았다.
- 전체 실제 최고속도도 GT **21.668653260**, 센서 **21.666138482km/h**로 21.0km/h 상한을 넘었다. 속도 개선 성공이나 후보 채택을 선언하지 않는다.

사용자 분류 B는 유효한 비교구간에서 제어성능을 판정할 수 있을 때에 해당한다. 이번에는 그 선행조건이 충족되지 않아 D로 분류하고, 관측된 수치상 미달을 아래 참고 비교에 숨김없이 남긴다. 공식 제어성능 항목은 모두 NOT_EVALUATED이며, 주행 기능 PASS와 구분한다.

[최종 판정 JSON](../results/m3/m3urban-20261010-endpoint-pi-release-01-checks/final-assessment.json), [기능 판정](../results/m3/m3urban-20261010-endpoint-pi-release-01-checks/assessment.json), [고정 기준에 따른 비교](../results/m3/m3urban-20261010-endpoint-pi-release-01-checks/speed-comparison.json).

## 실행 횟수와 환경

새 `m3urban-20261010-endpoint-pi-release-01` **runner 1회**, 서버1개, 재시도0, Baseline 추가실행0. CARLA0.9.16/Windows Python3.12.14, Town02/lincoln.mkz_2020/기존213점·109.140007249m 경로/요청20km/h/ego-only/Endpoint/자연 신호/기존renderer·spectator-follow를 사용했다. Lead/RF-DETR/연구센서 OFF, GNSS/IMU·RGB·전방Radar 기존 수집 경로, N0/seed·spawn을 유지했다.

시작 HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`, modified11/untracked97/staged0/lock0. 원격 GitHub main **NOT_VERIFIED**. 소스·설정·기존 테스트의 예상하지 못한 변경은 없었다. 실행 전287파일 manifest를 저장했고 실행 후 변경0을 확인했다.

이번 사용자 승인에 따라 수행했다. 기존 actual 승인을 재사용하지 않았다. 사용자가 ‘관찰할 준비가 됐습니다’라고 응답한 뒤 화면·콘솔 표시를 확인하고 시작했다.

|실행 증거|값|
|---|---|
|서버 실행파일|`D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`|
|새 서버 PID / UTC 생성|18584 / 2026-10-10T06:03:54.3570154Z|
|runner PID / UTC 시작·종료|3076 / 06:06:07.695517 → 06:08:20.309476|
|실제 wrapper 벽시계 시간|132.531s|
|control 시뮬레이션 시간|97.800001457s|
|명령 시도/반환/완료|1956 / 1956 / 1956|
|tick 요청|2006회, 예외0, 최소 요청 간격62ms, 기존 NO_CATCH_UP 유지|
|서버 정상 종료 관찰|15:08:41.2650106 KST / exit0|
|화면 FPS|NOT_MEASURED; simulation/wall 비율을 FPS로 부르지 않음|

기존 launcher의 최초 API 지도는 Town10HD_Opt였고, 빈 actor 상태를 확인한 뒤 기존 SessionObserver의 prepare_town02로 같은 서버에서 Town02를 준비했다. 준비 중 차량 생성/tick0. A/B의 현재 XODR467→actor33, XODR461→actor44를 새 조회로 확인했다. 숫자가 과거와 같더라도 과거 ID를 재사용한 것이 아니다. runner에서도 다시 binding을 기록했다. 신호 상태/시간/actor 배치 변경0, 신호 색을 기다리기 위한 추가 대기0.

## 사전 검사와 고정 평가 기준

465PASS 결과 당시 파일과 현재 파일을 해시로 비교했다. 그465개를 이번에 전부 재실행한 것은 아니다. 이번에는 **후보 연결·계약27개 PASS, 설치지도1개 PASS**, 각 exit0이다. 이전 Baseline 재현3341명령 차이0 결과와 산출물 해시도 유지됐다. 지도213점·승인 connector·정지선·종점 차체 조건을 검사했다. 종점 허용오차의 모든 자세가 도로안전 범위인 것은 아니므로 기존 차체 guard를 그대로 사용했다.

사전 프로세스 조회는 제한 권한에서 CIM 접근 오류(exit1)가 발생했다. 빈 목록을 PASS로 쓰지 않고 허용된 읽기 권한으로 재확인해 CARLA/주행클라이언트/포트 점유 없음, C 약25.49GiB/D 약181.67GiB 여유를 확인했다. 시스템 설정·설치 변경은 없었다.

[실행 전 평가 파일](../results/m3/m3urban-20261010-endpoint-pi-release-01-checks/evaluation-criteria.json)의 SHA256은 `da9a0cb51ebe4667905acd4ce68f01fa8f52d9c5f284647d7836c193e24b93fb`이며 실제 시작·후처리·종료 감사에서 같음을 확인한다.

|항목|고정 정의|
|---|---|
|속도 비교 구간|첫 정상 적용 throttle>0부터 연속 정상 CRUISE, 경로0–40.1m, 최종target20km/h. 더 이른 신호 개입이면 NOT_COMPARABLE|
|최고속도|위 구간 GT/센서 각각≤21.0km/h. 전체 최고도 별도 보고. 21은 평가 상한이며 새 제어 clamp를 추가하지 않음|
|초과 ZOH|GT>20 표본부터 다음 실제 tick 시각까지의 길이 합≤1s. 마지막 원본 행 뒤 시간을 만들어 더하지 않음|
|도달|최초 정상 적용 양의 throttle 시각→최초 GT≥20 시각≤5s. 센서 도달은 별도 기록|
|추종|각 실행의 최초 GT≥20부터 같은 구간 끝까지 표본 MAE/RMSE. 소수6자리 반올림 후 각각≤1.396892/1.514676km/h. 미도달/빈 결과 PASS 금지|
|불필요 제동|정상 초기 직선에서 센서·GT 모두target−0.5km/h 이하인데 brake>0인 표본·연속 에피소드0|
|진동|연속 두 행의 throttle>0↔brake>0 직접 전환. 최소 크기 기준은 엄격한>0, 별도 deadband 없음. 중립0 제외. [t,t+1s) 창<4회, 센서≥target 연속 에피소드 진입·이탈 경계 합≤2회|
|정착|±0.5km/h 내 연속1초는 진단 항목. 미정착/미관측 구분, 새 필수조건으로 승격하지 않음|
|신호/차체/Endpoint|기존 A/B RED 양쪽속도≤0.2m/s≥1s/GREEN2, 승인좌회전/차체 최소여유≥0.40m, 종점각거리·잔여≤0.5m/각속도≤0.2m/s≥1s/정상명령·정리|
|안전/종료|collision/적색위반/control INVALID/ABORT0, cleanup·복원·runner/server exit0·포트해제|

## 실제 후보 적용 증거

실제 JSON 옵션은 boolean 키가 아니라 `controller_integral_policy: "release_positive_on_target"`다. 기존 Endpoint 설정에 이 키 하나만 추가된 전용 설정을 사용했다. 전용 설정 SHA256은 `4e4b62bd14a1df8bde2a772d9734c7381fe9ba068d54ebc23a95acbc0c0cc293`이다. `execute()`가 이를 검증하고 `Controller(..., integral_policy=...)`에 전달한다. 기본 Controller는 여전히 `baseline`이다.

이번 연결 테스트는 실제 Controller 생성자의 전달값과 result/control row의 정책명을 확인했다. actual의 `scenario.json`, `controller-policy.json`, `result.json`, **모든1956 control row**에도 후보 이름이 기록됐다. 원본 명령을 실제 후보 코드로 다시 계산한 **1952개 Controller 호출이 수치·stamp까지 정확히 일치**했다(STARTUP4개는 원래 우회). Baseline 원본도1687개를 별도로 재계산해 일치했다.

gain0.55/0.18·적분±2·포화·조향·신호·센서·속도 cap·경로·차체·Endpoint·cleanup 코드는 오프라인 검증 이후 변경0. PI 내부값은 직접 기록하지 않았으므로 아래 I/P/effort는 사후 재구성이다. 로깅 구조도 이번 실행을 위해 바꾸지 않았다.

## 실제 시간 순서

시각은 CARLA simulation timestamp다. 아래 상대시각의0은 첫 정상 throttle frame35236이다.

|사건|frame|시각(s)|관측|
|---|---:|---:|---|
|첫 정상 throttle|35236|78.058678258|target20, sensor0, GT0km/h, throttle1|
|첫 안전제동|35245|78.508678265|GREEN1, throttle0/brake1, 진행거리약0m; +0.45s|
|초기 추가 안전정지|35257–35262|79.108678274–79.358678278|UNKNOWN5표본+GREEN1 대기1표본|
|초기 추가 안전정지|35275–35280|80.008678287–80.258678291|UNKNOWN5표본+GREEN1 대기1표본|
|GT/센서 최초20도달·GT초과·첫적분해제·정상보정제동|35355|84.008678347|첫throttle 이후5.950000089s|
|GT/센서 최고|35357|84.108678348|21.668653260/21.666138482km/h, target20, throttle0/brake0.262208243|
|첫20초과 마지막/다음20이하|35362 /35363|84.358678352 /84.408678353|해당 초과8표본, ZOH0.400000006s|
|A 정상 RED 정지|35506–36150|91.558678459–123.758678939|양쪽속도≤0.2m/s 연속32.200000480s|
|A GREEN1→GREEN2 재출발|36151 /36152|123.808678940 /123.858678941|GREEN1 안전정지 후 fresh GREEN2, throttle1|
|A 관련성 종료/retire|36180|125.258678962|후속 B 관측 단계|
|승인 교차로 통과 구간|36248–36381|128.658679012–135.308679111|road224/junction188 통과|
|B 정상 RED 정지|36484–37056|140.458679188–169.058679614|연속28.600000426s; Endpoint 조기 성공 처리 없음|
|B GREEN1→GREEN2 재출발|37057 /37058|169.108679615 /169.158679616|GREEN2 뒤 정상 진행/Endpoint cap|
|B 통과/retire|37082|170.358679634|양 신호 통과 완료|
|Endpoint 정상정지 hold|37167–37187|174.608679697–175.608679712|21표본,1.000000014901s, 최종속도0/0|

고정 비교 구간은35236–35244의9표본 뒤35245에서 처음 끊겼다. 출발점을35246 또는35281로 옮기지 않았다. 따라서 정상 초기 직선 전체가 성립하지 않는다. `speed-comparison.json`의 짧은 첫 조각 최대값은 전체 후보 최고속도가 아니며, 그 값으로 합격시키지 않았다.

[주요 속도 사건의 전체 값](../results/m3/m3urban-20261010-endpoint-pi-release-01-checks/speed-event-details.json)에 각 시점의 frame/time, 최종 목표·센서·GT 속도, throttle/brake, 진행거리, mode, 모든 cap·최종 제한 이유·실제 정책을 함께 기록했다. cap의 단위는 m/s이고 속도 비교 필드는 km/h다. [전체 시계열](../results/m3/m3urban-20261010-endpoint-pi-release-01-checks/candidate-speed-series.json)에서 전후 표본을 확인할 수 있다. I/P/effort 등 재구성 필드는 실제 관측 필드와 별도 표기했다. 설명용 초기 구간에도 1초 정착이 없어 안정 유지 사건을 만들어 넣지 않았다.

## 원본에서 각각 계산한 참고 비교

아래는 별도 [diagnostic-comparison.json](../results/m3/m3urban-20261010-endpoint-pi-release-01-checks/diagnostic-comparison.json)의 **설명용 공간 구간 비교**다. 첫 throttle 기준 경로0–40.1m의 정상target20 표본을 집계하되 실제 안전정지 개입도 따로 전부 남겼다. 고정한 연속 CRUISE 평가를 대체하지 않으며, 후보의 순수 PI 효과로 해석하지 않는다.

|지표|저장 Baseline actual|이번 Candidate actual|
|---|---:|---:|
|전체 GT 최고(km/h)|22.040094010|21.668653260|
|전체 센서 최고(km/h)|22.019349353|21.666138482|
|초기 공간구간 최대20초과(km/h / %)|2.040094010 /10.200470%|1.668653260 /8.343266%|
|초기 공간구간 GT>20 ZOH(s)|1.850000028|0.400000006|
|전체 주행 GT>20 ZOH(s)|1.850000028|0.800000012|
|첫 throttle→최초 GT20(s)|4.500000067|5.950000089|
|첫 throttle→최초 센서20(s)|4.550000068|5.950000089|
|도달 후 초기 공간구간 MAE(km/h)|1.396892320|1.914300515|
|동 RMSE(km/h)|1.514675852|2.119610154|
|정상 CRUISE 직접 가속↔제동 전환|0|2|
|정상 CRUISE 1초 최대전환|0|2|
|안전정지도 포함한 초기 직접전환 /1초 최대|0 /0|8 /4|
|정상 초기구간 불필요 brake 표본·에피소드|0 /0|0 /0|
|±0.5km/h 띠 최장 연속 span(s)|0.100000001|0.100000001|
|1초 정착|NOT_SETTLED|NOT_SETTLED|
|A RED hold(s)|20.900000311|32.200000480|
|B RED hold(s)|26.500000395|28.600000426|
|좌회전 방향 변화(deg)|90.040351868|90.020774841|
|차체 최소여유(m)|0.443895296|0.443397767|
|최종 센서/GT 종점 평면거리(m)|각0.249176072|각약0.247589114|
|최종 센서/GT 경로잔여(m)|각약0.249176010|각약0.247589107|
|최종 속도(m/s) /연속정지(s)|0·0 /1.000000015|0·0 /1.000000015|
|SAFETY_STOP 표본|24|30|
|control INVALID /ABORT /collision|0 /0 /0|0 /0 /0|
|명령 시도/반환/완료|1691/1691/1691|1956/1956/1956|
|runner/server exit|0/0|0/0|

최고값과 시간은 각 원본에서 독립 계산했다. 원본 파일 해시는 [입력 manifest](../results/m3/m3urban-20261010-endpoint-pi-release-01-checks/analysis-input-manifest.json)에 있다. 서로 다른 frame의 차량 상태를 동일하다고 가정하지 않았다. 자연 신호 대기시간 차이 때문에 전체 simulation time을 맞춰 성능을 비교하지 않는다.

![실제 속도·재구성 적분·명령 비교](../results/m3/m3urban-20261010-endpoint-pi-release-01-checks/figures/actual_speed_pi_commands.png)

![후보 전체 주행](../results/m3/m3urban-20261010-endpoint-pi-release-01-checks/figures/candidate_whole_run.png)

같은 이름의 PDF/SVG도 보존했다. 첫 그래프는 첫 throttle에 정렬한 실제 궤적을 보여주는 설명용 그래프다. 같은 상대시각이라도 경로 위치·신호가 다를 수 있고, 끝부분은0–40.1m 비교범위를 벗어난 점도 포함한다. I는 재구성, 속도와 명령은 실제 기록임을 구별했다.

## 원인·부작용과 안전정책

**직접 확인:** 초기 안전정지13표본은 GREEN1 대기3 + UNKNOWN10이다. 모두 throttle0/brake1이었다. 첫적분해제35355보다 먼저35245/35257–62/35275–80에서 발생했으므로 이 초기 중단을 후보 해제 분기의 결과라고 할 수 없다. source age는0.05s, 일부0.10s로 기존 freshness 범위 안이었다. 오래된 입력을 정상인 것처럼 바꾼 흔적이나 control INVALID는 없다.

**아직 미확정:** 초기 A UNKNOWN의 영상·ROI·HSV 원인과 자연 신호 위상/수집 타이밍의 정확한 기여. threshold를 완화하거나 프레임을 버리지 않았다. 이 중단 때문에 출발과 적분 상태 이력이 Baseline과 달라졌으므로, 도달 지연5.95s와 MAE/RMSE 악화를 후보 정책 하나의 인과효과로 단정할 수 없다.

최고 frame35357에서 P=−0.254548935, 재구성 적분−0.042551712, I기여−0.007659308, effort−0.262208243 → throttle0/brake0.262208243이다. 양의 I가 음의 P를 이겨 가속을 남기는 과거 원인은 이 순간 존재하지 않았다. 그러나 첫 정상보정제동35355 이후에도35357까지 속도가 증가했으므로 조건부 잔량 해제만으로 최고속도21 이하를 보장할 수 없다. 이0.10s를 고정된 액추에이터 지연으로 단정하지 않는다.

초기 정상 CRUISE 교정 전환은2회였지만, 안전정지 포함 전체는8회/1초 최대4회였다. 이를 PI 진동이 전혀 없었다고 축소하지 않으며, 신호 안전정지에서 생긴 전환과 속도오차 교정 전환을 분리한다. 정상 초기구간의 불필요 brake0은 제한된 정의의 결과다. 회전 중 제동4표본(Baseline19표본)은 별도 구간 수치이며 자연 관측 차이가 있어 단순 개선으로 부르지 않는다. 교차로 GT 최고11.615228km/h, 최대 |steer|0.279141이다.

A GREEN2 후 센서0.2m/s 초과까지 약0.30s(Baseline0.35s), B는약0.30s(동일)로 실제 재출발을 확인했다. 단일 실행의 수십ms 차이로 재출발 성능 향상을 주장하지 않는다.

전체 SAFETY_STOP30=A UNKNOWN15/A GREEN대기6/B UNKNOWN8/B GREEN대기1. Baseline24=A UNKNOWN2/A GREEN대기2/B UNKNOWN19/B GREEN대기1. UNKNOWN 횟수 감소만으로 신호 인식 개선을 주장하지 않는다. 후보 raw signal observation1880개 중 invalid134개(SOURCE_OR_POSE_MISMATCH1, OUT_OF_VIEW_ROI133), Baseline1617개 중 invalid134개로 별도 존재한다. 사전관측/무효 raw와 제어에 반영된 유효 신호를 구분하며 control INVALID0과 혼동하지 않는다. source/frame/time join 오류0, 관측 안전정지의 불안전 throttle0, 중대 센서고장 주입은 NOT_EXERCISED다.

## 신호·경로·종점과 종료

A/B 정지선은 독립 GT 앞범퍼 경로위치와 저장 RGB source/GREEN2로 통과를 교차 확인했다. 두 경계 모두 fresh GREEN2 근거가 있고 관측 적색위반0이다. 동적 GT 신호색을 정상 제어 입력으로 조회·대체하지 않았으며, 이를 독립 GT 색상 전수검증으로 표현하지 않는다. B 사전관측과 실제 관련성·A retire/B activate 정책은 변경 없이 유지됐다.

차체검사2006개에서 음수0, 승인 road5→road224/junction188→road8을 통과했다. Endpoint는 A/B retire2, 정상ENDPOINT, 센서/GT 각각 거리·잔여≤0.5m, 속도0/0m/s를21표본1.000000014901s 유지했다. B RED만으로 성공 종료하지 않았다.

cleanup/설정복원 모두 OK, collision0, worker error 없음, primary/secondary errors 없음. 콘솔의 카메라/radar unsubscribe 경고4줄은 원문 보존했으며, 정상 drain/destroy·post actor0·복원 결과와 구분한다. 서버 종료 전 새 PID18584/실행파일/UTC 생성시각을 다시 검사해 WM_CLOSE1회만 보냈고 강제종료0. runner/server exit0, 포트2000–2002 해제·CARLA 프로세스 부재 확인. 예전 PID를 종료하지 않았다.

원본 result의 `PASS_PENDING_SERVER_EXIT`은 그대로 보존했다. `assessment.json`은 기능+서버 종료의 PASS, `final-assessment.json`은 비교실험의 **D**다. 두 판정을 합쳐 CANDIDATE ACTUAL PASS라고 부르지 않는다.

## 원본 보존·수행 명령과 다음 행동

실제 호출은 `D:/CARLA/client-check/Scripts/python.exe -u -B -X utf8 <checks>/invoke_once.py`를 통해 `scripts/run_m3_urban_ego.py <새 run 경로> --config config/m3_urban_ego_endpoint_pi_release.json` **1회**, exit0. 별도 실행 wrapper의300초 watchdog은 작동하지 않았다. 서버는 기존 `start_m1_town02.ps1 -Mode Start -Renderer Default`1회/exit0. 비교·기능·진단·최종판정·그래프 도구도 각각 정상 종료했다. 새 코드/설정/테스트 기능 변경·튜닝·설치·commit/push·Notion0.

실행 전937개 기존 파일 SHA256/287개 source·config·test·script manifest, 이번 raw 파일 manifest를 보존했다. 기존6문서 누적 외 기존 파일 변화와 누락은 [종료 감사](../results/m3/m3urban-20261010-endpoint-pi-release-01-checks/preservation-after.json)에서 확인한다. 이번 raw 저장량124,432,444bytes로 기존 증거 예산 내다. 기존 sparse RGB 정책만 사용했고 전체RGB/연속 영상·화면FPS를 새로 저장했다고 주장하지 않는다.

종료 대조 결과 기존937파일 중931파일은 해시가 같고, 나머지6개는 승인된 문서 누적이다. 해당6개도 이전 원문 전체를 바이트 그대로 보존했다. 누락·예상 밖 변경0, source/config/test/script287파일 변경0, 이번raw50파일 변경0이다. Git은 modified11/untracked97→modified11/untracked98로 신규 보고서1개만 목록에 추가됐고 HEAD·staged0·lock0을 유지했다. 원격 main은 계속 NOT_VERIFIED다.

Baseline Endpoint actual PASS,10/2제한PASS,10/3DEMO,과거FAIL,curve lead RESEARCH/PAUSED를 유지한다. M3전체/M4/M5완료,35km/h 달성,반복성·통계적 개선을 주장하지 않는다. 후보는 기본값으로 채택하지 않으며 overshoot OPEN이다.

**다음 권장 행동 하나:** 이번 원본으로 초기 A신호 UNKNOWN/GREEN2 안전정지13표본의 원인을 오프라인 분석한다. 실제 재실행이나 PI/HSV 튜닝을 자동으로 진행하지 않는다. 그 원인을 분리한 뒤에야 공정한 후속 비교를 제안할 수 있다. 다음 사용자 지시를 기다린다.

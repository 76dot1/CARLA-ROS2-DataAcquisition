# M3 Urban 20km/h overshoot — 저장 로그 원인 분석

## 결론과 승인 경계

**목표가 잘못22km/h로 설정된 문제가 아니다. 초기 직선의 최종 목표는20km/h였지만, bounded PI의 양의 적분 잔량 때문에 이미 목표를 넘은 센서속도에서도 throttle이 계속 양수였다.** 이 명령 생성 원인은 코드와 저장 입력 재구성으로 CONFIRMED다. GNSS 차분속도의 구간평균 성격과 차량의 동적 응답도 함께 작용한 것으로 데이터가 지지하지만, 각 요인의 속도 초과 기여량이나 특정 수정의 효과는 아직 독립 검증하지 않았다.

1순위는 **목표 도달·초과 시 양의 적분 잔량을 해제하는 정책 하나의 오프라인 구현·검증**을 제안한다. 이번에는 구현하지 않았다. gain 값을 임의로 바꾸는 결론이나 무한 integral windup(적분값의 계속된 누적) 확정이 아니다. 기존 코드는 이미 적분범위와 출력포화 시 적분 저장을 제한한다.

이번 수행은 저장 파일 읽기, 새 분석 스크립트 실행, 그래프와 문서 기록뿐이다. CARLA server/client/tick0, 새 actual0, 모델 추론0, production 코드·gain·설정 변경0, 설치0, commit/push0, Notion0. Endpoint 단일 actual PASS와10/2 제한 PASS·10/3 DEMO·과거 FAIL·curve lead RESEARCH/PAUSED를 유지한다. M0/M1/M2 정의 범위 완료, M3전체/M4/M5 미완료,35km/h는 미달성 목표다. B UNKNOWN19/SAFETY_STOP은 별도 관측 문제이며 분석 범위를 신호 개선으로 넓히지 않았다.

## 입력·출력과 재구성의 한계

분석 결과는 기존 `results/m3/` 밖의 새 [분석 폴더](../results/analysis/2026-10-10-urban-speed-overshoot/)에 저장했다. 원본 실행 폴더는 읽기 전용으로 취급했다. [input-manifest.json](../results/analysis/2026-10-10-urban-speed-overshoot/input-manifest.json)에 실제 분석 입력의 경로·크기·전체SHA256이 있다. 상태 문서는 분석 전 원문을 별도 보존했다.

|입력|직접 사용한 정보|
|---|---|
|각 실행 control.jsonl|frame/time, progress, mode, 각 cap/binding, 최종MotionTarget, sensor speed, 평가GT 위치·속도, steer/throttle/brake와 명령 적용|
|signal-ticks.jsonl|같은frame의 센서 EgoState 위치·yaw·stamp, READY/INITIALIZING|
|sensors/raw-sensors.jsonl, sensor-settings.json|GNSS/IMU 원측정, 센서/수집frame·timestamp, 변환 기준, identity mount, N0/seed2042|
|tick-requests.json, scenario/result/pre/post/body-supervision/collector|50ms simulation step, 단일tick 기록, 설정·차체·종료 근거|
|실행 당시 source-manifest·server-observation|Controller/localization 등 동일 코드 확인, 서로 다른 실제 실행 출처|
|현재 Controller/Behavior/Urban/profile/adapter/route 및 지정 문서|명령 생성·속도제약 순서·관측과명령 시점·기존 검증범위|

**없는 필드:** 실제 PI 내부 적분/P/I/포화 전출력 직접 로그, 바퀴토크·엔진RPM·기어·구동저항·접지력, 엔진 내부 정확한 명령수신/적용시각, GT 속도의xyz 성분. 따라서 차량 내부 원인과 정확한 고정 지연을 식별할 수 없다. GT 속도는 코드상3차원 속력, 센서속도는 평면 위치 차분으로 정의가 약간 다르다. 실제 velocity성분 부재로 그 차이를 완전히 분해하지 않았다.

PI는 **측정값이 아닌 사후 재구성**이다. 초기integral0/previous_target=None, 기존dt0.05, STARTUP4cycle의 Controller 우회, stop 시 integral0, 목표감소 시 reset 규칙과 저장 조건을 그대로 재현했다. 현재소스와 각 실행manifest에서 Controller·localization·속도프로파일 등 핵심코드 해시가 같다. Endpoint runner의 승인된 종료 모드 변경은 구분했다. 미래 입력·GT 속도를 Controller 입력으로 대체하지 않았다.

세 실행 합계3353control rows 중 startup12개를 제외한 **3341개 명령에서 steer/throttle/brake/stamp 불일치0**(수치검사1e−12). 원측정으로 기존 SensorEgoProvider를 재생한3440개 READY 센서상태의 속도 차이0m/s. 각 실행 첫 INITIALIZING/ego=None1개는 값이 존재하지 않으므로 속도 비교대상이 아니며 보간·삭제하지 않았다. CARLA/rclpy/torch/rfdetr import를 차단했고 실제 로딩0이다. 초기 분석도구가 INITIALIZING None을 EgoState로 읽어 exit1이었으며, 타입/상태를 구별한 분석만 수정 후 exit0. 최초 로그를 보존했다.

## 세 실행의 독립 원본 최대값 재검산

|실행|control rows|최고 sensor / GT(km/h)|최고frame|simulation timestamp(s)|첫throttle 이후(s)|경로s(m)|
|---|---:|---|---:|---:|---:|---:|
|10/2 ego-only-02 공식|825|22.019349353 /22.040094010|4673|17.898104563|8.150000121|38.003513427|
|10/3 ego-only-video-01 DEMO|837|22.019349353 /22.040094010|29855|16.847237658|8.150000121|38.003513427|
|10/10 endpoint-01 주분석|1691|22.019349353 /22.040094010|59014|53.603907123|8.150000121|38.003513427|

세 peak에서 최종target20, throttle0.033736360566, brake0이며 sensor/GT peak frame도 같다. 각 파일의 각행에서 최대값을 직접 계산했다. 이전 보고서 최대값을 입력으로 쓰지 않았다.

원본 control 파일SHA256은 각각 `bedf5151c526ac5e4823b4dd3cb5b2f70b13fc0339e7a4a258e73221901436e0`, `da6ac3f392e1765cdc1fb3343a39c2381540a169b63971d2678d07a69e09b51a`, `a279dfbdfda6f1a76d4d565dada41be4bd57b84832b7b964123109374e548c5d`로 다르다.

첫 제어행끼리 맞춘 초기482행에서 progress/target/sensor/GT/throttle/brake/steer/재구성integral이 수치허용1e−12 내 동일하고, peak까지의 차이는 정확히0이었다. 이후482번 index부터 신호 대응에 따른 차이가 있다. 지도·차량·spawn·dt·N0 무잡음·seed·코드·초기상태가 같은 조건에서 같은 초기 동작이 나온 것으로 해석할 근거가 있다. **원본에서 같은 동적 패턴을 확인했다는 사실은 CONFIRMED, 동일 초기화가 그 이유라는 해석은 SUPPORTED_HYPOTHESIS**다. 미래 실행 전체의 결정성이나 통계적으로 충분한 독립 반복시험을 뜻하지 않는다.

![세 실행의 첫 가속 기준 정렬](../results/analysis/2026-10-10-urban-speed-overshoot/figures-v2/D_aligned_runs.png)

## 10월10일 최초 가속과 초과속도 구간

모든 아래timestamp는 시뮬레이션 시각이다. 상대시각은 최초양의throttle frame58851/t45.453907002를0으로 잡았다. 양의명령 시작과 실제 속도 상승 시작은 같다고 가정하지 않는다.

|사건|frame / timestamp(s)|상대(s)|sensor / GT(km/h)|target / throttle / brake|경로s(m)|
|---|---|---:|---|---|---:|
|최초 가속 명령|58851 /45.453907002|0|0 /0|20 /1 /0|0|
|최초throttle 포화1에서 감소|58874 /46.603907019|1.15|14.180056 /14.645308|20 /.903708 /0|1.339417|
|GT 최초20초과|58941 /49.953907069|4.50|19.129945 /20.025945|20 /.458833 /0|18.220759|
|센서 최초20도달·초과|58942 /50.003907070|4.55|20.557619 /20.812212|20 /.239322 /0|18.506282|
|첫초과 종료 확인|58953 /50.553907078|5.10|20.148378 /19.799329|20 /.272228 /0|21.726375|
|전체 최고속도|59014 /53.603907123|8.15|22.019349 /22.040094|20 /.033736 /0|38.003513|
|마지막초과 종료·신호cap 진입|59022 /54.003907129|8.55|19.892396 /19.548936|19.775809 /0 /.018103|40.334171|

최초 GT 도달까지4.50s, 센서 인식까지4.55s로1frame 차이다. 전체 최고값은 첫봉우리가 아니라 세 번째봉우리다. 첫도달 이후에도17.272778–22.040094km/h 사이로 움직였고, 신호 감속 전 ±0.5km/h 안에1초 안정화한 구간은 없다(최장관측0.10s). 초기 가속부터최종신호cap 진입은8.55s, 최고값에서 마지막20이하 확인은0.40s다. 이것을 PI 자체의 안정화시간으로 부르지 않는다.

|GT>20 에피소드|첫frame–마지막초과frame|첫t–마지막t(s)|표본|관측span(s)|표본유지시간 추정(s)|평균/최대초과(km/h)|
|---|---|---|---:|---:|---:|---|
|1|58941–58952|49.953907069–50.503907077|12|0.55|0.60|1.038599 /1.810001|
|2|58975–58987|51.653907094–52.253907103|13|0.60|0.65|1.151250 /2.030723|
|3|59010–59021|53.403907120–53.953907128|12|0.55|0.60|1.281811 /2.040094|

최대초과 **2.040094010km/h /10.200470%**. 세 구간37표본의 평균초과1.157058847km/h. 관측 첫~마지막span 합1.700000025s, 각 초과표본을 다음tick까지 유지한다고 보는 ZOH(표본 사이 값을 유지하는 근사) 합 **1.850000028s**다. 마지막 표본 뒤 임의의 시간을 더하지 않는다. 정확한 연속시간 초과길이는50ms 사이 속도가 저장되지 않아 미확정이다. 정상 제어구간의20km/h 초과는 전부 이 초기CRUISE에서 발생했다. 세 실행 모두 같은37표본/구간지표였다.

![A 목표와 실제속도: 초기 가속](../results/analysis/2026-10-10-urban-speed-overshoot/figures-v2/A_acceleration.png)

[A 전체실행 그래프](../results/analysis/2026-10-10-urban-speed-overshoot/figures-v2/A_full_run.png)와 모든시계열CSV/JSON도 보존했다. 선은 실제 표본을 연결한 표시이며, 추가 관측을 생성한 것이 아니다. PNG와 같은 이름의PDF/SVG는 벡터 출력이다.

## PI 계산과 직접 확인된 명령 원인

`Controller.step()`의 속도오차는 `e = target − sensor`(m/s)다. 비례항P=0.55e, 후보적분I*=clip(I+e×0.05,−2,+2), 포화전출력u=P+0.18I*. −1<u<1일 때만 I*를 다음적분값으로 저장한다. 출력은throttle=clip(u,0,1), brake=clip(−u,0,1)로 변환한다. 목표가 직전보다0.05m/s 넘게 작아지면 양의적분을 먼저 없애며, stop_required/잘못된target 분기에서는 integral0/full brake다. stop분기는 previous_target을 새로 갱신하지 않는 기존 동작까지 재생했다.

최고frame59014에서:

```text
target = 5.555555555556 m/s
sensor = 6.116485931395 m/s
e      = -0.560930375840 m/s
P      = -0.308511706712
I*     =  1.901378151547 m  (재구성, 직접로그 아님)
0.18I* = +0.342248067278
u      = +0.033736360566 -> throttle0.033736360566 / brake0
```

즉 비례항은 감속 방향인데 적분항이 이를 넘어선다. 초기CRUISE에서 센서가target보다 높은36표본 모두 양의throttle이며, GT>20인37표본도 모두 양의throttle이다. 최초23포화명령에서는 적분저장 억제가 작동했고, 이후 출력이비포화가 되면서 양의적분을 저장했다. 초기구간 적분상한2에 닿은표본22개가 있다. **무한 누적이나 포화방지 로직 부재는 REJECTED**다. 제한된 적분도 잔량으로 인한 양의출력을 만들 수 있다.

![C 오차와 재구성 PI 상태](../results/analysis/2026-10-10-urban-speed-overshoot/figures-v2/C_PI_reconstruction.png)

## 차량 응답과 측위속도의 구분

Frame59010→59014의0.20s 동안throttle은0.324081→0.033736으로 감소했지만GT는20.630273→22.040094km/h로 증가했다. GT 차분가속도는10.276023→0.249196m/s²로 낮아졌다. 다음frame59015에서GT감속이 관측된다. 초기CRUISE에는brake명령이전혀 없었고, 처음 post-acceleration brake는 신호cap이 개입한59022다.

**관측 n → 판단/명령 n → 다음tick n+1** 순서다.59022에서이미GT19.548936인 상태를 읽은 뒤brake0.018103을 보냈으므로, 그명령이59022의감속을 일으켰다고 역인과로 해석하면 안 된다.59023(0.05s뒤)GT16.951182가 관측됐지만, 저장 입력만으로 이 전체차이를 해당작은brake의효과로 분리할 수 없다. 기어변속·토크·저항이나정확한actuator지연값은 NOT_VERIFIED다. 반복되는빠른가속/감속을 특정차량내부원인으로단정하지 않는다.

![B throttle/brake/steering](../results/analysis/2026-10-10-urban-speed-overshoot/figures-v2/B_commands.png)

`SensorEgoProvider.update()`는 GNSS 위치와 IMU compass로자기상태를 만들며, 속도는 연속된평면위치거리/실제timestamp차이다. **IMU 가속도를 적분해 속도를 만드는 방식이 아니다.** 현재프레임쌍만허용하고누락/stale/frame lag를정상상태로재표시하지않는다.

GNSS/IMU→EgoState→control과GT의frame/timestamp는모두정합했다. 센서속도는[이전tick,현재tick]50ms 구간의변위속도이고GT는현재snapshot의속력이므로가속중sensor가낮을수있다. 최초GT초과때sensor19.129945/GT20.025945로0.896000km/h 차이, 다음frame에sensor도20을넘었다. 최고속도frame은양쪽같고차이0.020744657km/h다. 초기CRUISE 최대차이0.896000km/h; 전체최대1.612260km/h(frame59725,회전/안전정지후)은별도구간이다. 전체MAE0.052714800km/h.

원GNSS/IMU 재생은저장속도와완전일치했다. GT 위치에서계산한동일한평면차분속도와도최대5.46e−8m/s차이다. N0무잡음상태에서센서변환오류나무작위GNSS노이즈를주원인으로볼근거는없다. 한편구간속도와순간속도의차이는남는다. 정수frame이동검사는0이동RMSE0.205576km/h,1frame이전GT대조는0.332892km/h로 **고정1frame지연 가설은지지되지않는다**. 보간기술통계의등가지연18.7ms는설명용적합치일뿐실측센서지연이나새추정기성능이아니다. 임의timestamp보정은하지않았다.

## 최종 목표속도와 낮은 제한구간

`Behavior.decide()`가BaseCruise와활성Lead/Signal의최소값을선택하고, `constrained_target()`이곡률cap, 이어`endpoint_target()`이종점cap을적용한다. Lead는OFF다. 안전정지는별도즉시정지분기다. 실제최솟값은`binding`과최종target으로판별했으며reasons목록에신호가있다는이유만으로신호지배라고하지않는다.

최고frame59014의cap은request20/curvature20/signal22.625294/endpoint52.498256km/h/leadNone, binding=request,curvature,modeCRUISE다. 직선에서request와곡률cap이20으로같은값일뿐곡선감속이개입한것은아니다. 잘못된target이아니라올바른target의추종오차다.59022부터signal이19.775809km/h로낮아진다.

|최종target<20의지배제약|표본수|GT−target 최대(km/h)|MAE(km/h)|양의오차표본/ZOH(s)|
|---|---:|---:|---:|---|
|Signal|1074|+0.305025|0.162207|22 /1.100000|
|Curvature|176|−0.388165|2.600269|0 /0|
|Endpoint|128|+0.336640|2.984741|10 /0.500000|

최대 오차가 음수라는 것은 해당 구간에서 모두 target 아래였다는 뜻이다. MAE는 가속·정지 대기도 포함하므로 구간 간 단순 우열 비교에 쓰지 않는다. 양쪽 속도·target이 모두0.2m/s 이하인 대기를 제외하면 Signal은142표본/MAE1.215097, Endpoint는100표본/MAE3.800301이다. Endpoint에는 B 정지 후 낮은 cap으로 재가속하는 초기 오차가 크게 포함된다. SAFETY_STOP의 target0 추종과 B UNKNOWN은 별도 범주이며 이번20km/h cruise 초과와 합산하지 않는다.

## 원인 후보의 증거 등급

|후보|등급|판단|
|---|---|---|
|양의적분이음의P를넘어초과속도에서도throttle생성|CONFIRMED|peak 수식과전구간명령재구성일치|
|양의적분잔량을해제하면실제overshoot감소|SUPPORTED_HYPOTHESIS|명령방향근거는강하나변경된차량폐루프미검증|
|throttle감소후에도일정기간속도상승|CONFIRMED|59010–59014의관측과명령|
|특정기어변속·구동계지연이세봉우리의직접원인|NOT_VERIFIED|차량내부계측없음,단일이득/고정지연추정불가|
|GNSS차분이현재순간속도와달라목표도달을늦게인식할가능성|SUPPORTED_HYPOTHESIS|첫임계통과1frame차이,구간속도정의와원측정재생|
|오래된frame을현재로속였거나항상1frame늦은센서|REJECTED|stamp정합,frame검사통과,정수지연대조결과|
|무제한windup/포화방지없음|REJECTED|I범위±2와포화적분저장제한존재|
|속도프로파일이22km/h를요청|REJECTED|peak target20과전체cap대조|
|현재gain이잘못됐으며특정새gain이정답|NOT_VERIFIED|식별실험/후보비교없음|
|보고서최대값만재사용해서세실행이같음|REJECTED|서로다른원본해시/frame/timestamp에서독립재계산|
|같은초기화/N0조건이같은초기궤적을만듦|SUPPORTED_HYPOTHESIS|동일초기조건과482행수치패턴,이후차이확인|

## 수정 후보 — 최대2개, 모두 미구현

### 1순위: 목표도달·초과 시 양의 적분 잔량 해제

- 현상/근거:20초과인데I항이P항을상쇄한다. 기존감소target reset은target가일정하면작동하지않는다.
- 대상:`src/autonomy/controller.py:Controller.step()`의적분후보계산전처리. 제안계약은 **유효한비정지입력에서 e≤0이면 양의저장적분을0으로해제한후기존P/I식을계산**하는것이다. 음의적분·±2범위·gain0.55/0.18·출력변환·stop/invalid분기·조향은유지한다. production승인전이므로코드는작성하지않았다.
- 원리:센서가목표를넘었을때양의I만으로가속명령을유지하지않게한다. 이는속도초과0의보장이아니다. 최초GT초과시점에는센서가아직19.13이므로이정책만으로최초초과모두를예방할수있다고주장하지않는다.
- 위험:정상정속유지에필요한가속보상을지우므로undershoot,도달지연,스로틀/브레이크전환증가가능. 신호GREEN재출발·곡률진입·종점저속접근에영향을줄수있다. stop_required/UNKNOWN/cleanup은그대로유지하되회귀필수.
- 오프라인:신규순수unittest(예:`tests/test_controller_integral_release.py`),오차0/부호전환/양음적분/포화/target변경/stop/invalid상태전이검사. 저장입력으로명령변화구간을분류하되 **고정된과거속도입력의출력변화는새폐루프성능이아님**을명시. 기존Urban·Endpoint·M1/M2회귀유지.
- 실제비교:최대초과·시간·추종MAE/RMSE·도달시간·전환/불필요제동과아래전체안전계약. 실제실행은추가승인후에만한다.

### 2순위 보류: 목표 접근 구간의 throttle 제한

- 대상:`Controller.step()`의양의출력변환부분. 기존target계약은유지하고목표접근구간의양의명령만제한하는후보이며범위/수치미확정이다.
- 근거/원리:첫GT초과때sensor가목표미달인상태에서도throttle0.4588을보낸다. 접근단계부터명령을작게하면반응지연중가속을줄일가능성이있다. 특정제한계수의효과는NOT_VERIFIED.
- 위험:출발/신호재출발성능저하,목표에도달하지못하는정상오차,곡률·종점의낮은속도에서과도한억제.1순위와동시에변경하면원인분리가안되므로별도후보로남긴다.
- 오프라인:출력범위·단조성·부호/stop우선순위·상태경계검사및기존회귀. actual은1순위와섞지않고같은비교지표/초기조건으로별도평가. 현재는구현승인요청대상이아니다.

센서추정기교체나gain일괄튜닝은이번증거만으로1순위로추천하지않는다. 필요한최소추가계측은integral전후/candidate/P/I/effort/포화/reset사유,명령결정·반환의frame/monotonic시각이다. 이부분은로그에없어재구성했으므로향후변경검증에서직접기록을제안한다. 구동계원인을계속구분해야한다면기어/RPM·실제적용명령·GT속도xyz를 **평가전용** 으로추가확인하되필요API/부하/승인을먼저검토한다.

## 공정한 비교 설계와 제안 기준 — 미승인

현재10/10 Endpoint 원본/설정/manifest를Baseline으로동결한다. 새구현은1순위적분정책한가지만변경하고gain/HSV/freshness/GREEN2/route/corridor/센서/renderer는같게한다. 관측을GT로대체하지않는다. 새run/config/output을써서원본을보존한다.

1. 먼저오프라인새정책검사및기존72개회귀(설치지도조건명시)를실행한다. source별차이를분류하고정지/invalid/GT경계불변확인후멈춘다.
2. 사용자별도승인후실제비교파일럿은Baseline1회+Candidate1회의전용새세션쌍을제안한다(아직0회). 자연신호색/시간은조작하지않고,초기CRUISE는첫throttle기준시각과동일경로범위를맞춘다. 저장10/10은추가기준자료다. 재실행권한은자동으로부여되지않으며실패후멈춘다.
3. 초기 속도 비교는 경로0–40.1m와 최종target20 조건을 고정해 신호 개입 전으로 제한한다. 도달 후 tracking은 최초GT20 통과부터 같은 구간 끝까지 별도로 계산한다. 자연 신호 위상 변화로 조건이 달라지면 비교 불가 항목을 명시한다. 전체 Urban은 신호·회전·종점 안전 회귀로 따로 평가한다.
4. 두번의파일럿으로통계적성공률을확정하지않는다. 실행시간/분산과비교가능성을확인한뒤반복수와최종허용치를사용자와본평가전에정한다.

|지표|현재10/10 기준|다음파일럿의제안기준|
|---|---|---|
|정상CRUISE 최대20초과량|2.040094km/h|≤1.0km/h(최고≤21.0),약51%이상감소. 최종성능요구변경아닌파일럿채택기준|
|GT>20 표본유지시간|1.850000s|≤1.0s,같은ZOH정의로비교|
|도달후20target tracking|MAE1.396892/RMSE1.514676km/h|양쪽모두악화없음;비교경계변경시Baseline도같은경계로재집계|
|최초GT20도달|4.500000s|≤5.0s. 초과감소를과도한가속지연으로얻지않음|
|정속안정성|±0.5km/h내최장관측0.10s|같은 범위 안에서1초 지속을 후속목표로 점검; 조건 부족이면NOT_EXERCISED|
|불필요제동·토글|초기CRUISE brake0/스로틀↔브레이크전환0|센서·GT모두target−0.5km/h이하일때제동0. 초과교정을위한제동은별도허용검토;초과episode당진입/이탈2회이내·1초4회이상전환은불채택제안|
|가속·감속응답|n상태→n명령→n+1상태대조|최대/평균차분가속도와명령후반응시간을같은구간별보고,기존회귀를악화시키는해법은채택안함|
|A/B 신호|RED정지→distinct GREEN2→진행|각정상정지양쪽≤0.2m/s≥1s,관측상적색위반0;자연RED없으면해당항목NOT_EXERCISED|
|좌회전·차체|약90°/최소여유0.443895m|승인경로완주·기존guard통과,여유≥0.40m를파일럿제안. production corridor 완화없음|
|Endpoint|각거리0.249176m,속도0/0,hold1s|기존계약각평면/잔여거리≤0.5m,속도≤0.2m/s≥1s,정상명령·정리·복원·server exit0/포트해제|
|안전·신뢰성|collision/INVALID/ABORT0|각0및UNKNOWN안전정책동일. UNKNOWN발생수는별도보고하고임계값완화로줄이지않음|

제안수치는현재초과량/시간의약절반개선과기존안전계약보존을목표로한검토안이다. 구현성공·실제달성·공식최종ODD상한확정을뜻하지않는다. 속도만좋아지고신호정지/회전/Endpoint가나빠지면채택하지않는다.

## 실행·검증·보존 기록과 다음 승인 요청

분석명령은 `D:/CARLA/client-check/Scripts/python.exe -B -X utf8 results/analysis/2026-10-10-urban-speed-overshoot/analyze.py` 및 `supplement.py`, exit0. 그래프는이미존재하는bundledPython의ReportLab LinePlot/pypdfium2를사용해5개PNG/PDF/SVG를작성했다. 설치하지않았다. 최초B그래프의조향축범위표시문제를시각검토에서발견해`figures-v2`로수정했고구버전은남겼다. 최종모든표본의축범위포함과렌더링을확인했다.

시작HEAD8f9914a86d1f831563b457260b7f434609dbcb03,modified10/untracked93/staged0/lock0,remote main NOT_VERIFIED. 시작585파일에기존3실행및원본FAIL의raw파일과관련소스/문서를포함해SHA256을기록했다. 완료보존검사와최종Git상태는 [preservation-after.json](../results/analysis/2026-10-10-urban-speed-overshoot/preservation-after.json)에있다. 허용된문서누적외기존파일변경/원본손실0을확인한다. 과거최대값/FAIL/PASS를소급수정하지않는다.

**다음에 요청하는 승인은 후보1의오프라인구현·검증만이다.** Controller.step의양의적분해제조건하나,전용단위시험,관련회귀,명령차이분석과기록을범위로제안한다. gain/센서/신호/속도제약은유지하고CARLA actual·추가튜닝·commit/push는포함하지않는다. 먼저이정책과파일럿제안기준을검토한뒤승인여부를정한다. 이번에는여기서멈춘다.

## 실제 입력 SHA256 전체 목록

아래 목록은분석이읽은시점의해시다. 누적갱신되는상태문서는`documents-before/` 원문과대응한다.

|입력 경로|SHA256|
|---|---|
|`AGENTS.md`|`0305cce5a1be7a613767aacc1bbb290e9bfdeefa2ca638cc4e61cd0811883e47`|
|`CHATGPT_HANDOFF.md`|`9203979547637763560f17c5fd14b0765ef10dd6ab48cee795a52d91460760dc`|
|`NEXT_ACTIONS.md`|`7c4d63f767ea719e03a94666eb1f0caf5e0e11c86f8688938f3f7efe4d975cb4`|
|`PROJECT.md`|`52c8a8b6eaa96686d7bba02450ee0896770cd49977bd5208a7478522b6ccb1da`|
|`STATUS.md`|`ff4a42be0976be3e358b2740b69e36b6b7efc56dbf2ce045f3b04ca68848c28d`|
|`config/m3_signal_hsv_temporary.json`|`fed01b85c31e422a8307cff7401fc759a86e79a0afb781ba1a66fff3deb9111d`|
|`config/m3_urban_signal_reference.json`|`e05388baf4cc67f11c98d01579d7fd791b9f1c463b7beb8a4099305ac690b9be`|
|`config/m3_urban_town02_candidate.json`|`7beb92d3d49cf670db1dd79256948fea7b29efb68f130e09af1647dc9e7e2a91`|
|`docs/M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md`|`52c404efb4ce5446ea3c50690ba4a434b24a06cc37092ffb1dc9d46ad5c2a9fb`|
|`docs/M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md`|`5e3328d755cb0a9001f09f5b5f4097d1303b41f806b9117b30bbee5f539dd689`|
|`docs/M3_URBAN_ENDPOINT_OFFLINE_2026-10-10.md`|`e0c54b31783613082b9d4c658b18e4dd8f349070f1ec2f6b93e3203a3ae523bf`|
|`docs/PRESENTATION_EVIDENCE_PLAN.md`|`37e88040992b8d38bcbb7fc0c8ef05a2d5fe302bf06fe8a0134a2356679be95d`|
|`results/m3/m3urban-20261002-ego-only-02-checks/source-manifest.json`|`ad0c2b3295d2aeb03758937feb1dfc62ab0d46849eb88e75491d1ec76a88e52b`|
|`results/m3/m3urban-20261002-ego-only-02-server/server-observation.json`|`6da44906ce23b62c11ccf544283066ecb3a0c18200a4e7e041d10726c516dfc1`|
|`results/m3/m3urban-20261002-ego-only-02/body-supervision.json`|`dde325cccebd981c3bef99adc0e2f3eeebf46cf9665a627be9bd2e942b256d16`|
|`results/m3/m3urban-20261002-ego-only-02/control.jsonl`|`bedf5151c526ac5e4823b4dd3cb5b2f70b13fc0339e7a4a258e73221901436e0`|
|`results/m3/m3urban-20261002-ego-only-02/post.json`|`d533b6ba2c22586f2026fdfd08f4a54b02f451dc5bcf0187b52f586491b7f32f`|
|`results/m3/m3urban-20261002-ego-only-02/pre.json`|`811dc409af29733c4711c843421a83fb8fe9e22a29a05411358ade64d0391283`|
|`results/m3/m3urban-20261002-ego-only-02/result.json`|`fbbd32bb495014150e1ecfb2463f1551efd0a9df90c04c43713ce4c5a5f572c9`|
|`results/m3/m3urban-20261002-ego-only-02/scenario.json`|`62066d68cbb0785667edfd162160619efae353362a56c608dbd1078ea9a04ccd`|
|`results/m3/m3urban-20261002-ego-only-02/sensors/collector.json`|`0b774c942de77d6e4aee13f854cdd647ca4b956b354af0b345fcb7b7eb4ed182`|
|`results/m3/m3urban-20261002-ego-only-02/sensors/raw-sensors.jsonl`|`656547464f598e289baea4ad8b4d867f01481ca9861c593452ef1ebf9e9501e5`|
|`results/m3/m3urban-20261002-ego-only-02/sensors/sensor-settings.json`|`7a818b25aa4794efa159135a35a9263f9bdbfd87bf389f2a58b15d5f7a9cb3ff`|
|`results/m3/m3urban-20261002-ego-only-02/signal-ticks.jsonl`|`003954c9862f5285ae3f4932cc37836a56fa0842000b04a8eaceb56cf19572bd`|
|`results/m3/m3urban-20261002-ego-only-02/tick-requests.json`|`7958b19055d2671fbe74e39a8549091a97f6d07b863c86a8ce8e852ce64ff710`|
|`results/m3/m3urban-20261003-ego-only-video-01-checks/source-manifest.json`|`46cea96df11525f43e4d57b1a3c60cb6317cf1774fca5af14934d8b6e383e9a2`|
|`results/m3/m3urban-20261003-ego-only-video-01-server/server-observation.json`|`a14f872585aa42f953307aff0d829e637c7ff53c9323f31301d08a73d101b9ac`|
|`results/m3/m3urban-20261003-ego-only-video-01/body-supervision.json`|`5db0c020b1c76c8804868bf2a9c3ccc181f9b2fb372bc18d93df8ec528a90a1d`|
|`results/m3/m3urban-20261003-ego-only-video-01/control.jsonl`|`da6ac3f392e1765cdc1fb3343a39c2381540a169b63971d2678d07a69e09b51a`|
|`results/m3/m3urban-20261003-ego-only-video-01/post.json`|`c14fcd674a249d964cb86c8ea085f170bafaa6319e59c464994f8501722c2469`|
|`results/m3/m3urban-20261003-ego-only-video-01/pre.json`|`584e12046ea4dd0f00b2b9a562661e762cf0d733538c100061ee8e380d7c7543`|
|`results/m3/m3urban-20261003-ego-only-video-01/result.json`|`e1eeb19223cf205780204e082d333be6f207ba10b4614dbbd0839e74ed029d5f`|
|`results/m3/m3urban-20261003-ego-only-video-01/scenario.json`|`62066d68cbb0785667edfd162160619efae353362a56c608dbd1078ea9a04ccd`|
|`results/m3/m3urban-20261003-ego-only-video-01/sensors/collector.json`|`d261e340c320d340b8382a7f59966f69d383a7dd89fc1c9384e3dffda78ac573`|
|`results/m3/m3urban-20261003-ego-only-video-01/sensors/raw-sensors.jsonl`|`a788d2c062ebef03f322f2ee4041b8eb60452bfe72b299cf878d20d1cdef640d`|
|`results/m3/m3urban-20261003-ego-only-video-01/sensors/sensor-settings.json`|`7a818b25aa4794efa159135a35a9263f9bdbfd87bf389f2a58b15d5f7a9cb3ff`|
|`results/m3/m3urban-20261003-ego-only-video-01/signal-ticks.jsonl`|`4a17a8dece7cf5030d65f3f5dc967cec6145cc61157f83cd128d7417a22d51c5`|
|`results/m3/m3urban-20261003-ego-only-video-01/tick-requests.json`|`170d94d5b7336574d15aa67354df45ddf51d92813e0e29a83fa0e4543e17a91e`|
|`results/m3/m3urban-20261010-endpoint-01-checks/source-manifest-before.json`|`c9db550fb00a1275919a6624516113d66b2f8dd1420c4c13a09262ee28d06b6f`|
|`results/m3/m3urban-20261010-endpoint-01-server/server-observation.json`|`7261cbec98f61117cf02a989400af93f7eb50c8d1316d62c55b1bb495aedf7f5`|
|`results/m3/m3urban-20261010-endpoint-01/body-supervision.json`|`db072c86b3e1d24c48a81b13c2f7d66fc816742b64c55325de87dca0d3bc590f`|
|`results/m3/m3urban-20261010-endpoint-01/control.jsonl`|`a279dfbdfda6f1a76d4d565dada41be4bd57b84832b7b964123109374e548c5d`|
|`results/m3/m3urban-20261010-endpoint-01/post.json`|`222b86f75f03bde719ba1b9687d2e4a15f392a5322cce66addb0d96cd663bd5e`|
|`results/m3/m3urban-20261010-endpoint-01/pre.json`|`2f8c1a593187183e555f417dac6800b70580f1505c1892a862c0740717c3ea62`|
|`results/m3/m3urban-20261010-endpoint-01/result.json`|`27378e3b99f530c6f0707730c4811ee41ba4b999243665556e33d24d6924227a`|
|`results/m3/m3urban-20261010-endpoint-01/scenario.json`|`7ae53e82e29abff36f8cfb075323bc94d3f3844e05c29daa36fba32666bbfad4`|
|`results/m3/m3urban-20261010-endpoint-01/sensors/collector.json`|`2032b3e1a50eb9bf94484cd89ce7d5dcd50d3056e20116d8e49b7b718497fc5a`|
|`results/m3/m3urban-20261010-endpoint-01/sensors/raw-sensors.jsonl`|`7eada89bb933d6ce00b16273549ffc0d99f432d317b6b7290486043d98d19b49`|
|`results/m3/m3urban-20261010-endpoint-01/sensors/sensor-settings.json`|`7a818b25aa4794efa159135a35a9263f9bdbfd87bf389f2a58b15d5f7a9cb3ff`|
|`results/m3/m3urban-20261010-endpoint-01/signal-ticks.jsonl`|`d911d2d43fafe5b49d414870a3576d643a0a500fad00419da3f3b7fe8c2a07d4`|
|`results/m3/m3urban-20261010-endpoint-01/tick-requests.json`|`db76b0a4cdaa13d29f76f9d98925e8fc986033d690a583b1b6907534ca5978d1`|
|`scripts/run_m3_urban_ego.py`|`77f97974b40ab21cd2ab1dd3f5c642ba4e882ac5ee5f5fc861025772e32b02e1`|
|`src/autonomy/adapters/m1_adapter.py`|`0f807ce0405c801795eb8c46fbb4bd1849816146ddcadc198dcdda366ba266bd`|
|`src/autonomy/adapters/m2_control_adapter.py`|`a13a9a8cf58d28e66e820a9fe48cfdc53f4043909974f5e963fff4d5e1244c28`|
|`src/autonomy/adapters/m2_shadow_adapter.py`|`30b4150218bbeab06bdb4a656f0c2e58110d19d267da02855ac1b19943671d9e`|
|`src/autonomy/adapters/m3_signal_control_adapter.py`|`57dcf8e9baf8680e443ad7d0960d78bcd3a15269e5ba5c5268fdb806fce9f686`|
|`src/autonomy/adapters/m3_urban_ego.py`|`b6c4019414711743b7e294544496b3f9eed56c67d24ec111445e5a84e4732572`|
|`src/autonomy/behavior.py`|`51222cad0a67c256d52507d3f4c07fdfdef02cfadb19ae0a870b2a68d290394f`|
|`src/autonomy/controller.py`|`148088d98dee71aad031e774f219e488bb5f9b23481bd05ac1253c08f375c5d1`|
|`src/autonomy/localization.py`|`7f02c13aeac6efa62e32683d6ba02f6f7983d3a5af3c65a05adbf5d1c6f83bd9`|
|`src/autonomy/m3_urban.py`|`94a41dd9a0f896322ea70b673dc070719cdba2ba8c4e9763e0279d829b586966`|
|`src/autonomy/m3_urban_ego.py`|`343d6d647343e2bc4dcbde397a35080a36696103d5186c15d348344e7bdc162e`|
|`src/autonomy/route.py`|`8ecae4ea92bd71caad56b76cfd4ef72a9670209e083f0c694dbfab5dcf0fd597`|
|`src/autonomy/sensor_contract.py`|`95a981127ebf651342de776551c57f1a051acecf85d0d5beb309d1b53cfdddd7`|
|`src/autonomy/sensor_coordinates.py`|`0cf81ec96a37866eac5fa56e2e83c0bfd5843403ddb0538af2a6acae5296048a`|
|`src/autonomy/shadow_profiles.py`|`d8882f72e29b47341afd3112b13a5109191ddaa7311fb1a42b49bcb81ac33c4f`|
|`src/autonomy/types.py`|`15d31421172c85307c2f5717b0b324eea0e8a5ede5e918e8df512d9369597d6f`|

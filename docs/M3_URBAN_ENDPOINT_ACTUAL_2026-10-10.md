# M3 Urban Endpoint actual — 2026-10-10

## 최종 판정과 범위

**PASS — m3urban-20261010-endpoint-01, Town02 ego-only Endpoint 단일 실제 검증.** 서버 1개, runner 1회, 재실행 0회. A RED 정지 → 서로 다른 fresh GREEN2 → 재출발 → 좌회전 → B RED 정지·대기 → B GREEN2 → B 통과 → 목적지 감속·정지 → 정리·복원·server exit0까지 관측했다. 요청한 순서의 NOT_EXERCISED 항목은 없다. M3 전체 완료, 반복 성공률, 제한속도 성능 충족으로 확대하지 않는다.

사용자의 이번 직접 승인에 따라 실행했다. 과거 승인을 재사용하지 않았다. Town02/20km/h/ego-only/자연 신호, lead·RF-DETR·좌측 연구센서 OFF, 기본 renderer, GNSS/IMU·RGB ROI/HSV·freshness·distinct GREEN2·bounded PI·기존 속도 제한·corridor를 유지했다. 기존 front radar는 collector 수명주기용이며 lead 판단 입력이 아니다. GT는 평가와 별도 안전감독에만 사용했다.

원본 `result.json`의 **PASS_PENDING_SERVER_EXIT**는 수정하지 않았다. 별도 [assessment](../results/m3/m3urban-20261010-endpoint-01-checks/assessment.json)에 서버 정상 종료와 해제 증거를 결합했다.

## 사전 점검

- HEAD/main/local origin 추적참조 `8f9914a86d1f831563b457260b7f434609dbcb03`, 시작 modified10/untracked92/staged0/lock0. 실제 GitHub main은 NOT_VERIFIED 유지.
- 시작 보존 manifest 400파일, 실제 사용 source/config/test/scripts 285파일. 마지막 72개 검사(71PASS/1SKIP/exit0) 이후 285파일 해시 변경0. 이번에 전체72개를 다시 실행한 것으로 표현하지 않는다.
- 이전 SKIP이던 `test_m3_urban_ego.BindingTests.test_live_prepare_validator_and_junction_whole_body`를 설치된 CARLA0.9.16 로컬 지도 API로 실행: **1PASS/0FAIL/0ERROR/0SKIP, exit0**. Client/world/tick 없는 지도 검사다.
- 설치 Town02.xodr SHA256 `953c05f17def231239ffcadba3307628a82d0d335b67b4e29c3098f7aed1dd7d`, 경로213점/109.140007249m/전이2개/정규점 오차0. road5/lane1 → road224/junction188 → road8/lane1 승인 경로.
- A 정지선 s52.318105475m, B activation83.139991892m, B 정지선104.266655180m. B 선에서 종점 origin까지4.873352069m, B 정상 정지 origin에서 종점까지9.313253898m.
- 기존 종점0.25m 앞 정지 목표에서 뒷범퍼는 B 선보다2.170872230m 전진, 앞범퍼와 road8 끝의 여유0.598887205m, 이상 자세 차체 횡방향 여유1.081624761m. 정상 정지와 차체 조건이 양립한다.
- 다만 종점을0.5m 지나친 일부 자세는 다음 미승인 junction76에 걸린다. 45개 표본 중9개 거부. 허용 오차 범위 전체가 안전하다는 뜻이 아니며, 위치 판정과 기존 차체 검사 둘 다 통과해야 한다. route/corridor/허용치 변경0.
- 최초 일반 권한에서 프로세스/포트 조회가 접근 거부됐으므로 해당 빈 목록을 통과 근거로 쓰지 않았다. 승인된 권한으로 다시 읽어 기존 CARLA/포트2000–2002/확인 대상 제어 클라이언트 없음 확인. C 약26GiB/D 약181GiB 여유, launcher 최소 C22/D25GiB 충족. 원본 실제 실행 저장량121,310,899bytes(약115.69MiB), 기존190MiB 조기중단 예산 이내.
- 기본 launcher가 Town02 인자를 받아도 최초 API 지도는 Town10HD_Opt였다. 최초 지도 검증은 exit1(버전/지도 검사 예외)로 남겼다. 다른 actor가 없는 것을 확인한 뒤 기존 `SessionObserver.snapshot(..., prepare_town02=True)`로 동일 새 서버에 Town02를1회 준비하고 재검증했다. 이는 runner 재실행이 아니며 첫 차량 생성 전 정상 지도 준비다.
- 새 서버 PID12052, 실행파일 `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`, 생성UTC `2026-10-10T04:42:26.8473072Z`. 세 포트 소유권과 생성시각을 확인하고 해당 UnrealWindow만 표시했다. Visible=true/Minimized=false, 화면 앞으로 표시 성공. 별도 tick client 없이 기존 콘솔 패널을 표시했다.

## 실제 명령과 시간

기존 Python3.12.14/CARLA client·server0.9.16을 사용했다. 작업 폴더에서 전용 대기 콘솔 → `invoke_once.py` → 아래 변경 없는 runner를1회 호출했다. sentinel 및 새 output 경로로 중복 호출을 막았다. 300초 wall-clock 감시의 안전 인터럽트는 발동하지 않았다. runner 자체 한도는2400ticks다.

```text
D:/CARLA/client-check/Scripts/python.exe -u -B -X utf8 results/m3/m3urban-20261010-endpoint-01-checks/invoke_once.py
# 위 wrapper가 호출한 runner argv:
scripts/run_m3_urban_ego.py results/m3/m3urban-20261010-endpoint-01 --config config/m3_urban_ego_endpoint.json
```

정확한 절대경로 argv/PID24276/시작·종료는 [runner receipt](../results/m3/m3urban-20261010-endpoint-01-checks/runner-receipt.json)에 있다. runner 시작13:47:03.562414, 종료13:48:59.343934 KST, exit0. 준비·정리 포함 wall115.781s, 제어 관측 시뮬레이션84.550001260s, 정상 sim/wall 비율0.800000012. 화면 FPS는 NOT_MEASURED. 아래 시간은 해당 CARLA 세션의 시뮬레이션 timestamp이며 벽시계나 시작 후 경과시간이 아니다.

## 실제 흐름

|항목|control frame / simulation time(s)|관측 근거|
|---|---|---|
|A RED 정상 정지 유지|59084–59502 /57.103907175–78.003907487|419표본/20.900000311s, 양쪽속도≤0.2m/s, 마지막 양쪽0, 정지선 관측여유1.996408655m|
|A GREEN1 → GREEN2|59503 →59504 /78.053907488→78.103907488|source59502/t78.003907487와59503/t78.053907488의 서로 다른 GREEN. 두 번째 확인 후 throttle 허가|
|A 재출발·통과|이동59511/t78.453907494, retire59531/t79.453907508|이동 sensor0.371249515m/s; retire front_s52.365840701m, source59530 GREEN/t79.403907508|
|좌회전|경로상 진입59598/t82.803907558 → 진출59778/t91.803907692|sensor 진입11.803419418, 진출7.630841644km/h. 최종 GT yaw 변화90.040351868°|
|B activation|59713/t88.553907644|source59712/t88.503907643, front_s83.278364749m. 회전 중 관련 신호 활성화|
|B RED 정상 정지 유지|59878–60408 /96.803907767–123.303908162|531표본/26.500000395s, 마지막 양쪽0; 정지선 관측여유1.997738944m, 종점잔여9.310975090m. 여기서 종료하지 않음|
|B GREEN1 → GREEN2|60409→60410 /123.353908163→123.403908163|source60408/t123.303908162와60409/t123.353908163. GREEN2 후 endpoint 속도제한을 적용하며 재출발|
|B 재출발·통과|이동60416/t123.703908168, retire60434/t124.603908181|이동 sensor0.201721895m/s; retire front_s104.453010686m, source60433 GREEN/t124.553908180|
|Endpoint 제한·감속|60410부터 endpoint cap, 통과 후 제동60491/t127.453908224|60410의 ENDPOINT mode는 속도제한의 지배를 뜻하며 즉시 정지를 뜻하지 않음. 60491 sensor0.848083497m/s, target0.842120869, 남은거리0.486389186m|
|정상 종점 정지 유지|60517–60537 /128.753908243–129.753908258|21표본/1.000000014901s. 시작 sensor0.020142902/GT0.034475978m/s, 마지막 양쪽0. target0/stop_required=true/throttle0/brake>0|

원본 신호 관측 → source/pose stamp → 제어 소비와 GNSS/IMU EgoState를 join(같은 frame을 대응)한1691cycle에서 누락·불일치0. 관련 캐시의 source age는 최대0.050000000745s. A/B static identity467/461과 session actor33/44는 새 세션에서 다시 조회·기하 비교한 값이며 과거 actor 번호 재사용 가정이 아니다. [사건별 sensor/GT·cap·target·command 전체](../results/m3/m3urban-20261010-endpoint-01-checks/events-analysis.json).

## 정량 결과와 안전 해석

|항목|실측 결과|
|---|---|
|최종 센서 위치(m, 내부 좌표)|x41.853225708185, y−224.552215576172, z0.215324774384|
|최종 평가 GT 위치(m)|x41.853225708008, y−224.552215576172, z0.215324774384|
|종점 평면거리 sensor / GT|0.249176072111 /0.249176072111m|
|경로 잔여거리 sensor / GT|0.249176010376 /0.249176010377m|
|최종 속도 sensor / GT|0 /0m/s|
|유효 연속 종점 정지|1.000000014901s /21표본|
|요청 / 최고속도 sensor / GT|20 /22.019349353 /22.040094010km/h; GT 최대frame59014|
|whole-body 최소 / 종점 최종 여유|+0.443895296 /+1.081091222m; 감독1741표본/음수0|
|collision / control INVALID / ABORT|0 /0 /0|
|적색선 위반 관측|0; 두 경계 모두 RGB fresh GREEN2와 평가GT 앞범퍼 통과를 대조|
|명령 시도 / 반환 / 완료cycle|1691 /1691 /1691; finally 안전제동 별도|
|SAFETY_STOP|24cycle = A UNKNOWN2 + B UNKNOWN19 + GREEN1 확인대기3(A2/B1)|
|mode 수|STARTUP4/CRUISE300/STOP_SIGNAL1074/SAFETY_STOP24/TURN161/ENDPOINT128|
|tick request 간격|최소62/평균62.536207/최대125ms;50ms 미만0, NO_CATCH_UP|
|callbacks|RGB1721/Radar1721, worker_error=None|

**최고속도 초과는 OPEN ISSUE**다. 10/2 GT22.040094km/h와 이번 관측값은 같은 수준이며 Endpoint PASS가 속도목표 달성을 의미하지 않는다. gain·감속·신호 임계값 변경0.

**B UNKNOWN19도 남은 품질 문제**다. 해당 시 안전정지 명령을 적용했고, 회전 구간 sensor 최소속도는0.000549187km/h까지 내려갔다. 원본 raw B는 invalid UNKNOWN133/valid UNKNOWN37/GREEN49/YELLOW39/RED645, A는 invalid UNKNOWN1/valid UNKNOWN2/GREEN27/YELLOW39/RED645다. control INVALID0을 전체 원관측 invalid0으로 해석하지 않는다. 화면 가림·ROI·HSV 중 무엇이 원인인지는 이번 집계만으로 확정하지 않는다. 사전관측 중의 OUT_OF_VIEW와 제어 관련 구간을 구분해야 한다.

24개 SAFETY_STOP 모두 throttle0/brake>0이며 불안전한 명령 지속은 관측0이다. 중대 센서고장을 의도적으로 주입한 시험은 NOT_EXERCISED다. 적색위반0은 보존된 센서 신호와 GT 앞범퍼 경계 대조 범위이며, 별도의 동적 GT 신호색 정답은 조회하지 않았다. 실차 안전보장으로 표현하지 않는다.

## 정상 종료·원본 보존

- own actor135–140 제거 및 absence, sensor drain/front shutdown/worker 종료, settings/weather/spectator/map 복원 모두 PASS. post의 차량·보행자·센서0.
- 종료 직전 새 PID12052의 exe·UTC생성시각을 다시 대조하고 해당 창에 WM_CLOSE를1회 보냈다. 강제종료0. [서버 supervisor receipt](../results/m3/m3urban-20261010-endpoint-01-server/server-observation.json):13:49:20.376129 KST, **ExitCode0**. 13:49:32.832275 KST 프로세스/2000–2002포트/runner/전용콘솔 없음 확인.
- [원본 result](../results/m3/m3urban-20261010-endpoint-01/result.json) SHA256 `27378e3b99f530c6f0707730c4811ee41ba4b999243665556e33d24d6924227a`, PASS_PENDING_SERVER_EXIT 그대로. scenario/pre/post/control/signal-ticks/signal-frames/raw-sensors/body-supervision/tick-requests/collector 종료 근거 보존.
- 첫 RGB는frame58817/t43.753906976의 실제 BGRA8 1280×720 원본. 기존 sparse RGB는58846/59326/59806/60286과 기존 front 선택 프레임을 보존했다. 모든 이벤트의 전체 RGB가 저장된 것은 아니며 **종점 frame60517–60537의 새 영상/전체 RGB 저장은 없음**. 다른 프레임으로 대체하지 않았다. 화면 표시는 수행했지만 별도 영상 녹화 완료를 주장하지 않는다.
- 문서 갱신 전 시작400파일 모두 해시 동일. 갱신 후 검사에서는 허용된6문서의 누적 추가만 허용하며, 이전 원문 바이트를 포함하는지 확인한다. source/config/test/scripts285 변경0. 과거01 FAIL/02 PASS/10월3일 DEMO 및 기존 오프라인 실패 로그 보존.
- 문서 변경: 본 보고서 신규, PROJECT/STATUS/NEXT_ACTIONS/CHATGPT_HANDOFF 상단 누적, DEVELOPMENT_LOG/DECISIONS 하단 누적. 기능 코드·config·tests·launcher 변경0, 설치/추론/튜닝/commit/push/Notion0. 원격 main은 NOT_VERIFIED.
- 보존 해시/문서 원본/최종 Git 상태: [preservation-after.json](../results/m3/m3urban-20261010-endpoint-01-checks/preservation-after.json), 실행 전후 source manifest와 raw-evidence-manifest는 같은 검사 폴더.

분석 도구 최초 실행은 body_assumption의 배열을 dict로 가정해 TypeError(exit1)가 났다. actual 실패가 아니며 기존 result는 바꾸지 않았다. 저장된 실제 bounding_box_corners에서 앞범퍼 길이를 읽도록 분석 도구만 수정하고 분석 exit0. 첫 지도 확인 실패와 분석 오류도 diagnostics에 남겼다.

## 다음 행동 하나

**기존20km/h overshoot의 저장 로그 기반 원인 분석 범위를 검토한다.** 목표속도·센서 추정속도·GT·PI 출력과 actuator 응답을 대조하는 진단을 제안한다. 이번에는 원인이나 gain 수정안을 확정하지 않으며, 사용자 확인 전 구현·튜닝·추가 actual을 시작하지 않는다. curve lead RESEARCH/PAUSED, M3전체/M4/M5 미완료, 현재2환경/정상IN_ODD90%/반복수파일럿후확정 목표를 유지한다.

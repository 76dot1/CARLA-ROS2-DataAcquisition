# 앞차 + RGB 신호 corrected 통합 — LIMITED ACTUAL PASS (2026-09-30)

## 최종 범위

Run `m3combined-20260930-lead-signal-02`, fresh actual/server session **정확히1회**, 자동retry0. `GREEN + 정지 앞차 보호 = ACTUAL PASS`, `앞차 이동 후 sensor-only 재출발 = ACTUAL PASS`. 기준 HEAD `6589a31f27644ee75eea5732bd1a9fa83ba8440e`. M2 COMPLETE·앞차 LIMITED FIRST INTEGRATION COMPLETE·신호단독 LIMITED ACTUAL PASS 유지. M3전체완료 아님.

원본 `m3combined-20260929-lead-signal-01`은 FAIL 그대로다. 그 run은 frame11435 첫startupcycle에서 없는 `apply()`를 호출해 command/log 이전중단, completedcycle0. 원래 없던 age/command를 원본에 소급추가하지 않았다. 원본runner bytecopy는 이번checks/original-runner.py에보존하고 원본source manifest의hash와일치를확인했다. 원본runtime/server42개·이전signal성공331개 해시불변.

## 정확한 코드 수정

`scripts/run_m3_combined.py:74`의 명령 경로를 `a.apply_control(command)`로 고쳤다. 실제 contract는 CombinedAdapter → SignalControlAdapter → NaturalSignalAdapter → EmptyRoadRgbAdapter/M3FrontAdapter → M2ControlAdapter → CarlaAdapter의 상속경로이며 `CarlaAdapter.apply_control`에서 ControlCommand타입, 현재frame/timestamp freshness를 검사하고 CARLA steer=-internal steer / throttle·brake그대로 변환한다. 반환값은 기존과같이 사용하지 않는다. 별칭apply/getattrfallback/runner직접vehicle명령/예외무시 없음.

그 외 runner startup/normal/finalization 호출을 기존 성공signal runner와대조했다. PNG audit/preview 예외를 기존성공runner처럼errors에남겨result.json을완료하도록finally경계를맞췄다. Controller/Behavior/Localization/adapters/estimator/config값은 이번turn에서변경없다. 원본202source와비교할때기존파일차이는runner1개, 신규파일은test_m3_combined_runner.py1개뿐이다.

매cycle 명령 전 row를메모리에서구성하고 기존JSONL에한번기록한다. `control_mode=STARTUP/NORMAL/ENDPOINT`, 계산command와관측age, `command_call.method/attempted/returned/exception`, `cycle_completed`를구분한다. 호출실패는해당row를JSONL및result.failed_command_cycle에보존후예외를다시올린다. 성공호출647과완료cycle647은 실제차량반응을단독증명하는지표가아니며, 아래GT속도/거리로따로평가했다. Finally emergency brake는정상cycle/호출수에합산하지않는다. default=str/필드삭제/범용serializer추가없음.

## Offline regression: 실제 runner 경계

`tests/test_m3_combined_runner.py`3개는 실제 `execute()`/loop/Behavior/Controller/상속된apply_control/명령변환/파일writer를사용한다. CombinedAdapter의서버/모델/관측/actor외부의존성만명시적ScriptedAdapter/Vehicle로대역화했다. `apply_control` Mock없음, 없는apply를허용하는무제한Mock없음. Fixture속도/위치는스크립트이며실제인지/동역학성능검증아님.

1. 수정전현재소스로첫startupcycle을실행해동일AttributeError를실제로검출했다. `original-regression-failure.txt`에1testFAIL로그보존. working tree reset/checkout 없음.
2. 수정후startup hold→freshGREEN/lead→normal command→합성정지/이동/종료까지실제loop를통과. throttle/brake일치, 비영steer에대한부호반전, 정상JSONL/result저장확인. module code의호출만apply로되돌린in-memory mutant도FAIL검출.
3. cycle2의최하위Vehicle.apply_control에예외주입. 시도3/반환2/완료2, JSONL3행중실패행의command/age/exception보존, primaryfailure유지, finally safetybrake/cleanup/resultFAIL검증.

최초수정후test에서는tuple/list와Enum의메모리dictionary를JSON재로드값과직접비교한assertion오류2개가있었다. 검사만표준JSONroundtrip 비교로정정했다(생산serializer우회없음). 그로그도보존했다. 최종Windows/실제WSLperception 각각관련**59/59 PASS**. 동일집합이므로고유118개로합산하지않음. 전체suite미실행.

## 동일조건 준비와 provenance

기존 WSL Ubuntu-22.04 Python3.10.12 `/home/taeho/.venvs/m3-perception-rfdetr/bin/python`, CARLA0.9.16, RF-DETR1.10.1/384/FP32 eager, torch2.10.0+cu128, torchvision.25.0+cu128, CUDAavailable. 기존weight SHA256 `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d`. 설치/다운로드/환경변경0. 바로전combined01과같은환경이며더이전신호단독Windows3.12.14와는다르다.

Source/config203 SHA256을실행전에고정하고종료후203/203확인. `config/m3_combined_road15_{route,scenario}.json`, static target/HSV는원본과byte동일. Road15/lane1, initialgap8m, egocap2m/s, lead1m/s×2.5s, max120simseconds. 기존geometry/JSONreload/fullgate근거유지, runtimegate도통과. B2B/Natural singleRGB/listen/soleconsumer, nominal10Hz/same-frameRadar, confidence.10/raw.05/support6/P10/eligiblemedian, inclusive.25s와GREENdistinct2 모두동일. Natural signal mutations0, GT는소유권·평가·안전감독만. No-catch-up/dynamicfollowON, 기본launcher/renderer override없음/RHI UNVERIFIED RECORD_ONLY.

## Actual timeline와명령

- 00:05:02 KST process0/ports0、새 run directory없음. 전용PID7556 생성00:05:13.2255288KST. 최초독립snapshot→필요Town02load1회→async/null/rendered/actor0. 신규actor는실제setup기록에서확인: ego135/collision136/GNSS137/IMU138/lead139/leadcollision140/RGB141/Radar142. 과거ID를입력으로가정하지않음.
- Settling20 + Front startup30, RF-DETRwarmup10. 첫rawRGB frame12227/sim21.39901002496481, 1280×720 BGRA8/3,686,400B 즉시저장. SHA256 `ca45f36f26682d811c18984483a048ad9f4cb70ac51e1f2566680f130663356b`.
- 첫명령정상반환 frame12257/sim22.89901004731655. ControlmodeSTARTUP4cycles: 3개MISSING_LEAD준비대기와1개valid입력arminghold. phaseAPPROACH표시는마지막holdcycle에먼저바뀌므로phase카운트STARTUP3과mode카운트4를혼동하지않음.
- 첫NORMAL frame12261/sim23.099010050296783. 실제정상초기CRUISE/FOLLOW접근. FOLLOW첫frame12302/sim25.149010080844164, 센서속도1.612245/GT1.616167m/s. Sensor/GT≤.2첫FOLLOW frame12380/sim29.049010138958693; 이후지속정지근거확보. UNKNOWN/첫GREEN확인대기1cycle은정상앞차보호로계산하지않음.
- GREEN+lead정지보호 frame12735/sim46.799010403454304부터, LEAD_MOVE전환 frame12775/sim48.799010433256626까지**2.0000000298023224s**. GREEN_LEAD_HOLD phase40행+전환경계sample. 모두NORMAL/FOLLOW/freshGREEN2이상. 신호cap2/endpointcap2, 앞차cap및최종target0..0.0009116343515464346m/s. 38행brake1, frame12761/12762의미세throttle.000509604/.000517808도보존한다. GTspeed0..0.002183360979m/s, harnessoverride0. 따라서GREEN이신호제한만해제하고앞차제한을해제하지않음을실제확인했다. 완전한zero-command만있었다고쓰지않음.
- lead사전정의이동개시frame12775. Ego≥1m sensor/GT재이동확인frame12832/sim51.649010475724936, 당시egoGT.834669m/s. 최종재이동sensor2.165743466370/GT2.165743466368m.
- 최종frame12903/sim55.19901052862406, 관측32.350000482052565s. 완료647cycles=STARTUP4+NORMAL643, API시도647/반환647/명령예외0/safetycycle0. Behavior통계CRUISE41/FOLLOW601/EMERGENCY_STOP5(초기hold4+GREEN확인대기1;ABORT아님). endpoint제한정지없음.

## 수치와제한

| 지표 | 실제결과 |
|---|---|
| RGB/Radar callbacks | 677 / 677 |
| Detector scheduled/processed/positive | 323 / 323 / 323 |
| Same-frame association | 323/323 SUCCESS |
| Detector failure/superseded/evicted | 0/0/0 |
| GT gap min/max | 2.982771799 / 8.000000187m |
| sensor gap min/max | 2.991022284 / 8.018044434m |
| final GT gap | 3.266705635m |
| min ego / lead stop-line margin | 12.380887037 / 4.214696699m |
| max lead / signal source age | .150000002235 / .050000000745s |
| normal INVALID/freshnessABORT/stale reuse/GTdecision | 0/0/0/0 |
| collision / signal mutations | 0 / 0 |
| final sensor / GT ego speed | .055545345 / .035078369m/s |

최종 정지는기존`센서와GT속도≤.2m/s 연속≥1s`의제한된normalFOLLOW정지다. Exact0/productioncarfollowing은미검증. GREENhold와재출발PASS를endpoint/UNKNOWN/ABORT로대체하지않았다. RED+움직이는lead actual0frame이므로**OFFLINE_ONLY**. 여러신호/날씨/seed/차량·가림·교차로통과·일반실시간/production estimator/selector는미검증.

## 종료와시각증거

FrontFINISHED/failurenull/quiescent/activecallbacks0/queued0/occupied0/reservedbytes0, detectordrainPASS. Owned8개 exactdestroy+postabsencePASS, unexpectedactor0. Settings/weather/spectator restoration PASS, independentpostTown02/async/null/rendered/actor0. 00:07:36.7166424KST PID7556path+UTCcreationidentity검증후정상WM_CLOSE, supervisor00:07:38.2557436 EXIT_OBSERVED **exit0**. Ports2000–2002해제. Forcedtermination0. 단독closeProcess객체exitnull과supervisor실제exit0구분.

`result.json`의당시`PASS_PENDING_SERVER_EXIT`는덮어쓰지않았다. 별도`...-checks/assessment.json`에serverexit까지포함한LIMITEDACTUALPASS를기록한다. Runtime evidence+파생review총128,551,167B<209,715,200B. Callback안PNG/inference추가0. 원본과대표4장이모두실제동일run에존재한다.

- `review/00012736.png`: GREEN_LEAD_HOLD, same-frame선택bbox/Radarpoints/신호ROI.
- `review/00012776.png`: LEAD_MOVE시작, same-framebbox/Radar/ROI.
- `review/00012261.png`, `review/00012833.png`: 해당framedetector미처리, RGB/ROI만표시. 다른framebbox를끼워넣지않음.
- 이미지/원본은 `results/m3/m3combined-20260930-lead-signal-02/` 아래. Rendererrootcause는계속NOT_CONFIRMED.

## 다음행동하나

**이번제한된동시통합PASS와정지기준/미검증범위를검토한뒤관련변경의선별checkpoint범위를승인한다.** 추가actual/튜닝/새기능자동진행없음. Commit/push/Notion0, staged0, unrelated/autosave/raw/historicalFAIL보존, handoff미commit.

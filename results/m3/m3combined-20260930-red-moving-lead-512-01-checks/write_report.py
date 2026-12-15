from pathlib import Path
import json,hashlib
C=Path('results/m3/m3combined-20260930-red-moving-lead-512-01-checks');R=C.parent/'m3combined-20260930-red-moving-lead-512-01';a=json.loads((C/'assessment.json').read_text());r=json.loads((R/'result.json').read_text());rows=[json.loads(x) for x in (R/'control.jsonl').read_text().splitlines()]
text='''# RED + 움직이는 앞차 / detector512 — LIMITED ACTUAL PASS (2026-09-30)

Run `m3combined-20260930-red-moving-lead-512-01`. Fresh server/actual **1회**, 자동 retry0. 이번512 구성·Town02 road15/lane1·기존 acceptance에서만 **LIMITED ACTUAL PASS**. M2 COMPLETE, 앞차 LIMITED FIRST INTEGRATION COMPLETE, 신호단독/GREEN통합 제한적PASS 유지. M3전체완료/production detector·selector 채택/일반실시간/다중seed·날씨 검증 아님. 과거 RED actual 두 FAIL과 과거 RenderThread exact cause NOT_CONFIRMED 유지.

## Runtime 연결 및 실행 provenance

- HEAD `471bf103610304c0f7cc41d445372a1e00e27396` + 기존 미커밋진단코드 + 이번최소연결. `source-manifest.json` 214개 source/config/test 고정, 실행후전부불변. 직전diagnostic 소스와 변경5파일 및 신규2파일; config 모두동일. weightsSHA `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d` 재확인.
- **기본384/모델생성384/이번요청512/실제적용[1,3,512,512]·float32를 구분.** 같은 RFDETRNano(resolution=384), predict(shape=(512,512)), batch1 FP32 eager. 공용default384는shape인자를생략해기존동작유지. RGB1280×720/HSV·ROI그대로, bbox재scale0, 새CUDA동기화0. 기존predict후synchronize는유지; 새forward검사는tensor shape/dtype와counter만기록하고target_sizes GPU→CPU복사를하지않음.
- `src/autonomy/m3_detector_input.py`: 명시적384/512 및실제forward검사. `m3_detector_adapter.py`: 동일backend/warmup 경로로override전달, model_record입력provenance. `m3_combined_red_adapter.py`: run별값전달. `scripts/run_m3_combined_red.py`: `--detector-input 512` → 실제adapter연결. results분석스크립트import0. 기존controller/localization/behavior/estimator변경0.
- WSL Ubuntu-22.04 기존perception venv/RF-DETR1.10.1/torch2.10.0+cu128/동일weights. 서버CARLA0.9.16 기본launcher·renderer override0, RHI UNVERIFIED RECORD_ONLY. Natural signal mutation0, dynamic spectator-followON, no-catch-up, nominal10Hz/latest-frame, confidence.05/.10/support6/P10/median/controlfreshness inclusive.25/GREENdistinct2 유지. Shadowhistory max_age3.2는기존값이며실제제어freshness를대체하지않음.
- 실행명령 원본: checks/invocation.json. `scripts/run_m3_combined_red.py <NEW_OUTPUT> --host <현재gateway> --weights /home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth --scenario config/m3_combined_red_scenario.json --detector-input 512`. **재개명령은설명용이며새actual승인이아님.**

## 실행 전 핵심 검사

신규5개: default384 / RED실제runner512→실제load/backend/warmup10+normal호출 / source stamp·원영상bbox·JSON / 잘못된shape·FP16 fallback거부 / 최하위차량예외와FAIL저장·안전·cleanup / CLI wiring경계. 모델·외부actor는제한된test double이고실제apply_control/Behavior/Controller/writer는재사용. 이는오프라인연결검증이며실제인지성능아님.

Windows·실제WSL환경 **관련고유52/52 각각PASS**, 두환경합쳐104고유테스트라고하지않음. 실제모델추론은actual startupwarmup10와runtime506으로**516회**;20장/60회benchmark재실행없음. 초기테스트실패: 새double의중복front폴더생성과기존진단double의새keyword 미수용. 모두서버전fixture만보완, WSL초기실패로그보존. 새로운기능튜닝없음. 사후Windows에Pillow가없어overlay는기존WSLPillow를재사용했으며설치0/추가추론0.

## 실제 준비 및 timeline (simulation time; wall-clock과분리)

- PID20312, exe D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe, 생성UTC2026-09-30T14:44:52.4359481Z. 시작전OSprocess0/ports0; 독립Town02 async/null/rendered/actor0 PASS. Current target34/group[34,35,36] 실제재확인. 기존ID를가정하지않음.
- Actor: ego135/collision136/GNSS137/IMU138/lead139/lead-collision140/RGB141/Radar142. 초기gap8.000000m. 정확설정 road15/lane1, ego상한2m/s, FAST1m/s→SLOW.2m/s×16s→계획제동. 12.5–13.25s 시간창/최대120s불변.
- Warmup: 정지중source12243에서10회512, 정상통계별도. 이후control1014cycle /50.700000755 simulation s. STARTUP672/NORMAL342, command시도/정상반환/완료 각각1014. Safety-cycle0. Finally안전제동은정상cycle미합산.
- GREEN2: source12655 @47.027678903 → consume12656 @47.077678904, FAST요청. 앞차는GREEN중53.827679005에선통과.
- 다음freshRED: source12915 @60.027679097 → consume12916 @60.077679098. GREEN2대비13.000000194s로기존시간창내. ego정상접근시작, lead SLOW요청. startup hold를RED정지성공으로계산하지않음.
- **신호독립제한 witness**: frame13112–13118 /69.877679244–70.177679248, 연속7sample/0.300000004s, 앞차실제변위0.060058538m/속도약.245624m/s. Signal cap1.954717→1.297179m/s, lead cap2.000000→1.914515, endpoint cap2.000000. 신호cap이둘보다작으며 egoGT1.964468→.830645m/s, sensor1.966252→1.288759. 기존deceleration witness qualified=True. 전체moving+signal-dominant124cycle을연속124cycle의단일감속성공으로부풀리지않음. 두번째13sample구간은qualified=False로그대로보존.
- frame13119의일시적저속1sample후반등은지속정지로계산하지않음. 정상STOP_SIGNAL정지연속구간은 **13133–13257 /70.927679259–77.127679352,6.200000092s**, sensor/GT≤.2m/s. 기존≥1s기준최초확인은RED_HOLD event13153 @71.927679274.
- 계획제동: source13235/consume13236 @76.077679336, RED후16.000000238s. 앞차계획제동후별도종료hold약1.050000016s. END13257 @77.127679352. 정상접근거리17.565748m. 최종sensor/GT모두0m/s(이번관측사실이며일반exact0성능보장아님).

## 관측·동시부하·선택오류 검토

- 실제forward **516/516** shape512/FP32통과; warmup10 /정상detector506. model-warmup.json은10회시점의불변기록, result.model은최종516회로구분.
- RGB1044/Radar1044, raw consumer2088/2088·queue0·activecallback0·drain성공. Detector eligible/scheduled/processed506/506/506; 실패0/superseded0/skippedbusy0/results eviction0, finalpending0/peakpending1. bounded scheduler event로그1001개discard는의도된event ring통계이며추론result상실아님.
- 기존detector timing(전처리+추론+후처리/검증 worker구간)은 **mean24.890386 /P5020.626099 /P9552.273529 /max60.438006ms**, 표본506. GPU커널단독시간과동일하지않음. CARLA동시부하에서측정한관측age: 앞차max.150000002235s, 신호max.050000000745s. 정상freshness/INVALID/ABORT0. 초기12244–12246의MISSING_LEAD_OBSERVATION3cycle은STARTUP제동이며stale위반아님. 일반실시간보장으로확장하지않음.
- 전체tick1064, request interval 최소50.031443ms,평균65.658748ms,max12594.869034ms,<50ms0. 최대값은정지상태model load/warmup경계포함으로정상제어추론max와구분. no-catch-up유지.
- LeadVehicleObservation **506/506 exists/on_route**, support min9/median42/max63. 같은source Camera/Radar/GT frame/time확인 후506개비교. GT는사후평가만, runtime선택변경0.
- gap error bias/MAE **.017702256m**, RMSE.018585512, P95.027248707,max.060015282. max오차source12867: estimate18.533362/GT18.473346m,IoU.933793. 상대속도 bias.000399693/MAE.002623821/RMSE.015836755/P95.004444987/max.235480976m/s. adjacent gap max.185098m.
- Stored GTego transform+rigid Camera mount+GTlead vertices로동일source bbox를사후projection. Geometric IoU≥.3 506/506,≥.5 501/506,≥.7 484/506,최소.385353. 최저12799는부분bbox/candidate51/conf.104831/support12/gaperror+.022098m. 전체차체bbox항상유지라고쓰지않음. 가용506개에서큰false-near재발은관측되지않았으나7289/7153원본없는과거회귀까지검증했다고하지않음.
- 정상run의선택bbox/confidence/support/trace요약은506개저장. 전체rawclass출력/fulltrace는상실시bundle에만보존하는기존정책이므로모든506개selected raw class를복원했다고하지않음. 대표동일source12791/13153은실제원본+선택bbox+GTbbox+실제Radar overlay 저장,13153앞차/RED시각확인. 원본없는worst source에가짜overlay생성안함.

## 안전·원본·진단·종료

- MinGTgap **5.589118m**, final **6.562417m**. Ego정지선min/final **1.997512m**,ego route endpoint잔여min **1.500688m**. Lead전차체 minOpenDRIVE s(road끝여유) **2.253103m**,frontmax9.459208m로10.5m상한내. lead stop-line margin최소-9.459208m는승인된선행차선통과이며ego침범이아님. Collision0/GTdecision0.
- 진단ON, capacity4/peakRGB14,745,600B/eviction502. 상실없어loss=None/saved0/missing0/secondary0/observer·traceerror0. **미발생failure bundle을4개완료라고쓰지않음.** 정상event7장모두저장. 최초전체RGB12214 @24.977678575,3,686,400B,hash `fa7f763b628c1f59a69cef8d73db6c7962170115b139e678d7bd63687dc4219d`,즉시저장receipt/hash확인. Runtime디렉터리143,934,529B <200MiB.
- Sensor/detector drain PASS, owned135–142 destroy/absence PASS, settings/weather/spectator/map복원PASS. 독립post Town02 async/null/rendered/actor0 PASS. 신호setter0이라상태를강제복원하는mutation없음.
- 종료직전PID/전체경로/UTCcreationidentity일치.23:47:18.611780KST 정상WM_CLOSE, canonical supervisor23:47:19.871273 **exit0**. close-receipt의임시Process exit_code=null은null그대로이며0근거는server-observation. ports2000–2002해제, 강제종료0. Runtimeerrors0, crash/timeout0. 잔존차단없음.

## 결과 파일 / Git / 다음 행동

`result.json`의PASS_PENDING_SERVER_EXIT는불변원본으로유지하고, 정상server exit까지합친최종판정은checks/assessment.json의LIMITED ACTUAL PASS로별도저장했다. source/config manifest214개불변, 기존original RED33개기록hash불변. 원본과unrelated삭제/overwrite없음. 분석스크립트는checks에만추가; live 정책/기본값튜닝없음. commit/push/Notion0, staged0.

- 실행원본: `results/m3/m3combined-20260930-red-moving-lead-512-01/`
- source/invocation/tests/assessment/same-source-evaluation/overlay/종료receipt: 동일이름 `-checks/`
- launcher소유권/exit0: 동일이름 `-server/`
- 보고서: `docs/M3_COMBINED_RED_512_2026-09-30.md`

다음 행동 하나: 사용자가이번512구성의제한된actual PASS와한계를검토하고선별checkpoint여부를결정한다. **자동추가actual/해상도비교/production승격/다음기능진행없음.**
'''
report=Path('docs/M3_COMBINED_RED_512_2026-09-30.md');report.write_text(text,encoding='utf8')
h=Path('CHATGPT_HANDOFF.md');old=h.read_text(encoding='utf-8-sig');h.write_text(text+'\n---\n\n이하 이전 기록(당시 판정 보존):\n\n'+old,encoding='utf8')
status='''# RED + 움직이는 앞차 / detector512 LIMITED ACTUAL PASS — 2026-09-30

`m3combined-20260930-red-moving-lead-512-01`, fresh actual1회. 기본384·모델생성384 유지, 이번predict512만변경. 관측506/506, 정상독립신호감속witness7samples/.300s,앞차변위.060059m,정상RED정지6.20s/예정제동후hold1.05s. MinGTgap5.589118/final6.562417m,정지선여유1.997512m. Collision/freshness/ABORT/GTdecision0(초기missing3은startuphold). Cleanup/복원/postactor0/exit0/ports0. 기존PASS·과거FAIL보존,production/M3전체완료아님. [상세](docs/M3_COMBINED_RED_512_2026-09-30.md).

---
이하 과거 기록:

'''
p=Path('STATUS.md');p.write_text(status+p.read_text(encoding='utf-8-sig'),encoding='utf8')
p=Path('NEXT_ACTIONS.md');p.write_text('# 다음 행동 — 2026-09-30\n\n**이번512 RED+움직이는 앞차 LIMITED ACTUAL PASS 검토 및 선별checkpoint 승인 여부 결정.** 추가actual/튜닝/commit·push 자동진행없음. 기본384유지. [보고서](docs/M3_COMBINED_RED_512_2026-09-30.md).\n\n---\n이하 과거 next-action은 현재 승인이 아님:\n\n'+p.read_text(encoding='utf-8-sig'),encoding='utf8')
for name,body in [('DECISIONS.md','실행별detector-input512만허용하고공용기본384/모델생성384를유지했다. 공식predict shape override,새GPU동기화0. 이번제한적actual PASS를production/전체M3완료로승격하지않는다.'),('DEVELOPMENT_LOG.md','Windows/WSL핵심동일52각PASS 후freshactual1회,관측506/506·정상RED독립감속/정지PASS. 원본과실패보존,source214불변,drain/복원/exit0. 초기fixture수정과관측범위한계는상세보고에보존. commit/push0.')]:
 p=Path('docs')/name
 with p.open('a',encoding='utf8') as f:f.write('\n\n## 2026-09-30 — RED detector512 run-specific LIMITED ACTUAL PASS\n\n'+body+' [상세](M3_COMBINED_RED_512_2026-09-30.md).\n')
print('report/handoff/status updated')

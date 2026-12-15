# M3-B3B4 — unified single-lead detector Shadow

## 실행 전 고정 계약

2026-09-23 사용자 승인: actual run 최대1회. 준비/실행 실패 후 자동 수정·재주행 없음. 결과/코드는 사용자 검토 전 미commit. B3B3 문서 checkpoint `b86c42c9b29c28dbc118e922e64d64e65321829f` push 완료.

- Town02 / 기존90m route / GNSS+IMU N0 seed2042 / ego20km/h / offset0 / ClearNoon / sync20Hz.
- 같은 `vehicle.lincoln.mkz_2020` lead 하나. 동일 road/lane centerline `Waypoint.next()`로 ego bbox 길이+30m 앞 생성. 정지 후 평가 GT bumper gap 30±0.5m·same lane·앞뒤 순서 확인; 불일치 시 재배치 없이 BLOCKED. 이 허용치는 scenario 초기조건이며 perception 정확도 기준이 아니다.
- 환경 lead는 관측 중 local forward constant velocity20km/h, autopilot/TM/감속/차선변경 없음. Ego는 기존 SensorControlDryRun→Controller 명령을 실제 적용. exact lead ID만 허용하고 다른 차량/보행자·collision·lane/route·INVALID·timeout 중단 유지. Lead collision도 독립 기록한다.
- Front RGB1280×720/FOV90/tick0/lens0, 기존 mount(1.5,0,2)m. Radar 기존 bbox-front+0.1m/z0.8, FOV30×10°, range60m,1500points/s,tick0. Radar raw validation/B2D startup eligibility만 기록하며 fusion·거리/상대속도·Behavior 입력 없음.
- perception venv에 carla0.9.16만 추가. Python3.10.12/rfdetr1.10.1/torch2.10.0+cu128/torchvision0.25.0+cu128 그대로. project venv 불변. 전후 pip check/list와 imports는 `results/m3/m3b3b4-preflight-20260923/`.
- RF-DETR Nano pinned SHA256 `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d`;384px/FP32 eager/CUDA. 수집confidence0.05. production threshold 아님. 모델 변경/CPU fallback/해상도 감소/네트워크 모델 다운로드 없음.
- 실제 정지 Front RGB1장을 같은 detector worker에서10회 warmup, warmup 결과는 Shadow 통계/정답 비교 제외. 이후 첫 READY 제어 cycle의 실제 clock에 scheduler를 ARMED하고 SHADOW_START 기록.
- **시작 후8.0 simulation seconds**에서 scheduling admission 중단→ego throttle0/brake1→lead teardown 정지→sensor/GT 각각속도≤0.2m/s 연속1초→detector join5초→Front late-window/seal/drain→actor cleanup/restoration. Route completion/endpoint는 성공 조건이 아니다. 기존 Localization/Controller/Route/stop-duration 구현 변경 없음.
- 20Hz RGB / stride2 nominal10Hz. Window의 첫 frame 자체는 시작 전 측정이므로 제외. 예정eligible 약79~80은 참고치이며 처리율 합격기준 아님. 하나의 pending 최신 frame, 하나의 active inference, 결과128/events1024/GT640/Radar640 제한. 원본timestamp를 추론시각으로 바꾸지 않는다.
- overlay는 시작frame+**2,42,82,122,158**로 사전 고정(0.1/2.1/4.1/6.1/7.9초). 처리되지 않은 frame은 NOT PROCESSED 표시, 좋은 검출 frame으로 대체하지 않는다. 보존 raw는 기존 검증된22장 선택을 유지하고 overlay5장용 메모리 최대18MiB 추가. 총 evidence200MiB. static preview 별도.
- GT는 같은 snapshot frame의 lead bbox를 고정된 sync tick의 camera transform으로 투영. [CARLA0.9.16 공식 기하](https://carla.readthedocs.io/en/0.9.16/tuto_G_bounding_boxes/)의 intrinsic focal=w/(2tan(FOV/2)), UE(x,y,z)→camera(y,-z,x)를 적용. near0.05m edge clipping/화면 clipping. VISIBLE/PARTIALLY_VISIBLE/NOT_VISIBLE는 **frustum 기하 가시성**이며 물체 가림의 pixel-level 정답이 아니다. GT/frame/time을 detector에 입력하지 않는다.
- same-frame 결과마다 raw count/candidate bbox·class·confidence/GT bbox·visibility/IoU/추론시간/age 기록. VISIBLE processed frame에서 VEHICLE nonzeroIoU≥1이면 positive observed YES. 정확도/production IoU 기준 PASS라는 뜻이 아니다.

## 사전 infrastructure PASS 조건

unified import, CARLA+CUDA 동시실행, exact actor allowlist, raw Front 정상 수신/원래 stamp 보존, warmup10완료, detector 실제추론>0 및failure0, GT same-frame 평가누락0, bounded diagnostics 누락0,8초정확한window종료, fault없는ego sensor control 및GTfallback0,collision0, 실제정지/1초유지, 고정overlay5개, raw ledger/inventory/hash/bytes,200MiBbudget,detector/sensor drain,cleanup/restoration/independent actor0,전용server exit0. 하나라도 미충족이면 PASS 아님. Positive observed는 별도이며 infrastructure PASS와 합치지 않는다.

Fresh process/port0→canonical server최대1회→독립fresh snapshot→필요시Town02 load최대1회→독립Town02 async/null/rendered/actor0→즉시preflight→actual최대1회→independentpost→server종료. unexpectedbaseline은 repair없이BLOCKED.

## 현재 검증 기록

신규40/40 offline PASS. 최초37/37도PASS, cleanup실패 경로3개 추가. 앞선 Windows848/848 PASS 후 추가3개를 포함한 최종회귀를 진행한다. Actual CARLA = NOT_RUN (아래 후속 실행 기록 전).

## 실제 실행 결과 — 2026-09-23 01:34~01:36 KST

**M3-B3B4 SINGLE-LEAD DETECTOR SHADOW FAIL** / **positive vehicle detection observed = YES**. Actual1회만 수행. 최초 결과를 소급PASS로 변경하지 않았고 실패후 production code수정/actual retry0.

### Checkpoint / 환경 / 구현 / 오프라인

B3B3문서5개(STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG/B3B3report)만 `b86c42c9b29c28dbc118e922e64d64e65321829f`로commit/push, local/remote일치 확인. 새B3B4는미commit.

Perception venv 전후pip list/check/import 확인결과carla0.9.16만추가,기존ML버전모두불변,기존carla-project환경불변. 통합import/API호출0 preflight PASS. source신규는 `m3_single_lead.py`, `m3_detector_run.py`, `adapters/m3_detector_adapter.py`, `scripts/run_m3_detector_shadow.py`, `tests/test_m3_single_lead.py`. 기존수정은M3FrontAdapter의기본no-op hook4개, raw consumer의validated immutablepacket노출, scheduler의nonblocking request_stop 추출이다. 기존Localization/Controller/Route/Behavior/N0/N1/stop-duration알고리즘변경0.

| 오프라인 검증 | collected/executed PASS | exit |
|---|---:|---:|
| 신규 |40/40|0|
| 관련 M3 |453/453|0|
| Windows3.12.14 전체 |851/851|0|
| WSL Ubuntu22.04.5 Python3.10.12 전체 |851/851|0|

최초37/37·관련450/450·Windows848/848도PASS였으며 cleanup추가검사3개 후 최종위수량으로확장했다. 테스트FAIL수정 이력없음. 테스트후actual동안sourcehash변경0. 단mock은`get_actor()`가None/존재하는경우만모사했고 실제CARLA cached proxy semantics를 충분히모사하지못했다. 이한계는actualFAIL원인분석으로드러났다.

### 한 번의 session / 실제 조건

Run **`m3b3b4-20260923-single-lead-01`**. Windowsprocess/port0,WSL관련process0 확인→canonical launcher동일인수(창표시만Hidden)→PID25676,01:33:13.824738KST시작. 실제fresh mapTown10HD_Opt/async/null/rendered/actor0였으므로SessionObserver기존prepare_town02경로1회→Town02독립snapshot01:34:16.717920→즉시runnerpreflight→prepare sync0.05.

Ego135/lead139 모두Lincolnmkz2020,road12/lane-1,GT초기bumpergap **29.997273373m**. Command targetego/lead20km/h,leadconstantvelocity명령은window중유지. **실제GT lead speed는4.199794~5.795118m/s(mean5.534510)**로변동했으며,지령유지를실측속도완전일정으로표현하지않는다. Lead정지/차선변경시나리오는없고종료후에만정지명령. Detector/Radar가ego제어에연결되지않음.

ActualFrontRGB/Radar는사전기준과동일. 정적preview직접확인PASS. 모델pinnedweight/CUDA/FP32 load1회,실제정지RGB warmup10완료. 첫warmup1.45845s,이후약14.7~21.9ms로본관측통계에서제외.

### 관측 / 검출

| 항목 | 실제 값 |
|---|---:|
| SHADOW_START |frame22872 /35.114723876s|
| SHADOW_END |frame23032 /43.114723995s|
| 실제 관측 길이 |8.000000119s|
| window rawRGB/Radar |159/159 (시작·끝 경계 제외)|
| 세션전체 RGB/Radar/pairs |222/222/222;missing0|
| eligible/queued/processed |79/79/79|
| SUCCESS_DETECTED /SUCCESS_EMPTY |79/0|
| SUPERSEDED/FAILURE/rejected |0/0/0|
| 처리measurementframe범위 |22874~23030,stride2|
| 추론 mean/P50/P95/max |20.805963/18.158050/31.494542/52.273243ms|
| GT geometric VISIBLE processed |79|
| positive nonzeroIoU frame |79|
| 수집VehicleCandidate수 |4,795|
| 전체candidateconfidence mean/P95/max |0.099762/0.216245/0.713223|
| 전체candidateIoU mean/P95/max |0.139812/0.741911/0.942902|
| frame별최대IoU min/mean/P95/max |0.069630/0.796225/0.932673/0.942902|
| frame별최대IoU candidate confidence mean/P95 |0.379310/0.626987|
| publication simulationage mean/max |0.001266/0.050000s|

추론시간은B3A입력변환을포함한schedulercall시간이며warmup·GT계산시간제외. simulationage는caller가마지막게시한simulationclock기준으로,정확한transport/end-to-endlatency가아니다. 실측79개는nominal10Hz viability근거이지항상10Hz보장이아니다.

고정overlay **22874/22914/22954/22994/23030** 모두실제처리됐고cyanGT/yellowdetector로보존. 0.05수집threshold라낮은confidence의중복/배경candidate가많다. 79/79positive는사전nonzeroIoU조건충족이며정확도79/79또는production신뢰도보장이아니다. 아직negative/가림/다양한거리·조명/반복·independentholdout없고productionconfidence/IoU도미확정이다.

Radar222packets:STARTUP_NO_PREDECESSOR1/STARTUP_ELIGIBLE221. rawfinite/geometry와startupeligibility만검증,실제상대속도정확도·association·gap·FOLLOW검증아님.

### GPU / 제어 / 정지 / evidence

GPU nvidia-smi사용량MiB:CARLA전902,model전3208,load후3457,warmup후3528,관측3547/3555/3563,cleanup후3568,server종료후881. PyTorch최대allocated168,234,496bytes/reserved195,035,136bytes. nvidia수치는표본peak이며진정한전체VRAM고수위가아니다. OOM/crash/fallback없음.

INITIALIZING1/READY191/INVALID0,초기화0.100000001s,GTfallback0/stale reuse0/collision0. SensorpositionRMSE8.36e-10m,속도MAE0.040392m/s,bias-0.001087m/s,heading평균1.46e-7rad. Ego관측window속도MAE1.039350m/s(출발가속포함;순항MAE아님),횡RMSE0.000636m/max0.001773m.

8초후normalroutefinish대신`COMPLETED_WINDOW` intentionalstop. throttle0/brake1,최종GTspeed0.000336836m/s,Sensorstop1.000000015s/GTstop1.050000016s. Endpoint는이번합격대상아님.

Raw22장 **81,100,800bytes**:livecounter=ledger=inventory=actual합계/hashPASS. Overlay5장+staticpreview+로그포함원본55파일 **97,577,178bytes**(<209,715,200). Frontlatewindow/seal/consumerdrainPASS,detectorDRAINING→FINISHED/worker0/pending0. ResultJSONparsePASS. Noafterfinalstray/frame0,metadata/diagnostic누락0. 원본manifest는별도audit폴더에저장했다.

### 실패 계층 / 원인 1차 분석 / 종료

| 구분 | 근거 |
|---|---|
| 마지막 성공 |8초관측/79추론/안전정지/Front·detectordrain/기존CARLAcleanup/settings복원|
| 실패 단계 |신규ownedlead잔존확인. `M3DetectorAdapter.close()`의`self._world.get_actor(self.lead_id) is None`이false|
| 결과 |`cleanup.lead_absent=false`→`cleanup.ok=false`→top-level **FAIL**,runnerexit1|
| 동시에 확인된 사후사실 |별도SessionObserver01:35:25.996453KST에서Town02/async/null/rendered/vehicle0/walker0/sensor0. settings/weather/view복원PASS. 따라서실제lead잔존이증명된것은아님|
| 코드상 강한 설명 |CARLA `World::GetActor`는`Episode::GetActorById`의cached actor description으로객체를만들수있다. `get_actor(id)`non-None은현재생존을뜻하는검사가아님|
| 미확인 |실행당시반환proxy의actor_state/cache내용을따로로그하지않아해당객체내부상태까지는미확인|
| 한계 |offlineMock이캐시proxy를모사하지못했고,cleanup헬퍼가새actor존재검사의API의미를잘못선택함|
| 현재 처리 |원본FAIL보존. actual후코드수정/재실행0. 다음에snapshot/liveactor-ID기반검사의최소offline보완을검토|

공식source: [World.cpp98~109](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/World.cpp#L98-L109), [Episode.cpp103~119](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/detail/Episode.cpp#L103-L119), [Simulator.cpp351~361](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/detail/Simulator.cpp#L351-L361). Cache説明と独立actor0が一致するためsource-supportedだが今回判定を後からPASSに差し替えていない。

Sensorunsubscribe警告は重複stopの既存経路から出たがFrontfinalizationの例外/残callbackは0。Scheduler元coreの`actual_shadow=NOT_RUN`フィールドはofflineクラスの固定scopeラベルが残っている。Actualの証拠は上位run/processedframes/rawログに分離されているが、このメタデータ表現も次回レビュー対象とする。原本フィールドを書き換えない。

Server:Hidden起動のため`CloseMainWindow()`がfalse(終了要求未送信)、同一PIDのwindowへ正常WM_CLOSE送信→**01:36:44.275323KST exit0**。強制終了/再起動0。01:37:22KST確認で関連Windowsprocess0/port2000~2002listener0。Server終了後CARLAAPI再接続0。

## 根拠ファイル / 次の一手

- Run原本: `results/m3/m3b3b4-20260923-single-lead-01/` (`result.json`, `run/`, `front/`, `detections.jsonl`, `overlays/`, `independent-post.json`)。
- 独立再集計・原本hash: `results/m3/m3b3b4-20260923-single-lead-01-audit/{summary,run-original-manifest}.json`。runtime判定は変更しない。
- Server: `results/m3/m3b3b4-20260923-single-lead-01-server/`。Offline/env/preservation: `results/m3/m3b3b4-preflight-20260923/`。
- 既存unrelated53ファイル・B2B原本74ファイル保護hash維持。実行後sourcehash不変、staged0、B3B4commit/push0、Notion0。M2 COMPLETE/curvePASS保持。
- **次の行動1個: 原本FAILとindependentactor0をレビューし、lead cleanup判定の最小offline補完範囲を決める。** Confidence変更・window延長・2回目Shadow・association・FOLLOWは行わない。

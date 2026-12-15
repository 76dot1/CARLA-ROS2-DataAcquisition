# Front RGB traffic-signal 최소 오프라인 기반 — 2026-09-28

**Traffic-signal ROI/color observation foundation = OFFLINE VERIFIED (synthetic fixtures). Actual traffic-signal perception / RED stop / GREEN restart = NOT_RUN.** 작업은9월27일 시작,회귀/문서완료는9월28일 KST. CARLA/API/새센서/새inference/WSL/Notion 실행0.

## 앞차 checkpoint

사용자 승인에 따라 **M3 lead-vehicle function = LIMITED FIRST INTEGRATION COMPLETE**. 현재 ODD에서 sensor-only detection/selection, temporary gap/relative speed, CRUISE→FOLLOW, sustained FOLLOW 및 stopped-lead response actual verified. 기존 sensor/GT≤0.2m/s 연속≥1s acceptance에서normal hold2.85s이며 exact0은미도달(last0.0386m/s)이다. Production following/estimators/selector, exact standstill, general real-time guarantee, multi-vehicle/occlusion/multiple-seed robustness는NOT_VERIFIED.

Pacer/D2 PASS checkpoint **db918fe9a79f794f6771ff26d1833e8a44eb25ea** commit/push 완료. Local main=origin/main,staged0 확인. 총12파일: 기존4개adapter/runner변경,신규pacer/test, D2보고서/경량assessment,관련상태4파일의D2 hunk만포함. Raw/handoff/weights/autosave/B3B5 unrelated hunk 제외. 이번신호모듈/테스트/보고서는이commit이후의미커밋작업이다. D2run01/02/03 FAIL과04 PASS 원본243파일hash불변.

## 현재 구현을 읽어 확인한 연결점

|구조|실제 수준|
|---|---|
|types.TrafficSignalObservation|relevant,state RED/YELLOW/GREEN/UNKNOWN,stop_line_distance_m,Stamp 기존구현|
|WorldState / m3_world.assemble_world|ego/lead/signal/route와센서lineage,coverage,age/skew 검증. 오프라인기반재사용|
|behavior.decide|RED/YELLOW의정지경계buffer2m·decel2m/s² 속도제약, GREEN에서해제. 모든lead/signal제약의최소속도와reasons유지|
|STOP_SIGNAL 상태|신호제약이최솟값일때선택. 멀리있는RED에서cruise cap이더작으면CRUISE일수있으나signal_stop_limit은유지. RED이면무조건즉시brake하는구조아님|
|UNKNOWN/invalid|Relevant UNKNOWN은EMERGENCY_STOP. stale/invalid도보수적정지. Valid absence와다름|
|현재M3 FOLLOW runner|signal을scenario-disabled(False/UNKNOWN/None)로만든다. 실제RGBsignal연결아님;이번에변경하지않음|
|Front RGB|BGRA8 packet,frame/simulation timestamp,config identity,bounded ingress/history,종료drain 및evidence기반존재|
|RF-DETR/scheduler|차량후보용. 이번HSV를모델에추가하지않고경량ROI함수만구현|
|Route/Map|road/lane/s,polyline projection,static stop waypoint 관련기존조회경로. 기존empty-road preflight는relevant light를배제하므로신호용actual harness에서명시적단일대상정의가필요|

## 최소 구현

`src/autonomy/m3_signal.py` 하나를 추가했다. 기존types/behavior/controller/localization/route/runner는수정하지않았다.

- `SignalRegion`: relevant 여부,geometry_verified,단일lamp housing ROI(x0,y0,x1,y1),정지경계거리,geometry를계산한frame/time. Camera measurement와동일frame/time여야한다.
- `ColorPolicy`: HSV hue band(빨강은360/0wrap허용),최소saturation/value,최소pixel수/비율을 **호출자가명시**. Production/default threshold 없음. Test의색상값과threshold는synthetic fixture일뿐추천calibration값이아니다.
- `observe_signal`: 기존raw_packet_error로sensor/config/BGRA8/시간검증후ROI의pixel만colorsys로HSV분류. 하나의색만support기준충족하면해당색;무색/어둠/흰색/여러색동시충족은UNKNOWN. Hue policy가겹쳐한pixel에다중색이매치돼도UNKNOWN이다. Confidence model/temporal filter/generic framework는없다.
- `SignalEstimate`: 기존TrafficSignalObservation + ObservationEvidence + 이유 + 색상별count. Camera 원measurement stamp를DERIVED출력과SENSOR origin에보존한다. 현재시각으로restamp하지않는다.
- `stop_line_distance`: static route상의stop_s에서sensor EgoState의앞범퍼를기존Route.project로투영한s를뺀다. 신호기둥거리도GT차량좌표도아니다. 통과후음수도보존한다. Segment hint/정지선route association은호출자가정적검증해야한다.
- `projected_roi`: 기존project_camera pinhole을재사용해 **이미camera-local로변환된static lamp bounds**를ROI로만든다. 뒤/화면외/잘림은None이며신호없음으로해석하지않는다. 실제static lamp geometry추출과sensor pose/mount를통한world→camera 변환은이번에live연결하지않았다.

## Camera relevance와실제evidence 한계

읽은실제저장이미지: `results/m3/m3d2-20260927-stopped-lead-04/front/mount-preview.png`. 도로와앞차가보이나검증대상신호lamp ROI/RED·GREEN pair는없다. 해당run은relevant signal 없는single-lead조건이다. 따라서이이미지로HSV가CARLA신호에서충분하다고결론내리지않았다. 모델재추론/새이미지생성/CARLA조회는없었다.

첫actual 후보는route상관련신호1개,낮/ClearNoon,고정방향접근으로제한한다. 정적lane/road/stop-boundary와정적lamp housing위치로relevance와ROI를구하고,sensor-derived ego pose와Camera mount/intrinsics로같은frame의ROI를갱신하는안을우선한다. 화면고정ROI는stationary Shadow에서만단순하며움직이는ego의폐루프에그대로고정하면안된다. Actor의dynamic signal state/get_state/get_traffic_light_state는classifier/Behavior입력으로허용하지않는다. GT색은독립evaluator label로만사용한다.

## 의미 구분

|상황|출력 / downstream|
|---|---|
|정적route검증상관련신호없음 + 유효Camera/geometry|VALID_ABSENCE,relevantFalse,UNKNOWN,None,valid stamp;CRUISE가능|
|관련신호있고단일색상support|relevantTrue,RED/YELLOW/GREEN,정지경계거리,valid stamp|
|관련신호어둡거나색상충돌|relevantTrue,UNKNOWN,valid acquisition;기존Behavior EMERGENCY_STOP. GREEN/absence fallback금지|
|ROI없음/잘림/잘못된geometry/불일치frame|invalid stamp/coverageFalse;WorldState contract가거부|
|stale/GTsource/잘못된payload|invalid/coverageFalse;무음CRUISE전환없음|
|packet없음/타입잘못됨|예외;새유효관측없음. 향후runner가safe INVALID/ABORT로처리해야함|

Geometry_verified는producer의정적검증선언이지지도진실을모듈이인증하는것이아니다. GT를SENSOR로악의적으로재라벨한입력까지검출한다고주장하지않는다. ActualCamera신호freshness/tolerance는여전히사전계측후정의해야하며FOLLOW의.25s를새신호성능근거로자동채택하지않는다.

## Offline tests

신규 `tests/test_m3_signal.py` **17/17 PASS**, M3관련 **702/702 PASS**, exit0. Red/yellow/green,syntheticred→green Behavior해제,black/white/혼합UNKNOWN,validabsence,missing/clippedROI,stale/frame보존/geometryalignment/GT거부,bytes미확보,bumper거리와투영을검증했다. 기존WorldState assembler와decide까지사용한다. 단위테스트의restart는MotionTarget 해제이며actual차량재출발이아니다.

최초17개중projection fixture의기대bbox가(44,44,55,55)여서실패1개. 기존pinhole식의정답(45,45,55,55)로test만수정하고최초로그보존했다. 알고리즘/threshold를통과시키기위해조정하지않았다. FullWindows/WSL전체는이번에요청범위대로미실행;이전D2Windows1083PASS와구분한다.

## 실제시험준비판정 / 다음하나

**Actual RED/GREEN closed-loop ready = NO.** 핵심contract/HSV/Behavior오프라인연결은준비됐지만,실제단일신호route/정지선/lamp ROI metadata,RED/YELLOW/GREEN label image,temporary HSV값검증,신호용adapter/runner 연결과기존empty-road supervisor범위조정,시각/latency검증이아직없다. Empty-road FOLLOW runner를그대로실행할수없다.

다음행동하나: **단일관련신호의Front RGB Shadow 수집 범위(정적ROI/정지선·평가label·저장항목)를확정한다.** 별도범용framework/추가offline milestone을만들자는뜻이아니며,승인전actual은실행하지않는다. 첫Shadow에서실제image상태를보정·확인한후RED stop/GREEN restart로간다.

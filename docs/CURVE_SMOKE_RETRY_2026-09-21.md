# Town04 Curve Smoke — canonical preflight 적용 후 실제 1회 PASS

**CURVE SMOKE PASS. M2 COMPLETE 유지.** M3는 시작하지 않았다. 이 결과는 동일한 완만한 곡선 하나의 N0 단일 시범주행이며 다른 곡선·교차로·N1 일반화를 주장하지 않는다.

## 시작 상태와 변경 경계

2026-09-21 22:06 KST 확인: main / `c82fa2eefcee2404cd7420f88553a7bd98c41fce`, local/remote main 일치, staged0/lock0. 이전 curve 미커밋 준비 코드·보고서와 unrelated 자료가 그대로였고, 과거 검증 source94개 hash가 모두 일치했다. 새 실제 curve run은 없었다.

이번 실행코드 변경은 `src/autonomy/adapters/m1_adapter.py`의 정적 route 검사를 신규 `route_map_validation.py`로 연결한 것뿐이다. 신규 `tests/test_route_map_validation.py`를 추가했다. 이전 curve 작업의 map guard/harness 변경은 그대로 유지했다. Localization/2D speed/Controller/gains/Route projection/lookahead/stop/센서 설정/기존 M2 기준 불변.

기존 검사는 `get_waypoint(location, project_to_road=False)`의 역조회 중심점과 3D 거리<=0.15m를 요구해 같은 곡선 차선의 종방향 sampling 차이도 거부했다. 새 검사는 road/lane/s의 `get_waypoint_xodr` 중심점에 대해 위치<=0.15m를 그대로 적용한다. identity/폭/비junction/heading/s/order 검사를 함께 수행하며 nearest의 along/cross 차이는 별도 진단값이다. 완전히 s가 없는 legacy 경로는 기존 nearest 거리 검사를 유지한다. 상세 사전고정 의미는 [검사 계획](CURVE_CANONICAL_PREFLIGHT_2026-09-21.md).

## 실행 전 검증

| 검증 | 결과 |
|---|---|
| 신규 route-map 검사 | 22/22 PASS |
| 신규 검사 + 기존 curve tests | 29/29 PASS |
| 관련 adapter/session/closed-loop/shadow/curve | 143/143 PASS |
| Windows Python 3.12 전체 | 398/398 PASS, exit0 |
| Ubuntu 22.04 / Python 3.10.12 전체 | 398/398 PASS, exit0 |
| 설치된 OpenDRIVE offline carla.Map | Town02 46/46, Town04 61/61 PASS |
| 실제 서버의 선택 route preflight | 61/61 canonical_xodr PASS |

각 지도 canonical 위치 최대오차0m. Town04 nearest 역조회 최대0.512542m는 진단에 남고, 같은 s와 비교하는 위치오차0m로 구분됐다. 잘못된 road/lane/s/yaw/횡위치 변형은 두 지도 모두 거부됐다. 오프라인 carla.Map은 서버 접속이나 센서 주행이 아니다.

WSL 최초 sandbox 호출 E_ACCESSDENIED는 테스트 시작 전 차단이다. 승인된 동일 회귀 호출이 398/398 PASS했다. 프로세스 CIM 조회도 최초 권한 제한 후 승인된 읽기로 수행했다. 테스트/주행 실패로 집계하지 않는다.

## 실제 1회 조건과 경로

Run ID **`curve-20260921-Town04-N0-02`**, 22:17:45.273~22:20:17.166 KST, exit0. 이번 actual run1회/추가run0. CARLA0.9.16/Town04/N0/seed2042/20km/h/offset0/GNSS+IMU/every-frame/동기20Hz/capture=true, 환경인지 Behavior 연결 없음. 원본 선택route SHA256 `4d4014240660484960d7eba5bd057beab96b01e9094f4263130b80cff85018e3` 불변.

- road45/lane-4/s380..500,61점,127.577729933m,heading 총27.568035051°,junction없음.
- CARLA spawn: x=-221.628860,y=435.651886,z=0.5,yaw=-0.208197°.
- route end: x=-98.078751,y=410.834564,z=0,yaw=-27.776232°.
- 초기 sensor 준비 전 제동. INITIALIZING1 → READY564, unexpected INVALID0, GT fallback0, stale reuse0. 전체565cycle 중 READY99.823%.
- 시작 arming 이후 READY0.100000001s; 첫 수신cycle 이후 READY0.050000001s. 두 시간 원점 구분.
- 모든 READY의 실제 applied input은 SENSOR이며 기록된 localization EgoState와 동일. GT는 독립 평가/감독 경로, supervisor intervention0.

## 주행·측위 지표

| 항목 | 실제값 |
|---|---:|
| 순항 speed MAE | 0.392691375m/s |
| 전 구간 명령목표 대비 speed MAE | 0.581287845m/s |
| lateral RMSE / max | 0.017424399 / 0.025765017m |
| steering absolute mean / P95 / max | 0.008409583 / 0.012267951 / 0.016978365 |
| cycle-to-cycle absolute steering change mean / P95 / max | 0.000219645 / 0.000519725 / 0.012924733 |
| 유의한 횡오차 부호반전 | 0 |
| 최소 차로경계 여유 | 0.785207645m |
| final sensor progress / segment | 127.329652116m / 59 |
| final GT progress | 127.329652116m |
| termination step / frame | 564 (0-based) / 16504 |
| endpoint distance | 0.248093863m |
| final GT speed | 0.000141449m/s |
| final sensor speed | 0.000457769m/s |
| collision | 0 |
| sensor stop / independent GT stop | 각각1.000000014901s,21개 연속sample |
| position RMSE / P95 / max | 8.245e-10 / 1.330e-9 / 1.407e-9m |
| speed estimation MAE / bias / P95 / max | 0.033720405 / -0.001122548 / 0.121926914 / 0.482585967m/s |
| heading mean / P95 / max | 1.806e-7 / 3.824e-7 / 4.475e-7rad |
| state age / frame difference | 0s / 0 |
| sensor duplicate/out-of-order/missing/callback error | 모두0 |

Steering은 CARLA 정규화 명령[-1,1] 단위이며 radians가 아니다. 종점0.248m 앞 정지는 기존<=1m endpoint/elapsed-stop 기준의 정상 완료다. route.length에 정확히 도달했다고 표현하지 않는다. 위치의 매우 작은 오차는 N0 무잡음 조건의 결과이며 현실GNSS 정확도 보장이 아니다.

기존 사전 smoke assessment12/12 PASS. 직선 evaluation도 참고값으로 PASS이나 곡선 판정을 소급 변경하는 데 사용하지 않았다. 대표 chase 이미지에서 차선 내 진행을 확인했고, 전체 log의 최대횡오차/차로여유/유의부호반전 기준상 반복 발산 없음.

## 촬영·JSON·복원·서버

PNG/inventory292/292,최종125,533,392bytes(약119.72MiB),200MiB이내. **live final counter = ledger = inventory = 실제PNG** 독립 재감사PASS. 모든PNG 구조검사PASS,top/run result JSON parsePASS. 종료 이후 frame0. Capture292장은 준비구간10장과 실제driving frame282장을 포함한다.

카메라tick0.1s/시뮬레이션0.05s. 이미지frame15920..16503,최초 간격3frame1회 이후2frame290회. 마지막 control frame16504와 같은 PNG는 없음(`termination_frame_included=false`),마지막이미지는1frame앞이다. 기존 촬영 cadence 및 사전 smoke 기준에는 매control-frame 촬영을 요구하지 않았다. 해당 사실을 숨기거나 이미지/종료frame을 만들어 맞추지 않았다.

세션 순서:

1. 22:15:39 프로세스/포트0. WSL은 시스템 networkd/unattended Python만 존재.
2. 22:16:30 fresh PID26020 시작. 기존 launcher의 동일 executable/인수/작업폴더 사용,숨김창옵션만 지정. 실제 최초map은Town10HD_Opt.
3. 22:17:12 최초snapshot async/null/rendered/actor0 → explicitTown04load1회 →22:17:16 Town04독립snapshot async/null/rendered/actor0.
4. 22:17:45 run preflight async → prepare sync/0.05/rendered 기록 → 센서주행.
5. close: sensor/vehicle5개 삭제,충돌0,settings/weather/spectator복원PASS. 22:20:13 run독립post 및22:21:03 별도observer 모두Town04/async/null/rendered/vehicle0/walker0/sensor0. snapshot id/frame/timestamp 각JSON보존(snapshot id≠episode ID).
6. 22:21:08 CloseMainWindow가 숨김창을 찾지 못해false반환. 대상PID의 `UnrealWindow`를 읽기전용 확인하고22:22:08 WM_CLOSE 정상종료메시지를 전송했다. force termination없음. launcher소유 WaitForExit가22:22:09 exit0확인,22:22:34 CARLA/client0/포트0확인. 종료 이후CARLA재접속0.

## 증거 위치·보존

- 원본: `results/curve/curve-20260921-Town04-N0-02/` — result.json,run/result.json,samples/control-cycles,raw GNSS/IMU,shadow,292PNG,inventory/ledger.
- 별도 사후감사: `results/curve/curve-20260921-canonical-preflight-audit/analysis.json`, `artifact-manifest.json`, `drive-timeline.csv`.
- [실제 GT 궤적/원본 경로 상단뷰](evidence/curve-town04-2026-09-21/route-actual-overview.svg) — 동일평면축척,지도camera사진이 아닌 정적route와 실제평가좌표plot.
- 대표 이미지는 로컬 `results/curve/curve-20260921-Town04-N0-02/run/frames/`의 `00016037.png`(진입 전), `00016203.png`(중간), `00016503.png`(종점 정지)에 보존한다. 원본PNG는 Git에 포함하지 않는다. 작은MP4는 생성하지 않았으며 기존 연속PNG를 보존했다.

기존 첫실패/선정route/지도분석20개파일SHA불변. 실행직전96개 source/test/config/script hash와실행후동일. 시작94개 기존source중 이번승인변경은m1_adapter.py만이며나머지불변. 기존FAIL을PASS로덮어쓰지 않았다.

## 판단과 다음 행동

이번 단일 Town04 완만한 곡선에서 기존 Route/Controller/Localization을 tuning없이 실제사용해PASS했다. M3 전에 곡선추종 알고리즘을 수정해야한다는 근거는 이번 결과에서 발견되지 않았다. 한 곡선/N0/빈도로 결과이며 급곡선·교차로회전·N1곡선·환경인지/Behavior 통합은 미검증이다. route-map의 legacy fallback까지 모든지도에 일반화됐다는 주장도 하지 않는다.

다음 행동1개: **이 단일 곡선 PASS 결과와 preflight 변경사항을 검토한다.** 추가run/N1/M3/commit/push/Notion은 수행하지 않는다. 기존unrelated/autosave자료는보존한다.

## 종료 Git / 파일 확인 (22:27 KST)

main/HEAD와 원격main은 시작과 같은 `c82fa2eefcee2404cd7420f88553a7bd98c41fce`. staged0,modified tracked8,untracked62. `git diff --check` PASS,tracked diff는8파일+80/-15이며 기존 curve/unrelated 변경도 포함한 전체working-tree 수치다. 신규helper/test/보고서 등untracked는이stat에포함되지않는다. Git lock/merge/rebase/cherry-pick marker없음. commit/push0.

기존dirty64파일중STATUS/NEXT_ACTIONS/DEVELOPMENT_LOG만이번결과를누적했고나머지61개hash동일. 원본curve20개불변,새run303파일manifest/JSONparse확인. 상세보존상태는 `final-preservation-git.json`. Windows Python3.12.14,WSL Python3.10.12. 새코드3파일(m1_adapter/helper/test),신규문서2개및상태/다음/개발/결정기록만이번범위로변경했다. README/온보딩/과거보고서는수정하지않았다.

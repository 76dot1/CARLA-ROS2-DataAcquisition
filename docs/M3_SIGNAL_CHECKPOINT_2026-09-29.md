# Signal limited actual PASS checkpoint — 2026-09-29

사용자가 `m3signal-20260929-control-01`의 **RGB-derived RED stop / GREEN restart — LIMITED ACTUAL PASS**를 승인했다. 이번 작업은 선별 보존이며 **CARLA/server/API/actual0회**, 튜닝/새 기능/Notion0. M2 COMPLETE 및 앞차 LIMITED FIRST INTEGRATION COMPLETE 유지, **M3 전체 완료 아님**.

## 보존 단위

코드 commit `a29a45dd3ca512372d8633b2d5b351e408b05959`:22파일. EmptyRoadRgbAdapter→NaturalSignalAdapter→SignalControlAdapter가 사용하는 M3FrontAdapter startup seam, canonical route validation, shared HSV와 고정 policy, sensor signal observation/control runner, 관련4test모듈, 공용types/behavior/m1의 관련변경, 기본launcher Hidden실행만 포함했다. 기존 Controller/Localization/Route tracking/STOP_SIGNAL 수식·gain은 변경하지 않았다. `lead_enabled=True`가 기본이며 None lead는 명시적False에서만 허용한다.

실패용 SignalRecoveryAdapter/SignalShadowAdapter 추가 isolation옵션, RGB collection 실험모듈, DX11/CaptureLogs 실험옵션·관련launcher test추가분은 제외하고 작업트리에 남겼다. 기존HEAD에 이미 들어 있는 historical 코드는 삭제하지 않았다. B3B5/DAILY_PROGRESS/autosave/CHATGPT_HANDOFF/rawBGRA/ROI/영상/runtimeJSONL/crash/model은 stage하지 않았다. 문서도 관련 성공3단계와 이번 상태구간만 선별하고 다른미커밋 역사구간은 남겼다.

## 성공 source/config 대응

성공run frozen source194/194 및 runtime evidence331/331의 SHA256을 먼저검증했다. 정적import추적으로 actual 제어의localPython closure40모듈이 모두 snapshot에 존재하고 성공본과 AST(구문구조)가 같다. Git LF정규화 때문에38개는 working-tree CRLF해시와 달라질 수 있으며 mapping에 각각 표기했다. runtime classifier는 끝빈줄1개만제거; 알고리즘변경없음. Natural unit test만 ignored results target경로를 아래 동일config로 변경했다.

| versioned config | 원본 |
|---|---|
| `config/m3_signal_road15_static_target.json` | `results/m3/m3signal-20260929-road15-rgb-02-checks/offline/corrected-target.json` |
| `config/m3_signal_road15_control_route.json` | `results/m3/m3signal-20260929-control-01-checks/control-target.json` |
| `config/m3_signal_hsv_temporary.json` | 성공run 동일policy |

원본은 변경하지 않았다. config별 SHA256과194파일 포함/제외/차이는 [provenance](M3_SIGNAL_CONTROL_PROVENANCE_2026-09-29.json), 경량 실제 결과는 [assessment](M3_SIGNAL_CONTROL_ASSESSMENT_2026-09-29.json)에 보존했다. launcher는Default실제 engine인자를 그대로 유지하고 Hidden만추가했다. 과거DX11/log옵션은제외했으므로 checkpoint CLI에는 `-Renderer`/`-CaptureLogs`를 쓰지 않는다. 실행source파일 전체194개를 모두현재checkpoint에넣었다는 뜻이 아니라, **실제성공경로에 필요한의존성만 완결되게 포함**했다.

## 실행법과 외부 의존성

아래는 **후속 사용자 승인 후** 사용할 절차이며 이번작업에서는 실행하지 않았다. Windows Python3.12.14 + CARLA0.9.16 client/server 설치가외부필요; UE/CARLA실행물은저장소미포함. RF-DETR/model은신호경로에필요없음. Repo root에서 실행한다.

1. CARLA process/ports2000–2002없음확인 후 canonical launcher `./scripts/start_m1_town02.ps1 -Mode Start -OutputDirectory results/m3/<new-id>-server`. Rendereroverride없음, RHI UNVERIFIED/RECORD_ONLY.
2. 기존 SessionObserver로독립baseline확인. 실제map이Town02가아니면권한범위내 explicitTown02load1회후async/null/rendered/actor0검증. Unexpectedbaseline은repair하지않음. Launcher map인자만으로실제map확인했다고하지않음.
3. 다음runner(동일directory재사용금지):

```powershell
python -B -X utf8 scripts/run_m3_signal_control.py results/m3/<new-id> --target config/m3_signal_road15_static_target.json --route config/m3_signal_road15_control_route.json --policy config/m3_signal_hsv_temporary.json
```

4. 정상cleanup/post확인과신원확인된전용server정상종료/ports확인. Runner의PASS_PENDING_SERVER_EXIT만으로최종PASS선언금지. 강제종료승인없음.

고정조건:Town02road15/lane1, RGB/Radar/GNSS/IMU B2B경로, dynamicfollowON, 자연주기/mutation0, no-catch-up.05, requestcap2m/s, 전체HSV(S≥.5,V≥.3/hue/support/UNKNOWN)동일, inclusivefreshness.25, distinctGREEN2. 사용한전체sceneconfig는원본scenario.json및고정route/target/policy에대응한다.

## checkpoint 검증

Git index tree `fae7730bed3fd2c202928623d6279628d4a0f0a8`를 `git archive`로 별도임시경로에풀었다. 현재작업트리를reset/clean/stash하지않았다. 이snapshot에는 rawresults와제외untracked코드가없다.

- 관련 Python **258/258 PASS** (1.319s), exit0. Signal/control/natural/route/positive, 기존signal/shadow, FOLLOW/freshness/handoff, ingress/collector/pacer, Behavior/M1/routegate.
- launcher **23 offline assertions PASS**, exit0. fakeprocess123은testdouble이고 실제OS프로세스생성0.
- Constructor→실제RawWriter→첫원본후강제예외→FAILresult저장회귀포함.
- 기존actual전260/52/16 PASS로그와source일치확인. 서로중복집합이므로합산고유test수로주장하지않는다.
- 전체Windows/WSLsuite/1200frame영상replay/actual은이번checkpoint에서재실행하지않음. 이전1200replay는실제1200원ROI와signal-frames/plan이필요하므로저장소단독unit test와구분한다. 분석utility는포함하지만raw자료는로컬보존.
- staged diff/check및정확한22파일set확인. 첫cached검사에서classifier끝빈줄1개를발견해공백만정리했다. 새기능오류는발견되지않음.

검증명령(저장소만필요):

```powershell
$env:PYTHONPATH='src;tests'
python -B -X utf8 -m unittest test_m3_signal_control test_m3_signal_natural test_m3_signal_route test_m3_rgb_positive test_m3_signal test_m3_signal_shadow test_m3_follow test_m3_follow_freshness test_m3_follow_handoff test_m3_shadow_ingress test_m3_shadow_collector test_m3_tick_pacing test_behavior test_m1 test_m1_runner test_route_map_validation
./tests/test_m1_launcher.ps1
```

## 승인된 실제 판정 — 이번 새 실행 아님

- 초기hold618cycles:신호정지성공아님.
- 첫GREEN확인대기1cycle:재출발확인용보수정지, ABORT아님.
- normalREDstop:STOP_SIGNAL/endpoint이유없음, 기존≤.2m/s연속≥1s. 정지선여유**1.997588m**, 이후REDhold20.40s.
- distinctGREEN2후재출발**1.251861m**.
- 정상endpoint정지:최소/최종앞범퍼여유**.745649m**, sensor/GT0m/s. RED정지여유와다른값.
- 실제1회/66.3simseconds, RGB/Radar1356pairs, age최대.050000001s, collision/INVALID/ABORT/GTdecision0, drain/복원/postactor0/serverexit0/ports0.

현재운용복구PASS와과거크래시원인규명은별개다. 과거FAIL원본/판정은유지, RenderThread exactrootcause NOT_CONFIRMED. 교차로통과/앞차+신호동시처리/다중신호/날씨/반복성/production성능/일반real-time보장은미검증. M3전체완료로승격하지않는다.

다음행동:checkpoint결과확인후다음M3검증범위를사용자가결정한다. 추가actual/튜닝은자동진행하지않는다.


문서/설정검사 보충: 새 링크는 모두 versioned 파일로 해소된다. 기존 HEAD의 STATUS/NEXT_ACTIONS 과거본문에는 미추적 로컬보고서로 향하는13개 링크가 이미 있었으며 이번범위밖이므로 그대로보존/미해결로 기록한다. Config는 로컬원본과바이트동일하게복사했으나 Git저장시CRLF→LF정규화가발생한다. 원본SHA256과Git blob SHA256을각각기록했고, 전체JSON내용/숫자/필드가정확히같음을확인했다. 코드새기능실패가아닌checkpoint표현차이이며 actual재실행없음.

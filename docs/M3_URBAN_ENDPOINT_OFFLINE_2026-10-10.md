# Urban Endpoint 종료 조건 분리 — 2026-10-10

## 최종 상태와 권한

**ENDPOINT TERMINATION OFFLINE VERIFIED / ACTUAL NOT_RUN**.

사용자가 승인한 동일 29개 테스트의 임시폴더 오류 재확인과 Endpoint 오프라인 구현·검증을 수행했다. CARLA server/Client/world/tick, 모델 생성·추론, 설치, 제어기 튜닝, commit/push, Notion 갱신은 모두 0이다. 합성 입력을 사용하는 테스트에서 runner가 반환한 `PASS_PENDING_SERVER_EXIT`는 실제 CARLA 성공 근거가 아니다.

기존 10/2 `m3urban-20261002-ego-only-02` LIMITED ACTUAL PASS는 B 적색 정지까지이며 endpoint NOT_EXERCISED를 유지한다. 원본01 FAIL, 10/3 DEMO, overshoot GT22.040094km/h OPEN, B UNKNOWN8cycle/SAFETY_STOP, curve lead RESEARCH/PAUSED를 소급 변경하지 않았다.

## 시작 기준과 임시폴더 재검사

실제 저장소 `C:/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex`에서 시작했다. HEAD/main/로컬 origin/main은 `8f9914a86d1f831563b457260b7f434609dbcb03`, modified9/untracked88/staged0/lock0. 현재 GitHub main은 여전히 NOT_VERIFIED이며 이번에 다시 조회하지 않았다.

작업 전 392개 기존 파일의 SHA256을 기록했다. source/config/tests/scripts, 기존 미커밋 파일, 이전 재개 감사 결과, 선택한 과거 actual의 작은 result/config/assessment/manifest/invocation/server receipt가 대상이다. 전체 raw·영상·모델을 다시 해시하지 않았다. runner 작업 전 사본도 감사 폴더에 보존했다.

이전 ERROR12는 sandbox 기본 `AC/Temp/tmp...` 아래 파일 생성/접근/정리의 `PermissionError/WinError5`였다. 읽기 전용 ACL 조회에서 이전 실패 경로와 앞선 도구 프로세스의 기본 temp 경로는 현재 찾을 수 없었다. 도구 실행별 sandbox 경로가 다르게 관측됐으며 **정확한 과거 ACL 원인은 재구성하지 못했다**. 프로젝트 감사 폴더의 ACL은 읽을 수 있었다. 시스템 권한·전역 환경변수·OneDrive 설정은 변경하지 않았다.

새 격리 경로 `results/resume/2026-10-10-endpoint-offline/isolated-temp/`를 만들고, 검사 Python 프로세스 안에서만 `TEMP/TMP/TMPDIR`와 `tempfile.tempdir`를 지정했다. 기존 테스트 소스와 기존 결과는 수정하지 않았다.

```powershell
& 'D:/CARLA/client-check/Scripts/python.exe' -B -X utf8 'results/resume/2026-10-10-endpoint-offline/recheck_29.py'
```

Python3.12.14 한 환경. **동일29개 = PASS28 / FAIL0 / ERROR0 / SKIP1, exit0**. import53/JSON4/route213점109.140007249m/상속된 apply_control 확인도 통과했다. 과거 ERROR12 전부 이번에는 통과했고 테스트 제외로 통과시킨 항목은 없다. SKIP은 이전부터 명시적 `URBAN_XODR` 활성화가 필요한 선택적 설치 지도 검사이며 이번에도 활성화하지 않았다. 이 결과는 시스템 기본 temp 자체를 복구했다는 뜻이 아니라, 승인된 프로젝트 내부 임시 경로에서 필수 회귀 실행이 가능하다는 뜻이다.

## 변경 파일과 데이터 흐름

| 파일 | 수정/추가 내용 |
|---|---|
| `scripts/run_m3_urban_ego.py` | 기존 파일 중 유일한 기능 수정. `execute`에서 종료 모드 선택, endpoint 평가 기록, B 정지 후 계속 진행, timeout/예외/정리 실패 원인 구분 |
| `src/autonomy/m3_urban_completion.py` | 신규 순수 Python 평가 모듈. `termination_mode`, `EndpointCompletion.observe/timeout_reason` |
| `config/m3_urban_ego_endpoint.json` | 신규 명시적 Endpoint 설정. 기존 설정에 `termination_mode=endpoint`, `endpoint_position_tolerance_m=0.5`만 추가 |
| `tests/test_m3_urban_endpoint.py` | 신규22개 테스트 메서드. 합성 센서/GT 입력과 유한한 adapter 대역을 쓰며 실제 `UrbanEgoControl`, `Controller`, 상속 `CarlaAdapter.apply_control`을 호출 |

기존 `m3_urban_ego_only.json`, route/reference/HSV, 모든 기존 테스트, GNSS/IMU provider, WorldState, 신호 관측/cache/activation, fresh GREEN2, freshness0.25s, MotionTarget, bounded PI, 곡률·신호·endpoint 속도제한, adapter cleanup 코드는 변경하지 않았다. 새 평가 모듈은 `StopDuration`의 기존 연속시간 판정을 재사용한다.

코어는 계속 센서 입력만으로 목표와 명령을 만든다. Endpoint 평가기는 **명령이 정상 적용된 다음** sensor ego와 평가 GT, 종점/차체 정보를 읽고 완료 여부만 기록한다. GT 위치/속도를 판단·제어 입력으로 되돌리지 않는다. GT 위치를 바꾼 합성 시험에서도 공통 구간의 target/command가 동일함을 확인했다.

## 두 모드의 정확한 차이

| 항목 | 기존 B-stop 호환 모드 | 신규 Endpoint 모드 |
|---|---|---|
| 선택 | 종료 모드 키가 없으면 기본값 `b_stop` | 별도 설정에 `termination_mode: endpoint` 명시 |
| B RED 정상정지 | 기존 조건을 만족하면 기존 시점에 종료 | 관측 결과는 기록하지만 종료 성공으로 사용하지 않음 |
| B 이후 | 기존 실행 경로 유지 | 기존 fresh GREEN2와 경계 통과 정책으로 B를 retire한 후 종점 진행 |
| 종점 완료 | 기존 runner 판정을 그대로 유지 | 신호 통과·위치·정상 endpoint 제동·양쪽 속도·연속시간·명령 적용을 모두 요구 |
| 정리/복원 실패 | 기존 실패 처리 유지 | 정지 조건을 달성했더라도 최종 FAIL |

호환성을 위해 원래 B-stop 코드에 있던 **기존 endpoint fallback도 그대로 보존**했다. 이는 새 Endpoint 평가 기준을 통과했다는 의미가 아니다. `termination_mode`를 결과에 기록해 구분하며, 신규 목적지 검증은 반드시 Endpoint 전용 설정으로 수행한다. 알 수 없는 모드 값은 외부 world 조회 전에 거부한다. 기존 설정/판정을 바꾸어 과거 성공을 재정의하지 않았다.

## Endpoint 성공·실패 계약

Endpoint 모드는 다음 조건이 모두 이어져야 정지 조건 달성(`endpoint_stop=true`)으로 기록된다.

1. startup/ABORT/SAFETY_STOP이 아닌 정상 `ENDPOINT` 모드이고 endpoint 속도제약이 적용된다. target 속도0/stop_required, brake>0/throttle0이어야 한다.
2. A와 B 신호가 모두 기존 제어 로직에 의해 통과·retire됐다. B의 관측을 실제로 획득했어야 한다. GREEN 확인과 통과의 적법성은 기존 `RouteSignals`가 책임진다.
3. **ego 원점 기준** 센서/GT 각각의 종점까지 평면 거리≤0.5m이고, 각각의 경로 잔여거리 절댓값≤0.5m다. 기존 제어의 0.25m 감속 여유와 별개의 평가 허용치다. 측방으로 멀리 벗어나도 경로 진행률만으로 도착 처리하지 않는다.
4. 센서 추정속도와 GT 속도가 **각각≤0.2m/s**, 위 조건을 **시뮬레이션 시각 기준≥1초 연속** 만족한다. 20 samples를 1초로 바꾸지 않는다(0.05s 간격의 21 samples가 1초). 누락 frame/시간 간격은 hold를 끊고 중복/역행은 거부한다. 시간 경계에는 기존 StopDuration의 표현 오차 규칙만 적용한다.
5. 센서/GT는 각각 올바른 source, valid, 현재 frame/time, 유한한 위치·속도를 가져야 한다. GT는 평가 전용이다. 기존 차체 전체8꼭짓점의 승인 도로/corridor 검사 결과가 유효하고 margin≥0이어야 한다.
6. 매 cycle 명령 시도·정상 반환·완료가 확인돼야 한다. 정지 달성 후에도 collision 없음, worker 정상, emergency brake/자기 actor 정리/observer 종료/독립 post 복원 확인을 통과해야 runner의 `PASS_PENDING_SERVER_EXIT`가 된다. 최종 actual PASS는 별도 서버 exit0/포트 해제 증거까지 필요하다.

최대2400 ticks·dt0.05, 약120초 시뮬레이션 한도를 그대로 유지했다. 시간·센서·제동 기준을 완화하지 않았다. 새 모드는 stop_speed0.2/hold1.0/startup4를 확인하고, 위치 허용치가0.5m를 넘거나 잘못된 값인 설정을 거부한다.

미완료는 `status=FAIL`, 다음 중 실제 원인에 맞는 `termination_reason`과 마지막 관측을 남긴다.

- `ENDPOINT_TIMEOUT_BEFORE_B_ACQUISITION`: B 획득 이전에 tick 한도 소진.
- `ENDPOINT_TIMEOUT_WAITING_FOR_B_PASSAGE`: B 통과 전 한도 소진. RED가 계속된 경우도 여기에 해당하며 마지막 신호색은 원 로그로 확인한다. 무조건 “GREEN이 없었다”고 단정하지 않는다.
- `ENDPOINT_TIMEOUT_OUTSIDE_POSITION_TOLERANCE`: 신호는 통과했지만 종점 위치 조건 미충족.
- `ENDPOINT_TIMEOUT_NO_NORMAL_ENDPOINT_STOP`: 종점 위치에서 정상 endpoint 정지 상태 미확립.
- `ENDPOINT_TIMEOUT_STOP_HOLD_NOT_MET`: 양쪽 속도/연속 정지시간 조건 미충족.
- `EXCEPTION_OR_ABORT`: 관측 실패·적색 통과·차체 이탈·명령 예외·사용자 중단 등. 원 traceback과 secondary cleanup 오류를 보존한다.
- `ENDPOINT_STOP_COMPLETED_LIFECYCLE_FAILED`: 정지 조건은 달성했지만 충돌·정리·복원 등 최종 조건 실패. `endpoint_stop=true`만 보고 PASS로 해석하지 않는다.

`control.jsonl`의 `endpoint_evaluation`에는 양쪽 잔여거리/평면거리/속도, 위치/신호/명령 조건, 차체 margin, 연속시간·sample 수·완료 여부를 남긴다. output은 `exist_ok=False`로 새 폴더만 허용한다.

## 구현 검증 결과와 실패 이력

첫 구현 검사 `verify_endpoint.py`는 69개 메서드를 실행했다. 신규 테스트가 tuple을 JSON 배열과 직접 비교하는 오류로 **11개 메서드 실패(하위 사례 포함 failure event21), PASS57/SKIP1/ERROR0, exit1**이었다. 기존 테스트처럼 `json.dumps(..., allow_nan=False)`를 거친 의미 비교로 신규 테스트를 수정했다. runtime 정책을 바꾸어 통과시킨 것이 아니다. 당시 코드 사본·로그를 `implementation-check-01/`에 보존했다.

첫 검사 receipt의 `passed=47`은 총 메서드 수에서 하위 사례의 failure event 수를 빼던 감사 도구의 집계값으로, 고유 메서드 통과 수가 아니다. 원 receipt는 그대로 두고 `failure-analysis.json`에 **고유 메서드 PASS57/FAIL11/SKIP1**을 구분했다. 최종 검사 도구는 실제 `addSuccess`를 집계한다.

최종 명령:

```powershell
& 'D:/CARLA/client-check/Scripts/python.exe' -B -X utf8 'results/resume/2026-10-10-endpoint-offline/verify_endpoint_02.py'
```

**총72개 = PASS71 / FAIL0 / ERROR0 / SKIP1, exit0**.

| 집합 | 고유 테스트 메서드 수 | 결과 |
|---|---:|---|
| 기존 Urban boundary/ego/urban | 29 | 28PASS/1선택적지도SKIP |
| 신규 Endpoint | 22 | 22PASS |
| 기존 M1 geometry/controller/endpoint | 9 | 9PASS |
| 기존 M2 StopDuration | 12 | 12PASS |

서로 다른 실행의 숫자를 합산한 수가 아니다. B-stop 종료, B RED 지속/UNKNOWN, distinct GREEN2, 누락/stale/future/identity, 적색 경계 통과, 위치·양쪽 속도·시간, 명령 변환, 중단·primary/secondary 오류, 충돌·정리·복원 실패, 기존 output 덮어쓰기 금지를 확인했다. 외부 carla/rclpy/torch/rfdetr import는 감사 실행 도구에서 차단했다. 지도 SKIP이 남으므로 실제 종점 주변 도로·RGB·센서 지연·차량 동작 검증을 끝냈다고 하지 않는다.

## 다음 actual: 별도 승인 후 단일 실행 계획

**현재 NOT_RUN이며 이 문서가 실행 승인은 아니다.** 한 번의 Town02 ego-only Endpoint 주행만 제안한다. lead OFF, detector/추론0, 좌측센서0, N0/기존 seed2042, 요청20km/h, dt0.05, 기존213점/109.140007249m route, 기존 HSV/신호 activation/curvature/PI, 기본 renderer를 유지한다. 자연 신호를 쓰며 signal mutation0이다. clear35km/h·overshoot 개선·lead 통합 검증이 아니다.

실행 전 반드시 확인할 사항:

1. 현재 HEAD뿐 아니라 이번 미커밋 runner/helper/config/test의 해시를 새 source manifest에 기록한다. 기존 manifest와 같다고 주장하지 않는다. Python/CARLA0.9.16, Town02 map hash, route/reference·session-local actor binding을 다시 확인한다.
2. 설치 지도에 대한 선택적 검증이 이번에는 SKIP이었다. B 이후부터 종점까지 기존 route/차체 corridor가 허용 도로 안에 있는지 실행 준비 단계에서 확인한다. 기존 성공의 B 정지 위치와 새 종점은 다르다. 확인 실패 시 주행 NOT_RUN, 경계·route를 현장에서 늘리지 않는다.
3. 평가용 GT와 센서 원점,0.5m 위치 기준,0.2m/s·1s 기준을 실행계획에서 확인한다. 신호 자연주기·ROI가 B 통과까지 유효한지는 실제 검증 대상이다. 신호가 허용시간 안에 바뀌지 않으면 FAIL/미완료로 남기고 자동 재실행하지 않는다.
4. 다른 CARLA/client/tick 주체와 충돌하지 않는 전용 session, fresh pre snapshot, 단일 tick 주체, 자기 actor 정리, world/weather/spectator 복원과 서버 종료 절차를 확인한다. 벽시계 중단 한도와 감독 방법은 서버 준비 시 확정해야 한다. 과거 PID/actor ID를 사용하지 않는다.
5. 실행일 기반 새 run_id(예: `m3urban-YYYYMMDD-endpoint-01`)와 새 output/checks/server 경로, 저장공간·기존 evidence budget을 확인한다. 가능하면 같은 실행의 화면과 로그를 확보하되 새 GUI/추론/센서를 추가하지 않는다. 영상 저장·재생을 확인하기 전 확보 완료로 쓰지 않는다.

승인 후 runner 호출 형태(이번에는 실행하지 않음):

```powershell
& 'D:/CARLA/client-check/Scripts/python.exe' -B -X utf8 scripts/run_m3_urban_ego.py results/m3/<새-run-id> --config config/m3_urban_ego_endpoint.json
```

단일 시나리오: 출발 → A RED 정지/GREEN2 → 약90도 좌회전 → B RED 정지·대기 → B distinct fresh GREEN2 → B 정지선 통과 → 종점 감속·정지 → 정상 정리/복원/서버 종료. 자연 신호의 초기 상태가 달라 A/B RED 장면을 확보하지 못하면, endpoint 기능 판정과 별개로 **요청한 RED 대기→재출발 시나리오를 충분히 검증하지 못한 것**으로 기록한다. RED 관측을 만들려고 신호색을 바꾸거나 자동 재실행하지 않는다.

단일 실행의 최종 PASS에는 위 시나리오가 실제 로그에 존재하고 Endpoint 성공계약6개, collision/control INVALID/ABORT/적색위반0, 명령 시도=반환=완료, actor 부재·설정 복원·server exit0/포트해제가 필요하다. 원본 result는 그대로 두고 독립 assessment에 종합 판정한다. timeout, stale/누락, corridor 이탈, 예외, 정리 실패는 FAIL이며, 서버 종료 미확인은 PENDING/NOT_VERIFIED로 남긴다. overshoot22.04km/h 문제는 별도 OPEN이며 이번 Endpoint PASS로 해결됐다고 하지 않는다.

## 보존 증거와 다음 행동

감사 폴더는 `results/resume/2026-10-10-endpoint-offline/`다. `before.json`, `temp-acl-read.json`, `offline-result.json`, `tests.log`, `implementation-check-01/`, `implementation-check-02/`, 최종 `preservation-after.json`을 구분한다. 이전 `2026-10-10-baseline-check/`는 변경하지 않는다. 상태/인계/개발일지/결정 문서는 새 구간만 누적한다.

종료 후 Git은 HEAD/main 동일, staged0/lock0, modified10/untracked92다. 시작 대비 기존 파일의 변경은 runner1개와 진입·이력 문서6개뿐이다. 사전 기록392개 중385개가 원바이트 일치하며, 갱신한6문서도 과거 본문의 바이트를 보존했다. 기존 config/테스트 변경0, 기존 Git 상태에 있던 파일 소실0, 예상 밖 변경0이다. 신규 기능3파일과 이번 보고서1개가 untracked에 추가됐다. runner의 `git diff --check`는 exit0이며 Git의 LF/CRLF 안내를 기능 변경으로 세지 않는다.

다음 사용자 행동은 **Endpoint actual 단일 실행계획 검토**다. 오프라인 구현 승인은 actual/설치/튜닝/commit/push 승인으로 확장하지 않는다.

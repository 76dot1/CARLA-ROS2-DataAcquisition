# Urban Endpoint 현재 구현 오프라인 재검증

2026-10-10. **기존 구현 재검증 완료 / 이번 CARLA actual 0회.**

이번 요청의 두 작업은 이미 구현·검사 이력이 있으므로 현재 파일을 기준으로 다시 확인했다. 기존 구현을 재초기화하거나 이후 추가된 PI 후보 옵션·직선 비교시험 코드를 되돌리지 않았다. 기능 소스·설정·기존 테스트 수정은 0개다. 기존 Endpoint actual PASS도 보존하며 이번 오프라인 결과를 새 실제 주행 성공으로 표현하지 않는다.

## 1. 기본 임시폴더와 동일 29개 재검사

원래 재개 검사 `results/resume/2026-10-10-baseline-check/`는 **29개: PASS16 / FAIL0 / ERROR12 / SKIP1, exit1**이었다. 원 로그의 12개 오류는 sandbox 기본 `AC/Temp/tmp...` 안의 파일 생성·접근·정리에서 발생한 `PermissionError / WinError5`다.

이번에 당시 실패 경로와 현재 도구 프로세스의 기본 임시 경로, 프로젝트 내부 새 검사 폴더의 ACL(파일 접근 권한)을 읽었다. 당시 실패 경로는 이미 존재하지 않았고 현재 기본 경로와 프로젝트 경로의 ACL은 조회됐다. 실행마다 sandbox 경로가 달라진다. **과거 접근 거부를 일으킨 정확한 ACL/실행 토큰의 원인은 재구성하지 못했다.** 기본 임시폴더 자체를 수리했다거나 OneDrive가 원인이라고 확정하지 않는다.

기존 테스트를 변경하지 않고 새 검사 Python 프로세스에만 `TEMP/TMP/TMPDIR`와 `tempfile.tempdir`를 프로젝트 내부 새 경로로 지정했다. 전역 환경변수·Windows 권한·OneDrive 설정을 변경하지 않았다.

|검사|총수|PASS|FAIL|ERROR|SKIP|종료 코드|
|---|---:|---:|---:|---:|---:|---:|
|과거 최초 검사 — 원본 유지|29|16|0|12|1|1|
|이번 동일 ID 재검사|29|28|0|0|1|0|
|이번 Endpoint 포함 회귀|72|71|0|0|1|0|

29개 ID를 원래 `tests.log`와 자동 대조해 완전 일치했다. 과거 오류 12개 ID는 **전부 이번 PASS 목록에 존재**한다. 제외·숨김 처리로 통과시키지 않았다. 남은 SKIP은 원래부터 `URBAN_XODR` 명시 활성화가 필요한 `test_live_prepare_validator_and_junction_whole_body` 한 개다. 같은 29개 검사 조건을 유지하기 위해 이번에도 설치 지도 검사를 활성화하지 않았다. 과거 별도 actual 준비에서 이 로컬 지도 검사 1개가 통과한 기록은 보존하지만 이번 실행의 SKIP을 PASS로 바꾸지 않는다.

새 증거 폴더는 `results/resume/2026-10-10-endpoint-offline-recheck-02/`다. `same-29/`와 `endpoint-72/`에 별도 격리 임시 경로·로그·ID별 결과를 남겼다. 앞의29개는72개에 포함되므로 **101개의 고유 테스트를 통과했다고 합산하지 않는다**. 필수 오프라인 회귀에 남은 ERROR는0이다.

## 2. 확인한 구현 파일·함수

|현재 존재하는 파일|역할|이번 수정|
|---|---|---|
|`scripts/run_m3_urban_ego.py:execute`|종료 모드 선택, B-stop 호환, Endpoint 관측·성공·실패·cleanup 기록|없음|
|`src/autonomy/m3_urban_completion.py:termination_mode`|기본 `b_stop`, 명시적 `endpoint`, 허용 설정 검증|없음|
|같은 파일 `EndpointCompletion.observe`|센서/GT 위치·속도·시간·차체·신호 통과·명령 적용 평가|없음|
|같은 파일 `EndpointCompletion.timeout_reason`|실제로 미달한 종료 조건별 원인 분리|없음|
|`config/m3_urban_ego_endpoint.json`|기존 설정에 종료 모드와 위치 허용치만 추가|없음|
|`tests/test_m3_urban_endpoint.py`|기존22개 Endpoint 합성 검사|없음,22개 전부 PASS|

이번 새 Python 파일은 결과 폴더의 `audit_before.py`, `run_tests.py`, `review_contract.py`, `finalize.py`뿐이며 보존·검사·문서 기록 도구다. 새 보고서와 STATUS/NEXT_ACTIONS/CHATGPT_HANDOFF/DEVELOPMENT_LOG의 누적 구간을 작성했다. 설계 변경이 없어서 DECISIONS 원문은 변경하지 않았다.

## 3. B-stop과 Endpoint의 차이

|항목|B-stop|Endpoint|
|---|---|---|
|활성화|기존 설정에 종료 모드 키가 없으면 기본값|전용 설정 `termination_mode=endpoint`|
|B RED 정상 정지|기존 종료 판정 유지|기록만 남기고 목적지 성공으로 종료하지 않음|
|B GREEN 이후|기존 실행 경로 유지|서로 다른 fresh GREEN2를 확인하고 기존 경계 통과 정책에 따라 진행|
|목적지 성공|엄격한 신규 Endpoint 계약으로 재해석하지 않음|위치·속도·연속 유지시간·신호 통과·명령 적용·정상 정리를 모두 검사|

두 설정을 자동 비교한 결과 추가된 키는 `termination_mode=endpoint`, `endpoint_position_tolerance_m=0.5`뿐이다. `m3_urban_ego_only.json`은 바꾸지 않았다. B-stop의 원래 endpoint fallback(기존 코드의 보조 종료 분기)도 호환성을 위해 그대로다. 엄격한 목적지 검증은 반드시 Endpoint 전용 설정의 `termination_mode`와 `endpoint_evaluation`로 구분한다.

GNSS/IMU EgoState, WorldState, ROI/HSV, A/B 관련성·사전관측, source/frame/timestamp/freshness, GREEN2, MotionTarget, bounded PI, 신호·곡률·종점 제한, 안전중단·cleanup은 이번에 변경하지 않았다. Controller의 기존 기본 정책은 Baseline이고 이후 추가된 후보 선택 옵션도 원형대로 보존했다. GT는 평가/별도 안전감독 전용이며, GT 위치를 바꾼 합성 검사에서도 공통 구간의 목표와 명령이 같았다.

## 4. 실제 적용된 종료 계약

Endpoint 정지 달성에는 다음이 모두 필요하다.

1. A/B 신호가 기존 로직으로 통과·retire됐고 runner가 B의 유효 관측을 획득했다. RED 정지만으로 성공하지 않는다.
2. 정상 `ENDPOINT` 모드, endpoint 속도제약 적용, target=0/stop_required, throttle=0/brake>0이다. STARTUP/SAFETY_STOP/ABORT를 목적지 성공으로 계산하지 않는다.
3. 센서/GT 각각 ego 원점의 종점 평면거리≤0.5m이고 경로 잔여거리 절댓값≤0.5m다.
4. 두 속도가 각각≤0.2m/s이고 위 조건을 시뮬레이션 시간으로1초 이상 연속 만족한다. dt0.05에서는21개 연속 관측이1초다. frame/시간 공백은 hold를 끊으며 중복·역행도 검사한다.
5. 각 상태의 source·valid·현재 frame/time·유한한 수가 맞고, 기존 차체 전체8꼭짓점의 승인 corridor 검사 결과가 유효하고 margin≥0이다.
6. 명령 시도·정상 반환·완료가 확인되고, 정지 달성 뒤에도 충돌 없음·worker 정상·정리·독립 post 설정 복원이 통과해야 한다.

Runner의 성공 표시는 `PASS_PENDING_SERVER_EXIT`까지다. actual 최종 PASS는 별도 서버 정상 종료 코드0/포트 해제와 결합한 평가서가 필요하다. 합성 테스트의 같은 문자열은 실제 CARLA 성공이 아니다.

기존 한도2400ticks/0.05s(제어 관측 약120초)를 유지했다. 시간 초과는 `status=FAIL`과 함께 B 미획득, B 미통과, 종점 위치 미달, 정상 Endpoint 정지 미확립, 정지 유지시간 미달로 원인을 구분한다. 계속 RED인 경우는 B 미통과로 남기며 마지막 실제 신호색은 로그로 확인한다. 예외/ABORT는 `EXCEPTION_OR_ABORT`, 정지는 달성했으나 정리 등이 실패하면 `ENDPOINT_STOP_COMPLETED_LIFECYCLE_FAILED`다.

## 5. 회귀 범위·실행 명령

72개는 기존 Urban29개, Endpoint22개, M1 제어·기하9개, M2 StopDuration12개다. B-stop 호환, RED 대기→GREEN2→Endpoint, RED 지속 timeout, UNKNOWN 안전정지, missing/stale/future/identity 오류의 ABORT, 적색 경계 통과 거부, 두 위치·속도·연속시간 경계, GT 분리, 명령 예외·중단·정리/복원 실패, 기존 결과 덮어쓰기 금지를 확인했다.

```powershell
& 'D:/CARLA/client-check/Scripts/python.exe' -B -X utf8 results/resume/2026-10-10-endpoint-offline-recheck-02/run_tests.py same-29
& 'D:/CARLA/client-check/Scripts/python.exe' -B -X utf8 results/resume/2026-10-10-endpoint-offline-recheck-02/run_tests.py endpoint-72
```

두 프로세스 exit0. 두 번째 실행은 첫29개의 통과 receipt를 확인한 뒤 시작했다. `carla/rclpy/torch/rfdetr` import를 차단했고 해당 import 시도0, 서버 시작0, Client 연결0, 추론0이다. 테스트 콘솔의 `INITIALIZING/READY`는 합성 센서 대역 검사 출력이다. 신규 기능 테스트를 중복 작성하거나 기존 테스트를 약화하지 않았다.

## 6. 기존 자료와 Git 보존

시작 HEAD/main은 `8f9914a86d1f831563b457260b7f434609dbcb03`, modified11/untracked117/staged0/lock0이었다. Git에 보이는 기존636개 파일, source/script/config/test303개, 별도 원본 및 검사 이력82개를 기록했다. 10/2 Urban01 FAIL의 result/설정/평가 등7개와 원래29개 테스트의 소스3개도 과거 저장 해시와 대조해 일치했다. Urban01 원본 `status=FAIL` 그대로다.

10/2 B-stop 제한 PASS,10/3 DEMO,10/10 Endpoint Baseline actual PASS 및 후보 Urban 기능 PASS/성능 NOT_EVALUATED/종합D를 유지한다. 직선 PI 사전검사 RPC timeout과 Baseline/Candidate 주행0회 기록도 그대로 보존한다. 이번 테스트는 그 RPC 문제를 해결했다는 근거가 아니다.

종료 대조는 [preservation-after.json](../results/resume/2026-10-10-endpoint-offline-recheck-02/preservation-after.json)에 있다. 문서 누적4개 외 기존 파일 변경0, 소스·설정·테스트 변경0, 원본 손실0을 확인한다. 새 보고서1개로 untracked118, modified11, staged0/lock0이다. 원격 GitHub main NOT_VERIFIED, OneDrive OUT_OF_SCOPE, commit/push/설치/튜닝/Notion0을 유지한다.

## 7. 향후 actual 사전조건과 단일 시나리오 — 이번 미승인

이미10/10 Endpoint 실제 성공이 존재하므로 다시 최초 구현/최초 actual이라고 부르지 않는다. 추가 actual을 원할 때의 계획은 아래와 같다. 현재 남은 RPC 연결 문제부터 별도 승인 범위에서 확인해야 한다. 이번 승인으로 연결 진단이나 서버 시작을 하지 않는다.

사전조건: 새 미사용 run/checks/server 경로, HEAD뿐 아니라 미커밋 source/config/test 해시, Python/CARLA0.9.16의 실제 버전·RPC 응답, 실제 Town02·지도 해시·route/reference·신호 actor binding, B 이후 종점까지 차체 경계, GNSS/IMU 및 ROI 관측 준비, 시작 상태와 독립 Controller, 디스크 예산을 확인한다. 전용 서버·단일 tick 주체·새 pre snapshot, 사용자가 볼 수 있는 화면·콘솔, 현재 관찰 준비를 확인한다. 과거 PID/actor ID/실행 승인은 재사용하지 않는다.

**제안할 단일 실행:** 기존 Baseline `m3_urban_ego_endpoint.json`, Town02/ego-only/lead OFF/요청20km/h/N0·seed2042/dt0.05/기존 route·HSV·renderer로 출발 → A RED 정지→fresh GREEN2→약90도 좌회전 → B RED 대기→fresh GREEN2→B 정지선 통과 → 목적지 감속·정지 → 정상 정리/복원/서버 종료. 모델 추론·신호색 조작·gain 변경·자동 재시도는 없다. 제어2400tick 한도와 기존 별도300초 벽시계 안전 인터럽트 감독을 실행 승인 시 명시한다.

**PASS:** 요청한 자연 신호 순서의 실제 관측, 위 Endpoint 계약, collision/control INVALID/ABORT/적색위반0, 명령 시도=반환=완료, 차체 corridor 유지, 자기 actor 부재/설정 복원, runner exit0, server exit0/포트 해제를 모두 별도 근거로 확인한다. **FAIL:** timeout·센서/신호 오류·차체 이탈·명령 적용/정리/복원 실패를 원인대로 남긴다. 서버 종료 미확인은 PENDING/NOT_VERIFIED다. 자연 RED가 나타나지 않아 대기→재출발을 관측 못하면 해당 시나리오 항목은 NOT_EXERCISED로 남기며 조작/재실행하지 않는다.

20km/h overshoot와 신호 ROI 문제는 OPEN, 곡선 lead는 RESEARCH/PAUSED, M3 전체·M4·M5 미완료다. 이번 종료 분리 재검증으로35km/h·반복 성공률90%·앞차 통합까지 완료됐다고 해석하지 않는다. **오프라인 재검증 결과와 이 계획을 전달하고 여기서 멈춘다.**

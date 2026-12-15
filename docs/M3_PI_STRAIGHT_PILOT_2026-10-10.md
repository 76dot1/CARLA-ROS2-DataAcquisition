# 직선 PI 비교 파일럿 — 사전 RPC 검사 중단

2026-10-10. **BLOCKED_PRECHECK / NOT_RUN.** Baseline 실제 주행 0회, Candidate 실제 주행 0회다. Baseline 준비용 새 CARLA 서버는 1회 시작했고 정상 WM_CLOSE 후 exit 0, 관련 프로세스 없음과 2000–2002 포트 해제를 확인했다. 서버 시작을 주행 성공으로 계산하지 않는다.

사용자가 승인한 최대 한 쌍의 시험에 대해 소스 보존과 공통 검사를 수행했다. 첫 서버 버전 RPC(프로세스 간 원격 호출)에서 30초 응답 제한을 넘겨 차량 생성 전에 중단했다. 자동 재시도·추가 서버 시작·정책 변경은 하지 않았다. Candidate는 `NOT_RUN_BASELINE_GATE_FAILED`, 후보 성능은 `NOT_RUN`, 비교는 `NOT_EVALUATED_NO_ACTUAL_DRIVING_DATA`다.

## 사전검사와 확인 범위

|항목|결과|
|---|---|
|Git|main, HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`; 시작 modified 11 / untracked 116 / staged 0 / lock 0|
|소스·설정·테스트|303개 모두 최종 오프라인 `tests-04-final/result.json`의 SHA256과 일치|
|기존 오프라인 근거|고유 528개 범위, 마지막 신규 35 PASS 및 기존 저장 명령 167개 회귀 기록 보존. 이번에는 전체 테스트를 재실행하지 않음|
|설정 쌍|자동 비교 PASS. 유일한 값 차이는 `controller_integral_policy`: `baseline` / `release_positive_on_target`|
|평가기준 파일 해시|`bbad24ab2ce7c10f1e18209a46d4fa58489802ed824f411292f96cf84752535c`; 파일 변경 0|
|기존 Python / 로컬 CARLA 패키지|Python 3.12.14 / carla 0.9.16; 패키지 설치 0|
|로컬 물리 자료형 직렬화|`physics_record(carla.VehiclePhysicsControl())` 공개 필드 18개 기록 가능. Client 없는 자료형 검사이며 실제 차량 physics 검증을 대신하지 않음|
|서버 시작 전|CARLA/Python 프로세스 0, 관련 연결/포트 0, 기존 실행기 디스크 예산 통과|
|서버 실행|전용 PID 8984, 생성시각 `2026-10-10T13:10:13.162686Z`; 실행파일·생성시각·2000/2001/2002 포트 소유권 대조|
|화면|이번 소유 `UnrealWindow` 표시, visible true / minimized false. 사용자는 이번 두 실행 관찰 준비를 응답함|
|서버 API|첫 `get_server_version()`에서 timeout; 실제 서버 버전·현재 지도 조회 완료 못함|
|실제 지도·정지선·교차로·actor 조회|NOT_VERIFIED. 정적 지도 PASS를 실제 검사 PASS로 전환하지 않음|
|차량·bbox·physics·GNSS/IMU READY·시작 자세·Controller 초기화|NOT_RUN; actor spawn 이전에 중단|
|상태 콘솔·runner|시작하지 않음. 준비 helper만 작성됐으며 주행 승인 flag 없음|

시작/종료 보존 범위는 Git에 보이는 기존 파일 635개, 소스 manifest 303개, 별도 기존 실제 근거 및 오프라인 manifest 24개다. 전체 대용량 raw를 새로 복제했다고 주장하지 않는다.

## 실제 호출과 오류

기존 서버 실행기를 변경 없이 사용했다.

```powershell
./scripts/start_m1_town02.ps1 -Mode Start -OutputDirectory results/m3/m3pi-20261010-straight-baseline-01-server -CaptureLogs
```

실행 인자는 기존 Town02 요청, windowed 1280×720, Low, nosound, RPC 2000, Default renderer다. **인자에 Town02가 있어도 실제 지도가 Town02라고 확정하지 않았다.** 실행기는 서버가 닫힐 때까지 감독했고 최종 프로세스 종료 코드 0을 기록했다.

실패한 검사 명령:

```powershell
D:/CARLA/client-check/Scripts/python.exe -B -X utf8 results/m3/m3pi-20261010-straight-pilot-checks/server_precheck.py baseline
```

종료 코드 1. 경로는 `server_precheck.py:10` → `SessionObserver.snapshot()` → `m1_session_adapter.py:87`의 `client.get_server_version()` → 같은 파일 69행의 호출이다.

```text
RuntimeError: time-out of 30000ms while waiting for the simulator, make sure the simulator is ready and connected to localhost:2000
```

Client 생성 시도 1회, 성공한 서버 버전 조회 0회다. `load_world`, actor spawn, `world.tick`, Controller/주행 runner 호출, 양의 throttle 적용은 모두 0회다. 검사 함수의 첫 snapshot이 반환되기 전 오류가 발생해 계획했던 `server-precheck.json`은 생성되지 않았다. 별도 `precheck-failure.json`에 도구 출력의 오류와 출처를 전사했다. 이것을 원래 리다이렉트된 stderr 파일이라고 부르지 않는다.

**원인은 NOT_CONFIRMED다.** 서버는 확장 권한 실행 환경에서 시작했고 RPC 검사는 기본 제한 실행 환경에서 호출했다. 이 실행 환경 차이는 우선 점검할 항목이다. 기본 환경에서 포트 열람 접근 거부 및 소유 서버 프로세스 조회 차이도 관측됐다. 그러나 이 사실만으로 RPC timeout이 반드시 샌드박스 때문이라고 확정할 수 없다. 서버 준비 상태/응답성도 구분되지 않았다. 정상 창과 열린 포트는 CARLA RPC 응답 성공의 증거가 아니다. timeout을 늘리거나 다른 환경에서 연결을 재시도하지 않았다.

서버 stdout에는 초기화 메시지가 있고 stderr는 0 bytes다. 요청한 별도 `Unreal.log`는 생성되지 않았다. 원인이 제어기·경로·GNSS/IMU·차량 물리라고 판단할 실제 근거는 없다.

## 동결된 시험 구성과 미실행 평가

예정 구성은 Town02 road12/lane-1/section0, OpenDRIVE s25→145, 경로 241점/약120.005856m, `vehicle.lincoln.mkz_2020`, GNSS/IMU N0 seed2042, Front RGB/radar 수집이다. lead/모델 추론은 꺼져 있다. 공용 bounded PI의 Kp 0.55 / Ki 0.18, 적분 한계 ±2, 기존 조향·신호·곡률·종점·freshness 정책을 그대로 보존했다. 이 표기는 로딩할 **설정**이며 실제 주행에 적용됐다는 뜻이 아니다.

|평가 항목|Baseline|Candidate|
|---|---|---|
|실제 주행 횟수|0|0|
|첫 throttle frame/time|없음|없음|
|공간 0–40.1m 창|NOT_RUN|NOT_RUN|
|시간 0–15초 / 후기 10–15초|NOT_RUN|NOT_RUN|
|센서/GT peak·초과량·초과율|NOT_MEASURED|NOT_MEASURED|
|20km/h 초과 ZOH 시간·목표 도달시간|NOT_MEASURED|NOT_MEASURED|
|가속 포함/추종/후기 시간 가중 MAE·RMSE|NOT_MEASURED|NOT_MEASURED|
|여덟 가지 추종 비교|NOT_EVALUATED|NOT_EVALUATED|
|0.01 유의 명령 전환·진동·불필요 제동|NOT_MEASURED|NOT_MEASURED|
|목표 미만 가속 억제·정착·후기 편차|NOT_MEASURED|NOT_MEASURED|
|목적지 감속·정지·차체 안전|NOT_RUN|NOT_RUN|

실측 행이 없어서 속도/명령/오차/공간/후기 그래프는 만들지 않았다. 원래 평가기와 기준을 바꾸거나 과거 Urban/합성 데이터를 새 파일럿 측정값으로 사용하지 않았다.

## 정리 및 서버 종료

22:11:57 KST에 동일 실행파일/PID/생성시각과 2000–2002 포트 소유권을 재확인한 뒤, 이번 서버의 유일한 Unreal 창에 WM_CLOSE 1회 전송했다. 22:11:59 KST 감독 결과 `EXIT_OBSERVED`, exit 0이다. 22:12:17 KST에 CARLA/Python 프로세스 0과 관련 포트/연결 0을 확인했다. 강제종료는 하지 않았다.

Runner exit는 **N/A — 실행하지 않음**이다. 이번 Client가 actor나 센서를 만들거나 world 설정·지도·신호를 바꾸지 않았으므로 actor cleanup 및 설정 복원을 주행 PASS로 기록할 대상이 없다. 서버의 정상 종료와 포트 해제만 별도로 검증했다.

근거는 [서버 원본 기록](../results/m3/m3pi-20261010-straight-baseline-01-server/), [사전검사/창/종료 검사](../results/m3/m3pi-20261010-straight-baseline-01-checks/), [최종 별도 평가서](../results/m3/m3pi-20261010-straight-pilot-checks/final-assessment.json)에 있다.

## 파일 및 기존 이력 보존

`src/`, `scripts/`, `config/`, `tests/` 변경 0이다. 새 파일은 이번 `results/m3/`의 검사·단일 실행 준비 helper·receipt와 이 보고서다. 준비 helper 중 `invoke_once.py`, `runner_console.ps1`는 실행하지 않았다. 창 helper는 기존 소유권 검증/Show/WM_CLOSE 절차를 새 세션 경로에 한정했고, 창 조작 전에 포트 소유권도 검사한다.

STATUS, NEXT_ACTIONS, DEVELOPMENT_LOG, DECISIONS, CHATGPT_HANDOFF 5개 문서에는 기존 바이트를 보존하고 이번 결과를 누적한다. 기존 실패/성공 및 원본 result는 수정하지 않는다. 완료 검사 상세는 [보존 검사](../results/m3/m3pi-20261010-straight-pilot-checks/preservation-after.json)와 [이번 산출물 manifest](../results/m3/m3pi-20261010-straight-pilot-checks/output-manifest.json)를 참조한다.

10/10 Baseline Endpoint actual PASS, Candidate Urban 기능 PASS / 공식 성능 NOT_EVALUATED / 종합 D 및 과거 FAIL을 유지한다. Controller 기본은 Baseline이다. Overshoot·신호 ROI 문제 OPEN, 곡선 lead RESEARCH/PAUSED, M3 전체·M4·M5 미완료다. GitHub 원격 main은 NOT_VERIFIED, OneDrive는 OUT_OF_SCOPE다. stage/commit/push·설치·튜닝·Notion 갱신 없음.

## 결론과 다음 단일 승인 요청

“신호 교란 없는 실제 폐루프에서도 후보가 속도 초과를 줄이고 목표 도달·추종·제동을 유지하는가?”에는 **이번 자료로 답할 수 없다.** 두 주행이 모두 미실행이므로 긍정/부정 성능 결론을 만들지 않는다.

다음 문제는 **CARLA 서버와 검사 Client 사이의 localhost RPC 연결 확인** 하나다. 권장하는 최소 작업은 **새 소유 서버 1회와 동일 호스트 실행 환경의 읽기 전용 RPC 진단 1회, 정상 종료까지**다. 차량·센서 생성, world.tick, 주행, 제어기/설정 수정, 설치, 자동 재시도는 포함하지 않는다. 서버 버전·실제 지도·기존 actor·설정을 읽고 종료할 수 있는지를 먼저 확인한다. 이 진단의 승인을 요청하며, 직선 Baseline/Candidate 주행 재개는 진단 결과를 본 뒤 별도로 정한다. 이번 승인으로 자동 재개하지 않는다.

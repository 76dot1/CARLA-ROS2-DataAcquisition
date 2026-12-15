from pathlib import Path
import json,hashlib
from datetime import datetime,timezone
root=Path.cwd();folder=root/'results/analysis/2026-10-12-m4-system-integration/resume-06'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
data=read(folder/'partial-actual-assessment.json')
assert data['status']=='NOT_PASSED' and data['cleanup']['windows']=='RESTORED_READBACK_PASS'
def prepend(name,text):
 p=root/name;old=p.read_bytes();p.write_bytes(text.encode('utf8')+b'\n\n---\n\n'+old)
 return dict(original_sha256=hashlib.sha256(old).hexdigest(),original_bytes=len(old),suffix_preserved=p.read_bytes().endswith(old))
report='''## 2026-10-12 재개06 — Town02 진입, 준비 중 안전중단 / 서버 충돌·World 복원 미확인

**수정된 지도 검사로 실제 Town02 시나리오에는 진입했지만, 센서 기반 FOLLOW 주행과 전체 복원에는 성공하지 못했다.** 새 Run `m4sr-20261012-stopped-lead-06`. 서버1회, 실제 양의 가속명령 적용에 따른 주행시도0회, 추가 서버/시험0. 사용자 관찰 NOT_CONFIRMED. 전체 결과 **NOT_PASSED**, 정상 FOLLOW 성능은 NOT_EVALUATED다.

### 실제 통합 도달 범위

| 단계 | 이번 원본 근거 |
|---|---|
| 초기 World | client/server `0.9.16`, raw `Carla/Maps/Town10HD_Opt`. 빈 vehicle/walker/sensor 목록·World settings·날씨·view·simulation snapshot을 새 실행에서 저장 |
| 공식 지도 로딩 | 공식 XOSC 설정 처리 후 raw `Carla/Maps/Town02`; 로딩후 버전/지도/빈Actor/설정 검사 통과. 새 World를 받아 사용 |
| 공식 시나리오 | ScenarioManager 실행 진입. MKZ2020 Ego135·lead136, road12/lane−1, 초기 범퍼gap **9.9972709269m**로 9.5~10.5m 게이트 2회 통과 |
| 실제 센서 | GNSS139·IMU140·RGB141·Radar142와 collision137/138 생성·listen 및 소유권 기록. GNSS/IMU collector callback0, front-observations0행; 실측 관측 수신 성공으로 판정하지 않음 |
| 인지 워커 | PID402 READY, 기존 저장RGB warmup SUCCESS. 실제 새 RGB 추론·LeadSelection0, 저장영상 워밍업과 구분 |
| 제어 | `WAITING_FOR_FIRST_TICK`, Sensor READY 이전. 준비/안전/정리 full brake4회 API 반환, throttle 양수0. 정상 Behavior/Baseline Controller FOLLOW 호출·적용 NOT_RUN |
| 첫 안전중단 | frame54625, simulation **t=4.202518675476313s**, `STATIONARY_LEAD_MOVED`. 정상제어 시작 기준 상대시간은 정의하지 않음 |
| 복원/종료 | 프로젝트센서 및 워커 정리 근거는 있음. ScenarioRunner Actor전체 정리와 World 복원 최종 비교는 미확인. WSL runtime exit134, 서버exit3, supervisor exit1. 사후 관련프로세스·포트0 |
| Windows | Apply/Restore 각 정식UAC1회·exit0. 기존 두 규칙 Active/Persistent 원본 주소/포트/DeferToUser 및 앱별WER 제거 독립 readback PASS. 미복원 Windows설정0 |

### 최초 차단 원인과 뒤이은 충돌

첫 감독표본의 lead 속도벡터 `[0,0,-1.4700001478]m/s`, Ego `[0,0,-2.4500002861]m/s`였다. 수평성분은 모두0이고 z는 각각0.582400024m/0.381500125m다. 기존 `_supervise`는 lead의 3차원 속도 크기 `1.47m/s > 0.2m/s`를 정지 표적 조건 위반으로 차단했다. 즉 정상 전진이 아니라 **spawn 직후 수직 낙하 중 준비 감독이 시작된 사실**을 확인했다. 감독을 해제하거나 속도를 수평값으로 바꾸거나 기준을 완화하지 않았다. 준비가 안정되지 않았다는 원인이며 정상 FOLLOW 성공/실패 성능 비교와 다르다.

이후 공식 로그는 `Destroying ego vehicle 135` 및 중복 정리 중 `actor not found`를 남겼다. 최종 Actor 목록은 저장되지 않아 전체 정리 PASS로 해석하지 않는다. 워커는 exit0/강제kill false, 센서 cleanup 오류 없음. 정리·복원 구간에서 서버 PID15136이 **23:28:39 KST `EXCEPTION_ACCESS_VIOLATION reading address 0x00000001000002e0`**를 기록했다. WSL에는 `carla::client::TimeoutException` 10000ms 후 native 종료(exit134, 23:28:47)가 남았다. 이 순서는 서버 충돌이 Client 종료보다 먼저였음을 보여주지만 충돌을 유발한 정확한 함수·내부 원인은 미확정이다. World 복원 호출 중인지 다른 정리 작업인지 Python 단계별 종료 기록만으로 확정하지 않는다. 메모리 사용량 로그만으로 OOM을 단정하지 않는다.

소유창 Close 이후 서버 exit3(23:29:39), supervisor exit1. 프로세스·포트 해제는 확인됐지만 **정상 서버 종료는 실패**다. `world-after.json`/`world-restoration.json`/runtime `result.json`이 생성되지 않았다. 초기지도 복원 성공을 추정하지 않는다. 재개04 World복원 미확인도 그대로 유지한다. 원인 미확정 서버충돌/World복원 미확인 중단조건에 따라 허용상한2회 중1회만 사용하고 재실행하지 않았다.

### 성능 수치의 한계

초기/유일한 감독 gap9.9972709269m, GT progress0m, 해당 표본의 충돌목록0. 이는 전체 주행의 최소/최종gap 또는 정상 접근거리 기록이 아니다. 정상 접근거리·주행 최소/최종gap·센서/GT 최종 정지속도·연속 정상정지시간은 **미측정**이다. StopDuration 원본은 samples0/statusFAIL이며 정상정지0초 성공으로 바꾸지 않는다. INVALID/STALE은 센서제어 표본이 없어 NOT_EVALUATED. 안전감독 개입1종류/준비중단은 확인됐고 이를 정상 FOLLOW 정지로 세지 않는다.

runtime result가 없으므로 기존 `finalize_m4_scenario.py`는 필수 입력 부족으로 미실행. `supervisor-result.json`의 runtime_status NOT_RUN은 결과파일 부재에 따른 기본값이고 지도/Actor 실행 자체가 없었다는 뜻이 아니다. 원본은 수정하지 않고 분석폴더의 `partial-actual-assessment.json`에 단계별 실제 근거와 **NOT_PASSED**를 별도 기록했다. 가상의 runtime result/성능표본을 생성하지 않았다.

### 수정·검증·보존

실행 전 변경은 새 `m4-resume06` 승인 예산을 별도폴더로 분리한 `scripts/invoke_m4_scenario_session.ps1`, 그리고 프로젝트센서/제어 종료→인지워커 close→공식 Actor cleanup→World 복원 순서로 맞춘 `scenario_runtime.IntegratedRunner._cleanup`뿐이다. 기존 worker close는 idempotent이며 이번 actual exit0을 확인했다. 관련 신규/기존2검사PASS·PowerShell 승인/예산/구문 검사PASS. 기존 핵심76/재개05 10/저장RGB 추론 근거 재사용; 전체회귀·별도추론검사 반복0. PI/FOLLOW/센서/모델/시나리오/평가기준 변경0. 실행 후 제어·복원 코드를 추측으로 수정하지 않았다.

WER 지정폴더 덤프0, 해당 시간 Application/WER 이벤트0. 그러나 Unreal 자체 `UE4CC-Windows-8102DD4F46C03CE35B9E64981CEA4468_0000`에서 같은 PID·시각의 CrashContext(75102bytes), UE4Minidump(595343bytes), ini(112bytes)를 찾아 `resume-06/unreal-crash/`로 복사·SHA256 대조 보존했다. 덤프 확보와 원인분석 완료는 구분한다. CrashContext 원본은 UTF-16 BOM/UTF-8 XML선언 불일치여서 분석기 최초parse오류가 발생했고 BOM으로 디코딩하도록 로컬 요약스크립트만 수정했다. 원본 바이트는 그대로다.

근거: `results/m4/m4sr-20261012-stopped-lead-06/`의 initial/loaded identity, world-before, world-after-map-loading, sensors/actuation-evaluation.jsonl·commands.jsonl·sensor-ownership.json·cleanup.json, worker/cleanup.json. Windows 원본은 같은 ID `-checks/`와 `-server/`. 준비/원복·부분평가·덤프·소스manifest는 `results/analysis/2026-10-12-m4-system-integration/resume-06/`. V1 SHA256/바이트·V2 과거원문·기존미커밋/실험/FAIL 보존, commit/push/Notion0.

### 다음 작업 하나

**저장 원본과 새 Unreal 덤프로 M4 초기 Actor 안정화·정리/복원 장애를 오프라인 분석한다.** 정지 Actor가 안정되기 전에 준비감독이 시작되는 경계(`scenario_runtime._prepare_ego_vehicles`, 공식 Actor 생성/초기화 순서)를 검토하고 기존 감독·센서 기준은 유지한다. 서버충돌은 `scenario_runtime.execute`의 공식 cleanup/지도 복원 구간과 덤프로 호출 지점을 확인해야 한다. 원인 확정 전 추가서버나 새실주행을 자동 계획하지 않는다. 이번 결과는 제한된 지도/Actor 생성 경로 실증이고 DDS는 미경유, M4전체·A/B·35km/h 미완료다. 속도제어PAUSED/C1–C3 FAIL/C4 actual미검증/환경B CLEAR·EXECUTE NOT_READY 유지.''' 
handoff='''## 2026-10-12 최신 — M4 재개06: Town02 진입 / 준비중단·서버충돌 / World복원 미확인

**전체통합 NOT_PASSED. 공식 Town02 지도·Actor/센서 생성까지 실행했지만 정상 센서 FOLLOW 주행은 NOT_RUN.** 새 `m4sr-20261012-stopped-lead-06`, 서버1회(PID15136), 양의throttle 적용에 따른 주행시도0, 추가실행0. 실제관찰 NOT_CONFIRMED. 초기raw `Carla/Maps/Town10HD_Opt`→공식 XOSC 로딩후 `Carla/Maps/Town02`, 양쪽버전0.9.16/검사PASS. 초기 World 원값은 이번세션에서 저장했다.

Ego135/lead136·GNSS139/IMU140/RGB141/Radar142·collision137/138 생성. 초기gap9.9972709269m. frame54625/t4.2025186755s `WAITING_FOR_FIRST_TICK`에서 lead속도 `[0,0,-1.4700001478]m/s`로 기존 `STATIONARY_LEAD_MOVED` 안전중단. Ego도 `[0,0,-2.4500002861]`로 수직낙하 중이었다. 수평속도0이며 정상주행이 아니다. 준비 안정화 전 감독 진입 문제, 기준 완화0. fullbrake4회 API반환, throttle양수0. GNSS/IMU callback0·전방관측0행, 워커는 저장RGB warmup만PASS/실시간인지·LeadSelection·정상Behavior/Controller NOT_RUN. 접근·최종gap·정지속도/시간은 미측정, INVALID/STALE 미평가.

프로젝트센서cleanup 오류없음·worker PID402 exit0. 이후 정리/복원구간에서 같은 서버PID의 Unreal ACCESS_VIOLATION(23:28:39)과 Client TimeoutException/native exit134(23:28:47), 서버exit3 발생. 충돌유발함수는 미확정. `world-after`/복원비교/runtime result 미생성: Actor전체정리·초기World복원 NOT_CONFIRMED, 정상서버종료 FAIL. 사후프로세스/포트0. Windows Apply/Restore 각UAC1회·exit0 및 양쪽저장소/원래주소·포트·DeferToUser/WER제거 독립PASS. **재개04 World복원 미확인 유지.**

WER덤프0이나 Unreal 자체미니덤프595343bytes+CrashContext75102bytes+ini를 동일PID/시간으로 확인하고 해시대조 복사보존했다. `resume-06/unreal-crash/`. 원인 미확정 충돌/World복원 미확인이므로 2번째서버 금지조건에 따라 중단했다. runtime파일 부재를 가짜result로 채우지 않고 `partial-actual-assessment.json`에 부분근거 NOT_PASSED를 별도 기록. supervisor의 기본runtime_status NOT_RUN은 파일부재 표시이며 실제 지도/Actor생성을 부정하지 않는다.

실행전 수정: 새 승인 예산 분리, worker종료를 공식Actor정리/World복원 앞으로 이동. 관련2PASS/승인·예산구문PASS; 기존76/10/저장RGB근거 재사용. 실행후 기준·제어코드 수정0. 다음 하나는 **저장로그·덤프로 초기 Actor 안정화와 정리/복원 장애 오프라인 분석**이며 추가 실행은 새 지시를 기다린다. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), raw `results/m4/m4sr-20261012-stopped-lead-06/` 및 -checks/-server, 분석 `results/analysis/2026-10-12-m4-system-integration/resume-06/`. V1·과거V2·기존미커밋·actual/FAIL 보존, HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce, commit/push/Notion0. DDS미경유/M4미완료/속도제어보류·환경B차단 유지.''' 
status='''## 2026-10-12 최신 — M4 재개06 부분진입 / 실제 FOLLOW 미실행

초기Town10HD_Opt→공식Town02 로딩·엄격검사·Ego/lead/센서생성까지 확인. 첫 준비frame54625/t4.2025186755s에서 lead수직낙하1.47m/s가 정지표적 안전검사를 위반하여 중단. 정상throttle0, 실제센서관측0, FOLLOW성능 미평가. 이후 서버 ACCESS_VIOLATION/exit3·Client timeout/exit134, Actor전체정리·World복원 미확인. 전체NOT_PASSED. 서버1회/가속주행시도0/재실행0. 센서·worker정리 근거 있음, 프로세스/포트0·Windows원복 독립PASS. Unreal 미니덤프 보존. 다음은 초기안정화·복원장애 오프라인분석. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 기존FAIL·미검증·재개04복원미확인 유지.'''
next_action='''## 2026-10-12 최신 — M4 초기 안정화·정리/복원 장애의 오프라인 원인 분석

다음 작업 하나: 재개06 저장 원본과 같은 서버PID의 Unreal 미니덤프로 초기 Actor 안정화 및 정리/복원 장애를 분석한다. 수직낙하 중 lead정지 감독이 시작됐다는 근거는 확인됐으나, 이후 ACCESS_VIOLATION을 유발한 함수는 미확정이다. `scenario_runtime._prepare_ego_vehicles`의 초기화 경계와 `execute`의 cleanup/World복원 단계부터 확인하며 기존 안전기준을 완화하지 않는다. 추가서버/실주행/튜닝 자동실행 없음. 새 승인 전에 서버정상종료·World복원 가능성을 회복해야 한다. 이번 Town02/Actor생성 실측과 센서FOLLOW 미실행을 구분한다. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).'''
preserved={}
for p,text in [('docs/M4_SYSTEM_INTEGRATION_2026-10-12.md',report),('CHATGPT_HANDOFF_V2.md',handoff),('STATUS.md',status),('NEXT_ACTIONS.md',next_action)]:preserved[p]=prepend(p,text)
for p,text in [('docs/DEVELOPMENT_LOG.md','''\n\n## 2026-10-12 M4 재개06 — 실제 지도/Actor 진입, 준비중단·서버충돌

서버1회/가속주행시도0. Town10HD_Opt→Town02 로딩·Actor/센서생성까지 확인. 첫준비t4.2025186755/frame54625에서 lead수직속도−1.47m/s에 STATIONARY_LEAD_MOVED 중단. GNSS/IMU callback0·실시간앞차인지0·정상FOLLOW NOT_RUN. fullbrake4회 반환. 센서/worker정리후 서버 ACCESS_VIOLATION·exit3와ClientTimeout/exit134, World복원·Actor전체최종조회 미확인. Windows Restore/독립readbackPASS·프로세스/포트0. Unreal자체dump595343bytes 및CrashContext보존. 과거raw/FAIL/재개04미확인 보존. 실행전 새승인예산/worker정리순서만수정, 관련2PASS; 전체회귀재실행0. runtime result미생성은 분석폴더 partial-actual-assessment로만 보충, 원본조작0. 추가실행/튜닝/commit/push/Notion0. 다음은저장근거오프라인분석. 상세 M4_SYSTEM_INTEGRATION 상단.
'''),('docs/DECISIONS.md','''\n\n## 2026-10-12 M4 재개06 실행과 복원 경계

새 승인 예산은 과거 소비기록과 분리하고, 센서/제어중단 후 인지워커를 먼저 닫아 공식 Actor정리 및 World복원 전에 종료하도록 조정했다. 제어·센서·평가기준 불변. 실제실행은 초기 수직낙하로 준비감독중단 후 서버ACCESS_VIOLATION/World복원 미확인까지 발생해 두번째서버를 시작하지 않는다. 부분기록으로 normal FOLLOW PASS를 만들지 않고 runtime result부재 및 Actor/World최종확인 누락을 그대로 보존한다. 다음은 미니덤프·저장로그 분석이며 단순 안전기준완화/맹목재시도 금지.
''')]:
 file=root/p;old=file.read_bytes();file.write_bytes(old+text.encode('utf8'));preserved[p]=dict(prefix_preserved=file.read_bytes().startswith(old))
with (folder/'document-preservation.json').open('x') as f:json.dump(preserved,f,indent=2)
with (folder/'execution-closed.json').open('x') as f:json.dump(dict(run_id=data['run_id'],execution_authorized=False,
 server_starts=1,driving_attempts=0,additional_server_start_allowed=False,reason='SERVER_CRASH_AND_WORLD_RESTORATION_NOT_CONFIRMED',
 windows_restored=True,processes=0,ports=0,utc=datetime.now(timezone.utc).isoformat()),f,indent=2)
print('Saved partial actual assessment, report, V2, status, next actions and history; execution closed.')

"""Append/prepend this run only; preserve every prior document byte."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
RUN='m4sr-20261013-brake-only-08'
report=f'''## 2026-10-13 — M4 재개08 실제 무가속 준비·복원 진단

**차량 초기 안정화와 실제 센서 준비는 PASS. 센서·워커 정리 및 지도 복원 전 최종 Actor 잔존 0은 확인. 초기 World 복원은 NOT_VERIFIED, 서버 정상 종료 FAIL. 전체 진단 NOT_PASSED / 정상 FOLLOW NOT_RUN.**

### 단일 실행과 준비 경계

새 Run `{RUN}`, 서버 **1회**, 정상 주행0, 양의 throttle0, 재시도0. 새 승인·해시·준비 영수증 사용. 사용자의 이번 준비확인 생략 지시를 기록했으며 실제 관찰 상태는 NOT_CONFIRMED로 보존했다. UAC Apply/Restore 각각1회·exit0. 기존 두 방화벽 규칙만 EdgeTraversalPolicy Block 및 Windows172.29.80.1↔WSL172.29.86.81/2000–2002로 임시 제한, CARLA 전용 WER만 적용했다.

WSL은 처음 Stopped여서 사전 검사 WINDOWS_WSL_ADDRESS_CHANGED가 발생했다. 기존 Ubuntu를 시작한 뒤 원래 승인 주소가 그대로 확인됐다. 네트워크 설정 변경 없음. 서버 PID22756, 시작 UTC10:34:24.411. 기존 240초 관찰·프로세스/포트 소유권 게이트 PASS. WSL 런타임 PID389, 인지 워커408. 초기 지도 원문 `Carla/Maps/Town10HD_Opt` → 공식 XOSC `Carla/Maps/Town02`. 초기 settings(비동기, fixed_delta_seconds=None), 날씨·시점·전체 Actor 목록을 지도 전환 전에 저장했다.

### 실제 안정화 PASS

Ego135/lead136, 초기 범퍼 gap9.9972709269m. Ego spawn 반환 관측 frame55085/t3.8325240724s, lead batch 첫 실제 snapshot frame55089/t4.0325240754s. 이는 API 반환/최초 관측 프레임이며 엔진 내부 생성 시각을 임의로 추정하지 않는다.

ActorPreparation frame55090/t4.0825240761s 시작: Ego z0.381500125m·수직속도−2.450000286m/s, lead z0.582400024m·수직속도−1.470000148m/s. 실제 낙하 관측을 보존하고 가속 없이 기다렸다. 두 차량의 3D속도≤0.2m/s 최초 연속구간은 frame55096/t4.3825240806s. frame55116/t5.3825240955s에서 **연속1.000000015s**, 준비 시작 후 **1.300000019s**로 PASS(2초 제한 불변). 완료 시 Ego/lead 3D속도0.00225317/0.00408615m/s, z0.214941904/0.214642823m. 기록된 준비 구간 수평위치 변화는 둘 다0m. 27개 준비 프레임의 위치·3D/수평/수직속도는 raw와 파생 assessment에 보존. 충돌0, 감독 개입0.

### 실제 센서 준비 PASS — 2개 프레임의 제한된 근거

안정화 이후 GNSS140/IMU141/RGB142/Radar143 생성. frame55117·55118 (t5.4325240962·5.4825240970s) 각각 callback **2/2**, 이 관측 구간 누락0. GNSS/IMU collector duplicate/out_of_order/missing/callback_error 모두0. 이전/현재 GNSS·IMU의 네 origin, source=SENSOR, frame/time 대응 및 기존 ReadinessGate READY 확인. 실제 센서 추정속도0m/s.

RGB 두 장의 원본 BGRA를 lossless zlib로 저장. 저장 원본→기존 RGB 채널 변환→워커 입력 SHA256 일치 확인. 저장 과거 RGB warmup 요청1/10회와 **이번 실제 RGB 요청2/frame55118 추론1회 SUCCESS**를 구분했다. RFDETRNano-384-fp32-eager/cuda:0, 순수 worker37.66ms·부모 왕복66.81ms. 25개 차량 후보(25대 실제 차량이라는 뜻 아님). Radar callback2회에 반사점60/67개 수신. 기존 결합 관측은 lead exists/on_route=true, 추정 gap10.018158734m, 지원점37, confidence0.800979, ambiguity_present=true. 이번 한 프레임의 유효 관측을 정상 FOLLOW나 지속적인 인지 성능 PASS로 확대하지 않는다.

### 무가속·정리·복원 판정

| 항목 | 실제 결과 |
|---|---|
| Ego 명령 | **PASS**: 생성 직후 full brake1회 + 최종 경계31회 API 반환, throttle양수0. 실제 get_control29회 모두 throttle0/brake1. 기존 독점 제어자 검사 유지. |
| 정상 코어 | **NOT_RUN**: bridge.start/observe 미호출, Behavior/PI 출력 적용0. 센서 준비 후 SR stop_scenario만 호출, 프로젝트 추가tick0. |
| 프로젝트 센서·워커 | **PASS**: collision137/138 및 GNSS/IMU/RGB/Radar 각각 stop→destroy 반환, 오류0. 늦은 callback 폐기 경계 유지. worker408 exit0/강제종료false. |
| SR Actor 정리 즉시 확인 | **NOT_VERIFIED**: manager/provider cleanup 반환 후 UTC10:39:10.518의 조회에 Ego135가 남아 있었음. `SR_PROVIDER_EGO_REMOVAL_NOT_CONFIRMED` 경고를 보존. 비동기 삭제/관측 갱신 지연 가능성은 가설이며 확정하지 않음. |
| 지도복원 직전 최종 Actor 조회 | **PASS(이 조회 범위)**: UTC10:39:10.570 vehicle/walker/sensor 목록 모두0. 중간 경고를 소급 삭제하지 않음. |
| 중복 처리 | 동일 기록 stage 반복START0, SR manager/provider1회, World복원1회. loop/worker.close의 멱등 재호출은 있었으나 실제 센서 destroy/프로세스 종료를 반복하지 않음. 프로젝트의 Ego destroy0. |
| 초기 World 지도·설정·날씨 복원 | **NOT_VERIFIED**: `RESTORE_LOAD_INITIAL_MAP` START까지만 기록, RETURN 없음. 이후 설정·날씨 적용/최종RPC readback **NOT_RUN**. |
| 서버 정상 종료 | **FAIL**: 새 Unreal crash, server exit3, runtime exit139, supervisor exit1. raw result.json 미생성/INCOMPLETE_NO_RESULT. |
| Windows 원복 | **PASS**: 두 규칙 원래 주소·포트 Any/EdgeTraversalPolicy DeferToUser, PersistentStore·ActiveStore 일치, 이번 WER키 제거. 관리자 종료0 및 별도 restored-readback PASS. 프로세스/포트 각각0. 덤프 보존. |

### 이번 충돌 원본과 시간 관계

UTC10:39:10.590787에 초기 지도 `Town10HD_Opt` load_world 호출 START. 이후 반환/파이썬 예외/Client timeout 문자열 없이 runtime native exit139(외부 관측10:39:17.527). 같은 서버PID22756의 새 Unreal dump header10:39:17, CrashContext 파일기록17.732, WM_CLOSE반환19.071, server exit3 관측10:40:18.272. **파일 기록시각과 초단위 dump시각만으로 Client/서버의 실제 충돌 선후를 확정할 수 없다.** 이번에는 Client TimeoutException 기록이 없으며 재개06의 timeout134와 구별한다.

새 CrashGUID `UE4CC-Windows-27A4880443DC2E1100E73EB5D366F448_0000`, 예외 **0xC0000005 read0xffffffffffffffff**, TaskGraphThreadNP4/TID24304. exe+0x2331d26, PDB GUID/Age가 재개06과 동일하여 이전 정확한 PDB 매핑의 **FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76**와 일치한다. 새 덤프600062bytes/SHA256 `9a5467c65f776a1cb2e4af69bbf8b6b09cbf0543dd87c9063dddc9d35733a1a0` 및 CrashContext/ini를 별도 보존·해시 대조. WER폴더 덤프0, 해당 Application 이벤트0은 Unreal 충돌 부재를 뜻하지 않는다. **World 지도복원 호출 중 같은 함수 위치 충돌 재관측; 최초 잘못된 참조를 만든 근본 원인은 OPEN.** 렌더링 설정 변경·재시작·추가 RPC·튜닝 없음.

### 최소 구현·검증·보존

수정은 `scenario_actuation.py`(_apply/step의 BRAKE_ONLY·명령 readback·정리 단계 기록), `scenario_session.py`(기존 readiness 이후 실제 추론 확인→full brake→SR종료), `scenario_sensors.py`(callback/raw·실제 추론 출처·정리 기록), `scenario_runtime.py`(명시적 scope·생성 제동/관측·독립 진단결과), `invoke_m4_scenario_session.ps1`(새 승인/서버1회 예산), 신규 `tests/test_scenario_resume08.py`. 코어·PI·센서·ActorPreparation 기준·기존 XOSC 불변.

관련 **20 PASS/exit0**, 전체 회귀 반복 없음. 최초 테스트1FAIL은 중단된 fixture를 재사용해 CLOCK_GAP이 먼저 발생한 문제로 독립 fixture로 수정(운영코드 완화0). 사후 분석 최초 SHA 비교는 저장 BGRA와 워커 RGB를 직접 비교한 분석 오류였으며 기존 채널 변환을 적용해 정합성 확인; 실제 raw/모델 결과 변경0. 최초 오류도 별도 파일 보존.

실제 원본: `results/m4/{RUN}/` 및 `-checks/`, `-server/`. 요약·검사·새 충돌원본: `results/analysis/2026-10-12-m4-system-integration/resume-08/`의 `actual-assessment.json`, `summarize_actual.py`, `tests-final.log`, `unreal-crash/`, `restored-readback.json`, `os-after-restore.json`, `preservation-after.json`. raw result를 사후 생성하지 않았고 assessment는 별도 파생 문서다. 같은 실행의 센서 RGB 원본·frame·추론·수치는 확보됐으며 정상 주행 영상으로 표현하지 않는다.

**다음 우선순위:** 새 원본을 근거로 `RESTORE_LOAD_INITIAL_MAP`의 native crash와 즉시 Actor readback 경고를 오프라인에서 검토. 무가속 준비는 실제로 진전했지만 정상 FOLLOW 재개 게이트는 아직 열지 않음. 이번 예산 종료/추가실행0. 재개06 NOT_PASSED·M4전체미완료·DDS기존PASS(실제제어경로미경유)·속도제어PAUSED/C1–C3FAIL/C4actual미검증·환경B CLEAR/EXECUTE NOT_READY 유지. V1 및 과거 raw·FAIL/기존 미커밋 보존, commit/push/Notion0.

---

'''
handoff=f'''## 2026-10-13 최신 — M4 재개08 무가속 안정화·실제 센서 PASS / 초기지도 복원 중 재충돌

**전체 NOT_PASSED. Actor 안정화 PASS, 실제 센서 준비 PASS. 프로젝트 센서·워커 정리 PASS/지도복원 직전 Actor목록0 확인. World복원 NOT_VERIFIED·정상서버종료 FAIL. 정상 FOLLOW NOT_RUN/M4 미완료.**

새 `{RUN}`, 서버1회/PID22756, 정상주행0·throttle양수0·재시도0. 명시적 BRAKE_ONLY로 기존 코어 미시작, 최종 적용0/1·실제명령29회 readback 확인, fullbrake32회 API반환(생성시1+경계31). 원래ActorPreparation 그대로: frame55090/t4.082524→55116/t5.382524, 준비1.30s에두차량3D≤.2m/s연속1s 달성. 안정구간시작55096/t4.382524, 수평변위둘다0. 이후 GNSS140/IMU141/RGB142/Radar143 각2/2(frame55117/55118), 4-origin READY, Radar반사점60/67. 실제RGB RF-DETR1회 SUCCESS(37.66ms/왕복66.81ms), 저장RGB warmup10회와분리. 기존lead선택 gap10.01816m·지원점37·ambiguity_present=true. 정상FOLLOW 성능 검증은 아님.

프로젝트센서6개 stop/destroy 오류0·worker408 exit0. SR cleanup 직후 Ego135잔존 readback 경고는 유지하고, 뒤 최종vehicle/walker/sensor0을 별도 확인. 멱등close재호출≠중복Actor삭제. 초기 `Carla/Maps/Town10HD_Opt`/settings/weather/view/Actor원값 저장 후 Town02공식 로딩. `RESTORE_LOAD_INITIAL_MAP` UTC10:39:10.590 START 뒤 RETURN없음, runtime139/서버3. 초기지도·설정복원RPC readback NOT_RUN → NOT_VERIFIED; 프로세스·포트0으로 대체PASS금지.

새 Unreal CrashGUID27A4880443DC2E1100E73EB5D366F448_0000, PID22756/TID24304, 0xC0000005 read0xffffffffffffffff. 재개06과같은PDB/offset0x2331d26 → FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76. 근본원인OPEN; 이번Clienttimeout기록없음/native139, 충돌선후정밀시각미확정. 새600062byte덤프·CrashContext별도해시보존. WER덤프0/Application이벤트0과구별. Windows Apply/Restore각UAC1회exit0, 양방화벽저장소 원래Any/DeferToUser·WER키제거 독립PASS, 프로세스/포트0.

관련오프라인20PASS, 최초fixture/사후분석RGB채널hash오류보존. 변경: scenario_actuation/session/sensors/runtime·invoke_m4_scenario_session·test_scenario_resume08(무가속진단/기록/서버1회경계만). 코어·PI·기존센서/안전기준·XOSC불변. 상세 [M4_SYSTEM_INTEGRATION_2026-10-12.md](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md) 상단. 실제raw `results/m4/{RUN}/` 및-checks/-server, 파생assessment/새crash/검사/원복/보존대조는 `results/analysis/2026-10-12-m4-system-integration/resume-08/`.

다음하나: **새 충돌원본으로 World지도복원 native crash 및 즉시Actor readback 경고를 오프라인 검토**. 지금추가실행금지/정상FOLLOW재개보류. 재개06NOT_PASSED·M4미완료·DDS기존PASS/실제경로미경유·속도제어PAUSED/C1–C3FAIL/C4actual미검증·환경B CLEAR/EXECUTE NOT_READY유지. V1원문·과거V2·기존미커밋·actual원본보존, HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce/commit·push·Notion0.

---

'''
brief=f'''## 2026-10-13 — M4 재개08 결과

`{RUN}` 서버1회/정상주행0/양의throttle0/재시도0。ActorPreparation1.30s내 연속1s PASS, 실제 GNSS/IMU/RGB/Radar2/2 및 live RF-DETR1회 PASS. 센서·워커정리PASS, 즉시Ego잔존경고후 최종Actor목록0 확인. 초기지도복원 load_world 중 재충돌(runtime139/server3)로 World복원 NOT_VERIFIED/전체NOT_PASSED. Windows원복독립PASS·프로세스/포트0. 정상FOLLOW NOT_RUN, M4미완료. 다음은 새 crash/복원호출·Actor확인경계 오프라인검토, 새실행은별도승인. 코어/기준/기존PASS·FAIL보존. 상세는 docs/M4_SYSTEM_INTEGRATION_2026-10-12.md 상단 및 results/analysis/2026-10-12-m4-system-integration/resume-08/actual-assessment.json. 추가실행·튜닝·commit/push/Notion0.

---

'''.replace('。','. ')
changes={
 'docs/M4_SYSTEM_INTEGRATION_2026-10-12.md':('prepend',report),
 'CHATGPT_HANDOFF_V2.md':('prepend',handoff),
 'STATUS.md':('prepend',brief),
 'NEXT_ACTIONS.md':('prepend',brief),
 'docs/DEVELOPMENT_LOG.md':('append','\n\n'+brief+"관련 Python20PASS/exit0. 최초 fixture1FAIL 및 RGB/BGRA 분석 오류는 보존.\n"),
 'docs/DECISIONS.md':('append','\n\n## 2026-10-13 — M4 재개08 무가속 경계와 실제 결과 분리\n\n사용자 승인에 따라 정상코어 진입을 막는 명시적 BRAKE_ONLY를 최종 API경계에 추가했다. 기존센서/ActorPreparation/안전/PI 기준은 유지. 실제안정화·센서PASS와 정상FOLLOW NOT_RUN, 최종Actor잔존0과 초기World복원 NOT_VERIFIED를 분리한다. 지도복원 중 같은 지형렌더링 함수위치 충돌이 재관측되어 추가실행 없이 예산종료. 렌더링우회/정리경고완화/자동재시작은 하지 않는다. 근본원인 OPEN, 다음은 새원본에 대한 오프라인 검토.\n')}
preserved={}
for name,(mode,text) in changes.items():
    path=ROOT/name;old=path.read_bytes();new=text.encode('utf8')
    path.write_bytes(new+old if mode=='prepend' else old+new)
    got=path.read_bytes();ok=(got[len(new):]==old if mode=='prepend' else got[:len(old)]==old)
    assert ok
    preserved[name]={'previous_sha256':hashlib.sha256(old).hexdigest(),'previous_bytes_preserved':ok,'mode':mode}
(OUT/'document-preservation.json').write_text(json.dumps(preserved,indent=2),encoding='utf8')
print('Six cumulative documents saved; old bytes preserved. V1 untouched.')

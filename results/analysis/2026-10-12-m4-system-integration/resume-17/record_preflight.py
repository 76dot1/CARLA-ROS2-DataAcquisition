"""Record a blocked preflight without changing runtime, criteria or past results."""
from datetime import datetime, timezone
import json
from pathlib import Path

ROOT = Path.cwd()
OUT = Path(__file__).parent
r = json.loads((OUT / 'preflight-result.json').read_text(encoding='utf8'))
assert r['preflight_status'] == 'BLOCKED' and r['server_starts'] == 0
summary = """## 2026-10-13 — M4 재개17: FOLLOW 사전조건 미충족으로 실제 실행 차단

**ScenarioRunner 센서 기반 FOLLOW의 정상 접근·정지는 이번에 확인하지 못했다. 실제 실패 주행이 아니라 PREFLIGHT_BLOCKED / 실제 FOLLOW NOT_RUN이다.** 새 사용자 지시의 필수조건 중 정상 명령 readback·불일치 중단과 FOLLOW 활성화 기준 관측창 연결이 현재 코드에서 충족되지 않아, 지시7절의 사전검사 실패 시 주행 금지 조건을 적용했다. UAC/서버/Client·RPC/추론/Actor/실제throttle/정상주행 모두0회, Windows 변경·원복 작업0회다.

- 예정 Run `m4sr-20261013-town02-follow-17`과 이번 지시 해시를 `resume-17/request-scope.json`에 새로 기록했다. 실행허가·준비완료 영수증을 허위로 생성하거나 이전 실행예산을 재사용하지 않았다. 실제dispatch는 하지 않았다.
- **명령확인 조건 FAIL:** `ScenarioActuation.step()`의 `get_control()`과 불일치 중단은 `brake_only` 분기 안에만 있다. 기존 정상경로 대역에 유효센서 입력과 요청 throttle0.2/steer0.1, 불일치 readback throttle0.9/steer0.8을 준비해도 get_control 호출0, 정상명령적용 반환true, abort_reason=null이었다. 실제 CARLA 명령이 어긋났다는 증거가 아니라 확인·중단 경계가 없다는 오프라인 근거다.
- **관측창 원점 조건 FAIL:** 기존 XOSC Act/Storyboard StopTrigger는 각 SimulationTimeCondition(18,greaterThan)이며 공식 timer는 initialise의 GameTime을 기준으로 한다. `ProposalLoop.normal_start`는 최초ready에서 저장될 뿐 종료조건에 사용되지 않는다. 공식 timer 클래스만 실행한 합성 예: timer0초/FOLLOW1.4초→timer18.05초에서 종료조건SUCCESS지만 FOLLOW경과16.65초. 실제 재개17 주행시간 측정값은 아니다. 무조건18초를 더하거나 공식시계를 초기화하지 않았다.
- 이번 실행용 코어/Controller/안전감독/센서/모델/공식SR/XOSC/런타임 소스 변경0. 기존 테스트 대역과 고정 공식timer를 사용한 작은 재현 스크립트만 작성했다. 재현절차 exit0은 두 필수조건 PASS를 뜻하지 않는다. 전체회귀/실제재시도0.

다음 하나는 **FOLLOW 실행경계의 최소 오프라인 보완**이다: 정상 명령의 요청·적용·readback 일치 검사/불일치 즉시기존안전정지, 명시적 FOLLOW_ACTIVE 전이와 해당시각 기준18초 종료 연결을 한 범위로 정리한다. 기존XOSC원본의 독립18초 트리거와 새시계가 중복 종료하지 않도록 실행사본/Adapter의 정확한 수정범위를 먼저 확정해야 한다. 기준완화·PI튜닝·무조건시간연장·GameTime조작은 제안하지 않는다. 이번에는 해당보완과 실제시험을 수행하지 않았다.

재개16 BRAKE_ONLY 제한actualPASS와 과거06/08/12/14 NOT_PASSED 그대로 유지. 정상FOLLOW NOT_RUN/M4미완료/재개12RGBtimeout·Unreal근본원인OPEN. V1·과거V2/문서·미커밋 및 실제원본 보존, commit/push/Notion0. 근거: [M4 보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), `results/analysis/2026-10-12-m4-system-integration/resume-17/preflight-result.json` 및 `preflight-check.log`.

---

"""
report = """## 2026-10-13 — M4 재개17: 정상 FOLLOW 실행 전 계약 검사 차단

**아직 확인하지 못했다. ScenarioRunner 센서 기반 FOLLOW 실제시험은 사전검사에서 차단돼 NOT_RUN이다. 정상 접근·안전정지 성능 FAIL로 해석하지 않는다.** 최신 직접 전달 지시의 정상명령 readback/불일치 중단 및 FOLLOW 활성화 기준18초 계약이 기존실행코드와 맞지 않았다. 사용자 지시7절 **“사전검사 실패 시 정상 FOLLOW를 시작하지 않습니다.”**를 적용해 UAC와 서버 시작 전에 멈췄다.

### 1. 실행 상태

| 요청한 결과 | 상태/근거 |
|---|---|
| 새 Run ID | 예정 `m4sr-20261013-town02-follow-17`, 이번지시 해시·예산 새기록. 실행dispatch/준비완료영수증 없음 |
| 서버/정상주행 횟수 | 각각0; UAC Apply/Restore0, Client/RPC0, 실제추론0, 실제throttle0 |
| 초기지도/World/GT간격 | NOT_RUN — 이번실측 없음. 이전실측 재사용하지 않음 |
| ActorPreparation/센서readiness | NOT_RUN |
| FOLLOW활성화/실제적용명령 | NOT_RUN/0 |
| 최고속도/전진거리/최소간격/충돌 | NOT_RUN — 실측치 없음, 안전PASS 아님 |
| 최종간격/센서·GT속도/정지유지 | NOT_RUN |
| 실제 INVALID/STALE/timeout/감독개입 | NOT_RUN — 이번사전검사는 저장코드·대역만 사용 |
| 인지worker/Actor정리 | NOT_RUN — 생성하지 않음 |
| World복원/서버종료코드 | NOT_RUN — 서버exit0을 생성하지 않음 |
| Windows원복 | NOT_RUN — 시스템변경 없음, 원복할 이번변경 없음 |
| 종합 | PREFLIGHT_BLOCKED; 실제단일시험/성능판정 NOT_RUN |

### 2. 확인된 첫 번째 차이 — 정상 제어 readback 없음

실제파일 `src/autonomy/adapters/scenario_actuation.py`의 `ScenarioActuation.step()`은 `if self.brake_only:` 내부에서만 `ego.get_control()`을 읽고 BRAKE_ONLY 명령일치를 검사한다. `_apply()`의 정상경로는 `apply_control()` API반환을 기록하지만 적용값 readback 비교는 없다. 양의throttle가 가능한 정상경로에서 사용자4절의 요청·적용·readback 기록 및5절의 불일치 중단을 충족하지 않는다.

`tests/test_scenario_actuation.py`의 명시적 차량대역/유효센서 입력을 재사용하고 이번승인값(approach1m, final2.5~4.5m, safe2m, initial9.5~10.5m)을 전달했다. 요청 throttle0.2/steer0.1과 다른 readback throttle0.9/steer0.8을 반환하도록 대역에 설정했다. 정상 `step(ready=True)`는 **get_control 호출0**, api_returned=true, normal_sensor_control=true, abort_reason=null이었다. 즉 API성공과 실제적용일치가 구분되지 않는다. 실제 CARLA 오작동을 재현했다는 뜻이 아니며 이번필수안전경계가 없는지 확인한 작은 오프라인 사례다.

다음보완 대상은 `ScenarioActuation._apply`/`step` 및 필요한 명령계측이다. 정상명령과 해당frame의 CARLA 제어좌표(steer 부호변환 포함)를 비교하고, 불일치/읽기실패 시 기존 emergency_stop에 연결해야 한다. API의 값반영 시점과 수치표현오차를 오프라인 계약으로 확인한 뒤 실제검증해야 한다. 기존PI·차량거동성공 여부를 readback만으로 주장하지 않는다.

### 3. 두 번째 차이 — FOLLOW 시작과 종료 시계 연결 없음

원본 `config/scenarios/m4_town02_stationary_lead.xosc`의 Act StopTrigger `WindowEndNotSuccess`와 Storyboard StopTrigger `TimeoutNotSuccess`는 각각 `SimulationTimeCondition value=18 rule=greaterThan`을 사용한다. 공식 v0.9.16 고정commit `94ff3b8af752bad2b9d464ad5105868906aa34c0`의 `srunner/scenariomanager/timer.py:SimulationTimeCondition.initialise/update`는 조건초기화의 GameTime을 저장하고 그차이를 비교한다. 공식 `open_scenario.py`는 초기설정과 Story를 병렬로 만들며 프로젝트의 센서준비/최초FOLLOW전이를 이시계에 연결하지 않는다.

`scenario_session.py:ProposalLoop.normal_start`는 None초기화 및 첫ready에서의 할당 외에 종료판단에 사용되지 않는다. 승인JSON의 observation_s=18 검사도 실제시계 연결이 아니다. 공식timer 클래스만 AST로추출해 py_trees/GameTime 대역에서 실행했다. 조건초기화0초, 합성FOLLOW활성화1.4초, 조건평가18.05초이면 공식조건SUCCESS지만 FOLLOW경과는16.65초다. 이는 원점불일치의 예시이며 실제17의 시각이나 가용window를 실측한 값이 아니다.

수정한다면 명시적 FOLLOW_ACTIVE 시각과 센서준비를 구분하고 그시각 이후 최대18초를 보장하는 프로젝트 실행경계를 연결해야 한다. 현재XOSC 그대로의 조기종료와 중복되지 않게 원본보존·실행사본/Adapter 변경범위를 정해야 한다. 원본XOSC유지 지시가 있으므로 이번에 시간조건을 임의수정하거나 준비시간을 추정해 상수를늘리지 않았다. GameTime초기화/별도tick/관측창연장도 하지 않았다.

### 4. 수행·보존 및 다음 하나

신규작성은 `resume-17/check_preflight.py`와 새 요청·재현·문서 기록뿐이다. CARLA/SR runtime import/Client/RPC가 없는 실행이며 기존대역의 정상명령 호출과 공식timer 계산만 사용했다. 재현스크립트 exit0, **두필수조건은 FAIL/실제dispatch BLOCKED**다. 정상실행가능 검사를 PASS로 바꾸지 않았다. 전체회귀나 새로운동역학모델 없음.

다음 한 작업: **정상 FOLLOW 실행경계의 readback 안전정지 및 활성화 기준18초 연결을 최소 오프라인 보완**. 원본코어/PI/센서계약/공식SR/기존XOSC 보존하에 정확한실행사본 변경범위를 확인하고, 정상·불일치·준비실패·window종료 및 기존정리 불변을 검사한 뒤 새actual지시로 이어간다. 이번승인으로 조건을바꾼 재시험을 자동진행하지 않는다.

V1 SHA/이전문서bytes·미커밋파일·재개16actual127파일 보존검사는 `preservation-check.json`. 최신문서만 상단추가/개발일지누적한다. 재개16무가속PASS/과거06·08·12·14 NOT_PASSED/정상FOLLOW NOT_RUN/M4미완료/첫RGBtimeout·Unreal근본원인OPEN/속도개발PAUSED 유지. commit/push/Notion0. 새실측수치·종료영수증·성능PASS를 만들지 않았다.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-17/`의 current-instruction.txt, request-scope.json, check_preflight.py, preflight-check.log, preflight-result.json, preflight-closure.json. 기존actual파일은 수정하지 않았다.

---

"""
status = """## 2026-10-13 — M4 재개17: FOLLOW 사전검사 차단 / 실제 NOT_RUN

이번요청의 정상명령 readback·불일치중단 및 FOLLOW활성화 기준18초 연결이 기존경로에서 미충족. 정상경로get_control0/abort없음, normal_start가XOSC종료조건에미연결임을 작은대역으로 확인했다. PREFLIGHT_BLOCKED이며 주행성능FAIL아님. UAC/서버/Client·RPC/추론/실제throttle/FOLLOW모두0, 시스템변경0. 다음하나는 FOLLOW실행경계 최소오프라인보완이다. 재개16무가속actualPASS·과거실패·RGBtimeout/UE근본원인OPEN·M4미완료 유지. [V2](CHATGPT_HANDOFF_V2.md), [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

"""
next_action = """## 2026-10-13 — 재개17 이후 다음 하나

**정상 FOLLOW 실행경계의 최소 오프라인 보완:** 요청·적용·readback 일치검사와 불일치시기존안전정지, 명시적 FOLLOW_ACTIVE와 그시각 기준18초 종료를 연결한다. 기존XOSC의 독립18초 종료와 충돌하지 않도록 원본보존·실행사본/Adapter의 정확한수정범위부터 확인한다. PI/센서/안전수치변경·무조건시간연장·GameTime조작 금지. 관련대역검사 후 별도actual지시가 필요하며 이번승인으로 자동재실행하지 않는다.

재개17은 PREFLIGHT_BLOCKED, 서버/UAC/FOLLOW0. 재개16무가속actualPASS 유지, 정상FOLLOW NOT_RUN/M4미완료. [근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

"""
updates = {'CHATGPT_HANDOFF_V2.md': summary, 'docs/M4_SYSTEM_INTEGRATION_2026-10-12.md': report,
           'STATUS.md': status, 'NEXT_ACTIONS.md': next_action}
for name, prefix in updates.items():
    original = (OUT/'before-files'/name).read_bytes()
    assert (ROOT/name).read_bytes() == original, f'Concurrent edit: {name}'
    (ROOT/name).write_bytes(prefix.replace('\n','\r\n').encode('utf8')+original)
path = ROOT/'docs/DEVELOPMENT_LOG.md'
original = (OUT/'before-files/docs/DEVELOPMENT_LOG.md').read_bytes()
assert path.read_bytes() == original
path.write_bytes(original+('\r\n\r\n'+summary.replace('(docs/M4_SYSTEM_INTEGRATION_2026-10-12.md)',
    '(M4_SYSTEM_INTEGRATION_2026-10-12.md)').replace('\n','\r\n')).encode('utf8'))
closure = {'utc': datetime.now(timezone.utc).isoformat(), 'run_id': r['run_id'],
           'status': 'PREFLIGHT_BLOCKED', 'actual_follow': 'NOT_RUN',
           'server_starts': 0, 'normal_driving_attempts': 0, 'uac_apply_restore': [0,0],
           'actual_client_rpc_inference_actor_creation': 'NOT_RUN',
           'server_exit_code': None, 'windows_changes': 0,
           'runtime_source_changes': 0, 'additional_execution': 'NOT_SCHEDULED'}
with (OUT/'preflight-closure.json').open('x',encoding='utf8') as stream:
    json.dump(closure,stream,ensure_ascii=False,indent=2)
print('Saved preflight BLOCKED / actual NOT_RUN; prior document bytes retained.')

"""Append this actual result without replacing any historical document bytes."""
from pathlib import Path

ROOT = Path.cwd()
OUT = Path(__file__).parent
title = '## 2026-10-13 — M4 재개14: 첫 live RGB 성공 / 마찰 Actor 정리 누락 실측 확인'
summary = f'''{title}

**첫 실제 RGB는 warmup0에서 요청1/frame119734의 predict·응답·부모 검증까지 성공했다(왕복1.385971495s<2s). 이번 timeout은 재현되지 않았으므로 재개12의 초과 단계·원인은 UNKNOWN이다.** **이번 최종 신규잔존 Actor116은 실제 `static.trigger.friction`이며 공식 `ChangeRoadFriction.update()` 직접 생성→Provider 미등록→cleanup 후 잔존을 같은 Run에서 확인했다.** 과거 재개12의 숫자116 정체를 소급 확정하지 않는다.

- 새 `m4sr-20261013-town02-brake-only-14`, 서버1회 PID15728, warmup0/live1/재시도0/FOLLOW0/양의throttle0. Runtime·상위exit1/전체NOT_PASSED는 `ALL_NEW_ACTOR_CLEANUP_NOT_PASSED`이며 추론 실패가 아니다.
- worker420: 모델 import7.435671s/load3.325191s 후 READY(predict0). 첫 live predict1.325228s, 계측 inference구간1.341660s, worker 응답 elapsed1.344163s, 부모1.385971s. 모두 해당 프로세스 monotonic 차이이며 순수 GPU 시간이나 이전 timeout의 소요시간이 아니다. READY→부모 첫요청2.189703s에는 시나리오/Actor 준비가 포함된다.
- GNSS/IMU/RGB/Radar 각각2 callback, frames119733/119734, Radar60/67점, 기존4-origin·front readiness PASS. Actor 안정화1.30s/연속1.00s PASS. 명령경계31회 fullbrake API반환, 실제29회 throttle0/brake1 readback. 정상FOLLOW/센서물리값 전체검증 아님.
- worker는 EOF→wait→exit0/forced=false로 정상종료. kill0. 프로젝트센서6개 및 SR차량2개 최종제거, 초기111개→최종112개(신규116 하나). 생성 직후/정리 직전 SR pool은 [112,113]뿐. 미확인Actor임의삭제0. settings/weather/view PASS와 전체Actor복원 FAIL을 분리한다.
- 초기 Town02, A~E World ID `343718626765867280` 동일, 공급한 프로젝트/SR Client 지도API시도·전달0/복원load0. settings/weather 일치·view오차0. 서버exit0/강제종료false/프로세스·포트0, 이번충돌관측없음/WER덤프0. Apply1/Restore1 각각exit0, 방화벽 Active/Persistent·WER 독립원복PASS.
- 실행 전 최소 보완은 새 승인/Run/예산 연결, 부모 session_id, spawn반환후 frame/time·Provider목록 및 cleanup직전 typed pool 기록/기록실패시cleanup유지다. 관련5검사+추가2대역PASS 및 Python/PowerShell 승인경계PASS; 전체회귀·모델워밍업0. 코어/PI/센서·2초·ActorPreparation·공식SR/XOSC 불변.

다음 하나: **새 지시 후 `scenario_runtime.py`의 `PacedWorld.spawn_actor`/`cleanup_manager_once` 경계에서 확인된 ChangeRoadFriction 생성 핸들의 소유권 등록·한 번 정리만 보완**. 광범위 static삭제/하드코딩116/공식SR수정 금지. 첫 RGB timeout은 미재현·원인OPEN으로 보존하고 이번에 warmup/timeout/정리정책을 변경하지 않는다. 정상FOLLOW NOT_RUN/M4미완료/재개06·08·12 NOT_PASSED/Unreal원인OPEN 유지.

실제 원본 `results/m4/m4sr-20261013-town02-brake-only-14/` 및 `-checks/`, `-server/`; 분석·영수증 `results/analysis/2026-10-12-m4-system-integration/resume-14/actual-assessment.json`. 상세 [M4 보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). V1·과거V2·원본/덤프·기존미커밋 보존, commit/push/Notion0. 승인된 단일진단 종료, 추가실행 없음.

---

'''
report = f'''{title}

**질문1 — 첫 실제 RGB는 어디까지 진행했고 어디에서 초과됐는가?** 이번에는 요청 수신→RGB 변환→`model.predict()`→CUDA sync→결과 송신→부모 검증까지 모두 성공했다. 기존 2초 안에 반환됐으므로 **초과 단계 없음/timeout 미재현**이다. 재개12의 지연 내부 원인은 여전히 UNKNOWN이고 워밍업 생략의 인과·장애 해결을 선언하지 않는다.

**질문2 — 잔존 Actor의 실제 정체와 누락된 책임은?** 이번 Run의 Actor116은 `static.trigger.friction`이다. 공식 `srunner/scenariomanager/scenarioatomics/atomic_behaviors.py:309`, `ChangeRoadFriction.update()`의 생성호출과 반환116/타입, 관리 pool 미등록, 최종잔존116/타입이 직접 연결됐다. 생성 핸들을 보관·Provider에 등록하지 않아 정리 책임이 빠진 경로다. 이전 Run의 116과 같은 숫자라는 이유로 역사적 정체를 확정하지 않는다.

### 실행과 전체 판정

새 Run **m4sr-20261013-town02-brake-only-14**, 서버시작1/PID15728, BRAKE_ONLY1, warmup0/live추론1, 양의throttle0/정상FOLLOW0/재시도0. **전체 NOT_PASSED**: 실제 runtime `FAILED_OR_INCOMPLETE`/exit1의 오류는 `ALL_NEW_ACTOR_CLEANUP_NOT_PASSED` 하나다. 서버와 Windows 원복은 정상이며 이 실패를 PASS로 덮어쓰지 않는다.

### 첫 RGB 실제 타임라인

시각은 2026-10-13 UTC이며 한국시각은 +9시간이다. parent PID388, worker PID420, session은 위 Run, request1/frame119734(센서119, sim270.476018626s). 공통 ID와 입력 SHA256 `6b34875a661aae80caa9654449c4732ccbe7fb2e74ffbb4dcb27743c8aa23c3a`가 송·수신·응답에 일치한다.

| 단계 | 실제 UTC | 근거/같은 프로세스 내 측정 |
|---|---|---|
| 워커 생성 요청/반환 | 13:02:44.718634 / .726702 | parent 기록, worker420 |
| 모델 import | 13:02:44.988513→52.424179 | worker7.435671s |
| 모델 load | 13:02:53.352828→56.678017 | worker3.325191s; 기존 CUDA준비 포함 |
| 부모 READY | 13:02:56.694891 | 로딩완료/predict0회, 실제센서준비 아님 |
| 실제RGB callback | parent monotonic26.233078620s | frame119734, callback UTC 없음; 부모 요청까지46.676288ms |
| 부모 요청준비/2초 deadline | 13:02:58.884591 / .888507 | deadline은 parent monotonic28.282020758s |
| IPC 쓰기 반환 | 13:02:58.902254 | deadline측정 시작부터15.395249ms |
| 워커 header/payload/요청완료 | 13:02:58.895587 / .903753 / .906217 | 동일 request1/frame/hash |
| 추론 시작 | 13:02:58.908662 | 실제 이번 RGB 입력 |
| RGB 변환 | 13:02:58.911113→.913788 | worker2.674877ms |
| model.predict | 13:02:58.916603→13:03:00.241825 | worker1.325228350s |
| 기존 CUDA synchronize | 13:03:00.244705→.247506 | worker2.800163ms |
| 추론 반환 | 13:03:00.250320 | START→RETURN1.341660489s, 성공 |
| 결과 직렬화·쓰기 완료 | 13:03:00.256629 / .262133 | RESULT request1 |
| 부모 pipe/queue/검증 | 13:03:00.269547 / .271865 / .275514 | 저장 parent_elapsed1.385971495s, 검증로그시 deadline여유0.611351338s |
| 부모 EOF/worker EOF | 13:03:00.419562 / .420469 | 협조적 종료 요청·수신 |
| 부모 wait 반환 | 13:03:01.791792 | worker exit0, kill0/forced=false |

worker 응답에 기록한 elapsed1.344162798s와 단계 START→RETURN1.341660489s는 측정 경계가 조금 다르므로 혼동하지 않는다. 모델 predict 구간이 이번 응답시간의 대부분이지만 GPU kernel만 분리한 시간이 아니다. 단계 로그 비용도 포함한다. **프로세스 사이 monotonic를 직접 빼지 않았다.** READY→부모요청2.189703251s에는 Actor/센서 준비가 들어가며 추론 지연으로 세지 않는다. 과거 재개12의 2초 초과 구간은 당시 세부계측이 없고 이번 미재현이므로 여전히 확정 불가다.

실제 worker RESULT와 4-origin readiness까지 PASS. GNSS117/IMU118/RGB119/Radar120 각2 callback(119733/119734), Radar60/67점 수신. 이는 기존 수신·origin·front producer 계약의 성공이며, 전체 물리 센서값·주행 안전·FOLLOW 성공을 뜻하지 않는다. raw IMU 가속도와 Radar 첫 프레임 속도에 큰 값이 그대로 기록되어 있다. 이번 진단에서 물리적 의미나 원인은 분석·확정하지 않았으며 정상값으로 정정하지 않았다.

### Actor 소유권과 정리

- 초기 Actor111개. Ego112/lead113은 공식SR Provider pool에 등록; 프로젝트 충돌센서114/115와 GNSS/IMU/RGB/Radar117~120은 프로젝트 소유. friction116은 공식SR 직접 spawn으로 생성됐다.
- friction 생성 반환 UTC13:02:57.374088, frame119706/sim269.076018605s, World343718626765867280. 이것은 **spawn 반환 후 관측 snapshot**이며 엔진 내부 정확한 생성시각으로 주장하지 않는다. 호출파일·함수·클래스·반환ID/type은 실제 계측이다. friction 기본1.0은 고정 XOSC/공식 파서의 코드 근거이며 이번 spawn 로그에 attribute readback이 별도로 있지는 않다.
- 생성 직후 pool `[112,113]`; cleanup직전 UTC13:03:00.298512 typed pool도 MKZ2020 두 대뿐. 공식 manager cleanup START13:03:00.301791→RETURN13:03:01.830075, 이후 runner cleanup도 반환했다. 공식 pinned 코드에서 manager→scenario.terminate→Provider cleanup이 연결된다. **개별 ChangeRoadFriction terminate 시각은 별도 기록하지 않아 NOT_RECORDED**다. inherited terminate는 로그만 남기며 별도 핸들 정리를 하지 않는 코드가 확인된다.
- 프로젝트 stop/destroy·worker EOF 종료 완료, SR 차량정리 완료. 중간 차량2/센서6은 `PENDING_FINAL_READBACK`으로 남기고 최종 vehicle/walker/sensor0과 구분한다. 최종 전체112개 중 신규잔존은 **[116:static.trigger.friction]** 한 개다. 자동삭제0이며 전체신규Actor정리FAIL. 개별116 destroy 요청/반환은 **NOT_RUN**이다.
- 따라서 `world_restoration.ok=true`와 기존 `actor_cleanup_status=FINAL_EMPTY`는 settings/weather/view 및 기존 vehicle/walker/sensor 범주를 가리킨다. 새 `all_new_actor_cleanup.status=FAIL`이 전체 판정을 막았으며 **모든 Actor 복원 PASS가 아니다**.

### 안정화·무가속·복원

ActorPreparation frame119706/sim269.076018605→119732/sim270.376018625, **1.30s** 내 READY. 119712부터 두차량3D≤0.2m/s **연속1.00s**; 기준/제한2초 변경0. 기존 명령경계 fullbrake API반환31회, 실제제어 readback29회 모두 throttle0/brake1; 추가 초기 spawn hook brake는 별도경로이며 이31에 합산하지 않는다. normal_frames29는 루프 표본수이고 정상FOLLOW 프레임수가 아니다.

| 확인 | 실제 결과 |
|---|---|
| 초기지도 / World A~E | Carla/Maps/Town02 / 모두343718626765867280 |
| 공급한 SR·프로젝트Client load/reload | 시도0·전달0; 복원load0 |
| 차량 안정화 / 실제센서준비 | PASS / PASS |
| 프로젝트센서·워커 / SR차량 | 최종정리PASS / 최종정리PASS |
| 모든 신규Actor 잔존0 | FAIL: friction116 하나 |
| settings/weather/view RPC readback | PASS, settings/weather 일치, 위치·각오차0, 동일World |
| 서버 종료 | exit0, 강제종료false, supervisor0, runner1/상위1 |
| 충돌/프로세스·포트 | 이번충돌관측없음, Application관련이벤트0/WER덤프0, 관련프로세스·포트0 |
| Windows | Apply1/Restore1 각각exit0, 두규칙 Active/Persistent 원래Any/DeferToUser, 앱WER키없음 독립readback PASS |

이번 정상 서버종료는 재개06/08 Unreal 충돌 근본원인 해결 증명이 아니다. 미니덤프 부재만으로 무충돌을 판정한 것이 아니라 소유 서버exit0/비강제종료와 로그를 함께 사용했다.

### 이번 변경·검사·보존 및 다음 하나

실행 전 `scenario_runtime.py`/`invoke_m4_scenario_session.ps1`에 새승인·Run/예산 바인딩, `PacedWorld.spawn_actor`의 반환후frame/time·pool목록 및 `cleanup_manager_once`의 typed pool기록/기록실패시정리계속, `scenario_detector_process._trace`의 session_id를 최소추가했다. 공식SR/worker모델/코어/센서/2초/PI/안전/ActorPreparation 수정0. 준비복사본은 새Run 영수증만 생성하며 과거 승인/PID/예산 재사용0.

실행 전 관련 unittest5 PASS(exit0), 추가2개 대역PASS, Python·PowerShell 승인/범위/실패차단 검사PASS. 추가대역 최초 호출에서 PYTHONPATH 누락으로 ModuleNotFoundError가 났고 실행환경만 고친 뒤 통과했다(`check-invocation-error.txt` 보존); UAC/실제실험 재시도가 아니다. 실행후 검증은 저장 원본 간 정합성 assertion만 수행했다. 전체회귀0.

다음 작업 하나는 **프로젝트 `src/autonomy/adapters/scenario_runtime.py`의 `PacedWorld.spawn_actor`와 `cleanup_manager_once` 경계에서 이번 공식 ChangeRoadFriction 호출로 생긴 정확한 핸들의 등록·단일 정리 책임을 추가하고 오프라인 확인**하는 것이다. 공식SR 파일 수정, 무차별 static삭제, 숫자116 하드코딩은 피한다. **이번에는 구현하지 않았으며 후속 지시가 필요하다.** RGB timeout은 재현되지 않은 OPEN항목으로 유지하고 warmup조건비교/timeout변경/추가실행0으로 종료한다.

증거: `results/m4/m4sr-20261013-town02-brake-only-14/`의 worker/parent-stages·worker-stages·requests, lifecycle-stages, sensor원본, result/world-restoration, 같은Run-checks/-server. 파생: `results/analysis/2026-10-12-m4-system-integration/resume-14/actual-assessment.json`, `actual-evidence-sha256.json`(127파일), UAC/원복영수증, 실행전검사/보존대조. V1/과거V2/실패원본·덤프/기존미커밋·공식SR pin 보존. 정상FOLLOW NOT_RUN/M4미완료/재개06·08·12 NOT_PASSED/Unreal원인OPEN. Git commit/push·Notion0.

---

'''
def prepend(relative, text):
    path = ROOT/relative
    old = path.read_bytes()
    assert not old.startswith(title.encode()), relative
    path.write_bytes(text.encode('utf8') + old)
    assert path.read_bytes().endswith(old)

prepend('CHATGPT_HANDOFF_V2.md',summary)
prepend('docs/M4_SYSTEM_INTEGRATION_2026-10-12.md',report)
prepend('STATUS.md',f'''{title}

전체NOT_PASSED(신규Actor정리FAIL). 첫live RGB warmup0/1회 왕복1.385971s로2초내성공·센서준비PASS, 이전timeout원인UNKNOWN. 이번116=static.trigger.friction은 공식ChangeRoadFriction 직접생성/pool미등록/최종잔존 실측확정; 역사적116은소급확정금지. 안정화1.30s/연속1s PASS, 양의throttle0/FOLLOW0. Town02 A~E 동일World343718626765867280/load0, settings/weather/view PASS·전체Actor복원FAIL. 서버1/exit0, 워커EOF/exit0/kill0, Windows Apply/Restore각0·독립원복PASS. 다음은 확인된마찰Actor 핸들소유권·단일정리 보완(새지시필요). 추가실행0, M4미완료/UE원인OPEN/과거FAIL유지. 상세 [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [V2](CHATGPT_HANDOFF_V2.md).

---

''')
prepend('NEXT_ACTIONS.md',f'''## 2026-10-13 — 재개14 이후 다음 하나

새 지시 후 `scenario_runtime.py`의 `PacedWorld.spawn_actor`/`cleanup_manager_once`에서 **공식 ChangeRoadFriction의 확인된 생성 핸들 소유권 등록·단일 정리**를 최소 구현하고 오프라인검사한다. 기존 unknown 차단·최종전체Actor검사 유지, 공식SR수정/전체static삭제/ID116하드코딩 금지. 이번에는 구현·추가actual0.

첫 실제RGB는 warmup0에서도 왕복1.385971s 성공해 timeout미재현/과거원인UNKNOWN. 이번friction116의 등록누락·잔존이 실제확정됐고 전체NOT_PASSED다. 서버exit0/같은World설정복원/Windows원복PASS와 전체ActorFAIL을 구분한다. 정상FOLLOW는 계속NOT_RUN; 다음 actual은 정리보완·별도승인후 검토. [최신 보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

''')
with (ROOT/'docs/DEVELOPMENT_LOG.md').open('ab') as stream:
    stream.write(('\n\n'+summary).encode('utf8'))
print('Prepended V2/report/STATUS/NEXT; appended DEVELOPMENT_LOG; V1 untouched.')

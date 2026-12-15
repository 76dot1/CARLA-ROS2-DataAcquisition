"""Append verified resume16 conclusions; retain every previous document byte."""
import json
from pathlib import Path

ROOT = Path.cwd()
OUT = Path(__file__).parent
a = json.loads((OUT / 'actual-assessment.json').read_text(encoding='utf8'))
assert a['status'] == 'PASS' and a['normal_follow'] == 'NOT_RUN'
RUN = a['run_id']
WORLD = a['world']['boundaries'][0]['world_id']
ACTOR = a['friction']['spawn']['actor_id']

summary = f"""## 2026-10-13 — M4 재개16: 마찰 Actor 단일 정리·전체 World 복원 실제 PASS

**예. 실제 CARLA에서 공식 마찰 Actor를 정확히 한 번 제거했고 전체 신규 Actor 잔존 0, 실제 센서 준비, 동일 World 복원, 서버 정상 종료를 모두 확인했다. 이번 PASS는 BRAKE_ONLY 단일 진단에 한정한다. 정상 FOLLOW는 NOT_RUN이며 M4 전체는 미완료다.**

- 새 Run `{RUN}`, 서버1회/PID19856, 무가속 시나리오1회. Apply1/Restore1 각 exit0, runtime·supervisor·최상위 exit0. 추가 실행/재시도0.
- 공식 `ChangeRoadFriction.update()`(고정 SR atomic_behaviors.py:309)가 반환한 `static.trigger.friction` Actor{ACTOR}, World`{WORLD}`를 이번 세션 소유로 등록했다. 초기111개 및 Provider pool112/113에 미포함임을 확인했다. ID는 이번 실제 반환값이며 재개14/12와 같은 객체라는 뜻이 아니다.
- manager START→RETURN→등록 핸들 destroy START 1회→RETURN true→최종 World readback ABSENT. 초기111개→최종111개, 초기 ID/type 집합 일치, 신규잔존0/초기누락0; 차량·보행자·센서도 각각0. 중간120개/PENDING_FINAL_READBACK은 보존하며 최종111개와 구분한다.
- 두 차량 안정화1.30 simulation초/연속1.00초 PASS. GNSS/IMU/RGB/Radar 각2 callback(frames118145/118146), 4-origin·front readiness PASS, Radar60/67점. 실제 RGB 요청1 왕복1.403661279초<2초, predict1.343494804초. warmup0, worker421 EOF→wait→exit0/kill0. 센서 물리값 전부나 정상 FOLLOW 인지성능 검증은 아니다.
- 양의 throttle0: full brake API31회·실제 제어 readback29회 모두 throttle0/brake1. FOLLOW0. 초기 Town02, A~E World`{WORLD}` 동일, 제공된 프로젝트/SR Client의 load/reload 시도·전달0, 복원load0. settings/weather 일치·view오차0, 서버 종료 전 RPC 확인 PASS.
- 서버 exit0/강제종료false, 관련 프로세스·포트0. 해당 구간 Application Error/WER 기록0, 앱별 새 덤프0으로 이번 충돌 관측 없음. 방화벽2개 ActiveStore/PersistentStore와 WER 독립 원복 확인 PASS.

이번 소스 변경은 새 `m4-resume16`/Run ID/예산 연결(`scenario_runtime.py`, `invoke_m4_scenario_session.ps1`)뿐이다. 재개15 PacedWorld 구현 불변 및 기존25 PASS를 재사용하고 새 Python 승인경계·PowerShell dispatch/parse 검사만 통과했다. 공식SR/XOSC/코어/PI/센서/2초/ActorPreparation 불변. 실제 `result.json`의 외부정리 대기 상태 원문은 그대로 두고 후속 종료영수증을 합친 별도 `actual-assessment.json`으로 제한 PASS를 판정했다.

다음 하나: **새 사용자 승인 후 동일 Town02에서 정지 선행차에 센서 기반 FOLLOW 단일 시험을 검토**한다. 요청상한10km/h(기존 FOLLOW가 추가 제한), 초기gap10±0.5m, 정상접근≥1m, 목표gap3m/최종GT2.5~4.5m, GTgap<2m 안전중단, 센서·GT≤0.2m/s 연속1초, lead준비2초/관측18초, 안전감독 개입은 정상 성공 제외. 이번에는 실행하지 않는다.

재개06·08·12·14 NOT_PASSED 유지. 재개12 RGB timeout 및 재개06·08 Unreal 근본원인 OPEN. V1/과거V2/실행원본·덤프/기존미커밋 보존, commit/push/Notion0. 근거: [M4 보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), `results/analysis/2026-10-12-m4-system-integration/resume-16/actual-assessment.json`, `results/m4/{RUN}/`와 `-checks/`, `-server/`.

---

"""

report = f"""## 2026-10-13 — M4 재개16: 마찰 Actor 단일 정리 및 전체 World 복원 실제 검증

**예. 공식 마찰 Actor 단일 제거, 전체 신규 Actor 잔존0, 센서 준비, 동일 World 복원, 서버 exit0을 실제 CARLA에서 확인했다. 제한된 BRAKE_ONLY 진단 PASS이며 정상 FOLLOW NOT_RUN/M4 전체 미완료를 유지한다.**

### 1. 실제 결과

| 항목 | 판정 | 실제 근거 |
|---|---|---|
| 새 세션/예산 | PASS | `{RUN}`; 서버1회/PID19856, 무가속 시나리오1회, 재시도0 |
| 마찰 Actor 생성 | PASS | Actor{ACTOR}, `static.trigger.friction`, 공식 `ChangeRoadFriction.update()`/atomic_behaviors.py:309; 반환후 frame118118/time268.820544105s |
| 소유권 등록 | PASS | 실제 반환 핸들 등록; session `{RUN}`/World`{WORLD}` 일치, 초기목록 미포함, 생성후·정리직전 Provider pool[112,113] 미포함 |
| 단일 정리 | PASS | manager cleanup START/RETURN 후 friction DESTROY_STARTED 정확히1회, DESTROY_RETURNED=true |
| 전체 Actor 최종확인 | PASS | 최종 readback에서 friction 없음. 초기111→최종111, ID/type 집합 일치. 전체 신규0/초기누락0 |
| 차량·보행자·센서 | PASS | 최종 세 범주 각각0, 프로젝트 소유 센서6개·SR 차량2개 제거. 임의 전체Actor 삭제 없음 |
| 초기 안정화 | PASS | frame118118→118144, 1.300000019s; frame118124부터 연속1.000000015s, 양쪽3D속도≤0.2m/s(안정구간 최대각0.185553074) |
| 실제 센서 준비 | PASS | GNSS117/IMU118/RGB119/Radar120 각2 callback, frames118145/118146, source/time/freshness·4-origin·front readiness 통과. Radar60/67점 |
| 실제 RGB 추론 | PASS | 요청1/frame118146, 부모 왕복1.403661279s<2s, predict1.343494804s, inference계측구간1.359231045s; 저장RGB warmup0 |
| 인지 워커 | PASS | PID421, 협조적 EOF→wait→exit0, forced_kill=false, 오류0 |
| 무가속 경계 | PASS | full brake API31회, 실제제어 readback29회 throttle0/brake1; 양의throttle0, collision/감독veto기록0 |
| World 동일성 | PASS | 초기/최종 `Carla/Maps/Town02`, A/B/C/D/E 모두 `{WORLD}`; 프로젝트/SR Client load/reload 시도0/전달0, 복원load0 |
| 설정·최종 RPC | PASS | 서버 종료 전 실제 readback: settings/weather 동일, view 위치·각도오차0, 최종Actor목록 확인 |
| 서버 정상 종료 | PASS | 서버/runtime/supervisor exit0, 강제종료false, 소유WSL종료 확인 |
| 프로세스·포트 해제 | PASS | 서버 종료 후 별도OS확인: 관련 프로세스0/포트0 |
| 이번 충돌 관측 | PASS | 정상exit0, 지정시간 Application Error/WER/.NET CarlaUE4 이벤트0, 앱별덤프0. 과거 충돌원인 해결 판정 아님 |
| Windows 원복 | PASS | Apply1/Restore1 각각exit0. 방화벽2개 × Active/Persistent 4개 비교일치, WER 앱키 최초부재→종료후부재 |
| 정상 FOLLOW / M4 전체 | NOT_RUN / 미완료 | normal_follow 미실행, ROS2 제어경로 미포함; 주행성능 평가하지 않음 |

### 2. 실제 정리 순서와 잔존 검사

동일 부모PID389에서 기록된 UTC 순서:

1. 13:38:06.520247 spawn 반환, 13:38:06.523556 PROJECT_FRICTION REGISTERED.
2. 13:38:09.469802 manager/provider cleanup START, 13:38:10.879673 RETURN.
3. 13:38:10.882814 friction DESTROY_STARTED(1회), 13:38:10.886621 DESTROY_RETURNED true. 이 단계는 `PENDING_WORLD_READBACK`이며 아직 최종제거 판정이 아니다.
4. 13:38:10.939972의 중간 SR_CLEANUP_READBACK은 Actor120개 및 friction을 보여 PENDING으로 유지했다. 이것을 최종잔존0으로 바꾸지 않았다.
5. SR_RUNNER_CLEANUP RETURN 이후 13:38:11.043128 최종 전체Actor 관측/13:38:11.047173 반환에서111개, 신규0/초기누락0 확인. 추가destroy/tick/sleep 없이 기존 lifecycle 진행으로 확인했다.
6. settings/weather/view 적용·readback 및 단계E 13:38:11.154917 확인 후 서버 종료. 원본 pending 경고와 최종 판정을 구분한다. 중간 캐시/반영 지연의 내부원인을 이번 근거만으로 확정하지 않는다.

`all_new_actor_cleanup.automatic_destroy=false`는 최종 목록검사 함수가 미확인 Actor를 자동삭제하지 않는다는 의미다. 앞선 검증된 핸들의 단일destroy와 모순되지 않는다. spawn기록의 `cleanup_owner=NOT_ASSUMED` 이후 별도 REGISTERED 이벤트로 소유권이 확정된다. 이번 숫자116을 역사적 Actor116과 동일 객체로 취급하지 않는다.

### 3. 실행 연결 및 검증 범위

재개15 25PASS의 마찰 처리 구현은 AST(코드 구문구조) 동일함을 확인했다. 이번 변경은 `src/autonomy/adapters/scenario_runtime.py`의 approval/same-world 분기 및 `scripts/invoke_m4_scenario_session.ps1`에 새 재개16/정확한Run/독립예산을 연결한 것이다. 공식SR 0.9.16 commit `94ff3b8af752bad2b9d464ad5105868906aa34c0`/XOSC/코어/센서/PI/추론2초/ActorPreparation 변경0. 전체회귀 및 추가워밍업0.

Python 승인검사(새정상/준비미완료/이전Run/잘못된안전범위) 및 PowerShell scope/budget/profile·금지5조건/parse 검사 PASS. 실제 명령은 `resume-16/run-once.ps1`이며 Apply→독립readback→상위session→서버정리→Restore→독립readback을 한 번 수행했다. Apply/Session/Restore와 최상위 프로세스 모두exit0. 실행전 승인·Run·시작영수증은 새로 생성했다.

`result.json`의 `RUNTIME_COMPLETED_PENDING_EXTERNAL_CLEANUP`, server/ports 외부확인대기, generic `normal_frames=29`는 원문보존한다. 29개는 BRAKE_ONLY cycle이며 정상주행이 아니다. 후속 supervisor/Windows 영수증과 최종Actor목록을 결합한 별도 `actual-assessment.json`에서 제한actualPASS를 판정했다. 저장원본 대조 스크립트 exit0; 실제추가실행이 아니다.

센서 PASS는 기존 callback·origin·front readiness와 첫RGB응답 범위다. raw IMU 가속도·Radar 속도 등 모든 물리측정 품질 또는 정상 FOLLOW 인지성능을 검증한 것은 아니다. 추론계측은 각 프로세스 monotonic 차이이며 순수GPU시간으로 해석하지 않는다. 재개12timeout/재개06·08Unreal근본원인은 OPEN으로 남긴다.

### 4. 다음 작업 하나 — 별도 승인 후 정지 선행차 FOLLOW 1회

실행계획만 제안하며 이번에는 가속/추가실행0이다. 동일M4Town02/World·정식Windows준비/원복·단일SRtick·기존센서/Baseline을 유지한다. 요청상한10km/h(기존FOLLOW 추가제한), 초기범퍼gap10±0.5m, 정상접근≥1m, 목표gap3m/최종GT허용2.5~4.5m, GTgap<2m 안전중단, 센서·GT≤0.2m/s 연속1초, lead준비2초/관측18초를 제안한다. 안전감독 개입·센서실패·충돌·정리실패는 정상FOLLOW성공으로 세지 않는다. 새 승인에서 실행예산과 정상제어 허용을 명시해야 하며 이번BRAKE_ONLY승인을 재사용하지 않는다.

### 5. 근거와 보존

- 실제 원본: `results/m4/{RUN}/`(lifecycle-stages, result, world-before-full-identity, world-restoration, 센서·워커 원본), `{RUN}-checks/`, `{RUN}-server/`.
- 승인/실행/정리·원복: `results/analysis/2026-10-12-m4-system-integration/resume-16/`의 approval.json, run-once.log, execution-closed.json, applied/restored-readback.json.
- 분석: actual-assessment.json, assessment-check.log, actual-evidence-sha256.json(새실행127파일), preservation-check.json. 재개15오프라인25PASS 및 새승인경계 검사근거 별도보존.
- V1 원문·과거V2/문서·실행원본/덤프·기존미커밋 보존. 과거06/08/12/14 NOT_PASSED 유지. Git commit/push/Notion0, 정상FOLLOW0/M4미완료/속도제어PAUSED/환경B미확장. 단일 진단 종료 후 추가실행 없음.

---

"""

status = f"""## 2026-10-13 — M4 재개16: 무가속 단일 실제 진단 PASS

`{RUN}` 서버1회/exit0. 공식마찰Actor{ACTOR} 반환핸들등록→manager반환→destroy1회/true→최종부재 PASS. 초기/최종111개 ID/type 동일, 신규잔존0/초기누락0. 안정화1.30s/hold1s, GNSS/IMU/RGB/Radar 각2callback·4-origin·front PASS, 첫liveRGB1.403661279s<2s/warmup0, workerEOF/exit0. 양의throttle0/FOLLOW0. Town02 A~E World`{WORLD}` 동일/load0, settings/weather/view/RPC복원PASS. 서버정상종료와 프로세스·포트0 각각PASS. Apply/Restore0, 방화벽Active/Persistent·WER독립원복PASS.

제한된BRAKE_ONLY actualPASS이며 정상FOLLOWNOT_RUN/M4미완료. 과거06/08/12/14 NOT_PASSED, RGBtimeout/Unreal근본원인OPEN 유지. 다음은 새승인후 정지선행차FOLLOW 단일시험 조건제안. 추가실행0/commit·push·Notion0. [V2](CHATGPT_HANDOFF_V2.md), [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

"""
next_action = """## 2026-10-13 — 재개16 이후 다음 하나

**별도 새 승인 후 동일M4Town02 정지 선행차의 센서 기반 FOLLOW 단일시험을 검토한다.** 재개16에서 무가속 준비·마찰단일정리·전체신규Actor0·World/Windows복원·서버exit0을 확인했으나 정상FOLLOW는 NOT_RUN이다. 이번 실행승인/영수증/예산 재사용 금지.

제안조건: 요청10km/h 상한/기존FOLLOW 제한, 초기gap10±0.5m, 정상접근≥1m, 목표3m/최종GT2.5~4.5m, GTgap<2m 중단, 센서·GT≤0.2m/s 연속1초, lead준비2초/관측18초. 기존센서·안정화·단일tick·동일World·마찰소유권 및 최종잔존/서버/Windows원복 gate 유지. 안전감독 개입은 정상성공 제외. 실제가속과 실행예산은 새 사용자 승인에서 명시. 첫liveRGBtimeout 및 UE근본원인은OPEN, 과거실패원본보존. 이번 추가실행0. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [V2](CHATGPT_HANDOFF_V2.md).

---

"""
updates = {'CHATGPT_HANDOFF_V2.md': summary,
           'docs/M4_SYSTEM_INTEGRATION_2026-10-12.md': report,
           'STATUS.md': status, 'NEXT_ACTIONS.md': next_action}
for name, prefix in updates.items():
    path = ROOT / name
    original = (OUT / 'before-files' / name).read_bytes()
    assert path.read_bytes() == original, f'Concurrent document edit: {name}'
    path.write_bytes(prefix.replace('\n', '\r\n').encode('utf8') + original)
log = ROOT / 'docs/DEVELOPMENT_LOG.md'
original = (OUT / 'before-files/docs/DEVELOPMENT_LOG.md').read_bytes()
assert log.read_bytes() == original
entry = '\n\n' + summary.replace('(docs/M4_SYSTEM_INTEGRATION_2026-10-12.md)', '(M4_SYSTEM_INTEGRATION_2026-10-12.md)')
log.write_bytes(original + entry.replace('\n', '\r\n').encode('utf8'))
print('Updated V2/report/STATUS/NEXT at top; appended DEVELOPMENT_LOG; prior bytes retained.')

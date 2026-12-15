## 2026-10-13 — M4 재개13: 첫 RGB timeout·워커 강제 종료·Actor116 오프라인 분석

**첫 RGB 지연 원인 UNKNOWN, 부모의 즉시 워커 kill 경로 CONFIRMED, Actor116의 실제 타입·생성자·정리 책임 UNKNOWN.** 이번은 저장 근거 분석·최소 계측/판정 수정·오프라인 검사만 수행했다. CARLA 서버/Client/RPC/실제 추론/주행/UAC/Windows 설정 변경 0회. 재개12의 제한된 PASS와 전체 NOT_PASSED, 정상 FOLLOW NOT_RUN, M4 미완료, Unreal 충돌 근본 원인 OPEN을 유지한다.

### 1. 최초 RGB timeout: 확인된 경로와 기록 한계

재개12 `worker/cleanup.json`은 `TimeoutError:WORKER_RESPONSE_TIMEOUT`이다. 기존 `_exchange()` 순서상 RGB 전체 write/flush가 반환된 뒤 응답 대기에서 제한을 넘었다. **WRITE_TIMEOUT은 아니지만 IPC 시간이 짧았다는 뜻은 아니다.** 부모가 2초 안에 응답을 확보하지 못했음을 입증하며, 모델 연산 자체가 2초 이상 걸렸다는 측정값은 없다.

`load_backend()`는 가중치 검증, 모델 생성, CUDA 배치/eval, `torch.cuda.synchronize()`, 입력 어댑터 생성 후 READY를 반환한다. 이때 **predict 호출은 0회**다. 따라서 모델 로딩 완료는 확인되지만 첫 실제 추론 준비 완료는 미검증이다. 모델 로딩 미완료라고 표현하지 않는다. 최초 실행의 지연 초기화·전처리·추론·결과 변환/전송 중 어디에 시간이 소요됐는지는 UNKNOWN이다.

| 단계 | 재개12 저장 근거 | 판정/한계 |
|---|---|---|
| 워커 생성 | invocation의 실제 Python/인자, cleanup PID420 | 생성 시각 미기록 |
| 모델 로딩 | stderr 로컬시각 21:09:07, 21:09:09 가중치 메시지 | 단계별 완료시간 미기록; 로그 자체에 시간대 없음 |
| READY | requests.jsonl의 실제 READY·환경·모델 식별값 | UTC/monotonic 미기록; 첫 추론 완료 아님 |
| 첫 RGB callback | 실제 frame118850, sim271.147660930; producer=EGO_INITIALIZING | 아직 추론 요청 아님 |
| 추론 대상 RGB callback | frame118851, sim271.197660930; RGB119, monotonic_ns26741256175 | 실제 저장 관측 |
| 요청 식별·송신 | 첫 detect, warmup0; request ID는 코드상1 | ID1은 코드 재구성값이며 실제 요청 로그에는 없음. 직렬화/송신 시간 미기록 |
| worker 수신·추론 시작/완료·응답 | 21:09:13 모델 미최적화 경고, 성공 RESULT0 | 경고를 GPU 실행 시작·완료 시각으로 취급하지 않음. 수신·연산·응답 단계 시간 UNKNOWN |
| 2초 응답 제한 | 기존 response_timeout_s=2.0; WORKER_RESPONSE_TIMEOUT | 정확한 deadline/kill 시각 미기록 |
| 최초 센서 정리 | COLLISION_STOP:115 STARTED UTC12:09:15.958622, monotonic_ns29040222109 | 위 RGB callback부터 **2.298965934s**; 전체 구간이며 순수 추론시간 아님 |
| 이후 close 재호출 | RESOURCE_CLOSE:ScenarioDetectorProcess UTC12:09:16.035190→.038372; PROJECT_WORKER_CLOSE .122962→.126954 | 이미 closed인 객체의 재호출. 이 구간을 최초 kill 시각으로 해석하지 않음 |

`ScenarioSession.step()`은 `lease.read()`의 실시간 추론 성공 이후에 4-origin readiness gate를 호출한다. frame118851에서 read가 예외를 내므로 최종 gate/readiness는 완료되지 않았다. callback 수신과 센서 준비 성공은 다르다.

### 2. 재개08 대조

| 항목 | 재개08 | 재개12 |
|---|---|---|
| 모델·환경 | RFDETRNano384 FP32 eager, 동일 weights/metadata | READY의 numpy/torch/rfdetr/Python/GPU 문자열까지 동일 |
| 준비 순서 | 워커 준비·저장 RGB warmup 후 시나리오 준비 | 실제 초기 Town02 확인 후 워커 준비, 저장 warmup 없음 |
| warmup | 요청1, 저장 frame5435, 10회 합계 worker3.088666s / 왕복3.111691s | NOT_RUN |
| 첫 live | 요청2, frame55118, worker37.663910ms / 왕복66.812812ms | 코드상 요청1, frame118851, 2초 응답 timeout |
| 정상 종료 | EOF 종료, exit0/forced=false | 부모 kill, exit-9/forced=true |

warmup 10회 **합계**만 있으며 첫 회차 시간은 없다. 성공한 이후37.66ms를 첫 회차에 적용하거나 10회 합계를 첫 회차 지연으로 대체하지 않는다. warmup 생략에 따른 최초 실행 비용은 가능한 가설이나 비교 두 건만으로 인과관계를 확정할 수 없다. 초기 지도/준비 순서도 다르다. **warmup 복구·timeout 연장·FP16/모델 최적화는 이번에 하지 않았다.**

### 3. exit-9: 확인된 부모 종료 정책

기존 `_exchange()`가 timeout을 failure로 고정하고 `close()`를 호출한다. `close()`는 failure가 있고 워커가 살아 있으면 **stdin EOF보다 먼저 process.kill()** 한다. 당시 forced=true/-9와 정확히 일치한다. 취소 메시지/협조적 종료 요청/유예 대기는 이 분기에서 수행되지 않았다. 이후3초 wait는 이미 kill한 프로세스 회수용이다. 워커가 종료 요청을 거부했거나 CUDA가 영구 정지했다는 증거가 아니다.

정상 close는 stdin EOF→최대3초 wait, 종료하지 않으면 kill→최대3초 회수다. 이 정책과 failure 즉시 kill은 그대로 유지했다. live 실패 반환 경로에 새 유예 대기를 넣으면 바깥 emergency_stop 전달까지 늦출 수 있으므로 이번에 협조적 재시도를 추가하지 않았다. 종료 요청 방식·대기 제한·kill 이유·실제 반환코드를 새 로그로 구분한다. **강제 종료는 정상 정리 PASS가 아니다.**

### 4. Actor116: 실제 식별과 공식 코드 문제를 분리

재개12 최초 전체 Actor111개(ID1–111), 최종 전체목록에 새 ID116만 잔존했다. 중간/최종 readback에는 ID만 있고 type/생성 stack/등록 소유권 기록이 없다. vehicle/walker/sensor 최종0이지만 모든 신규 Actor0은 FAIL이다. **116의 실제 타입·생성자·정리 책임은 UNKNOWN**을 유지한다. 다른 run의 동일 숫자는 사용하지 않았다.

공식 SR commit `94ff3b8af752bad2b9d464ad5105868906aa34c0`에서 다음은 CONFIRMED다.

- 이 XOSC에는 EnvironmentAction/RoadCondition이 없다. 그래도 `OpenScenario._create_environment_behavior()`가 `ChangeRoadFriction`을 만들며 `OpenScenarioParser.get_friction_from_env_action()`은 기본값1.0을 반환한다.
- `ChangeRoadFriction.update()`는 `World.spawn_actor(static.trigger.friction, …)`를 직접 호출하고 반환 핸들을 보관하거나 Provider pool에 등록하지 않는다. 액션 자체에 teardown이 없고 부모 `AtomicBehavior.terminate()`는 로그만 남긴다.
- `ScenarioManager.cleanup()`→`scenario.terminate()`→`CarlaDataProvider.cleanup()`에서 Provider는 `_carla_actor_pool`의 Actor만 destroy batch에 넣는다. BasicScenario의 other_actors 정리와 Runner의 Ego 정리도 이 마찰 Actor를 직접 소유하지 않는다.
- 해당 공식 update 메서드를 **CARLA 없는 대역**에서 실행하면 마찰 Actor를 하나 만들지만 pool은 빈 상태다. 코드상 정리 등록 누락은 확인됐다. 하지만 역사적116과의 직접 대응은 **LIKELY 가설**이다.

따라서 이번에는 자동 destroy를 추가하지 않았다. 다음 계측에서 실제 생성 호출부/반환 ID/타입이 일치하면, 공식 파일을 바꾸지 않는 프로젝트 실행 경계에서 **그 호출로 생성된 핸들만 등록해 한 번 정리**하는 후속 변경을 검토한다. 이번에는 미확인 ID116 삭제나 모든 static.* 삭제를 하지 않는다.

### 5. 최소 변경

| 파일·함수 | 변경 |
|---|---|
| `src/autonomy/adapters/scenario_detector_process.py`: `read_request`, `__init__`, `_exchange`, `_read_responses`, `close` | 별도 parent-stages 기록: 생성, 요청 origin/ID/hash, 직렬화/쓰기, 원래2초 deadline, 응답 pipe/queue, 검증, 실패, EOF/wait/kill/회수. failure 즉시 kill 및 정상3초 대기 불변 |
| `scripts/scenario_detector_worker.py`: `main`, `load_backend` | 별도 worker-stages 기록: import/load/READY, 헤더·payload, RGB 변환, predict/기존 CUDA sync, 추론·직렬화·응답. READY에 MODEL_LOADED_FIRST_INFERENCE_NOT_RUN/실제 readiness 미검증 명시 |
| `src/autonomy/adapters/scenario_lifecycle.py`: `LifecycleJournal`, `actor_removal_readback`, `restore_world` | 기존 기록기 재사용, IPC 기록은 flush만/기존 lifecycle fsync 유지. 최종 타입 추가, 같은 World 초기 전체ID와 비교한 `all_new_actor_cleanup` 독립 판정. 미확인 객체 자동삭제0 |
| `src/autonomy/adapters/scenario_runtime.py`: `PacedWorld.spawn_actor`, `execute`, `finalize_result` | 실제 spawn 호출 파일/함수/클래스·반환ID/타입 기록. 신규Actor잔존/증거없음이면 전체 성공 차단. settings/weather/view 복원과 전체Actor 정리를 별도 판정 |
| `tests/test_scenario_resume13.py`, 기존 runtime/resume07 테스트 대역 | 신규10검사, 기존 대역에 전체목록 영수증/type_id 제공. 기존 안전·timeout·정리 기준 완화 없음 |

진단 로그는 stdout 프로토콜/응답 큐에 섞지 않는다. UTC/monotonic/PID/request ID로 연결하며 새 GPU 동기화·tick은 추가하지 않았다. 기록 비용은 실제 timeout/왕복 측정 안에 포함되고 기존 숫자와 동일한 측정 비용이라고 주장하지 않는다. flush-only 로그는 OS 장애 시 마지막 행 보존을 보장하지 않는다. 부모 기록 실패가 kill을 막거나 spawn 기록 실패가 반환 핸들을 유실시키지 않도록 처리하며, 기록 실패는 별도 오류로 남겨 전체 성공을 차단한다.

### 6. 검사와 보존

**최종 관련44 PASS / FAIL0 / ERROR0 / SKIP0, exit0**: 신규10 + 기존 관련34. 실제 Windows Python subprocess/pipe와 비활성 대역을 사용한 오프라인 IPC이며 CARLA/RF-DETR 실제 실행이 아니다. 모델 초기화 실패→READY 미발행, READY와 live 구분, warmup이 live origin/readiness를 만들지 않음, 실제2초 timeout 유지, 실패 즉시 kill과 정상 EOF/3초 fallback, 기록장애 시 자원 정리, 공식 friction spawn의 미등록, unknown 자동삭제0/잔존FAIL, 기존 단일정리·무가속·동일World 보호를 확인했다.

첫 실행42검사는 errors18/exit1이었다(서브테스트 및 teardown 오류 포함). 신규 close 기록의 자식 `pid`가 공통 기록의 부모 `pid`와 충돌한 TypeError가 원인이고, 후속 파일 핸들 정리 오류가 동반됐다. cleanup을 별도 하위 객체에 저장하도록 수정 후42 PASS. 이후 기록 IO 오류가 정리를 막지 않는 보호2검사 추가, 관련44 PASS. 최초 로그 `tests-first.log`와 후속 `tests-final.log`, `tests-final-44.log` 모두 보존한다. 기존 actual 실패를 고친 결과로 소급하지 않는다.

파생 근거는 `results/analysis/2026-10-12-m4-system-integration/resume-13/`의 `saved-evidence-analysis.json`, `analyze_saved.py`, before/보존 대조 및 검사 로그다. 재개12 source manifest와 작업 전 관련4소스 SHA가 모두 일치함을 확인해 당시 종료경로 해석에 사용했다. V1/과거V2/기존보고서 원문·실험/덤프·미커밋 유지, official SR 변경0, commit/push/Notion0.

### 7. 다음 단일 진단의 선행조건

새 사용자 지시 전 실제 실행하지 않는다. 새 Run/승인/정식 환경 준비가 필요하며 M4Town02·동일World·BRAKE_ONLY·단일tick·2초응답·기존 센서/ActorPreparation 기준을 유지한다. 먼저 새 부모/워커 단계 로그의 생성·쓰기 가능 여부와 공식SR pin을 확인하고, warmup은 자동 복구하지 않는다. 다음 무가속 진단은 **원인 분리용 계측**이며 장애 해결을 전제한 성공 시험이 아니다.

첫 live frame의 request/deadline→worker predict/응답→parent 수신과, 실제 friction spawn 호출·반환타입/ID→Provider 정리→최종 전체목록을 같은 run에서 연결한다. 미확인 Actor 자동삭제는 계속 차단한다. timeout/잔존/강제종료는 그대로 FAIL이고 FOLLOW를 열지 않는다. 실제 warmup 효과, 최초 CUDA/전처리/추론/IPC 지연 배분, Actor116의 역사적 정체, 새 계측의 실제 오버헤드 및 Unreal 근본원인은 미확정이다.

---


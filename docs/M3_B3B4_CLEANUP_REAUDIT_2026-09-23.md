# M3-B3B4 cleanup semantics correction / immutable offline re-audit

- 기록 시각: 2026-09-23T02:02:27.397526+09:00
- 원본 run: `m3b3b4-20260923-single-lead-01` (actual 1회는 이전 작업)
- 이번 작업: **actual CARLA/API/actor/model inference/rerun 0회**. commit/push/Notion 0.
- 원본: **M3-B3B4 SINGLE-LEAD DETECTOR SHADOW FAIL** / positive observation YES.
- 별도 재감사: **corrected_cleanup_reaudit = PASS; corrected_infrastructure_verdict = PASS**.
- 새로운 live cleanup verification 경로: **offline verified / actual CARLA NOT_RUN**.
- M2 COMPLETE / Town04 curve smoke 1회 PASS 상태는 변경하지 않음.

## 1. 기존 cleanup의 호출 순서와 정확한 원인

실행 당시 adapter 사본: `results/m3/m3b3b4-cleanup-reaudit-20260923/original-adapter.py.txt`.
SHA256 `0d1b98fbe4e40da0486cde3f511f1b042e4b0a780e88db41f9ff83f4fbcb09dd`는 원본 result.source_hashes와 일치한다.
현재 수정된 파일의 번호와 혼동하지 않도록 아래 번호는 **당시 사본** 기준이다.

1. 205–216: scenario 움직임 정지 및 detector drain; 오류 별도 보존.
2. 217–223: lead collision sensor stop/destroy, false/exception이면 detector_errors에 기록.
3. 224–227: lead.destroy(), false/exception이면 detector_errors에 기록.
4. 228–229: lead handle 비움, base.close()로 ego/다른 sensor cleanup 및 world 복원.
5. 230–235: 같은 client world.get_actor(lead_id)가 None인지로 lead_absent 판정, base.ok에 AND.

실행에서 `cleanup.errors=[]`, `detector_errors=[]`, `carla_cleanup_ok=true`, `lead_absent=false`였고 기존 전체 FAIL의 유일한 check는 cleanup이었다. Actor description/handle 존재를 server-side liveness로 간주한 것이 판정 의미의 문제다.

CARLA 0.9.16 [Episode.cpp GetActorById/GetActors](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/detail/Episode.cpp#L103-L119)는 ID 조회에서 cached actor description을 먼저 사용한다. GetActors는 episode state의 actor IDs를 기준으로 구성한다. [World.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/World.cpp#L98-L109)의 get_actor 반환을 단독 생존 증거로 사용할 수 없다. 모든 get_actors가 즉시 별도 RPC를 수행한다는 주장도 하지 않는다. **close 후 현재 world enumeration + 새 client의 독립 post observation**을 결합한다. `is_alive`로 바꾸지 않았다.

## 2. 최소 보완

- `src/autonomy/m3_cleanup_audit.py`: 순수 데이터 검사. destroy action과 final absence를 분리한다.
- `src/autonomy/adapters/m3_detector_adapter.py`: close 시작에 owned IDs 보존(208), destroy 요청/return 기록(228–237), 기존 base.close(240), get_actors/filter 조회(252–253), scenario_cleanup 저장(255–260).
- `scripts/run_m3_detector_shadow.py`: 별도 SessionObserver post snapshot(81)에서 같은 owned IDs를 재검증(82–85). 최종 cleanup check는 local cleanup과 independent cleanup 모두 PASS여야 한다(130–131).
- `scripts/reaudit_m3_cleanup.py`: CARLA 연결 없는 기존 증거 읽기 전용 재감사, 원본 외부 파일만 exclusive-create. immutable manifest mismatch면 해석 중단.
- `tests/test_m3_cleanup_audit.py`: 30개 신규 사례.
- `tests/test_m3_single_lead.py`: 기존 lifecycle fixture를 실제 정수 ID와 enumeration으로 갱신. 잔존 lead 실패 의도는 그대로 유지.

정리 대상 enum 범위는 vehicle.*, walker.*, sensor.*다. static map actor는 actor0 범위가 아니다. fields는 owned_actor_ids / requested_destroy_ids / destroy_call_results / post_world_actor_ids / owned_actor_ids_remaining / unexpected_actor_ids_remaining / handle_level_diagnostics / action_verdict / absence_verdict / cleanup_verdict다.

**정책**: action PASS + owned absent + unexpected dynamic actor 없음 + independent observation 성공일 때만 cleanup PASS. destroy false여도 최종 absence는 별도로 PASS일 수 있지만 전체 cleanup은 FAIL. observation 없음/실패/잘못된 schema는 UNVERIFIED이며 empty 목록으로 대체하지 않는다. Detector drain/primary 오류를 제거하지 않는다.

Localization/Controller/Route/Behavior/센서 계약·설정/실험 합격 기준/모델/threshold는 변경하지 않았다. 실제 차량 제어 루프인 m3_detector_run도 이번에 변경하지 않았다.

## 3. 역사 evidence의 한계와 해석

원본이 직접 기록한 destroy true IDs: **135, 136, 137, 138, 141, 142**.
Lead **139**, lead collision sensor **140**의 반환 bool은 원본 JSON에 직접 기록되지 않았다.

이 둘은 당시 실행 source hash 일치, 해당 source의 false/exception 기록 분기, 명시적으로 빈 detector_errors/errors 및 lead 초기/소유 sensor metadata를 결합하여 성공 요청으로 **추론**했다. 새 output에 `SOURCE_AND_ERROR_LOG_INFERENCE`, `raw_destroy_return=NOT_RECORDED`를 명시한다. 알 수 없는 다른 source 버전에는 이 추론을 사용하지 않는다. 이 한계를 숨기거나 새 실제 측정값으로 표현하지 않는다.

실제 부재는 추론과 별도로 다음 독립 관측이 입증한다.

- post: **2026-09-23 01:35:25.996453 KST**, snapshot frame23110.
- `vehicle.*=[]`, `walker.*=[]`, `sensor.*=[]`.
- owned **[135,136,137,138,139,140,141,142]**, remaining **[]**, unexpected **[]**.
- Town02 / async / fixed_delta=null / rendered.
- settings/weather/spectator restoration PASS, 원본 pre/post를 다시 비교해 PASS.
- server PID25676, exit0, **01:36:44.275323 KST**. Post 확인은 server 종료 전이다.

`original_overall_verdict=FAIL`, `original_cleanup_check=FAIL`, `original_lead_absent=false`는 보존한다. 새 PASS는 **같은 actual run의 infrastructure에 대한 corrected offline verdict**이며 원본 JSON/보고서의 runtime verdict를 소급 변경하지 않는다.

## 4. 테스트와 재감사

| 범위 | 결과 | 실행 환경 / 로그 |
|---|---:|---|
| 신규 cleanup / 역사 해석 / integrity | 30/30 PASS, exit0 | Windows `cleanup-tests-final.log` |
| B3B4 runner/evaluator, B3B2/B3A, B2*/M3-A 포함 전체 M3 | 483/483 PASS, exit0 | `m3-regression.log` |
| M1/M2 session/recovery/capture | 134/134 PASS, exit0 | `lifecycle-capture.log` |
| Windows 전체 | 881/881 PASS, exit0 | Python3.12.14, `windows-full.log` |
| WSL 전체 | 881/881 PASS, exit0 | Ubuntu22.04.5/Python3.10.12, `wsl-full.log` |
| immutable corrected re-audit | 25/25 checks PASS, exit0 | `corrected-cleanup-reaudit.json`, `reaudit.log` |

모든 로그 위치: `results/m3/m3b3b4-cleanup-reaudit-20260923/`. 테스트 수는 baseline851 + 신규30 = 881이며 실행 수/개별 ok 수를 확인한다. mock/offline 검증을 실제 새 cleanup 경로 실행으로 표현하지 않는다.

요청한 8-case matrix를 모두 포함한다: stale get_actor/enum 없음 PASS; lead 남음 FAIL; ego만 사라짐 FAIL; sensor 남음 FAIL; 모두 없음 PASS; unexpected actor FAIL; destroy실패/absence 분리; observer실패 UNVERIFIED. 추가로 malformed enum, ownership 밖 destroy, duplicate 결과, 검토하지 않은 역사 source, hash 내용변경/파일추가·누락/path escape를 검사한다.

신규26개 1차 PASS 후 integrity4개 추가하여30개 재검증 PASS. 테스트 실패 없음. 보조 읽기 출력 한 번에서 정수 run_files에 len()을 호출한 TypeError가 있었으나 조회식만 정정했으며 프로젝트 테스트 실패/실제 실행 오류가 아니다. 로그 집계 1차식도 기존 disk-full mock의 중간 진단 출력 때문에 ok 1개를 누락했다. 각 test 시작행과 별도 ok행을 함께 확인하여134/881/881 실행·성공 수를 재확인했으며 테스트 재실행이나 판정 변경은 없었다.

## 5. corrected re-audit 결과와 원본 보존

- 원본 run55/55 SHA256 및 byte수 일치, 파일 추가/삭제/overwrite 없음.
- 원본 result, original overall FAIL, old report, original manifest 변경 없음.
- 과거 B2B first16 / diagnostic16 / geometry42 (=74) 해시 불변.
- 기존 unrelated 53개(기존 modified1+untracked52) 해시 불변.
- detector visible/positive **79/79**, candidates **4,795**, inference failure0/superseded0.
- runtime COMPLETED_WINDOW, INITIALIZING1 / READY191 / INVALID0, GTfallback0/stale reuse0, collision0.
- intentional stop PASS: sensor **1.0000000149011612s**, GT **1.0500000156462193s**, final GT speed **0.0003368356370450977m/s**.
- detector drain / sensor drain / raw accounting / evidence PASS.
- raw RGB BGRA22장 **81,100,800bytes** live=inventory=actual. Run55파일 **97,577,178bytes**.
- cleanup action(역사 추론 명시), exact-ID absence, post actor0, restoration, server exit PASS.

**B3B4 infrastructure는 재주행 없이 corrected PASS로 인정할 근거가 충족됐다.** 원본 overall FAIL은 역사 증거로 그대로 남는다.

## 6. Detector 결과의 범위

Actual positive single-lead detection observed = YES. GT frustum상 VISIBLE인 processed79frame에서 positive candidate 관측 및 IoU/confidence 분포 확보. Occlusion/production recall/precision을 입증한 것이 아니다. Collection threshold0.05에서 후보4795개가 생성됐으므로 FP 분석, threshold calibration, 대표성 있는 negative/positive 평가, Radar association/거리·상대속도/Behavior 연결은 미완료다. `production detector accuracy verified`라고 쓰지 않는다.

## 7. Git / 다음 작업

main / HEAD `b86c42c9b29c28dbc118e922e64d64e65321829f`, staged0. commit/push/Notion 없음. 기존 uncommitted B3B4 파일 및 raw/unrelated를 보존한다. 새 변경은 cleanup/audit/tests와 이 보고서·상태/누적기록뿐이다.

다음 작업 하나: **corrected re-audit를 검토하고 B3B4 checkpoint 보존 범위를 결정한다.** Actual 재주행, detector calibration/association 구현을 자동 시작하지 않는다.

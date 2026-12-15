# 2026-11-03 R80 누적 Git 동기화 검토

기존 원격: https://github.com/thk0631/Programming-Project / main. 시작 HEAD·원격 HEAD는 `987261d0b15b31b66ab7511c5124231ab39844e8`로 일치했다. 기존 미커밋35추적+81미추적을 각각 검토했다. 새 기능/시험은 수행하지 않는다. 아래 포함목록은 현재 소스·테스트·설정·문서이며 과거 성공을 현재 코드 전체의 실제 PASS로 소급하지 않는다.

## 게시와 로컬 원문 구분

개인 계정 경로/이메일은 게시용 index 사본에서만 익명화한다. 일반 실행 알고리즘/상수/기한은 바꾸지 않는다. 로컬 원문과 before-documents는 보존하므로 이 파일들은 commit 후에도 의도적인 로컬 차이로 남을 수 있다. `WINDOWS_USER`/`WSL_USER`는 placeholder이며 실행 승인이나 실제 설치경로가 아니다. 기존 source manifest는 실행당시 로컬 원문의 SHA256이므로 익명화한 Git 사본 해시와 혼동하지 않는다. 이전 Git 이력과 V1은 변경하지 않는다. 기존 이력의 개인정보 제거 작업은 이번 범위에 포함하지 않는다.

## 포함 경로 전체

- `AGENTS.md`
- `CHATGPT_HANDOFF_V2.md`
- `NEXT_ACTIONS.md`
- `PROJECT.md`
- `README.md`
- `STATUS.md`
- `config/scenarios/m4_conflict_stop_diagnostic.json`
- `config/scenarios/m4_moving_crossing.json`
- `docs/DECISIONS.md`
- `docs/DEVELOPMENT_LOG.md`
- `docs/GIT_HANDOFF_REVIEW.md`
- `docs/M4_SYSTEM_INTEGRATION_2026-10-12.md`
- `experiments/m3_conflict_tracking/README.md`
- `experiments/m3_conflict_tracking/producer.py`
- `experiments/m3_conflict_tracking/test_producer.py`
- `experiments/m3_crossing_yield/README.md`
- `experiments/m3_crossing_yield/crossing_yield.py`
- `experiments/m3_crossing_yield/offline-demo.json`
- `experiments/m3_crossing_yield/test_crossing_yield.py`
- `scripts/check_m4_scenario_dds.py`
- `scripts/evaluate_m5_results.py`
- `scripts/invoke_m3_pi_preparation.ps1`
- `scripts/invoke_m4_live3_preparation.ps1`
- `scripts/invoke_m4_scenario_dds.ps1`
- `scripts/invoke_m4_scenario_session.ps1`
- `scripts/m3_pi_window.ps1`
- `scripts/m4_dds_entry.ps1`
- `scripts/m4_dds_startup.py`
- `scripts/m4_live3_delivery.py`
- `scripts/m4_phase_c7.py`
- `scripts/m4_phase_dds_suite.py`
- `scripts/m4_phase_replay.py`
- `scripts/m4_phase_test_world.py`
- `scripts/m4_readonly_rpc_probe.py`
- `scripts/m4_rpc_preparation.ps1`
- `scripts/m4_scenario_b.py`
- `scripts/m4_scenario_c.py`
- `scripts/m4_scenario_c_batch.py`
- `scripts/m4_scenario_dds_bootstrap.bash`
- `scripts/observe_m3_pi_preparation.ps1`
- `scripts/run_m4_live3_core.py`
- `scripts/run_m4_scenario.py`
- `scripts/run_m4_scenario_dds_environment.py`
- `src/autonomy/adapters/conflict_observations.py`
- `src/autonomy/adapters/m2_control_adapter.py`
- `src/autonomy/adapters/scenario_actuation.py`
- `src/autonomy/adapters/scenario_backend.py`
- `src/autonomy/adapters/scenario_bridge.py`
- `src/autonomy/adapters/scenario_crossing_scene.py`
- `src/autonomy/adapters/scenario_dds.py`
- `src/autonomy/adapters/scenario_detector_process.py`
- `src/autonomy/adapters/scenario_diagnostic.py`
- `src/autonomy/adapters/scenario_live3_authority.py`
- `src/autonomy/adapters/scenario_live3_process.py`
- `src/autonomy/adapters/scenario_live3_runtime.py`
- `src/autonomy/adapters/scenario_phase.py`
- `src/autonomy/adapters/scenario_phase_dds.py`
- `src/autonomy/adapters/scenario_phase_runtime.py`
- `src/autonomy/adapters/scenario_phase_test_authority.py`
- `src/autonomy/adapters/scenario_ros2_node.py`
- `src/autonomy/adapters/scenario_runtime.py`
- `src/autonomy/adapters/scenario_sensors.py`
- `src/autonomy/adapters/scenario_session.py`
- `src/autonomy/adapters/scenario_termination.py`
- `src/autonomy/crossing_yield.py`
- `src/autonomy/evaluation.py`
- `src/autonomy/m3_conflict_core.py`
- `src/autonomy/m3_follow.py`
- `src/autonomy/ros2_contract.py`
- `src/autonomy/scenario_conflict.py`
- `src/autonomy/scenario_continuity.py`
- `tests/check_m4_c_batch_entry.ps1`
- `tests/check_m4_c_entry.ps1`
- `tests/check_m4_launcher_preflight.ps1`
- `tests/check_m4_live3_delivery.ps1`
- `tests/check_m4_live3_entry.ps1`
- `tests/check_m4_r69_preparation.ps1`
- `tests/check_m4_r70_rpc.ps1`
- `tests/check_m4_r71_window.ps1`
- `tests/check_m4_r73_notification.ps1`
- `tests/check_m4_r73_world_id.ps1`
- `tests/check_m4_r74_context.ps1`
- `tests/check_m4_r74_pipeline.ps1`
- `tests/check_m4_r74_pipeline.py`
- `tests/check_m4_remaining_entry.ps1`
- `tests/test_conflict_feature_support.py`
- `tests/test_m3_conflict_core.py`
- `tests/test_m3_conflict_observations.py`
- `tests/test_m3_pi_preparation.ps1`
- `tests/test_m4_live3_delivery.py`
- `tests/test_m4_live3_delivery_budget.py`
- `tests/test_m4_r70_probe.py`
- `tests/test_m4_uac_notification.py`
- `tests/test_m5_evaluation.py`
- `tests/test_scenario_brake_confirmation.py`
- `tests/test_scenario_c01_actual_driver.py`
- `tests/test_scenario_c_batch.py`
- `tests/test_scenario_conflict_stop.py`
- `tests/test_scenario_consume_commit.py`
- `tests/test_scenario_crossing_recovery.py`
- `tests/test_scenario_dds_c.py`
- `tests/test_scenario_dds_environment.py`
- `tests/test_scenario_functional_live3.py`
- `tests/test_scenario_functional_v2.py`
- `tests/test_scenario_live3_execution.py`
- `tests/test_scenario_live3_runtime.py`
- `tests/test_scenario_moving_crossing.py`
- `tests/test_scenario_phase.py`
- `tests/test_scenario_phase_actual_test.py`
- `tests/test_scenario_phase_brake.py`
- `tests/test_scenario_phase_c7.py`
- `tests/test_scenario_phase_dds.py`
- `tests/test_scenario_phase_end.py`
- `tests/test_scenario_phase_replay.py`
- `tests/test_scenario_remote_follow.py`
- `tests/test_scenario_runtime.py`
- `tests/test_scenario_source_checkpoint.py`
- `tests/test_scenario_startup_graph.py`

## 게시용 개인정보 표기 변경 파일

- `CHATGPT_HANDOFF_V2.md`
- `STATUS.md`
- `docs/DEVELOPMENT_LOG.md`
- `docs/M4_SYSTEM_INTEGRATION_2026-10-12.md`
- `scripts/invoke_m4_scenario_session.ps1`
- `scripts/m4_rpc_preparation.ps1`
- `scripts/m4_scenario_dds_bootstrap.bash`
- `scripts/run_m4_scenario_dds_environment.py`
- `src/autonomy/adapters/scenario_detector_process.py`
- `src/autonomy/adapters/scenario_live3_process.py`
- `tests/check_m4_live3_entry.ps1`
- `tests/check_m4_r74_pipeline.py`
- `tests/test_scenario_dds_environment.py`

## 제외와 재현 의존성

- 최초 git status에 나온116개 중 파일 전체 제외/판단대기0개. 기능·테스트·작은 합성 offline-demo.json 포함. 새 요약을 넣은 README와 기존 Git 인계문서도 포함한다.
- `results/analysis/**`, `results/m4/**` 등 **미추적 실행 산출물 전체**(실행 ZIP, RGB/Radar/관측/제어 raw, 개인경로·PID/승인영수증·복원설정·source snapshot)는 로컬 유지·게시 제외. 기존 Git 추적 경량 자료는 이번에 변경/삭제하지 않는다.
- `results/dependencies/**`, venv/cache/모델가중치/CARLA/Unreal 설치물/빌드물/수업원본/개인설정·자격증명은 기존 .gitignore 유지. 새로 강제 add하지 않는다.
- 실행/저장자료 회귀 검사는 해당 로컬 results와 공식 SR/CARLA/ROS2 설치에 의존할 수 있다. Git clone만으로 모든 actual/저장자료 검사가 재현된다고 주장하지 않는다. 원본을 공개 fixture로 위장하거나 개인정보 포함 raw를 넣지 않는다.
- 정확한 로컬 미추적 제외 파일 목록은 `results/analysis/2026-11-03-r80-github-sync/ignored-files-complete-local.txt`, 코드의 results 참조 위치는 같은 폴더 `local-evidence-dependencies.json`에 기록한다. 이 목록 자체도 사용자 PC 경로·원본이름을 포함할 수 있어 게시하지 않는다.
- `docs/DEVELOPMENT_LOG.md`의 새 EOF 공백 경고는 게시용 사본에서만 제거한다. 원문은 보존한다.

## 검증·판정 범위

Git diff/index whitespace·파일목록·민감패턴·크기·Python AST/JSON/PowerShell 구문 및 내부 모듈 존재를 정적으로 확인한다. 기능 테스트/WSL/UAC/CARLA/DDS 실행0회, 새로운 기능 PASS 생성0. GitHub 도구404 뒤 기존 Git 인증의 ls-remote가 정상 동작했다. 최종 push 결과와 commit/원격HEAD는 로컬 final-result.json과 최종 답변에서 확정한다.

아래는 과거 인계문서 원문이다.

---

# 노트북 인계 — 커밋/push 전 검토 (2026-09-13)

## 게시 완료 후속

사용자16개 승인 후 ca5518f 생성·push exit0. 사전 원격 HEAD f1c04a3 일치 확인. 이전 helper 오류는 허용된 실행 환경에서 해소됐고 설치/설정 변경 없음. 아래는 승인 전 검토 기록이다. 다음은 노트북 기존 변경을 보존하면서 최신 main을 받아 실제 Python/작은 테스트를 확인하는 일이다. 완료 기록 후속 커밋 역시 승인된 파일에만 한정한다.

## 현재 상태와 권한

M0 완료 / 1A PASS / 1B PASS / 1C PASS / M1 직접 경로 추종 미착수.
9/16까지 데스크톱을 사용할 수 없어 노트북에서 이어가기로 결정했다. 이번 작업은 인계 준비만이며 새로운 기능/설치/시뮬레이션을 시작하지 않았다. **stage·commit·push는 실행하지 않았고 사용자 확인 대기**다.

- branch: main
- remote: origin → https://github.com/thk0631/Programming-Project.git
- HEAD: f1c04a3d41a29e921aa58fe8ad0b6f8b8009a835
- 로컬 origin/main도 같은 값. 원격 최신값을 뜻하지는 않는다.
- git ls-remote origin refs/heads/main: exit128, git-remote-https helper 부재. GitHub 현재 HEAD는 미확인이며 push 전에 읽기 확인 필요. 강제 push 금지.
- 시작 시 수정8개/미추적5개, staged 없음. .git 루트 *.lock 발견 없음. 최종 후보 수정10개/신규6개.

## 포함할 변경 목록 (명시적으로 이 16개만 검토)

| 종류 | 파일 | 변경 이유 |
|---|---|---|
| 수정 | .gitignore | 전체1C 프레임 집계 JSON을 로컬 보존·Git 제외 |
| 수정 | AGENTS.md | 이미 요청한 발표용 증거 확보 규칙 |
| 수정 | ARCHITECTURE.md | 진단 검증과 미구현 본체 구분 |
| 수정 | PROJECT.md | M0/1A/1B/1C 결과, 노트북 인계 상태 |
| 수정 | README.md | 오래된1C 미실행 정정, 작은 결과/인계 링크 |
| 수정 | STATUS.md | 최신 완료 상태와 게시 대기, 과거 이력 보존 |
| 수정 | NEXT_ACTIONS.md | 장비 선택 대기에서 커밋/push 검토 대기로 갱신 |
| 수정 | docs/DECISIONS.md | 1C 후 D1 우선 유지 및 발표 기록 결정 |
| 수정 | docs/DEVELOPMENT_LOG.md | 1C/Notion/인계 작업 누적 |
| 수정 | docs/TEST_PLAN.md | 기존 발표용 증거 기록 방침 연결 |
| 신규 | scripts/carla_wsl_probe.py | 이미 실행한1C 진단 코드, 새 M1 기능 아님 |
| 신규 | docs/D1_1C_RESULT.md | 실제 결과·실패·한계·실행 조건 |
| 신규 | docs/D1_1C_SUMMARY.json | 6회 결과/설정/표본 수/원본 SHA256, 전체 샘플 제외 |
| 신규 | docs/PRESENTATION_EVIDENCE_PLAN.md | 단계별 화면/로그/수치 보존 방침 |
| 신규 | docs/HANDOFF_2026-09-13.md | Notion 링크와 이전 인계 판단 기록 |
| 신규 | docs/GIT_HANDOFF_REVIEW.md | 이 검토 문서 |

이 변경은 현재 로컬 HEAD에 들어 있지 않다. 본 세션에서 GitHub로 게시하지 않았다. 외부에서 같은 내용을 게시했는지까지 원격 확인한 것은 아니다. M0 본체 src/tests는 변경하지 않았다.

## 제외하고 로컬에 보존할 것

- docs/D1_1C_EVIDENCE.json: 820,770bytes 전체 프레임 집계, 삭제하지 않고 .gitignore로 제외. 작은 요약만 게시 후보.
- results/1c-20260912: 원본 JSON6개/PNG16개, 총2,435,162bytes. Git 제외 유지, 이번 전송 없음. 원본이 노트북에 필요하면 별도 인계 승인 후 전송·해시 확인.
- CARLA 설치 디렉터리/ZIP/실행파일, WSL 이미지/VHDX/스왑, venv, 대용량 영상·원본 데이터, 수업 원본.
- 토큰/비밀번호/개인키/.env. 검사 결과는 아래 범위 내 결과이며 비밀정보 부재를 절대 보증하지 않는다.

현재 새 원본 자료를 과거 커밋에 넣거나 과거 이력을 다시 쓰지 않았다. 기존1A의 이미 커밋된 작은 JSON 증거는 보존한다.

## 검증

- 6회 원본 JSON SHA256이 기존 집계 기록과 모두 일치한 뒤 요약 생성. 초기 FAIL/EXPECTED_INTERRUPT/PASS 구분 유지.
- python -X utf8 -S scripts/run_tests.py: 25개 PASS,0.228초,exit0. CARLA/ROS2 없이 기존 핵심 테스트 재검증.
- 후보 파일의 대표 토큰/개인키/인용된 비밀번호 할당 패턴을 검사. 내용 노출 없이 파일·행만 보고하도록 검사하며 발견 없음.
- git diff --check 및 제외 규칙 확인. LF/CRLF 경고는 Git 줄바꿈 안내이며 코드 실패와 구분한다.
- 새로운 CARLA/WSL 실행·설치·시스템 설정 변경 없음.

## 승인 후와 노트북 재개

사용자가 목록을 확인한 뒤 커밋/push를 승인하면, 먼저 원격 조회 도구 문제를 해결하고 원격 변경을 확인한다. 후보16개만 명시적으로 stage하고 staged diff/비밀정보/크기를 재확인한 뒤 커밋한다. 게시한 원격 커밋과 로컬 커밋이 일치하는지 확인하기 전에는 인계 완료라고 보고하지 않는다.

노트북에서는 기존 폴더·미커밋 변경을 먼저 확인한다. 확인된 커밋을 받아 필수 문서와 이 문서를 읽고 실제 Python 실행기로 scripts/run_tests.py부터 검증한다. 데스크톱 절대 경로/WSL 주소/가상환경을 그대로 사용하지 않는다. Git은 소스와 문서 인계이며 CARLA/WSL 실행환경 전체 이동이 아니다. M1 구현·추가 설치는 별도 후속 작업이다.

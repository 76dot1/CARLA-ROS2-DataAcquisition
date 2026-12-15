# M2-C5 checkpoint 선별 보존 — 2026-09-21

확인 시작: 2026-09-21 10:08:34 KST. 시작 main/HEAD `8fa8e16386cee97e45bb53fe7e31e215806c4328`, modified11/untracked60/staged0. GitHub main 독립 조회도 동일했다. c9ca5d5는9/14 과거 기준점이다.

## 현재 상태와 검증 경계

**M2-C5 N1 synthetic-noise sensor closed-loop 3/3 PASS across distinct seeds**.

R3 original runtime `FIRST_RUN_PASS` / original auxiliary audit `FAIL` / corrected offline re-audit `PASS`를 보존한다. **new live final capture counter actual CARLA validation = NOT_RUN**. M2 전체 완료는 아직 확정하지 않는다.

9/17 이후 새 commit·실행 결과·코드 변경은 발견되지 않았다. 기존 final-preservation-git의 코드/테스트87개 SHA256이 모두 동일하다. 파일시각 외에도 Git diff, daily progress, 결과/보고서, commit history를 대조했다. 야간 DAILY_PROGRESS_2026-09-17.md와 NOTION_DAILY_UPDATE_PENDING_2026-09-17.md는 개발과 분리하고 제외한다. Notion은 이번 작업에서 수정하지 않는다.

기존 신규15/15, 관련72/72, Windows357/357, WSL357/357 PASS 로그와 corrected re-audit48/48 PASS를 읽었다. 오늘 재실행하지 않았다. 보호목록2,359개 및 R3보호267개(원본run237개 포함)의 해시가 불변이다.

## A — 첫 코드/테스트 checkpoint

Commit: `bcfedb58bdf5084ad43fbb1ba03c2b6daa27a916`

Message: `Fix final capture accounting and session observation metadata`

9개 파일,433삽입/5삭제. 정상 fast-forward push 후 원격 main 일치를 확인했다. 코드 내용은 이번 작업에서 수정하지 않았다.

- `scripts/assess_m2_n1.py`
- `scripts/run_m2_closed_loop.py`
- `scripts/reaudit_m2_final_capture.py`
- `src/autonomy/adapters/m1_adapter.py`
- `src/autonomy/adapters/m1_session_adapter.py`
- `src/autonomy/final_capture.py`
- `tests/test_m1_session.py`
- `tests/test_m2_recovery.py`
- `tests/test_final_capture.py`

관측 snapshot identifier/frame/timestamp 및 완료이미지 장부·final drain 이후 최종byte/count·엄격한 audit·관련tests만 포함한다. Controller/Route/Localization/2D estimator/N1 profile/elapsed stop/주행 합격 기준은 시작 checkpoint 대비 diff0. Snapshot.id를 episode ID라고 부르지 않는다.

## B — 두 번째 문서/경량 증거 checkpoint

Message: `Record M2-C5 N1 three-seed validation`

- `STATUS.md`
- `NEXT_ACTIONS.md`
- `docs/DECISIONS.md`
- `docs/DEVELOPMENT_LOG.md`
- `docs/02_PROGRESS_TIMELINE.md`
- `docs/03_CURRENT_STATUS.md`
- `docs/M2_C5_N1_BLOCKED_2026-09-17.md`
- `docs/M2_C5_N1_BLOCKED_2026-09-17.json`
- `docs/M2_C5_R3_ISOLATED_2026-09-17.md`
- `docs/M2_C5_R3_ISOLATED_2026-09-17.json`
- `docs/M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md`
- `docs/M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.json`
- `docs/M2_C5_CHECKPOINT_2026-09-21.md`
- `docs/evidence/m2-c5-checkpoint-2026-09-21/preservation.json`

기존 C5 차단·R3 최초감사·재감사 보고서/JSON은 원문 그대로 포함한다. STATUS/NEXT와 팀 안내2개에는 새 상태를 앞에 추가하고 과거 원문을 보존한다. decisions/development log의 기존 C5 추가분을 포함한다. preservation.json은 기존 검증로그/원본 SHA256이며 PNG나raw JSONL 내용은 포함하지 않는다. 제외 목록은 아래 C에 남긴다. 정확한 두 번째 commit ID와 push결과는 Git history 및 완료 응답으로 확인한다.

## C — 이번 두 commit에서 제외 / 원본 유지

- `docs/DAILY_PROGRESS_2026-09-15.md`
- `docs/DAILY_PROGRESS_2026-09-14.md`
- `docs/DAILY_PROGRESS_2026-09-16.md`
- `docs/DAILY_PROGRESS_2026-09-17.md`
- `docs/M1_C_2026-09-14_RESULT.md`
- `docs/M1_C_2026-09-14_SUMMARY.json`
- `docs/M1_DEVELOPMENT_RECONSTRUCTION_2026-09-14.md`
- `docs/M1_HISTORY_EVIDENCE_2026-09-14.json`
- `docs/M1_MAP_RESTORE_ANALYSIS.md`
- `docs/M1_N1_APPROVAL_SCOPE.md`
- `docs/M1_N1_EXEC_FORMAT_BLOCKED_2026-09-14.md`
- `docs/M1_N1_EXISTING_SERVER_RESUME_SCOPE.md`
- `docs/M1_N1_INTEROP_BLOCKED_2026-09-14.json`
- `docs/M1_N1_INTEROP_BLOCKED_2026-09-14.md`
- `docs/M1_N1_MODE_PREFLIGHT_BLOCKED_2026-09-14.json`
- `docs/M1_N1_PREPARATION_BLOCKED_2026-09-14.json`
- `docs/M1_N1_PREPARATION_BLOCKED_2026-09-14.md`
- `docs/M1_N1_REOPEN_RESULT_2026-09-14.md`
- `docs/M1_N1_SERVER_ABSENT_2026-09-14.json`
- `docs/M1_N1_SITE_PREFLIGHT_BLOCKED_2026-09-14.json`
- `docs/M1_N1_TIMESTAMP_BLOCKED_2026-09-14.md`
- `docs/M1_PRE_C_FIX_PLAN.md`
- `docs/M1_PRE_C_FIX_RESULT.md`
- `docs/M1_PRE_C_TEST_EVIDENCE.json`
- `docs/M1_RESUME_A_RESULT.md`
- `docs/M1_RESUME_SCOPE.md`
- `docs/M1_TIMESTAMP_FIX_EVIDENCE.json`
- `docs/M1_TIMESTAMP_FIX_PLAN.md`
- `docs/M1_TIMESTAMP_FIX_RESULT.md`
- `docs/M1_TOWN02_API_PREP_EVIDENCE.json`
- `docs/M1_TOWN02_API_PREP_RESULT.md`
- `docs/M1_TOWN02_OPERATION_PLAN.md`
- `docs/M1_TOWN02_PREFLIGHT_PLAN.md`
- `docs/M1_TOWN02_PREFLIGHT_RESULT.md`
- `docs/M1_TOWN02_PREFLIGHT_TEST_EVIDENCE.json`
- `docs/M1_WINDOWS_CALL_PREFLIGHT_2026-09-14.json`
- `docs/M1_WINDOWS_CALL_PREFLIGHT_2026-09-14.md`
- `docs/M1_WINDOWS_SERVER_IDENTITY_2026-09-14.json`
- `docs/M2_C1_EVIDENCE_2026-09-17.json`
- `docs/M2_C1_FIRST_RUN_2026-09-17.md`
- `docs/M2_C1_RECOVERY_EVIDENCE_2026-09-17.json`
- `docs/M2_C1_RETRY01_2026-09-17.md`
- `docs/M2_C1_RETRY02_2026-09-17.md`
- `docs/NOTION_DAILY_UPDATE_PENDING_2026-09-17.md`
- `docs/WSL_ACCESS_DIAGNOSIS_2026-09-14.json`
- `docs/WSL_ACCESS_DIAGNOSIS_2026-09-14.md`
- `docs/WSL_INTEROP_REGISTRATION_DIAGNOSIS_2026-09-14.json`
- `docs/WSL_INTEROP_REGISTRATION_DIAGNOSIS_2026-09-14.md`
- `docs/WSL_POWERSHELL_PATH_DIAGNOSIS_2026-09-14.json`
- `docs/WSL_POWERSHELL_PATH_DIAGNOSIS_2026-09-14.md`
- `scripts/run_m1_windows_session.ps1`
- `tests/test_m1_windows_session.ps1`

전체 results/, PNG, raw JSONL, 환경별 서버기록, 설치물/venv는 Git에 추가하지 않는다.

## R3 판정 이력과 session incident

cycle집계106,663,293bytes + 마지막 frame8100 PNG480,477bytes = final107,143,770bytes. PNG/inventory225/225, budget209,715,200bytes 이내. 최초 auxiliary audit FAIL은 cycle/final 시점 혼동이며 수정하지 않는다. 별도 corrected audit48/48 PASS로 재확인했다.

과거 live final counter는 NOT_RECORDED. 재감사 장부는 불변PNG에서 재구성했으며 새 코드의 실제 검증이 아니다. PID11004 unexpected sync, in-place recovery 불일치, 21:07KST UI hang 후 사용자 수동 종료는 원인미확정 세션 사건으로 별도 보존한다.

R1/R2/R3 seed2042/3042/4042 지표와28개 min/mean/max/population std는 기존 [최종 JSON](M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.json) 및 [보고서](M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md)에 그대로 있다. 통계적 일반화·현실GNSS성능·heading noise강건성·3개 독립server세션으로 주장하지 않는다.

## M2 완료 전 후보 분류 — 제안이며 시험 승인이 아님

| 후보 | 분류 | 현재 M2 목적에 따른 이유 |
|---|---|---|
| sensor dropout/stale | 필수 | 센서 입력을 제어에 쓰는 M2의 핵심 계약. READY 상실 시 stale 재사용 없이 ABORT/제동·cleanup하는 실제 통합 근거가 아직 없다. 최소 대표 결측/지연 범위 확인 필요. |
| Ctrl+C/lifecycle | 필수 | M2의 GNSS/IMU 및 현재 진입점 중단 시 자기 actor 정리·복원·부분로그 보존 확인 필요. M1 중단 PASS를 새 M2 경로에 대신 적용하지 않음. |
| new live final capture counter | 필수 | 새 종료·증거 집계의 실제 callback/final-drain 검증이 NOT_RUN. 별도 성능주행 확대보다 승인된 최소 lifecycle시험과 함께 확인 가능. |
| N1 ±0.5m | 선택 | N0 좌우복구2/2와N1 정상3seed는 이미 검증. 잡음과편차 조합은 강건성 확장이며 현재 제한된M2 목표의 필수로 자동 추가하지 않음. |
| curve route | 불필요(현재 M2 완료 범위) | 제한된거의직선경로가 현재 범위. 곡선은 후속범위이며 곡선 미검증 한계는 유지. |

수업 공식 시험 규정이 아니라 프로젝트 목표와 현재 증거에 따른 제안이다. M2 Completion Gate의 최종 수치·시험 범위는 별도 검토해야 하며 Entry Gate 통과만으로 M2 완료를 선언하지 않는다.

다음 행동1개: **M2 완료 기준 검토 및 추가 검증 필요 여부 결정**.

## 작업 제한과 환경 기록

새 기능·코드 변경0,새 테스트0,WSL기동0,CARLA실행/API0,Notion변경0. 원본삭제/이동/덮어쓰기 없음. GitHub push만 이번 사용자 요청으로 수행한다.

최초 원격조회는 번들Git HTTPS helper 경로 및 sandbox 네트워크 제한으로 실패했고, 기존helper를 명시한 권한허용조회로 성공했다. 설치나 영구Git설정은 변경하지 않았다. 이후 문서 생성용 긴 일회성 명령은 Windows 명령길이 제한(206)으로 시작 전 차단되어, 문서와 경량 JSON을 나누어 작성했다. 프로젝트 테스트나 CARLA 실패가 아니다.

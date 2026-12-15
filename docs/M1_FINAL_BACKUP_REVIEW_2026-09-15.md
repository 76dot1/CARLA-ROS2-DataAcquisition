# M1 완료 기준점 선별 검토 — 2026-09-15

부모 main c237fd07972c2dfad8164032725b3691cfd1d0b3 및 c9ca5d5 보존. 목적은 M1 정의 범위 결과와 실제 사용한 코드의 백업이다. 새 주행·테스트·주행 코드 수정은 없다. commit 메시지: `M1 defined-scope validation complete`. 원격은 commit 직전/후 재조회하고 앞서 있으면 push를 중단한다. force push 금지. 실제 commit hash/push 결과는 Git 이력과 Notion 마감 절에서 확인한다.

## 포함

총 35파일. 소스4/테스트1, 현재 상태·최종 보고·관련 실패/보완 이력, 작은 원본 JSON8/요약1, SVG4/HTML1/자료설명1, 대표 PNG2. 정상3회 원본 작은 사본은 이전 commit에 이미 있다.

- `NEXT_ACTIONS.md`
- `STATUS.md`
- `PROJECT.md`
- `README.md`
- `docs/TEST_PLAN.md`
- `docs/DAILY_PROGRESS_2026-09-15.md`
- `docs/DECISIONS.md`
- `docs/DEVELOPMENT_LOG.md`
- `scripts/run_m1_direct_recovery.py`
- `src/autonomy/adapters/m1_adapter.py`
- `src/autonomy/runner.py`
- `src/autonomy/capture_evidence.py`
- `tests/test_m1_capture_interrupt.py`
- `docs/M1_CTRLC_CAPTURE_FIX_2026-09-15.md`
- `docs/M1_OFFSET_PLUS05_2026-09-15_RESULT.md`
- `docs/M1_OFFSET_MINUS05_PREPARATION_BLOCKED_2026-09-15.md`
- `docs/M1_FINAL_VALIDATION_2026-09-15.md`
- `docs/evidence/m1-final-2026-09-15/carla-minus05-recovery.png`
- `docs/evidence/m1-final-2026-09-15/carla-N1-driving.png`
- `docs/evidence/m1-final-2026-09-15/ctrlc-flow.svg`
- `docs/evidence/m1-final-2026-09-15/final-20260915-offset-plus05-run.json`
- `docs/evidence/m1-final-2026-09-15/final-20260915-offset-plus05-session.json`
- `docs/evidence/m1-final-2026-09-15/index.html`
- `docs/evidence/m1-final-2026-09-15/manual-20260915-ctrlc-01-run.json`
- `docs/evidence/m1-final-2026-09-15/manual-20260915-ctrlc-01-session.json`
- `docs/evidence/m1-final-2026-09-15/manual-20260915-ctrlc-02-run.json`
- `docs/evidence/m1-final-2026-09-15/manual-20260915-ctrlc-02-session.json`
- `docs/evidence/m1-final-2026-09-15/manual-20260915-offset-minus05-01-run.json`
- `docs/evidence/m1-final-2026-09-15/manual-20260915-offset-minus05-01-session.json`
- `docs/evidence/m1-final-2026-09-15/normal-lateral.svg`
- `docs/evidence/m1-final-2026-09-15/normal-speed.svg`
- `docs/evidence/m1-final-2026-09-15/offset-recovery.svg`
- `docs/evidence/m1-final-2026-09-15/README.md`
- `docs/evidence/m1-final-2026-09-15/summary.json`
- `docs/M1_FINAL_BACKUP_REVIEW_2026-09-15.md`

## 제외·보존

전체 PNG/JSONL/시간별 CSV, tmp의 일회 분석 도구/미리보기, CARLA 설치물/WSL/venv, 환경별 서버 영수증, 무관한 과거 진단 및 Windows 실행관리 파일은 add하지 않는다. 로컬 원본 삭제/이동 없음. 대표 PNG2장은 같은 실행의 frame/시각과 연결되는 발표 근거라 명시적으로 선별한다.

## 검토 결과

- 선별 파일(본 검토서 제외) 1555693바이트, 개별1MiB초과0. 정상 PNG2장만 포함.
- 토큰/API key/암호/개인키/인증정보 포함 URL 패턴 검출0, 파일명/JSON 내용 검토. 패턴 검사는 모든 가능한 비밀정보 부재의 수학적 보장이 아니다.
- .gitignore 변경 없음. results/tmp/venv/설치물 제외 규칙 확인. 파일 목록을 명시하여 staging한다.
- Controller/PID/Route/evaluation/metrics/Behavior/config 변경 없음. 현재 source/config는 Ctrl+C02 기록 해시 일치.
- 기존7회 원본 JSON/JSONL 해시 유지, 작은 JSON8개 내용 일치, HTML 참조 파일 모두 존재.
- 기존 신규19/전체85개 오프라인 PASS 기록 및 Ctrl+C02 실제 PASS 확인; 이번 재실행 없음. 정상/편차 보완 전과 중단 보완 후 코드 경계는 최종 보고에 명시.
- Git index 기존 staged 파일0, lock0. 백업 전 원격 main 조회는 c237fd0 일치.

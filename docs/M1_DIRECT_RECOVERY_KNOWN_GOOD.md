# M1 direct recovery known-good 로컬 기준점

2026-09-14. 기준 실행 direct-recovery-20260914-01: 실제20km/h/offset0/capture=false1회 PASS. 최종 N1 아님. 코드/실행 로직 변경 없이 아래 파일을 선별해 로컬 커밋하며 push하지 않는다.

시작 Git: main, HEAD fa7a84e2563e647027b7603a5f437e207397c081. staged 변경/확인 범위 lock 없음. 기존 작성자 설정 사용, 설정 변경 없음.

## 검증

PASS run/result.json의 src/config 해시 전부 현재 파일과 일치. 후보32파일352,924바이트(이 문서/이번 기록 추가 전), 비밀키 헤더·토큰·비밀번호 대입 패턴 후보0개. 이름/확장자/용량/의존성도 검토했다. 패턴 검사만으로 모든 비밀 탐지를 보장하지 않는다.

Windows 번들 Python 기존 오프라인109개 PASS,3.335초,exit0. 실행:
`python -B -X utf8 -c "import sys,unittest; sys.path[:0]=['src','tests']; suite=unittest.defaultTestLoader.loadTestsFromNames(['test_config_adapter','test_m1','test_m1_cli','test_m1_runner','test_m1_session','test_m1_direct_recovery']); result=unittest.TextTestRunner(verbosity=1).run(suite); sys.exit(not result.wasSuccessful())"`
출력의 Session save failed: disk full은 저장 실패 테스트가 만든 대역 오류로 실제 디스크 부족이 아니다. 이번 CARLA/WSL 실행 없음. 실제 주행/WSL17개 검증은 M1_DIRECT_RECOVERY_2026-09-14.md의 이전 실행 증거다.

## 선별 목록

- `src/autonomy/adapters/carla_adapter.py`
- `src/autonomy/adapters/m1_adapter.py`
- `src/autonomy/adapters/m1_session_adapter.py`
- `src/autonomy/controller.py`
- `src/autonomy/evaluation.py`
- `src/autonomy/route.py`
- `src/autonomy/runner.py`
- `config/m1_route.json`
- `scripts/run_m1.py`
- `scripts/run_m1_direct_recovery.py`
- `scripts/run_m1_session.py`
- `scripts/start_m1_town02.ps1`
- `scripts/check_m1_collision.py`
- `scripts/inspect_m1_route.py`
- `tests/test_config_adapter.py`
- `tests/test_m1.py`
- `tests/test_m1_cli.py`
- `tests/test_m1_direct_recovery.py`
- `tests/test_m1_runner.py`
- `tests/test_m1_session.py`
- `tests/test_m1_launcher.ps1`
- `docs/M1_DIRECT_RECOVERY_2026-09-14.md`
- `docs/M1_MINIMUM_PLAN.md`
- `docs/M1_REMAINING_AFTER_DIRECT_RECOVERY.md`
- `STATUS.md`
- `NEXT_ACTIONS.md`
- `docs/DEVELOPMENT_LOG.md`
- `docs/DECISIONS.md`
- `results/m1/collision-diagnostic.json`
- `results/m1/direct-recovery-20260914-01/recovery-result.json`
- `results/m1/direct-recovery-20260914-01/run/result.json`
- `results/m1/dev-20kph-02/result.json`
- `docs/M1_DIRECT_RECOVERY_KNOWN_GOOD.md`

HEAD의 공통 모듈/pyproject/.gitignore는 상속한다. run_m1_session.py는 복구 테스트의 import 의존성으로 포함하며 관리 entry point를 복구에서 호출하지 않는다. 기존 고정 서버 시작 스크립트도 보존한다.

## 제외와 재현 한계

README/PROJECT/TEST_PLAN의 기존 변경, run_m1_windows_session.ps1과 대응 테스트, 과거 N1/WSL/PowerShell/crash 진단 문서는 제외하고 로컬에 남긴다. 누적 상태 문서에는 이 미커밋 자료 링크가 있을 수 있으며 이번 재현은 직접 복구 보고서와 선별 증거를 따른다.

.gitignore는 변경하지 않는다. 기존 규칙은 venv/.venv, 비밀 파일, CARLA 설치물/압축물/실행파일/WSL디스크, results/*를 제외한다. results의 위4개 작은JSON만 명시적 git add -f로 포함하며 이후 tracked이므로 이4파일의 변경은 무시되지 않는다. 이미지/샘플JSONL/manifest/서버PID영수증/나머지 결과는 포함하지 않는다. 비표준 이름의 비밀 파일까지 무시 규칙이 막는다고 가정하지 않고 정확한 목록으로 add한다.

collision-diagnostic.json(2,910바이트)은 현재 runner의 필수 입력이다. 제외하면 새 checkout에서 진단 근거 부재로 차단되므로 원본을 보존한다. 나머지JSON3개는 PASS/전후복원/어제비교 근거다. 기록된 주소/경로/ID는 당시 정보이며 새 환경이나 현재 서버를 보장하지 않는다.

이 기준점은 전체M1/곡선/최종반복 완료나 서버/설치/venv 백업이 아니다. 과거 결과의 HEAD/dirty를 새 커밋으로 고쳐 쓰지 않는다. 새 커밋 해시는 Git 이력과 완료 응답으로 확인한다. 대용량 원본은 현 디스크에만 남는다.

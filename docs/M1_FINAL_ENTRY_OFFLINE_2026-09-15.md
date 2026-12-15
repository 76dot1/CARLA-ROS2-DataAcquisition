# 최종 M1 직접 진입점 보완 — 오프라인 시험 오류로 중지

2026-09-15. 기준 main/HEAD c9ca5d5911b29b2323f18b3c79f614fb42ef0069. 시작 시 modified4개(PROJECT/README/STATUS/TEST_PLAN), untracked43개를 보존했다. 기준점 이후 src/config/scripts/tests의 tracked 변경은 없었다. 확인 범위 Git lock 없음. 이번 commit/push/reset/checkout/설치/시스템 변경 없음.

## 구현 범위

코드 변경은 scripts/run_m1_direct_recovery.py와 tests/test_m1_direct_recovery.py 두 파일이다. Controller/Route/runner/adapter/평가/경로/20km/h 목표/합격 수치는 변경하지 않았다.

- capture true/false, offset 0/±0.5, recovery/normal/offset/manual-interrupt 종류를 명시한다. 잘못된 조합은 지도 조회 전에 거부한다.
- 기존 Town02 준비→현재 runner→저장 결과 확인→증거 검사→사후 복원 확인 구조 유지. PowerShell preflight/NEW-REUSE/Windows 실행ID 관리 추가 없음.
- 정상/편차는 기존 평가 PASS가 필요하다. 수동 중단은 원본 INTERRUPTED와 별도 interrupt_check PASS를 구분하고 실제 run 단계 중단·자동 주입 없음·부분 표본·제동 호출 오류 없음·cleanup·복원 확인을 요구한다. 물리적 정지까지 측정했다고 표현하지 않는다.
- 촬영 시 JSON 목록/실제 PNG 목록 일치, 중복·경로 탈출 차단, PNG 헤더/640×360/IEND, 동일 frame의 시각 연결, 최소 주행 이미지, 종료 용량≤200MiB를 검사한다. 로그 표본 수가 결과와 일치해야 한다.

## 실행한 오프라인 시험

기존 WSL Ubuntu-22.04/사용자 taeho/Python3.10 환경에서 실행했다. WSL 기동은 했지만 CARLA 서버 조회·시작·API 연결은 하지 않았다.

```powershell
wsl.exe -d Ubuntu-22.04 -u taeho --cd '/mnt/c/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex' --exec /home/taeho/.venvs/carla-project/bin/python -B -X utf8 -c "import sys,unittest; sys.path[:0]=['src','tests']; suite=unittest.defaultTestLoader.loadTestsFromNames(['test_m1_direct_recovery','test_m1_session.Town02PreparationTests','test_m1_runner','test_m1_cli','test_m1']); result=unittest.TextTestRunner(verbosity=1).run(suite); sys.exit(not result.wasSuccessful())"
```

結果: Ran 66 tests in 8.210s; FAILED(errors=1); exit1。65개 성공/1개 오류이며 전체 PASS가 아니다. 새 관련 테스트는19개, 기존 Town02 준비9개 및 runner/CLI/제어·평가 관련 시험을 포함한다. 실제 CARLA 대역 시험이며 주행 성능 증거가 아니다.

## 마지막 성공 단계와 실패

- 마지막 성공: known-good 확인, 최소 진입점/테스트 구현 완료, 기존 WSL에서 관련 테스트 시작.
- 실패: tests/test_m1_direct_recovery.py의 test_corrupt_png_and_over_budget, Path.stat 대체 상태에서 check_evidence 호출.
- 직접 오류: TypeError: an integer is required.
- 경로: check_evidence → folder.glob('*.png') → pathlib.is_dir → S_ISDIR(self.stat().st_mode).
- 확정된 직접 원인: 용량 초과를 만들기 위해 Path.stat 전체를 Mock(st_size=201MiB)으로 대체했다. glob도 디렉터리 여부 검사에 stat().st_mode 정수를 필요로 하는데 이 Mock은 정수 st_mode를 제공하지 않는다. 따라서 의도한 용량 초과 ValueError 전에 테스트 대역에서 TypeError가 발생했다.
- 한계: 이 시험의 용량 상한 분기와 이어지는 손상 PNG 검사는 완료되지 않았다. 다른65개 성공으로 이를 검증됐다고 취급하지 않는다. Controller/Route 오류나 실제 디스크 부족의 증거가 아니다.
- 실패 후 코드 수정/테스트 재실행 없음. N1/N2/N3/±0.5/Ctrl+C 모두 NOT_RUN. 새 서버/재시도/추가 주행0.

주요 traceback:

```text
test_m1_direct_recovery.py:171
    with self.assertRaises(ValueError): direct.check_evidence(self.output,self.value,True)
run_m1_direct_recovery.py:35
    or set(names) != {p.name for p in folder.glob('*.png')}):
pathlib.py:1305 in is_dir
    return S_ISDIR(self.stat().st_mode)
TypeError: an integer is required
```

## 다음 최소 작업

테스트에서 실제 stat 결과와 디렉터리 판정을 보존하고 대상 PNG의 st_size만 바꾸는 대역으로 한정하는 보완안을 검토한다. 구현 코드를 즉석에서 수정하지 않았다. 보완 후 관련 오프라인 검증이 전부 통과해야 N1을 시작할 수 있다. known-good은 보존되며 현재 미커밋 진입점은 최종 검증 기준으로 아직 확정되지 않았다.

## 후속 승인 — stat 테스트 대역만 수정, 1/1 → 66/66 PASS

tests/test_m1_direct_recovery.py의 test_corrupt_png_and_over_budget만 보완했다. 원래 Path.stat을 저장하고 실제 stat_result를 얻은 뒤 대상 PNG일 때만 st_size(index6)를201MiB로 바꾼 동일 타입 stat_result를 반환한다. 디렉터리/다른 파일은 실제 반환값 그대로다. st_mode/st_size가 정수로 유지되어 glob의 파일 종류 판정이 정상 동작한다. assertRaisesRegex로 capture budget exceeded를 확인해 다른 ValueError를 성공으로 오인하지 않게 했다. 이어지는 손상 PNG 검사도 단독 시험 내에서 실행됐다.

기존 WSL Python -B -X utf8에서 test_m1_direct_recovery.DirectRecoveryTests.test_corrupt_png_and_over_budget 단독1개: 0.006s, OK, exit0. 통과 후 위와 동일한5개 테스트 대상 모음66개: 7.701s, OK, exit0. 추가 수정/반복 시도 없음. production의 src/config/scripts 파일 SHA256 작업 전후 모두 일치. Controller/Route/runner/adapter/평가/합격 기준/Town02 준비/capture 실제 처리 변경 없음. CARLA 실행/접속/N1/설치/설정/commit/push 없음. 코드 외 상태·다음 작업·개발 이력은 실제 결과로 갱신했다. 이전66개 중1오류 기록은 당시 결과로 보존한다.

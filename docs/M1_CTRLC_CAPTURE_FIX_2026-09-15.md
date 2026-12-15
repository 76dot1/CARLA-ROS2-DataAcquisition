# Ctrl+C 촬영 목록 일관성 및 사후 복원 확인 보완

2026-09-15. 기준 main / c237fd07972c2dfad8164032725b3691cfd1d0b3.
이번 작업은 승인된 두 가지 보완과 오프라인 회귀 시험만 수행했다. 실제 CARLA 실행·접속·주행·서버 조작·설치·시스템 설정 변경·commit/push 없음.

## 실제 실패 증거는 그대로 보존

`results/m1/manual-20260915-ctrlc-01/recovery-result.json`은 outer FAIL,
run_status INTERRUPTED, interrupt_check PASS, drive_attempts 1이다.
run/result.json의 cleanup은 차량147/센서148·149 삭제·부재, 설정·날씨·시점 복원,
Town02 유지 및 collision 0을 확인했다. 제동 호출 오류는 없지만 물리적 정지는 미측정이다.
부분 로그161개, 정상 PNG90장과 images 목록89개의 불일치가 관찰되었다.
목록 미등록 파일은 02326678.png 하나이며, 이전 읽기 분석에서 PNG 구조·CRC·압축 데이터가 정상이었다.
당시 outer는 capture_and_log_evidence에서 실패하여 독립적인 after/restoration 조회에 도달하지 않았다.

사용자 관찰: 주행 중 Ctrl+V로 실행 명령 문자열을 한 번 붙여넣은 뒤 Ctrl+C를 한 번 눌렀다.
별도 명령 실행·파일 손상·CARLA 영향의 근거는 확인되지 않았다. Ctrl+V를 원인으로 확정하지 않는다.
파일 저장 후 결과 목록 반영 전 중단 가능성이 코드에서 확인되지만, 실제 중단된 정확한 명령 위치는 기록되지 않았다.
기존 결과와 실패 상태를 수정하거나 파일90장을89장으로 줄이지 않았다.

## 승인 범위 내 변경

| 파일 | 변경 |
|---|---|
| src/autonomy/capture_evidence.py (신규) | 한 이미지 처리 동안 SIGINT(Ctrl+C 신호)를 보류하고 처리 후 KeyboardInterrupt 전달. 공통 PNG 완전성 검사 |
| src/autonomy/adapters/m1_adapter.py | save_images가 runner 소유 inventory에 완료 파일을 즉시 등록. 일괄 반환 제거, 중복 frame 덮어쓰기 차단 |
| src/autonomy/runner.py | save_images 호출 두 곳에서 meta['images']를 전달. 주행·제어·평가·cleanup 로직 불변 |
| scripts/run_m1_direct_recovery.py | PNG 공통 검사 사용, evidence와 restoration 결과·오류를 독립 보존 |
| tests/test_m1_capture_interrupt.py (신규) | 신규19개 오프라인 회귀 시험 |

### 파일과 목록 사이의 중단 처리

기존 구조는 PNG 저장 → save_images 내부 임시 목록 → 함수 반환 → runner 목록 확장이었다.
반환 전에 Ctrl+C가 발생하면 이미 저장된 이미지 메타데이터가 runner에 전달되지 않았다.

현재 구조는 한 이미지마다 Ctrl+C 신호를 잠시 보류 → PNG 저장 → 완전성 확인 →
runner가 직접 소유한 목록에 frame/시각/파일명 추가 → 기존 신호 처리기 복원 → 보류된 Ctrl+C 전달이다.
신호를 없애거나 다음 이미지까지 계속 촬영하지 않는다. 직접 KeyboardInterrupt를 발생시키는 저장 대역도
finally에서 완전한 파일은 등록하고 예외를 다시 전달한다. 손상·미완료 파일은 등록하지 않으며,
원본 파일을 삭제하지 않고 오류로 남긴다.

공통 검사는 기존 640×360/PNG 서명/IHDR/IEND 검사를 유지하고 CRC·압축 데이터·8bit RGB/RGBA
픽셀 데이터 길이/필터 검사를 추가한다. 실제 파일 목록 일치·중복·frame/시각·200MiB 검사도 유지한다.
정상 주행의 속도·횡오차·종점 등 성능 threshold는 변경하지 않았다.

범위 한계: 주 실행 스레드에서 사용하는 한 이미지 단위 처리다. 저장이 끝날 때까지 Ctrl+C 전달이 지연된다.
프로세스 강제 종료·전원 중단·무기한 저장 정지를 해결하거나 물리적 안전을 보장하지 않는다.

### evidence 실패와 restoration 분리

run_result 검증을 통과하면 evidence 검사 성공/실패를 기록하고, 실패해도 기존 읽기 전용
observer.snapshot(host) 및 compare_snapshots를 수행한다. evidence FAIL은 errors에 남는다.
restoration 비교 실패나 조회 timeout도 별도 restoration FAIL과 오류로 보존한다.
evidence FAIL + restoration PASS인 경우에도 outer는 FAIL이다. 원래 주행 결과의 INTERRUPTED는 유지한다.
이번 최소 범위는 evidence 단계 실패에 대한 분리이며, 그 이전 준비/주행 결과 실패 흐름은 바꾸지 않았다.

## 오프라인 시험 결과

실행 환경: 기존 Ubuntu-22.04 / taeho / /home/taeho/.venvs/carla-project/bin/python,
Python3.10.12. -B -X utf8, sys.path에 src/tests 지정, unittest 사용.
기본 제한 권한의 최초 WSL 접근은 Wsl/Service/E_ACCESSDENIED(exit1)로 Python 시험 시작 전에 차단됐다.
설정 변경 없이 허용된 실행 권한으로 동일 신규 시험을 실행했다. 서비스 capacity 차단이나 테스트 실패는 없었다.

| 실행 | 범위 | 결과 |
|---|---|---|
| 신규 단독 모듈 | test_m1_capture_interrupt | 19/19 PASS, 0.385s, exit0 |
| 전체 관련 회귀 | 신규19 + 기존66 | 85/85 PASS, 10.049s, exit0 |

전체 모듈: test_m1_capture_interrupt, test_m1_direct_recovery,
test_m1_session.Town02PreparationTests, test_m1_runner, test_m1_cli, test_m1.

신규 검증: 정상 촬영 완전 일치, 저장 직후 SIGINT, 저장 완료 후 직접 KeyboardInterrupt,
PNG 검증 중/목록 append 중 SIGINT, 미완료 파일과 중단, 압축 payload 손상,
저장 파일 없음, 이전 완료 파일 유지, 중복 frame 덮어쓰기 거부,
실제 추가 파일·실제 누락·목록 중복·손상 PNG·손상 로그의 evidence FAIL 뒤 restoration PASS,
evidence FAIL와 restoration 불일치/timeout 동시 보존, 정상 manual-interrupt 별도 PASS,
runner 통합 대역에서 부분 로그·완료 inventory·INTERRUPTED·제동·cleanup·결과 저장 보존.
신호 시험은 오프라인 테스트 프로세스에서만 signal.raise_signal(SIGINT)를 사용하며 CARLA에 접속하지 않았다.
기존19개 직접 진입점 및 정상/양방향 offset/Town02 준비/runner/CLI/평가 시험도 모두 통과했다.

Git diff 확인: Controller/PID, Route, Behavior, 평가/metrics, config 경로·20km/h·합격 기준,
기존 테스트 파일 변경 없음. git diff --check exit0. 기존 미커밋·untracked 자료 보존.

## 현재 판정과 다음 작업

새 코드는 오프라인 검증 완료이며 실제 Ctrl+C 재시험 NOT_RUN이다.
기존 정상3/3 및 양방향 편차의 기존 결과를 새 코드의 실제 검증으로 소급하지 않는다.
manual-20260915-ctrlc-01은 핵심 중단/cleanup PASS, 전체 FAIL로 보존한다.
Ctrl+C 전체1/1 PASS 또는 M1 전체 완료로 변경하지 않는다.
다음은 이 변경을 검토한 후 별도로 승인된 수동 Ctrl+C 실제 재시험 명령·절차를 준비하는 것이다.


## 후속 실제 검증 — 2026-09-15

위 NOT_RUN은 보완 직후 상태다. 사용자 수동 manual-20260915-ctrlc-02에서 실제 outer PASS/INTERRUPTED/interrupt_check PASS를 확인했다. 유효샘플141/정상PNG80/목록80, evidence·cleanup·독립restoration PASS, errors[], 충돌0. 기존FAIL을 소급 수정하지 않았다. 상세 [최종 보고](M1_FINAL_VALIDATION_2026-09-15.md).

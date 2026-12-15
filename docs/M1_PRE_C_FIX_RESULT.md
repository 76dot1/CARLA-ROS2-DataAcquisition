# M1 C 전 소프트웨어 보강 결과 — 2026-09-14

**승인된 최소 수정과 CARLA 없는 회귀 시험 완료. 최종63개 PASS,0.775초,exit0. 실제 CARLA 검증은 미실행이다.** 기존34개를 유지하고29개 시험 함수를 추가했다(경계값은 subTest로 여러 사례 확인). [실제 최종 출력과 단계 기록](M1_PRE_C_TEST_EVIDENCE.json).

## 실제 변경

| 파일 | 결과 |
|---|---|
| src/autonomy/runner.py | 진단 사전 검사, 준비 환경/구독 확인, 충돌 목록 누적, 정리 후 최종 판정, 오류 단계별 기록, 임시 파일을 통한 최종 JSON 저장 및 저장 실패 FAIL |
| src/autonomy/adapters/m1_adapter.py | timeout 설정·sensor stop 실패에도 자기 객체 정리 시도, 날씨/시점/설정 복원 각각 시도, 종료 중 쌓인 충돌 큐 반환 및 조회 확인 |
| scripts/run_m1.py | main(argv) 입력 시험 지원, 설정 오류 exit2, 실행/출력 직렬화 오류 exit1. 기존 속도/편차/중단 허용 범위 유지 |
| tests/test_m1_runner.py | 실제 runner.run 흐름을 대역 Adapter/평가 응답으로 시험; Adapter.close도 대역 world/sensor로 별도 확인 |
| tests/test_m1_cli.py | run 대역을 통해 입력 거부·경계값 전달·종료 코드 확인 |

Controller, route, evaluation, config, 기존 테스트와 실제 결과 원본은 변경하지 않았다. 이전 감사의269개 파일 해시 중 변경은 위 소스3개뿐이고266개는 일치했다. 신규 테스트는 이 비교 목록 밖이다. HEAD fa7a84e 유지, stage/commit/push 없음.

## 문제→수정→재검증

수정 전에 먼저13개 회귀 시험을 추가했다. 전체47개 중 실패5개·오류2개,exit1이었다. 마지막 조회 충돌/close에서 반환된 충돌/중단 중 충돌/진단 무효/준비 구독 불량 사례는 잘못된 성공 상태를 보여줬다. timeout 설정 예외 및 복합 정리 오류는 기존 예외 처리가 빠진 것을 재현했다. 이는 CARLA 충돌 실험이 아니라 제어된 대역 응답에 의한 재현이다.

소스 보강 후 동일47개 PASS. CLI·저장·진단 변형·정리 시험을 더해62개 PASS, 로그 쓰기 도중 실패 보존 시험까지63개 PASS로 마감했다. 모든 실행은 기존 scripts/run_tests.py, Windows 번들 Python3.12.14의 -B -X utf8 -S 옵션을 사용했다. 하위 CLI 시험도 실제 CARLA를 실행하지 않는다.

핵심 사례: 마지막 센서 조회에서만 이벤트를 반환하면 예전에는 PASS였으나 현재 FAIL과 이벤트가 최종 JSON에 남는다. 센서 중지 도중 들어온 큐 이벤트도 close가 반환하며 runner가 판정에 반영한다. 제동/정리 오류가 겹쳐도 처음 주행 오류를 덮어쓰지 않는다.

## 계획 대비 확인 범위

| 계획 | 확인 시험/결과 |
|---|---|
| R01 정상 | test_normal_flow: 실제 runner 흐름·최종 JSON·정리 확인 |
| R02/R03 지연 이벤트 | test_late_final_event_rejects_pass / test_close_event_rejects_pass, Adapter의 test_events_queued_during_stop_are_returned |
| R04 조회 오류 | test_final_query_error_still_closes / test_query_incomplete_at_close |
| R05~R07 제동/정리/복합 오류 | test_multiple_errors_preserved / test_close_false: 각 오류 메시지와 저장 확인 |
| R08 진단 무효 | test_invalid_proof_never_connects / test_proof_failure_variants: 누락/JSON/필드/이벤트/환경 부적합 시 connect 호출0 |
| R09 준비 불일치 | test_prepare_mismatch_never_controls / test_environment_version_mismatch: 주행 명령0, 정리1회 |
| R10/R11 중단 | 계획/사용자/중단+충돌 시험 및 표본 수가 계획과 같아도 수동 중단을 예외 주입으로 오분류하지 않는 시험 |
| R12 저장 | manifest/samples open/result 임시 쓰기/직렬화/교체 실패, samples 쓰기 중 부분 기록 실패에서 FAIL·정리·부분 증거 확인 |
| R13 기존 폴더 | 기존 출력 경로 거부, connect0, 원래 바이트 보존 |
| R14 정리 시작 오류 | timeout 설정 실패에도 destroy 시도, 날씨 복원 실패에도 시점/설정 복원 시도 |
| CLI | 필수값·형식·유한값·경계값·설정 누락/오류·PASS/중단/FAIL 종료 코드 및 출력 직렬화 실패 |

평가 함수는 runner 흐름 시험에서 고정 응답으로 대체한다. 따라서 이 시험의 PASS는 주행 성능이 아니다. 실제 수치 기준은 변경 없이 기존 evaluation 시험으로 유지한다. 새 테스트 개수 자체보다 위 실패 분기가 검증된 것이 중요하다.

## 작은 구현상 정리

계획된 예외 주입은 명시적 injected_interrupt 표시로 구분했다. 이전의 표본 수 일치 조건만 쓰면 같은 표본 수에서 사용자가 중단한 경우도 EXPECTED_INTERRUPT가 될 수 있어, 관련 회귀 시험을 추가했다.

준비 순서를 try 안으로 옮기면서 실제 cruise override 기록은 manifest 저장 전에 위치하게 되었다. 별도 기능을 추가한 것은 아니지만 계획에서 뒤로 미뤘던 실제 인자 기록 문제가 이 재배치로 함께 해소되었다. scripts/tests 해시 확대는 아직 하지 않았다. 후속 실측에는 현재 변경3개와 신규 시험2개 해시를 별도 기록하고 최종 묶음 전에 추적 범위를 보강해야 한다.

## 실제 검증으로 남은 항목

- 기존 충돌 진단 JSON은 읽기 전용으로 새 구조/환경 검사를 통과했고 SHA-256은 그대로다. 검사는 CARLA를 import하지 않았으며 서버에 연결하지 않았다. 이 PASS는 과거 접촉 증거의 형식/내용 확인이다.
- 센서 생성/listen/callback 경로는 수정하지 않았지만 close 생명주기는 보강했다. 실제 종료 중 콜백 전달·설정 복원은 대역 시험으로 보증하지 않는다. 후속 C에서 확인할 대상이다. 필요 시 별도 실제 진단 범위를 정해야 하며 이번에 과거 진단을 새 코드 검증으로 갱신하지 않았다.
- 강제 프로세스 종료, 반복 Ctrl+C, 디스크 전체 쓰기 불가 상황에서 완전한 정리/파일 보존을 보증하지 않는다. 저장 실패 시 stderr와 이미 남은 파일을 사용하며 성공으로 보고하지 않는다. 임시 파일은 result.json 완료 증거가 아니다.
- Windows Python 단위 시험이며 WSL Python과 실제 서버의 검증은 아니다. B 환경/공간·지도 복원 방침 확인과 C 개발 실측은 아직 수행하지 않았다.

M0/1A/1B/1C 및 기존 M1 개발 결과는 보존했다. 새 M1 주행 성적을 만들지 않았고, ROS2/ScenarioRunner·설치·시스템 설정·commit/push 작업은 없었다.

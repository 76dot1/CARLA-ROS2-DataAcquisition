# Town02 명시적 API 준비: 구현·오프라인 검증

2026-09-14. 사용자 승인 범위는 최소 구현과 오프라인 회귀 시험이다. 실제 서버 조회/조작, CARLA 접속, 지도 로드, N1, 설치, 시스템 설정 변경, commit/push는 하지 않았다.

## 변경과 이유

- src/autonomy/adapters/m1_session_adapter.py: snapshot에 prepare_town02=False 옵션 추가. 기본값과 주행 후 관찰은 읽기 전용이다. 준비 옵션에서 버전 확인 → 현재 지도 확인 → 다른 지도이면 기존 차량/보행자/센서 부재 확인 → client.load_world('Town02') 최대1회 → 반환된 새 world의 지도 확인 순서다. 이미 Town02이면 로드하지 않는다.
- scripts/run_m1_session.py: 주행 전 snapshot에만 prepare_town02=True 전달. N1 runner 호출과 주행 후 snapshot은 유지한다.
- tests/test_m1_session.py: 요청 네 조건과 추가 차단 조건을 검증하는9개 시험 및 준비/후속 호출 옵션 검증 추가.

1A에도 전체 경로 시작 인수 이후 Town10HD_Opt였고 API 로드로 Town02를 확인한 기록이 있다. 이번 PID27484도 같은 실제 지도 불일치로 주행 전에 중지했다. 따라서 시작 인수를 신뢰하는 대신 세션 준비에서 실제 지도를 확정한다. 과거 FAIL 결과를 변경하지 않는다.

## 동작 경계

지도 확정 뒤에만 새 world에서 actors/settings/weather/spectator/view를 읽고 session-before.json을 저장한다. 로드 예외/timeout, 새 지도 조회 실패 또는 Town02 불일치 시 주행 함수 호출0, 차량/센서 생성0, 기준 상태 파일 없음, 실패 결과와 단계별 이벤트는 저장한다. 기존 API 호출당 최대30초/관찰 전체60초 제한을 유지한다. 자동 재시도/지도 복귀/추가 tick은 없다. 종료 시 원래 Town10으로 돌아가지 않으며 주행 후 읽기 관찰도 load_world를 호출하지 않는다.

## 검증 결과

- 관련 세션 테스트56개 PASS(2.319초).
- Windows 전체119개 PASS(3.422초, exit0).
- 기존 WSL Python3.10.12 전체119개 PASS(13.050초, exit0).
- Windows 관리120개 및 기존 시작 스크립트23개 오프라인 검사 PASS.
- 이미 Town02이면 reload0; Town10이면 load_world('Town02')1; timeout/일반예외/잘못된 반환 지도/지도조회 실패면 N1 차단; 새 지도 확인이 모든 기준 상태 읽기보다 먼저임을 호출 순서로 검증.
- 기존 actor가 있거나 버전이 다르면 지도 로드도 차단. 기본 snapshot은 다른 지도에서도 로드하지 않음을 검증.
- 코드40파일 중 위3파일만 변경, 나머지37개 동일. Controller/Route/runner/평가/서버 시작/Windows 관리 스크립트 유지.

시험 출력의 'Session save failed: disk full'과 가상 PID123 메시지는 기존 모의 시험의 의도된 출력이다. 실제 서버 오류나 시작이 아니다.

## 다음 기준

새 해시 기준은 M1_TOWN02_API_PREP_EVIDENCE.json의 new_baseline_sha256이다. 이전 M1_WINDOWS_CALL_PREFLIGHT 기준을 사용하면 승인된3파일 변경 때문에 준비가 차단되므로, 후속 준비 확인은 새 기준을 사용해야 한다. 기존 근거 파일은 덮어쓰지 않는다.

실제 load_world 안정성 및 N1은 미검증이다. 다음 실제 실행은 별도 승인 후 기존 서버 신원/공간/새 코드 기준을 확인하고, Town02 준비와 정상1회를 수행하는 범위로 정한다.

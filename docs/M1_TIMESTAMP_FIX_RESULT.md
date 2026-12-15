# 서버 생성 시각 수정 결과 — 2026-09-14

승인된 scripts/run_m1_session.py와 tests/test_m1_session.py만 구현 변경. 문서/증거 갱신 외의 기존36개 코드/설정/시험 파일은 해시 동일. Controller·경로·평가·시작PS·서버 영수증 불변. 서버 조회/조작·CARLA 접속·N1 재시도·설치·설정 변경·commit/push 없음.

## 수정과 이유

parse_server_created_at는 정해진 시각 형식과 명시적 시간대만 허용한다. UTC 초 단위 datetime과 오른쪽0으로 채운7자리 소수부 정수로 비교한다. 따라서 실제 Windows .5380494를 손실 없이 처리하고 마지막 자리만 다른 생성 시각도 구분한다. float/반올림/소수초 자르기 및 시간 오차 허용으로 검사를 약화하지 않았다. PID/실행경로/포트소유 검사 유지.

영수증 시각은 Windows 조회 전에 검증하고 현재 조회 시각도 별도로 검증한다. 오류 메시지의 receipt.CreatedAt/current.CreatedAt로 잘못된 쪽을 구분한다. 기존 영수증을 재작성하거나 Windows 시각 출력 형식을 변경하지 않았다.

## 실제 검증

1. 기존 WSL 가상환경 Python3.10.12에서 순수 datetime.fromisoformat에 실제7자리 문자열 입력: 수정 전과 같은 ValueError 재현, exit1. CARLA 호출 없음.
2. 수정 후 같은 WSL Python으로 scripts/run_tests.py 전체: **105개 OK(기존92+신규13),12.202초,exit0**.
3. Windows 번들 Python으로 -B -X utf8 -S scripts/run_tests.py 전체: **105개 OK,2.959초,exit0**.

신규13개는 실제7자리/Z/UTC,1~7자리,시간대 및 날짜경계,100ns·1마이크로초·1초 차이,6/7자리 정밀도,잘못된 형식/달력/offset, BOM 영수증 보존,PID재사용·경로·포트 불일치,잘못된 영수증/현재시각 분리,Windows 실패/깨진JSON,시각 실패 시 접속/runner0을 검증한다. 기존 세션 정상 대역 흐름도 전체시험에서 유지됐다. 계획 T01~T12를13개 신규 메서드와 기존 세션시험으로 확인했다.

서버 식별 subprocess는 Mock으로 대체했다. 출력의 disk full은 기존 저장 실패 주입 시험이며 실제 디스크 부족이 아니다. 원본 시각 상수를 테스트에 포함해 Git 제외 results나 실제PID 생존에 의존하지 않는다.

## 남는 범위

이번 오류의 순수 처리와 서버 식별 계약은 실제 Python3.10에서 검증됐다. 라이브 PowerShell/서버 조회·CARLA 지도/주행/복원은 실행하지 않았다. PID22860의 현재 상태도 조회하지 않았다. N1 재개 시 기존 서버 처리/재사용 범위를 먼저 명시해야 하며 새 서버 자동 시작은 없다. 이전 실패 원본은 그대로 보존했다.

새 코드 기준은 M1_TIMESTAMP_FIX_EVIDENCE.json의 new_baseline_sha256에 기록했다. 이전 준비 증거JSON은 덮어쓰지 않았으므로 그 기준과 이번 승인2파일의 차이는 정상이다. 다음 준비에서는 새 기준을 사용한다.

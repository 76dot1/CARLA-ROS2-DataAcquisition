# N1 서버 시작 후 시각 해석 오류로 준비 차단 — 2026-09-14

**서버 시작1회 / 세션 명령1회(exit1) / CARLA API 접속0회 / 차량 생성·주행0회. N1 NOT_RUN.** 사용자 조건대로 실패 후 추가 시도·코드 수정·재시작 없이 중지했다.

## 확인된 진행

기존 CARLA/포트 점유0, 기존33+준비5파일 해시 동일, Python3.10.12/carla 패키지0.9.16/주소172.29.80.1 및 공간 기준 통과. 검증된 기존 Python 경로로 진행했다.

start_m1_town02.ps1 Start1회로 PID22860을21:02:07 KST에 시작. Town02 지도 인수/1280×720/Low 적용 요청과 server-started.json 저장. 포트2000이 PID22860 소유임을 Windows 조회로 확인했다. 감독 셸은 서버 종료 대기 상태로 남겼다. API로 실제 지도는 확인하지 못했다.

run_m1_session.py --kind normal --speed-kmh20 --offset0 호출1회에서 다음 오류로 종료1:

`Invalid isoformat string: '2026-09-14T12:02:07.5380494+00:00'`

## 원인과 검증 범위

check_server는 Windows가 ToString('o')로 제공한 생성 시각을 Python datetime.fromisoformat으로 읽는다. 이번 Windows 시각은 소수점7자리이며 기존 WSL Python3.10이 이 문자열을 거부했다. 예외 문자열과 현재 코드/시작 영수증을 대조한 결과다. 추가 재현 시험은 하지 않았다.

이는 CARLA 엔진 crash나 주행 제어 문제와 구분되는 세션 준비 코드의 실제 런타임 호환 문제다. 기존 오프라인 서버 식별 시험은 소수점 없는 시각을 사용해 이 입력 형태를 검증하지 못했다.92개 대역시험 PASS가 실제 Windows출력/Python3.10 조합까지 검증한 것은 아니었음이 드러났다.

실패는 execute의 server_check에서 output.mkdir/observer.snapshot/runner 이전에 발생했다. session 폴더와 주행 결과가 없으며 원본 서버 영수증2개가 남아 있다. 서버 시각을 임의 편집하거나 식별 검사를 건너뛰지 않았다.

## 마지막 상태·증거

21:03:30 Windows 읽기 확인에서 PID22860/Responding=true. 종료·재시작·지도 변경 없이 유지. 'Town02 시작 요청'과 '실제 Town02 검증 완료'를 구분하며 후자는 NOT_VERIFIED다. 서버 종료 코드는 실행 중이므로 아직 없다. 현재 주행 화면 증거나 실제 차량 장면은 확보하지 않았다.

원본: results/m1/n1-20260914-01/server/server-plan.json, server-started.json. 준비 결과 preparation-result.json 및 도구 출력에서 추출한 session-stderr.log 추가. 코드38파일 해시 차이0. 설치/시스템 설정 변경/코드 수정/commit/push 없음.

## 다음 후보

서버 시각 정밀도/시간대 처리 최소 수정안 및 Windows 실제7자리 시각을 사용하는 Python3.10 회귀 시험을 CARLA 없이 먼저 검토한다. 검사 제거 대신 같은 시각을 일관된 정밀도로 비교하도록 해야 한다. 이번에는 수정하지 않았으며 기존 서버가 남아 있어 다음 실행 시 무조건 새 서버를 시작하면 안 된다. 기존 PID 소유권/상태를 확인한 처리 범위는 별도로 명시한다.

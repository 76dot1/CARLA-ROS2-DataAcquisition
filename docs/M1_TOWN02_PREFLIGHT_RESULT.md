# Town02 실행 전 준비 구현 결과 — 2026-09-14

승인된 신규5개 파일 구현 완료. 기존33개 소스/설정/스크립트/테스트의 C 당시 SHA256 모두 동일. Controller·경로·평가 수치와 기존 runner/CLI는 변경하지 않았다. main HEAD fa7a84e 유지. 설치·CARLA 실행/접속·WSL 기동·commit/push 없음.

## 실제 구현

- start_m1_town02.ps1: 기본 PlanOnly, 명시적 Start만 서버 실행. 기존 CARLA 및2000~2002 포트 점유, C22GiB/D25GiB, 실행 파일/Town02.umap 존재 검사. PID/생성 시각/경로/인수 저장, 같은 감독 셸에서 종료 대기·종료 코드 기록. 자동 종료/재시작 없음. 원본 로그 위치는 후보로 기록하며 엔진 로그 생성은 미검증.
- run_m1_session.py: --host/--output/--kind/--server-record 필수, 한 번의20km/h normal/offset/manual-interrupt만 수행. 전경 같은 Python에서 기존 runner 호출. 전후 Windows 프로세스 경로·PID·생성 시각·포트 소유를 시작 영수증과 비교하는 읽기 검사 포함. 실제 구현/테스트에서는 이 생산용 경로를 대역으로 교체했고 Windows 서버에 접속하지 않았다.
- m1_session_adapter.py: CARLA는 실제 snapshot 호출 때 지연 import. 세계 상태를 읽어서 기본 Python 자료로 반환하고 각 호출의 시각·오류 traceback을 기록한다. 최대30초/호출, 전체 관찰60초 예산. tick/지도 로드/actor 생성/설정 복원 기능 없음.
- 시험2개: 기존 unittest 발견 방식과 PowerShell 자체 검사 사용. 새 의존성 없음.

run 결과 저장/반환값 일치, 원본 소스해시·선언 속도/편차/촬영 조건, 충돌/센서 근거, 정리 결과, 시점·날씨·설정 복원, 전후 코드해시를 검사한다. 수동 Ctrl+C의 원본 INTERRUPTED는 그대로 두고 사전 선언한 manual-interrupt에서만 별도 interrupt_check=PASS를 허용한다. 자동 주입·준비중단·미전달완주는 실패다.

## 실제 검증

기존 번들 Python으로 scripts/run_tests.py: **92개(기존63+신규29) OK,2.177초**. 초기87개도 통과했고 이후 서버 신원/정상 읽기/import/실행해시 검사를 보강하여92개가 됐다. PowerShell 파서 및 대역검사 **23개 PASS**, 최종 결합 셸 종료0. git diff --check 종료0. 구체 명령/최종 출력 발췌/신규 파일 해시는 M1_TOWN02_PREFLIGHT_TEST_EVIDENCE.json에 보존.

대역의 PID123/종료3은 감독 기록을 검사하는 가짜 값이다. 출력에 나타난 'Session save failed: disk full'도 저장 실패 주입 시험이며 실제 공간 부족이나 CARLA crash가 아니다. 모든 신규 CARLA 호출은 strict object/Mock으로 대체. import 별도 프로세스에서도 carla/rclpy가 로드되지 않는지 확인했다.

## 준비안과의 세부 차이·한계

- 설치본 D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/Town02.umap 존재를 제한된 읽기로 확인했다. /Game/Carla/Maps/Town02 시작 인수 후보는 반영했지만 **실제 직접 시작 성공은 미검증**이다. 시작 뒤 다른 지도가 확인되면 차단하고 자동 지도를 로드하지 않는다.
- 실제 프로세스 신원과 포트 검사는 WSL에서 powershell.exe 읽기 명령을 사용한다. 이는 다음 승인된 실측에서 인터롭/권한/출력 형식을 확인해야 한다. 현재 셸의 실행 권한이나 신호 전달을 대역 성공으로 보장하지 않는다.
- 다음 실측의 시작 영수증은 server-started.json이며 UTF-8 BOM도 읽는다. PID 재사용은 생성 시각으로 구별한다. 감독 셸이 끊어지면 종료 코드가 미확인일 수 있으며 새로 확인 없이 재시작하지 않는다.
- wrapper는 설정/날씨/시점을 다시 쓰지 않는다. 기존 runner의 복원이 실패하면 보고하고 멈춘다. runner 실패 후 후속 API 재시도도 하지 않는다. 서버 열람 유지는 관찰 시각의 확인이지 이후 생존 보장이 아니다.
- 촬영 상한은 기존 주기 검사에 더해 종료 후 전체 용량을 확인한다. 200MiB는 순간 초과를 불가능하게 하는 하드 상한이 아니다. 테스트는 작은 파일/상한 대역을 사용한다(초기 검증에 용량 경계용 임시 파일을 사용했고 이후 작은 파일 대역으로 바꿈).
- 각 실행 시작/종료에 C22GiB/D25GiB/WSL내부2GiB 기준을 확인한다. 이는 원래2GiB 묶음 예산을 매회 다시 확보하는 보수적 방식이며 전체6회를 자동 배정하는 작업 큐/예산 장부는 만들지 않았다.

## 다음 범위

CARLA 미실행 준비 구현이 끝났다. 다음은 실제 기존 서버 처리 방침과 시작/종료 범위를 확인하고, 승인된 전용 서버 시작·주소/지도/소유권 검사 및 최종 정상 첫1회를 수행하는 단계다. 아직 실행 승인은 없다. 실제 Town02 직접 시작, Ctrl+C 전달, 정상3회/편차2회/중단1회, 장시간 서버 안정성과 곡선 성능 모두 미검증. D0 crash 해결을 주장하지 않는다.

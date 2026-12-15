# D1 1A Windows 내부 연결 시험 결과
실행일: 2026-09-10. 사용자 승인: 1A 다운로드→용량 확인→통과 시 해제/Windows 내부 시험만. 1B/1C 미승인.
결론: **1A PASS**. D1 전체 호환성/WSL 연결/M1 직접 경로 추종 완료 아님.

## 설치 결과
- 공식 ZIP: D:\CARLA-downloads\CARLA_0.9.16.zip, 7,812,252,810 bytes (7.276 GiB).
- ZIP 32,841개 항목의 해제 총량:19,398,059,218 bytes (18.066 GiB). 40 GiB 해제 예산 통과.
- SHA256:0972f26fa3f1c741fbfcb4602b4ccf520415b8f8cf3d06cb83c9502fe8118bd2. 로컬 식별용 해시이며 제작사 공개 해시와 대조한 것은 아님.
- 대상:D:\CARLA\0.9.16. 기존 대상 없음 확인 후 생성. 각 파일 해제 시 zipfile CRC 검증 PASS. 경로 이탈/심볼릭 링크 검사 및 잔여 공간 기준 통과.
- 공식 클라이언트 cp312 wheel SHA256를 PyPI와 대조 PASS. D:\CARLA\client-check에만 Python3.12.14 가상환경과 carla0.9.16 설치. 전역 Python/PATH 변경 없음.
- 패키지 LICENSE MIT 고지 확인·보존. 엔진/제3자 파일 전체를 MIT로 단정하거나 재배포하지 않음.
- 마감 여유:C:27.23 GiB, D:136.00 GiB. ZIP·해제본·가상환경 보존.
- 증거:[패키지 검사](D1_1A_PACKAGE_RESULT.json).

## 실제 Windows 시험
서버 실행파일:D:\CARLA\0.9.16\CarlaUE4\Binaries\Win64\CarlaUE4-Win64-Shipping.exe
실행 인자:/Game/Carla/Maps/Town02 -quality-level=Low -RenderOffScreen -nosound -carla-rpc-port=2000 -unattended -NoSplash -abslog=D:\CARLA\1a-server.log
주의: 최초 실행은 인자의 지도 대신 실제 Town10HD_Opt를 로드했다. 인자만 보고 Town02 성공으로 판단하지 않음. 이후 CARLA API load_world("Town02")로 명시적으로 로드하고 API로 확인.
요청한 abslog 파일은 발견되지 않았으며 서버 로그가 저장됐다고 보고하지 않는다. 원래 실행 프로세스 정보는 D:\CARLA\1a-server-process.json에 기록했다.
Windows endpoint:127.0.0.1:2000. 서버/client 버전 모두0.9.16. 실제 지도 Carla/Maps/Town02.
독립 진단 adapter:scripts/carla_connection_probe.py. CARLA 객체는 adapter 내부에만 있고 JSON에는 평범한 값만 출력. 본체의 미구현 adapter/controller를 완성했다고 표시하지 않는다.
시험:vehicle.lincoln.mkz_2020 한 대, spawn index0, 고정0.05s, tick 주체1개. 정착20 tick→throttle0.3 가속40 tick→brake1 정지80 tick. 총140 frame(7초 시뮬레이션). 사전 정의 명령 시퀀스 검증이며 경로 추종 폐루프 controller 완성 아님.
최종:가속구간 이동0.5009155m, 최대속도0.7766892m/s, 최종속도0m/s, 모든140 frame 연속 및0.05s 간격 확인.
Ground Truth 상태이며 센서 인식 시험 아님. 1A에는 센서 스트림/WSL/ROS2/SR를 실행하지 않았다.
최종 진단 실행시간23:04:33.934~23:04:34.433 +09:00. 최신 snapshot/actor 목록에서 자기 차량 삭제 및 기존 world settings 복원 확인.
이번에 시작한 PID10664의 실행 경로를 대조하고 Stop-Process로 종료, 서버 종료와 TCP2000/2001 대기 없음 확인. 다른 프로세스 종료 없음.
[최종 실행 JSON](D1_1A_CONNECTION_RESULT_FINAL.json)에 frame·시간·위치·속도·명령·validity·지도·날씨·초기 위치 포함.
무작위 seed는 설정하지 않았고 생성 위치를 순서로 선택했음을 명시. 완전 재현/실차 안전/성능 벤치마크로 주장하지 않는다.

## 실패·원인 분리·수정
1. [첫 시험](D1_1A_CONNECTION_RESULT.json), exit1:연결/가속/정지/140 frame/설정 복원은 통과했으나 get_actor(id) is None 삭제 판정 실패. 실제 지도도 Town10HD_Opt였음.
2. Town02 API 로드 성공(exit0). 후속 조회에서 이전 차량은 snapshot/차량 목록 모두 없음. 이 명령의 PowerShell 전체 exit1은 없는 서버 로그 경로를 조회한 마지막 명령 상태였으며, Python 지도 로드 exit0과 구별한다.
3. [재검증](D1_1A_CONNECTION_RESULT_RECHECK.json), exit1:삭제 확인을20 tick까지 기다려도 같은 판정 실패. 단순 지연 가설만으로 해결되지 않음.
4. [원인 진단](D1_1A_CLEANUP_DIAGNOSIS.json), exit0:삭제 후 snapshot에는 대상 없음, 현재 차량 목록도 비었지만 get_actor(id)는 객체를 반환하고 is_alive도True였다. 이 세션에서 그 조회를 삭제 확인 기준으로 쓰기 부적절함을 실측. CARLA 전반의 원인을 확정한 버그 보고는 아님.
5. 삭제 판정을 최신 snapshot.find(id)와 현재 world.get_actors()의 id 목록으로 바꾸고20 tick의 제한된 확인 구간 유지. [최종 재검증](D1_1A_CONNECTION_RESULT_FINAL.json), exit0 PASS. 첫 실패 두 건을 덮어쓰지 않음.
1차 조회 오류를 숨기거나 모의 결과를 실제 성공으로 바꾸지 않았다. D2 전환 증거가 되는 WSL 경계 실패는 전혀 시험하지 않았다.

## 명령/검증
- curl.exe --fail --location --silent --show-error --connect-timeout 30 --max-time 3600 --output D:\CARLA-downloads\CARLA_0.9.16.zip https://downloads.carlasim.com/Windows/CARLA_0.9.16.zip : exit0
- 번들 Python -B -X utf8 tmp/inspect_extract_1a.py : exit0, 용량·경로·SHA256·CRC 해제 검사.
- 번들 Python -B -m venv D:\CARLA\client-check : exit0
- 격리 Python -B -m pip --disable-pip-version-check install --no-index --no-deps --no-cache-dir <검증한 wheel> : exit0
- 격리 Python -B -X utf8 scripts/carla_connection_probe.py --output docs/D1_1A_CONNECTION_RESULT_FINAL.json : exit0
- 격리 Python -B -X utf8 -S scripts/run_tests.py :25 tests,0.293s,OK,exit0. 초기 같은 테스트도25 tests,0.347s,exit0.
- runpy로 진단 모듈 import 후 carla 미로딩 확인:PASS,exit0.
- 최종 진단 코드 SHA256:d2dee6bb63874d81a66bfa926e33c8642234c683d019fe94088b327de426bbd8.
- Git main/no commits/untracked 유지. 대용량 패키지는 프로젝트 밖 D:에만 존재.
- WSL 선택 기능/VirtualMachinePlatform은 InstallState2 그대로, .wslconfig 없음. WSL/재부팅/방화벽/드라이버/시스템 설정 변경 없음.
실행 중 CARLA의 지도 캐시 메시지는 로컬 CARLA 서버에서 받은 자료이며 ROS2/SR 설치 증거가 아니다.

## 다음 단계
1A 승인 범위 완료. 1B는 아직 미승인:WSL2/Ubuntu22.04 D: 설치, D: 스왑 계획, 관리자 기능 변경과 사용자 재부팅 등이 포함됨.
사용자가1B를 승인하기 전 실행하지 않는다. D1 최종 확정 및 D2 전환 조건은 기존 계획 유지.

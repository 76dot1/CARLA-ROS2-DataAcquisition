# 실제 세션 PowerShell 실행 오류: WSLInterop 등록 진단

2026-09-14. 읽기 전용 진단 완료. 서버 시작/종료/재시작, CARLA API 접속, N1 main/execute/runner 실행, 코드/설정 변경, 설치, commit/push 없음. 기존 WSL의 Python과 제한된 시스템 자료를 읽었고 PowerShell 고정문자 출력 및 기존 check_server의 Windows 프로세스/포트 **읽기**만 분리 검사했다. 실패 조건에서 check_server는 실제 Windows 조회 실행 전에 거부됐다.

## 직접 원인을 좁힌 증거

| 관찰 | 성공한 경우 | 실패한 경우 |
|---|---|---|
| Python | 기존 가상환경3.10.12 | 동일 가상환경3.10.12 |
| PowerShell 경로 | /mnt/c/WINDOWS/System32/WindowsPowerShell/v1.0/powershell.exe | 같은 경로로 탐색 성공 |
| 파일 |495,616bytes, 시작바이트4d5a(MZ) | 경로 탐색 성공, 절대경로 실행도 실패 |
| /proc/sys/fs/binfmt_misc/WSLInterop | enabled, interpreter /init, flags PF, magic4d5a | 항목 없음 |
| 단순 출력 | 세션 모듈 import 전후 모두exit0 | 동일 프로세스의 실제함수 전/후 모두errno8 |
| 실제 check_server 분리 호출 | 성공으로 주장하지 않음 | errno8 Exec format error |

실패 조건에서 binfmt_misc 자체는 마운트되어 있고 status=enabled지만 등록 목록은 register/status뿐이었다. Windows 실행 파일의 MZ 형식을 /init으로 전달할 WSLInterop 항목이 없었다. 따라서 이번에 재현한 Exec format 오류의 직접 원인은 **실행 환경에 Windows 실행 형식 처리 등록이 없는 상태**로 좁혀졌다. 파일 탐색만 성공하거나 절대 경로를 쓰는 것으로 해결되지 않는다.

Linux 커널의 binfmt_misc는 파일의 식별 바이트와 등록된 처리 프로그램을 연결하는 기능이다. 확인한 WSLInterop의 magic4d5a/interpreter /init 의미는 [Linux 커널 공식 문서](https://kernel.org/doc/html/v5.16/admin-guide/binfmt-misc.html)의 등록 구조와 일치한다. 이 문서는 일반 동작 설명이며 이 PC에서 등록이 없어진 원인을 판정하는 자료는 아니다.

## 이전 설명의 정정

앞선 비교에서는 direct basename 실패/절대경로·셸·Python 성공을 관찰해 호출 방식 차이로 설명했다. 이번에는 **동일 프로세스 안에서도 단순 출력과 실제함수가 함께 실패하고, 절대경로도 실패**함을 확인했다. 따라서 '셸 경유 또는 Python 호출이면 해결'이라는 결론은 충분하지 않았다. 성공 시와 실패 시의 WSLInterop 등록 상태를 함께 확인하지 않은 진단 공백이었다.

세션 모듈을 import만 한 전후 모두PowerShell출력이 성공한 관찰도 있어, import만으로 등록을 없앤다고 볼 근거가 없다. 모든진단에서 carla가 로드되지않았음을 확인했다. CARLA제어/지도/Controller와 독립된Windows실행연동계층 문제다. 앞선 새서버응답중에도오류가있던실측과함께,사용자의CARLA창종료가이Exec format의충분한설명이아님을뒷받침한다.

## 관련 설정·서비스 읽기 결과와 한계

- /etc/wsl.conf에는 [boot] systemd=true. PID1은systemd. 이번에변경하지않음.
- /usr/lib/binfmt.d/WSLInterop.conf 및 /etc/binfmt.d/WSLInterop.conf는없음. 다른위치까지전체검색하지않았으며,이파일부재자체를설치손상으로단정하지않음.
- systemd-binfmt.service는inactive/dead,Result=success,실행시각n/a. 이번부팅최근25줄조회에서21:25:57/21:26:39/21:27:27/21:28:23/21:28:57에조건미충족으로실행을건너뛴기록. 서비스가등록을삭제했다는증거는없음.
- 성공한환경에서는등록존재,이후실패환경에서는등록부재를관찰했다. 정확히언제누가등록을제거했는지,수명/부팅/마운트문맥중어떤요인이원인인지는미확정이다.
- 현재프로세스의마운트namespace는읽었지만 /proc/1/ns/mnt는권한거부. 추가권한확장으로추적하지않았다. 시스템서비스로그의생략/정보부족을crash나제거성공으로해석하지않음.

## 다음 판단

같은 N1 명령을 반복하거나PowerShell경로만바꾸는것은현재근거로충분한해결책이아니다. WSLInterop 등록의복구/유지방안을검토하되등록쓰기·systemd/WSL설정·서비스재시작은별도승인전적용하지않는다. 대안으로Windows서버신원확인을Windows측에서수행하도록역할을옮기는최소코드변경안을검토할수있으나,검사삭제/오래된JSON맹신으로대체해서는안된다. 어느안도이번에구현하지않았다.

N1의직접CARLA통신/주행은여전히미실행이다. 이번결과는연동실패원인을좁힌진단이며해결완료가아니다. 기존38파일해시일치,현재CARLA서버생존은별도조회하지않았다. 이전원본/실패보고서는보존한다.

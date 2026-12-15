# WSL E_ACCESSDENIED 읽기 전용 진단 — 2026-09-14

## 결론

같은 wsl.exe --list --verbose 명령을 같은 번들 Python으로 실행한 비교에서 **제한된 도구 환경은 접근 거부, 샌드박스 밖은 정상 조회**였다. 이번 배포판 열거 실패는 도구 실행 권한 경계와 관련된 것으로 좁혀졌다. WSL 설치 손상이나 CARLA 호환성 문제를 뒷받침하는 결과가 아니다. 정확히 어떤 Windows 토큰/서비스 접근 검사가 거부했는지까지 추적한 것은 아니다.

## 실제 관찰

| 조회 | 결과 |
|---|---|
| 최초 Get-Service | WslService Running / Automatic. 진단에서 시작하거나 설정한 값 아님 |
| 제한 환경 wsl.exe --list --verbose | 종료4294967295(0xFFFFFFFF), 액세스가 거부되었습니다 / Wsl/EnumerateDistros/Service/E_ACCESSDENIED |
| require_escalated로 샌드박스 밖 동일 명령 | 종료0, Ubuntu-22.04 / Stopped / VERSION2 |

이번에는 subprocess 반환 코드를 직접 수집하고 UTF-16LE 출력을 해독했다. Python/셸 종료0과 내부 wsl.exe의 실패를 구분했다. 샌드박스 밖 조회는 승인된 읽기 전용 진단 범위이며 Windows 관리자 설정 변경/WSL 재설정이 아니다. 관리자 권한 자체가 필수라는 결론도 내리지 않는다.

배포판 상태는 **Stopped**였으며 wsl -d/--exec 등 배포판 실행 명령을 사용하지 않았다. Windows의 WslService 실행 상태와 Ubuntu 배포판 실행 상태는 서로 다르다. 목록 조회 성공은 Ubuntu 내부 Python/네트워크/CARLA 연결까지 확인한 것이 아니다.

## 수행하지 않은 일

WSL/Ubuntu 시작, CARLA 실행/접속, 설정 변경, 서비스 재시작, 설치, N1 재시도, 코드 수정, commit/push 없음. 기존33+준비5파일의 해시 차이 없음. 추가 이벤트/레지스트리/전체 환경 검색은 비교 결과를 설명하는 데 필요하지 않아 하지 않았다.

## 다음 실행에 대한 의미

이번 오류만을 이유로 WSL 재설치·권한/시스템 설정 변경을 할 근거는 없다. 향후 N1 재개가 승인되면 WSL 관련 명령을 허용된 도구 실행 권한으로 수행하고, 이전에 미확인인 내부 버전/주소/여유/Windows 읽기 연동을 그때 검증한다. 별도 단계 오류가 생기면 해당 사실을 기록하며 이번 목록 조회 성공으로 전체 준비가 통과했다고 간주하지 않는다. 현재 사용자의 N1 재시도 금지를 유지하고 자동으로 재개하지 않는다.

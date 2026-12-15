# WSL→PowerShell 호출 경로 진단 — 2026-09-14

## 결론

**PowerShell 파일과 WSL→Windows 실행 연결은 동작했다.** 실패는 이번 환경에서 wsl --exec에 powershell.exe 이름만 직접 전달하는 방식에 한정하여 재현됐다. 절대 경로·Ubuntu 셸·현재 프로젝트와 같은 Python subprocess 방식은 성공했다. 앞선 N1 준비 차단은 Codex가 선택한 직접 실행 점검 명령에서 발생했으며, 실제 세션 코드의 실패를 재현한 것이 아니다.

현재 scripts/run_m1_session.py의 check_server는 Python subprocess.run(['powershell.exe', ...])를 사용한다. 같은 기존 가상환경 Python에서 동일 실행 파일 탐색 방식으로 고정 문자열 출력이 성공했으므로, 이번 경로 문제만을 위해 코드·설정 변경이나 재설치를 할 근거는 없다.

## 실측 비교

모든 PowerShell 호출은 -NoProfile -NonInteractive와 Write-Output 'WSL_INTEROP_READ_ONLY_OK'만 수행했다. CARLA 프로세스/포트 조회, 서버 접속, N1 스크립트 실행은 하지 않았다. 허용된 도구 실행 권한에서 각각1회 비교했으며 이것은 사용자가 승인한 진단이고 N1 재시도가 아니다.

| 방식 | 결과 |
|---|---|
| wsl --exec powershell.exe ... | exit1, execvpe(powershell.exe) failed: No such file or directory |
| wsl --exec /mnt/c/WINDOWS/System32/WindowsPowerShell/v1.0/powershell.exe ... | exit0, 고정 문자열 정상 출력 |
| wsl --exec /bin/sh -c 내 command -v 및 powershell.exe 실행 | exit0, 경로 발견 및 고정 문자열 정상 출력 |
| 기존 /home/taeho/.venvs/carla-project/bin/python의 subprocess.run(['powershell.exe', ...]) | 외부/내부 exit0, shutil.which가 실제 경로 반환, 고정 문자열 정상 출력 |

이 결과는 호출 진입 방식에 따른 실행 파일 탐색 차이를 보여준다. WSL 내부의 정확한 PATH 구성/토큰/exec 구현 원리까지 추적해 확정한 것은 아니다. 전체 환경변수/레지스트리/디스크 검색은 하지 않았다. PowerShell 파일 누락이나 WSL 연동 전체 고장으로 설명할 수 없는 증거가 확보됐다.

## 적용할 후속 원칙

다음 승인된 준비에서 읽기 점검은 검증된 절대 경로 또는 실제 세션과 같은 가상환경 Python subprocess 방식으로 수행한다. 실패했던 직접 basename 방식은 준비 선행 조건으로 재사용하지 않는다. 현재 프로젝트 코드 수정은 필요하다고 판단하지 않는다.

단, 이번 성공은 PowerShell 고정 문자열 출력에 대한 것이다. 실제 Get-Process/Get-NetTCPConnection 권한, 실제 서버 PID/생성 시각/경로 판정, JSON 처리, Town02 시작·주행·정리까지 통과했다고 말할 수 없다. 그 부분은 승인된 N1 준비/실측 때 확인한다.

## 보존 상태

기존33+준비5파일 해시 동일. 코드/설정/설치/commit/push, CARLA 실행·접속, N1 재시도 없음. 진단 MD/JSON 및 상태 문서만 갱신했다. 앞선 N1 준비 차단 기록은 삭제하거나 성공으로 바꾸지 않았다. N1 NOT_RUN 유지.

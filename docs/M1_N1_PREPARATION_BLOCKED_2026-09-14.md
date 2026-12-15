# N1 준비 차단 — 2026-09-14

승인된 N1 시작 전 점검에서 WSL 목록 조회 권한 오류로 중지했다. **새 CARLA 시작0회 / 주행0회 / WSL 시작0회, N1 NOT_RUN**. 준비 차단이며 주행 FAIL로 집계하지 않는다.

## 실측

- start_m1_town02.ps1 -Mode PlanOnly: 종료0, CanStart=true, 기존 CARLA 프로세스0,2000~2002 TCP listener0.
- C:63,908,368,384bytes(약59.52GiB), D:143,138,828,288bytes(약133.31GiB). Windows 측22/25GiB 기준 통과. WSL 내부 공간/버전/주소는 확인하지 못함.
- 기존33+신규준비5파일 SHA256 기준 일치. main HEAD fa7a84e, 기존 미커밋 보존, .git 최상위 lock 파일 없음.
- wsl.exe --list --verbose: Wsl/EnumerateDistros/Service/E_ACCESSDENIED. 출력에 인코딩 깨짐이 있으나 오류 식별자는 확인 가능. 같은 셸의 뒤이은 해시검사 Python이0으로 끝나 도구 전체 종료0이며, WSL 단독 종료 코드는 별도 보존되지 않았다. 전체 종료0을 WSL 조회 성공으로 해석하지 않는다.

## 중지와 한계

사용자의 실패 후 추가 시도 금지 및 N1 승인안의 권한/연동 오류 준비 차단 조건을 적용했다. WSL 재조회·권한 상승 재시도·시작·설정 변경·CARLA 시작/접속·주행·추가 시험·코드 수정·설치·commit/push 없음. 상태 기록 문서와 작은 증거JSON만 작성했다.

현재 실행 도구의 권한 제한인지 Windows/WSL 서비스 권한 문제인지 분리되지 않았다. WSL 손상이나 설치 실패, CARLA crash 재발을 의미한다고 단정하지 않는다. 별도 승인된 읽기 전용 권한 진단이 다음 후보이며 N1 실행을 자동 재개하지 않는다.

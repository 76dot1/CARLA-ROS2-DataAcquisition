# 기존 서버 재사용 N1: Exec format 준비 차단 — 2026-09-14

기존 서버PID22860의 생성 시각/경로/포트2000~2002 소유 일치 및Responding=true 확인. 다른 CARLA 프로세스는 조회 목록에 없음. 새38파일 해시 일치,Python3.10.12/carla패키지0.9.16/gateway172.29.80.1 및공간기준 통과.

승인된 run_m1_session.py를1회 실행했으나 `check_server`의 `subprocess.run(['powershell.exe',...])`에서 `[Errno 8] Exec format error: 'powershell.exe'`로exit1. CARLA API접속/차량생성/runner주행0, N1 NOT_RUN. 새서버시작/기존서버종료/재시작0. 실패후재시도없음.

이 오류는 앞선 wsl --exec basename의 No such file or directory 및7자리시각 ValueError와 다르다. Python의 실제Windows프로그램 실행 단계에서 실패했으며 현재Windows생성시각을받아비교하는단계에도 도달하지못했다. 기존영수증시각파싱은그앞에서통과했다. 이전같은가상환경의python -c 단순PowerShell출력은성공했지만이번파일실행세션에서는실패했다. 차이가왜발생했는지현재근거만으로확정할수없다. 연동등록/환경/실행진입방식 차이 등의 가설을 확인하려고 추가명령을실행하지않았다.

원본 results/m1/n1-resume-20260914-01/preparation-result.json 및session-stderr.log는 실패후도구출력을기록한자료다. session하위폴더는생성전실패로없으며run결과도없다. 이전서버영수증및과거실패보존.38파일불변,코드/설정/설치/commit/push없음. 서버는사전조회시응답했고이후조작하지않았지만실패후현재상태를다시조회하지않았다.

다음진단은성공했던python -c와실패한실제파일실행의WSL→Windows실행조건을묶어서대조하는읽기전용범위가적절하다. 단일호출성공만으로다시전체연동준비가완료됐다고선언하지않는다. 서버/CARLA/N1조작이나환경설정변경은별도승인없이는진행하지않는다.

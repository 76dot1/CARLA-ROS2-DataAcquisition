# 새 서버 승인 후 N1 준비 결과 — 2026-09-14

사용자가 기존CARLA를직접종료했다고알렸고 기존감독기록에서PID22860의21:17:17/exit0종료확인. 이후새서버시작금지예외를명시적으로질문했으며 사용자가 “진행해보도록 해”로 새시작1회/정상1회진행을승인했다.

## 수행

기존서버/포트0,38파일새해시일치,환경/공간통과. Town02서버를1회시작하여PID2008/21:22:54,포트2000소유확인. Ubuntu /bin/bash -lc를거쳐기존가상환경Python과run_m1_session.py를1회실행했다. 코드·설정변경없음.

## 실패와 구분

세션은 `[Errno 8] Exec format error: 'powershell.exe'`/exit1로주행전실패. 서버신원검사의Windows프로그램실행단계이며CARLA API접속/차량생성/runner주행0,N1 NOT_RUN.21:23:46실패후Windows관찰에서PID2008/Responding=true로서버가살아있음을확인했다. 따라서CARLA창종료만으로이Exec format오류를설명할수없다. 셸경유도해결하지못했음이이번실측으로확인됐으며정확한WSL실행연동원인은미확인이다.

실제지도는API검증전차단되어NOT_VERIFIED. 새서버를Town02인수로시작한것과지도검증완료를구분한다. 서버유지,종료/재시작/추가시도/코드수정/설치/설정변경/commit/push없음. 기존38파일해시불변.

원본 results/m1/n1-reopen-20260914-01의server영수증및preparation-result.json/session-stderr.log보존. 이전실패기록도유지. 이후에는현재실패진입방식의WSL→Windows실행조건을진단하거나해당경계의최소변경안을검토해야하며,같은N1명령을추가근거없이반복하지않는다.

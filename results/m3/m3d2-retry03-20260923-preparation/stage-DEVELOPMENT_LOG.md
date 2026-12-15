# 개발 이력 (누적)

## 2026-09-22 — B3A checkpoint / M3-B3B0 detector selection

B3A 기존 신규55/관련369/Windows·WSL각748 PASS 및 BGRA22개 input-contract 기록과 source hash를 확인했다. 새 테스트를 실행하지 않았다. 코드·테스트2개를 `107c1c8b071dfb6d909d6f6fa07a23d7df53d902`, 경량Markdown5개를 `9d4c932a68dd5fda717ce48949de930c3df25de1`로 각각 commit/push했다. actual remote main 일치/staged0을 확인했고 unrelated modified1/untracked52와 raw evidence는 제외했다.

공식 YOLO26n/SSDLite320/RF-DETR Nano 자료를 조사했다. 설치 안정성·직접 구현 경계·license와 원영상 bbox 출력 관점에서 RF-DETR Nano primary, weights 조건 확인이 필요한 SSDLite320 fallback을 추천했다. 모델 성능은 직접 측정하지 않았고 공식 다른 GPU benchmark를 RTX4060Ti 지연으로 사용하지 않았다. WSL별도환경/native384/원영상좌표 복원/20Hz와 detector rate 분리/positive calibration+holdout 계획을 문서화했다.

새 문서는 [B3B0 보고서](M3_B3B0_DETECTOR_SELECTION_2026-09-22.md), NEXT_ACTIONS/DECISIONS/이 기록에 한정한다. README/STATUS/production/test 수정0, 설치·weights/data다운로드·inference·CARLA/API·WSL기동·Notion0. B3B0 설계는 사용자 검토 전 미commit/미push로 남긴다. Actual vehicle detector inference=NOT_IMPLEMENTED/NOT_RUN, 다음 행동은 RF-DETR Nano 설치 범위 검토 및 승인 하나다.

## 2026-09-13 M1 계획 구체화

필수 문서와 types/behavior/본체 adapter/config/시험 계획 대조. 기존20km/h 초기속도 표기와 정지 출발 의미 분리, 종점 감속·정지 유지·관측 실패 구분을 구현 과제로 확인. 공식 CARLA 동기화/센서 문서 확인. M1_MINIMUM_PLAN.md 작성 및 현재 상태/다음 행동/시험/결정 기록 연결. 기존 미커밋 문서 보존. 이번 새 코드/단위 테스트/실제 CARLA 시험/서버 조작/설치/commit/push 없음. 문서 참조와 diff 검사로 확인.

## 2026-09-13 사용자 요청 렌더링 창 열람

기존 서버 부재 확인 후 CARLA를 -windowed -ResX=1280 -ResY=720 -quality-level=Low -nosound -carla-rpc-port=2000 -NoSplash로 실행, PID10672. 읽기 API exit0,0.9.16/Town10HD_Opt/frame640/no_rendering_mode=False. Computer Use로 실제 도시 화면 확인 및 전면 표시. 사용자 열람을 위해 종료하지 않음. 새 차량/제어/M1/설치/시스템 변경 없음. 원격제어 가능 여부 정정은 문제 해결 사례로 포함하지 않음. 이번 검증은 API/화면 확인이며 단위 테스트 재실행 없음.

## 2026-09-13 작업 환경 안내 정정 및 계획 재확인

사용자가 월요일~수요일 원격제어로 데스크톱 사용 가능하다고 정정했다. 운영 전제 변경으로만 기록하며 문제 해결 사례에 포함하지 않는다. 필수 문서/Git/기존 M1 계획 확인 후 현재 문서 정정. 시작 미커밋/루트 lock 출력 없음. M1은 직접 경로 추종 폐루프와 로그·렌더링 증거가 다음 목표. 이번 코드/설치/CARLA/단위 테스트 실행 없음, 문서 diff 검사로 검증. 원격제어 자체 검증이나 GitHub/Notion 갱신 없음.

## 2026-09-13 승인된16개 파일 커밋·push

사용자 확인 후 게시 승인 수신. 허용된 실행 환경의 git ls-remote exit0, 원격 main=f1c04a3으로 로컬 기준과 일치. 설치/인증 수집/설정 변경 없이 이전 helper 오류 해소. 명시한16개만 stage, staged 목록 완전 일치 및 diff --check exit0. ca5518f 생성 및 git push origin main exit0. 전체 원본/설치파일 제외 유지, M1 구현 없음. 직전25개 테스트 PASS 이후 코드 변경 없어 반복 실행하지 않음. 게시 완료 기록은 같은 승인 파일 내 후속 커밋으로 게시한다.

## 2026-09-13 노트북 인계 Git 사전 검토

9/16까지 데스크톱 사용 불가·노트북 이동 결정 수신. main/origin/HEAD와 수정8·미추적5개, staged 없음·루트 lock 없음 확인. 원격 ls-remote exit128: HTTPS helper 부재, 원격 HEAD 미확인. README 오래된1C 미실행 수정 및 현재 문서 갱신. 전체1C JSON은 삭제 없이 Git 제외하고 작은 요약 생성. 출처 해시/샘플 수·결과 대조와 단위 테스트로 검증. 상세 GIT_HANDOFF_REVIEW.md. 새 기능/설치/CARLA 실행/stage/commit/push 없음.

## 2026-09-13 Notion 진행 총정리·장비 이동 판단

필수 문서·실제 미구현 본체 Adapter·1A/1B/1C 근거·Git 상태·결과22개 파일 대조. Notion 스킬 적용, 기존 과목 아래05/06 작성·재조회 및 허브/과거02~04 후속 갱신. 상세 HANDOFF_2026-09-13.md. Git 원격 읽기 조회는 HTTPS helper 부재로 실패, 로컬 조회는 정상. 새 테스트/시뮬레이션/설치/설정 변경/commit/push 없음. 실제 주행 우선이면 데스크톱 M1 후 이동, 문서/Python 우선이면 현시점 인계 후 이동 제안. 결정은 사용자 대기이며 설계/환경 전환 확정 아님.

## 2026-09-06 M0-1: 로컬 환경과 원본 확인

작업 루트는 사용자 지정 로컬 Windows Codex 폴더. Get-Location/Get-ChildItem -Force 결과 비어 있었고 기존 AGENTS/프로젝트 파일 없음. 번들 Git rev-parse는 기존 저장소 없음(exit128)을 반환. 바로 위 폴더에는 Orientation.pdf(3,951,853 bytes), 요청 PPTX는 확인 범위에 없음. 전체 PC 검색/다른 폴더 수정 없음.

일반 PATH의 git/python/py/docker/ros2/nvidia-smi 발견 실패. Codex workspace dependency 조회로 Python3.12.14 및 Git2.53.0.windows.3 실행기를 찾아 --version 실행 성공. 새 설치 아님.
CIM OS/CPU/GPU 첫 조회는 샌드박스 접근 거부. 승인된 읽기 전용 재조회로 Windows11 Home, Intel Core Ultra5 226V, RAM/GPU 값을 확보. 디스크 최초 약21.66GiB에서 Python/호스트 재조회 약154.18GiB로 달라져 최초값과 재조회값 모두 ENVIRONMENT.md에 기록. 변화 원인은 추정하지 않음.

PDF 스킬을 읽고 pypdf로31쪽 텍스트 추출. 첫 시도는 cp949 출력 인코딩 오류로3쪽에서 중단(exit1). 원인 확인 후 -X utf8과 stdout UTF-8로 수정하여31쪽 추출 성공(exit0). Poppler pdftoppm으로 p5~6/28~30을 tmp/pdfs에 렌더링하고 시각 확인. PDF29쪽의 예제 명시, p5 일정 눈금, p6 평가표, p28/30 도구 목록 확인. 원본 이동/변경/공개 없음; 임시 이미지는 Git 제외.

공식 CARLA 릴리스/0.9.15 문서, bridge 문서, SR release/tag/지원 문서 및 UE5 native 문서를 읽음. ROS Humble 페이지는 차단 본문이라 확인 실패로 기록. 조합 전체를 선정하거나 설치하지 않음.

## 2026-09-06 M0-2: 문서·최소 코드 생성과 첫 검사

사용자 요구의 루트/docs/config/src/scripts/tests/results 구조 생성. 추가 config.py로 설정 검증 공유. 공통 dataclass, behavior의 최소 속도 제약 결합, MAE/RMSE/TTC/성공률, JSON 구조/실행 준비 검사, 명시적 미구현 adapter, doctor, unittest 실행기를 작성. 지도/경로/출발 위치 및 시나리오 필수값은 null로 보존. 제어기/실제 주행/ROS2/OpenSCENARIO는 구현하지 않음.

첫 테스트 명령: 번들 python.exe -X utf8 -S scripts/run_tests.py. 25개, 0.632s, OK, exit0. CARLA/rclpy 없이 import하는 별도 프로세스와 잘못된 설정 CLI 종료 코드를 포함.
git init -b main 실행 성공. 전역 작성자/원격/커밋 없음. doctor의 Git 조회는 호스트와 샌드박스 계정 차이로 dubious ownership(exit128) 발생. 연결된 루트에만 명령 단위 -c safe.directory를 추가해 해결; 전역 설정 변경 없음. 잘못된 scenario kind가 목록인 경우 예외 대신 오류 목록을 반환하도록 보강하고 테스트 입력 추가.

## 2026-09-06 M0-3: 최종 코드 검사 및 기록

2026-09-06 23:57:53+09:00부터 최종 코드 검증. 정확한 실행기/명령/작업 경로/출력은 m0_verification.txt에 저장, 환경은 m0_environment.json에 저장. 결과:

- 프로젝트 밖에서 절대경로 run_tests.py: 25 tests, 0.559s, OK, exit0. 실패/오류/건너뜀0.
- doctor.py: root_read_write=true, exit0. 현재 Python carla/rclpy/srunner 미발견. 서버 접속 시도 없음.
- check_config.py --draft: DRAFT VALID (not runnable), exit0.
- check_config.py: CONFIG NOT READY, exit2. map/route/spawn/map_route_verified, 신호 경계/빨강 지속시간, 앞 차량 spawn/속도 미설정 차단.
- Git status: main, no commits, 신규 파일 untracked; check-ignore: 수업 원본/.env/mock 결과/서버 실행 파일/tmp 렌더 제외; remote: 빈 결과, exit0.
- 코드/설정18개 파일의 SHA256를 증거 파일에 기록. 커밋 해시가 없는 현재 버전을 식별하기 위한 자료이며 성능 결과가 아님.

STATUS/NEXT_ACTIONS와 문서를 결과에 맞게 작성. 실제 CARLA/ROS2/OpenSCENARIO는 NOT_RUN, results에는 README만 있음. 학생 다음 행동은 터미널에서 M0 테스트1회 실행 후 결과 전달. 큰 설치/시스템 변경/GitHub/push/다른 프로젝트 수정 없음.

## 2026-09-07T00:00:26.903323+09:00 M0-4: 문서 포함 마감 검사

필수 경로31개 존재, 검증한 코드/설정 해시18개 일치, results는 README만 존재, Git lock 없음 확인. 최종 git status exit0: main/no commits, STATUS.md와 NEXT_ACTIONS.md를 포함한 신규 파일은 untracked. 코드 변경 없이 문서만 추가했으므로 테스트 중복 실행은 하지 않음.

## 2026-09-07T00:32:15.711296+09:00 M0-5: 학생 재실행 확인과 M1 준비 문서

사용자 요청: 학생 제공 이미지의 M0 결과 확인, 상태 문서/Git 확인, 큰 설치 없이 학교 환경과 M1 확인 사항 정리. AGENTS/PROJECT/STATUS/NEXT_ACTIONS 및 관련 환경/수업/결정/개발 기록을 읽고 이어서 수행.

첨부 이미지 codex-clipboard-8e9d4136-f2db-40ed-bfdb-e0e26fb26220.png에서 Windows PowerShell의 번들 Python 및 스크립트 절대 경로 실행, Ran 25 tests in 0.382s, OK와 프롬프트 복귀를 시각 확인했다. 화면에 종료 코드/실행 시각은 없어 추정하지 않았다. 이미지 수신/검토일은 2026-09-07. 이미지 자체를 저장소로 복사하지 않았고 테스트 성공 사실만 기록.

생성: docs/M1_PREPARATION.md (학교 문의문, 답변 항목/결정 영향, 분기, M1 단계별 증거, 짧은 behavior 학습 예). 갱신: STATUS.md/NEXT_ACTIONS.md/docs/ENVIRONMENT.md/docs/COURSE_REQUIREMENTS.md. 학교 문의는 전송하지 않음. 설계/버전 선정 변경이 없어 DECISIONS 기존 결정을 유지.

검증: 번들 git.exe -c safe.directory=<연결 루트> status --short --branch 및 remote 실행 모두 exit0. main/no commits, 신규 파일 untracked, remote 없음, .git 잠금 파일 없음. Python 읽기 검증에서 기존 m0_verification.txt의 코드/설정 18개 SHA256 모두 일치, 변경 문서5개 UTF-8 재읽기 통과. 명령 실행은 아래 PowerShell→번들 Python 표준라이브러리 검사로 수행했고 exit0 확인. 코드 변경이 없으므로 unittest는 이번 세션에서 다시 실행하지 않음(NOT_RUN); 학생 이미지의 PASS와 기존 자동 검증을 구분. CARLA/ROS2/OpenSCENARIO 실행 NOT_RUN. 설치/다운로드/시스템 변경/GitHub/커밋/push 없음.

다음 학생 행동 하나: M1_PREPARATION.md의 문의문을 수업에서 안내한 조교/교수님 채널에 보내기. 답변이 오면 다음 요청에서 전달.

## 2026-09-08T09:21:06.413366+09:00 프로젝트 경로 변경 확인

현재 루트: `C:\Users\thk06\OneDrive\Desktop\2026-2-2\프로그래밍프로젝트-Codex\Codex`. 이전 상위 폴더 이름이 프로그래밍프로젝트-Codex로 변경됨. 이 경로를 명시한 터미널 실행과 문서 쓰기/재읽기로 접근을 확인했다. 세션의 기본 작업 경로는 여전히 이전 위치여서 명시적 workdir가 필요했다. 새 경로가 세션의 기존 쓰기 허용 목록에 반영되지 않아 이 문서 갱신 명령에 한정한 권한 승인을 사용했다. 앱의 기본 경로나 지속 권한 설정을 변경한 것은 아니다.

README/NEXT_ACTIONS/ENVIRONMENT의 현재 경로를 갱신했다. 과거 m0_environment.json/m0_verification.txt의 경로는 당시 증거로 유지. 기존 코드/설정 18개 해시 일치. 코드 변경 없음, 단위 테스트 및 CARLA 실행은 이번 작업에서 NOT_RUN.

검사 명령: Get-Location, Get-Content, git -c safe.directory=<현재 루트> status --short --branch; Python 표준라이브러리 SHA256/문서 재읽기 검사. Git main/no commits 확인. 현재 경로 수정 외 설치/코드/설정/커밋/push 변경 없음. 다음 학생 행동은 기존 학교 문의문 전달을 유지한다.

## 2026-09-10T18:18:13.423939+09:00: A 방향 및 조교 답변 문서 반영

사용자 승인: 기존 M0를 유지하며 직접 판단·제어, ROS2/OpenSCENARIO 통합, 반복 정량 평가 목표를 누락/과장 없이 문서에 반영. 코드/설치 작업은 범위 밖.
시작: AGENTS/PROJECT/STATUS/NEXT_ACTIONS 및 관련 문서/Git 읽기. main/no commits, 신규 파일 untracked. 이전 쓰기 허용 루트가 남아 명시적 새 workdir와 문서 갱신용 권한 승인을 사용.
수정 대상13개: README, AGENTS, PROJECT, ARCHITECTURE, STATUS, NEXT_ACTIONS, COURSE_REQUIREMENTS, M1_PREPARATION, ENVIRONMENT, TEST_PLAN, DECISIONS, SOURCES_AND_LICENSES, 본 로그. 과거 문의/결정/환경 자료는 역사 기록으로 보존하며 현재의 필수 여부 대기 안내를 갱신.
출처 구분: 사용자 전달 조교 답변/사용자 목표와 A 선택/과거 공식 자료 조사. Humble은 권장, 장비는 미확보, AI와 제출 상세는 미정. 원문 작성일을 몰라 면담 상대 날짜를 환산하지 않음.
검증: 정확한 문자열 위치 확인, 쓰기 전 동시 변경 검사, 문서 UTF-8 재읽기, 코드/설정/과거 증거 해시 비교. 기존 코드/설정18개 해시 일치. 테스트 재실행 NOT_RUN, 실제 CARLA/ROS2/OpenSCENARIO NOT_RUN. 설치/다운로드/commit/push 없음. 다음 행동은 설치 없는 A 호환성 조사 요청.

마감 검증 2026-09-10T18:18:13.911399+09:00: 문서13개 쓰기/재읽기 PASS. M0 코드/설정18개 해시 일치, 소스/스크립트/테스트/설정/과거 증거 변경 없음. 새 테스트 실행 없음.

## 2026-09-10T18:31:11.177759+09:00 설치 없는 호환성 조사

작업: 기존 문서/Git 상태를 읽고 공식 릴리스·태그·wheel 목록·의존성·ROS 플랫폼 자료 비교. 명령: Get-Content, git --no-optional-locks -c safe.directory=<현재 루트> status --short --branch, Get-ChildItem .git -Filter *.lock -Recurse, 번들 Python -X utf8 -B - 로 문서 쓰기/재읽기와 SHA256 비교. Git 조회 exit0, main/no commits/untracked, lock 출력 없음. 보고서 신규 및 상태/다음 행동/환경/출처/결정 갱신. 18개 코드/설정 해시 일치. 테스트 재실행 NOT_RUN, 실제 CARLA/ROS2/SR NOT_RUN, 설치/다운로드 실행 없음. 일부 웹 경로 접근 실패는 공식 태그 소스와 대체 공식 문서로 보완, 실패 페이지는 읽었다고 하지 않음. 새 루트가 세션 쓰기 목록 밖이므로 문서 갱신 명령 한정 권한 요청을 사용함.

## 2026-09-10T19:20:54.365739+09:00 집 데스크톱 검토

작업: 사용자 제공 집 데스크톱 사양과 공식 CARLA/ROS/SR/WSL 자료를 비교해 D1/D2/D3 선택안 기록. 명령: Get-Content, git --no-optional-locks -c safe.directory=<현재 루트> status --short --branch (exit0, main/no commits/untracked), Get-ChildItem .git -Filter *.lock -Recurse (출력없음), 번들 Python -X utf8 -B - 문서 쓰기/재읽기와18개 SHA256 대조. 저장 후 문자열 재읽기 PASS, 코드/설정 해시18개 일치. 실제 데스크톱에 접속/실측하지 않음. 테스트/설치/서버/통합 NOT_RUN. 새 루트 문서 쓰기만 한정 권한 요청; 기존 기록 보존.


## 2026-09-10: D1 최소 검증 및 D2 전환 계획
AGENTS/PROJECT/STATUS/NEXT_ACTIONS, 호환성/결정/개발 기록과 Git를 읽고 공식 WSL 위치/네트워크, CARLA 동기 실행, Humble/SR 자료 확인. Get-Content 및 git --no-optional-locks status --short --branch 조회 exit0, main/no commits/untracked, .git *.lock 출력 없음. 같은 대화의 실측값을 출처로 사용하며 이번 하드웨어 재측정은 하지 않음.
D1_VALIDATION_PLAN.md 신규 작성, STATUS/NEXT_ACTIONS 최신 안내 추가 및 과거 기록 보존, DECISIONS/본 로그 누적. 문서만 갱신하고 파일 내용 재읽기 및 변경 대상 외 SHA256 일치 검사를 수행하는 명령을 사용. 실제 결과는 도구 출력에 기록. 코드/설정 수정 없음. 단위테스트·CARLA·ROS2·SR NOT_RUN. 다운로드/설치/시스템 설정/프로젝트 복제/커밋/push 없음.


## 2026-09-10: D1 1차 설치 전 체크리스트 확인
필수 문서/계획/Git 재읽기 exit0(main/no commits/untracked, lock 없음). 22:45+09:00 CIM 디스크/선택 기능, 경로 존재, .wslconfig, TEMP 드라이브, TCP2000/2001 대기, VC++ 런타임을 읽기 조회(exit0). 번들 Python -B -c 버전 조회 exit0(3.12.14 x64). 공식 HEAD/릴리스 API/PyPI JSON으로 설치파일 크기 확인(exit0). Python3.10.11 설치파일도 HEAD 조사했지만 최종 진단 설치 후보에서 제외.
원격 ZIP 메타데이터 진단은 요청 범위 최대2MiB/ResponseHeadersRead로 제한했으나 HTTP206 대신200 수신, 본문 읽기 전 예외·연결해제(exit1). 미확정 해제 크기를 성공으로 표시하지 않고 후속 승인된 다운로드 후 목록 조회로 진단 계획 변경. D1 호환성 실패 아님.
체크리스트/메타데이터 JSON 신규 및 STATUS/NEXT_ACTIONS/계획/결정/본 로그 갱신. 설치/대용량 파일 저장/설정/재부팅/프로젝트 복제/커밋/push 없음. 문서 재읽기·JSON 파싱·src/scripts/tests/config SHA256 전후 비교 명령으로 검증. 단위테스트 및 실제 CARLA/ROS2/SR NOT_RUN.


## 2026-09-10 22:53~23:05: 승인된 D1 1A
AGENTS/PROJECT/STATUS/NEXT_ACTIONS/체크리스트와 Git/lock/디스크 읽기 후1A수행. curl 공식ZIP 다운로드 exit0(7,812,252,810bytes). Python zipfile32,841항목/18.066GiB/경로검사/예산PASS, SHA256기록·CRC해제 exit0. 격리venv/pip wheel해시검사/import exit0. Windows 서버PID10664 시작, 실제 초기Town10HD_Opt였고 API로Town02 전환. 최초/재검증은 삭제판정 exit1, snapshot/actor목록/get_actor 불일치 진단 exit0, 판정 수정 후최종140frame/이동·정지/삭제/복원 PASS exit0. 상세명령·시각·실패/최종JSON은 docs/D1_1A_RESULT.md. 원본 실패는 보존.
기존25 tests PASS(exit0), 진단 모듈 CARLA 미로딩 import PASS. 실행경로로 PID확인 후이번서버만 종료. 마감 C:27.23/D:136.00GiB. WSL/방화벽/드라이버/시스템설정/재부팅 변경 없음. 문서·새 진단코드·실제JSON증거 기록, 본체src/config 수정 없음.1A완료와M1/WSL/ROS2/SR미실행을 구분. 다음은1B승인 여부결정.

## 2026-09-11: Notion 상세 진행 기록 작성
사용자 요청에 따라 기존 과목 페이지의 기록 경계 안에 상세 문서 4개를 생성했다. 목표·수업 근거·설계·완료 기준, 기술 호환성·D1/D2·실측·설치 예산, 개발 연대기·실패 원인·1A 실제 결과, 후속 단계·전환 조건·Git/GitHub/Notion 역할을 정리했다. 근거는 프로젝트 Markdown과 1A JSON이며 실제 실행일 2026-09-10과 문서화 날짜를 구분했다.
상위 페이지 https://app.notion.com/p/3ce5985bbc7d81969642dac929cfc928 의 진행 현황/다음 할 일/개발 로그/결정만 부분 수정. 기존 9월 7일 기록·과목 속성·완료 후 정리 양식 보존. 하위 페이지 4개의 ID는 3d85985b-bc7d-812b-ab73-d3d07408f4ad, 3d85985b-bc7d-81df-a7d2-de2506e35eb0, 3d85985b-bc7d-8189-883e-ee64578a6bd1, 3d85985b-bc7d-8170-836d-f2a0833328a9.
검증: Notion create_pages/update_page 성공 응답 후 상위/하위 총 5페이지 fetch로 저장 내용·목차·부모 경로 확인. 파일명이 웹 주소로 자동 변환된 표시를 인라인 코드로 보정. PowerShell Get-Content 및 git status --short --branch exit0, main/no commits/untracked. 문서만 변경하므로 단위 테스트와 CARLA 재실행 NOT_RUN. 설치·다운로드·WSL·시스템 변경·GitHub 생성/commit/push 없음. 다음은 상세 문서 04 확인; 1B 미승인, D1 최종 확정 보류 유지.

## 2026-09-11 11:03: 1B 승인 전 재점검
CIM 첫 제한 환경 조회 접근 거부, 읽기 전용 제한 밖 재조회 exit0. C:21.790/D:135.763 GiB, WSL 관련 기능 비활성. 공식 API/HEAD 크기 확인 exit0. D1_1B_PREAPPROVAL.md에 변경·재부팅·스왑·D:40/C:6 예산 기록. C: 잔여 기준 미달로 보류. 1B 설치/1C 연결 단계 구분 정정. 문서만 변경; 설치·시스템 변경·테스트/CARLA 실행 없음. STATUS/NEXT_ACTIONS 갱신.


## 2026-09-11 11:12 +09:00 공간 확보 후 재확인
사용자 공간 확보 완료 알림 후 Get-PSDrive C,D 읽기 조회(exit0). C:65.337 GiB(70,154,866,688bytes), D:135.763 GiB(145,774,198,784bytes). 기존 1B 추가 예산 C:6/D:40 GiB 차감 시 C:59.337/D:95.763 GiB로 잔여 기준20/25 GiB 모두 통과. 이전 C: 공간 부족 보류 사유 해소. 실제 설치 크기 확정이나 설치 승인은 아님. WSL 기능은 이번에 재조회하지 않았으며 이전 비활성 기록과 구분. 설치·설정·삭제·이동·CARLA 실행 없음.


## 2026-09-11 11:14~11:17: 승인된 1B Windows 단계
공식 파일2개 다운로드/해시/Microsoft 서명 PASS, 사용자 .wslconfig D:스왑4GB 생성. 관리자 helper로 MSI exit0, VMP DISM exit3010(재부팅 필요), 기능 Enabled 및 WSL파일2.7.13.0 확인. 자동 재부팅 없음. Ubuntu는 이미지 준비만 완료, 사용자 재부팅 후 기존 승인 범위로 설치 계속. scripts/install_1b_windows.ps1 구문 PASS, JSON/설정/문서 재읽기. 상세 docs/D1_1B_RESULT.md, 관리자 결과 JSON 보존. C:64.258/D:135.184 GiB. 1C/ROS2/SR/방화벽/본체 코드 변경·테스트 실행 없음.


## 2026-09-11 재부팅 후: Ubuntu·Python·일반 계정 준비
실제 LastBootUpTime 11:20:50.5+09:00, VMP InstallState1(Enabled), WSL2.7.13.0/status exit0. 설치 전 배포판 없음(exit4294967295). WSL help가 옵션을 출력하면서 exit4294967295 반환, 한국어 표시 깨짐은 ASCII 옵션/등록 정보와 실제 결과로 보완.
Ubuntu 이미지 공식 SHA256 재일치, 대상 부재 확인 후 wsl --install --from-file D:\WSL\downloads\ubuntu-22.04.5-wsl-amd64.wsl --location D:\WSL\Ubuntu-22.04 --name Ubuntu-22.04 --version 2 --no-launch 실행 exit0. Lxss BasePath D:\WSL\Ubuntu-22.04, Version2 확인. Ubuntu22.04.5 x86_64, Python3.10.12.
apt-get update 목록47.7MB. apt-get --assume-no --no-install-recommends install python3-venv python3-pip에서 다운로드11.2MB/추가10.1MB, 신규6·필수 Python 의존성 갱신5·삭제0·138개 미갱신 확인. assume-no exit1은 의도된 중단. 예산 확인 후 -y로 같은 패키지 설치 exit0. 전체 업그레이드 없음. 최초 dpkg-query 미설치 패키지 exit1은 설치 전 상태이다.
python3 3.10.12/pip22.0.2/venv·ensurepip import PASS, dpkg --audit 출력 없음. D:\WSL\swap.vhdx 존재 및 Linux swapon SIZE4294967296bytes(4GiB) 활성. 동적 스왑 VHDX 파일 Length37,748,736bytes는 논리용량4GiB와 다르다. Ubuntu ext4.vhdx 측정 당시1,790,967,808bytes. C:63.705/D:133.481GiB(사용자 venv 생성 전).
사용자 선택 taeho 수신 후 adduser --disabled-password --gecos 빈값 및 기본 WSL 일반 그룹 adm,cdrom,sudo,dip,plugdev 추가. wsl --manage Ubuntu-22.04 --set-default-user taeho 성공. 실제 기본 whoami taeho. /home/taeho/.venvs/carla-project를 해당 계정으로 생성, Python3.10.12/pip22.0.2/pip check PASS(exit0), 소유권 taeho:taeho.
passwd taeho만 실행하는 로컬 대화형 창 PID25384를 열었다. 비밀번호 수집/로그/해시 조회 없음. 최초 상태 조회 L(잠김)로 아직 로컬 입력 대기, 후속 P 확인 전 전체 완료로 표시하지 않는다.
로컬 문서 기록 명령에서 따옴표 구문 오류(exit1)가 한 번 발생했고 해당 명령은 실행되지 않았다. here-string으로 수정하여 기록. 설치 실패와 구분한다.
1C/CARLA/ROS2/SR/방화벽·미러 네트워크/전체 프로젝트 복제 미실행. 본체 src/tests/config 수정 없음. 일반 계정 환경 검증은 수행했으며 프로젝트 unittest/CARLA는 NOT_RUN.


## 2026-09-11 1B 최종 완료
로컬 비밀번호 입력 후 passwd --status taeho가 P(설정됨)를 반환(exit0). 비밀번호 문자열이나 해시를 읽지 않았다. 이전 L 상태는 입력 대기 당시 기록. WSL2/Ubuntu22.04/Python3.10/사용자venv/pip/기본 일반 사용자/D:배포판과4GiB스왑 활성 검증 모두 완료. 마감 C:63.739/D:133.419GiB. 1B PASS,1C·ROS2·SR·CARLA 실행 NOT_RUN 및 방화벽 변경 없음. 본체 폐루프 완료나 D1 최종 확정으로 해석하지 않는다.

## 2026-09-12 GitHub 비공개 첫 업로드 준비
사용자 요청으로 Programming-Project 비공개 저장소 생성/첫 커밋 업로드 승인 확보. 필수 문서·Git·lock 읽기, main/no commits/remote 및 작성자 없음 확인. GitHub connector/gh 없음. Browser 스킬로 사용 가능한 브라우저 확인: Codex 브라우저만 있으며 github.com/new에서 로그인 화면. 로그인 정보를 추정하거나 비밀번호/토큰을 수집하지 않았다.
번들 Python -X utf8 -S scripts/run_tests.py:25개 PASS,0.219초. git ls-files --others --exclude-standard 기반 파일 크기 확인, 최대 약50KB. 대표 토큰/개인 키 패턴 rg -l 결과 없음(exit1은 일치 없음). README의 최신1A/1B 상태 보완, .gitignore MSI/WSL/VHD/VHDX 제외 추가. 문서/무시 규칙만 변경하고 기존 코드 보존. GitHub 생성·commit·push는 로그인 전 미실행, 자동 업로드 미설정. 사용자 로그인 후 기존 승인으로 계속.

## 2026-09-12 발표용 자료 확보·기록 방침

사용자 제안에 따라 문서 방침 반영. 필수 문서/ARCHITECTURE/TEST_PLAN/types.py/behavior.py 및1A JSON 항목을 읽고 현재 자료형/순수 판단 함수/본체 adapter/Controller와1A 진단 경계를 확인. 시작 Git main...origin/main, 미커밋 변경·lock 출력 없음.
PRESENTATION_EVIDENCE_PLAN.md 신규: 우선순위, 단계별 자료 확보, 설계/구현/검증 표기, 실제 렌더링 촬영, run_id/frame 기반 영상·로그 연결, 정량 그래프/결측/실패 보존, GUI 후순위, 저장 위치/대용량 원본 분리. AGENTS/PROJECT/ARCHITECTURE/TEST_PLAN/STATUS/NEXT_ACTIONS/DECISIONS 연결. 기능 코드/설정 변경 없음. 1C는 사용자 요청으로 보류. 문서 diff·공백 검사와 참조 파일 존재로 검증; unittest·CARLA·새 시각자료 제작 NOT_RUN. GitHub/Notion 갱신·commit/push 없음.

## 2026-09-12 1C 승인·실행 완료

WSL venv carla0.9.16 설치 exit0. Windows/WSL API 조회 성공, 방화벽 변경 없음. 신규 carla_wsl_probe.py로 Town02 차량 및 RGB320×180,300tick 반복3회 PASS. 초기1회 설정 문자열 비교 FAIL: None 시간 간격의 비정상 문자열 관측, 실제 속성 비교로 수정 후 재검증. 실패 원본 유지. 50tick 의도적 KeyboardInterrupt 정리 PASS, 자신의 서버 재시작 후300tick PASS. 서버 종료. PNG16장과 원본/통합 JSON 확보. 상세 D1_1C_RESULT.md. unittest 직접 호출 src경로 오류3개/exit1 후 기존 scripts/run_tests.py25개 PASS/exit0. 기존 문서 변경 보존, GitHub/Notion 업로드 없음. M1/ROS2/SR 미실행.

## 2026-09-12 GitHub 첫 코드 업로드 완료
브라우저에서 thk0631/Programming-Project의 Private 표시와 사용자 초기 커밋27688627e0124ef295caa313d434482a81e1ec61(README만)을 확인했다. 저장소를 중복 생성하지 않았다. 기존 Git Credential Manager 인증으로 fetch exit0. 원격 초기 커밋에서 작성자 thk0631 및136639603+thk0631@users.noreply.github.com 확인, 이 저장소 로컬 설정만 적용.
원격 초기 커밋을 부모로 main을 연결하고 read-tree로 index만 초기화해 로컬 파일 보존. README의 원격 과목 설명도 보존. 명시한 프로젝트 파일54개 stage, git diff --cached --check PASS. 첫 코드 커밋7ee5301 생성 및 push -u origin main exit0. 강제 push/이력 삭제/전역 작성자 변경 없음. LF/CRLF 경고는 Git 줄바꿈 안내이며 실패 아님. 후속 문서 커밋으로 업로드 완료 상태를 갱신한다. 1C/CARLA/WSL/ROS2/SR 실행 및 설정 변경 없음. 지속 자동 업로드는 미설정.

## 2026-09-14 중단된 M1 개발 이력 사후 복원

사용자 요청으로 새 개발을 중단하고 fa7a84e HEAD와 working tree(조사 시작 수정9/신규11)를 비교했다. M1 본체는 HEAD에 없으며 미커밋 상태다. 현재 소스, 실행 manifest/result/samples, 같은 작업의 이전 commandExecution/fileChange 기록을 구분하여 docs/M1_DEVELOPMENT_RECONSTRUCTION_2026-09-14.md 및 M1_HISTORY_EVIDENCE_2026-09-14.json에 정리했다. 사후 추출한 대화 도구 출력은 당시 저장 원본과 구별한다.

10km/h는723표본/최종 result 없음과 method JSON 직렬화 예외(H). 20km/h 첫 시험은 MAE0.501891 및 시점복원 FAIL, 수정 후 개발1회 MAE0.147175/종점0.249642/정리 PASS. 원본 재계산 일치. Controller의 이전 내용은 메모리에서 역패치해 당시 해시 일치 확인. bool 구독값 처리·PI 누적 초기화 조건·시점 수치 비교의 이유와 한계를 기록했다. 마지막 의도적 충돌 진단은 이벤트 frame214145/상대144/정리 PASS이며 정상 주행 성과와 분리한다. 지도 최종 복원·초기 서버 종료 원인 미확인, 마지막 서버 도구 출력 CARLA_EXIT=0 확인.

현재 runner는 마지막 PASS 해시와 다르고 CLI/테스트도 이후 보강됨. 기존31개/32개 시험 PASS는 H에서 확인, 현재34개 시험 재실행은 하지 않음. 최종 정상3/편차2/중단1 및 PASS 실행의 저장 영상은 미완료. 감사 중 읽기 재계산 명령의 manifest 키 가정 오류(exit1)를 로그 목표값 사용으로 정정(exit0); 원본 영향 없음. 이번에는 상태 문서와 감사 기록만 작성하고 소스·설정·시험 원본 보존, CARLA/설치/시스템 설정/commit/push 없음. STATUS/NEXT_ACTIONS의 미착수 표기를 과거로 보존하고 개발 시험 진행 상태로 정정했다.

## 2026-09-14 M1 재개 범위 계획
사용자 이력 검토 완료 후 필수 문서·Git/HEAD/lock을 읽기 확인. docs/M1_RESUME_SCOPE.md 작성, STATUS/NEXT_ACTIONS 갱신. A 준비검증부터 단계별 제안, 정상3/편차2/중단1 및 촬영 조건 고정, 직선/곡선·지도 복원·중단 방식의 검증 경계 명시. 코드·설정 수정/테스트/CARLA/설치/commit/push 없음. HEAD fa7a84e 유지. 계획 문서만 검토하고 실행은 보류.

## 2026-09-14 M1 재개 A — 기존 시험 실행과 정적 검토

Windows Python3.12.14에서 기존 실행기 -B -X utf8 -S scripts/run_tests.py:34개 PASS/0.233초/exit0. 마지막 PI 및 평가 회귀 시험2개도 실행 확인. runner/CLI 직접 테스트는 기존 suite에 없음. 종료 finally의 지연 충돌 판정, 진단 증거의 PASS 조건 미연결, 정리/JSON 예외, CLI 입력과 해시/실제 속도 인자 기록 보완 목록을 docs/M1_RESUME_A_RESULT.md에 기록. 이는 정적 검토이며 CARLA 장애 재현은 아님. 이전 감사의 보호 대상269개 해시 일치. 코드·설정·기존 테스트 수정/설치/CARLA/commit/push 없음. STATUS/NEXT 갱신, B/C 전 최소 보완안 검토 권장.

## 2026-09-14 C 전 최소 수정·회귀 시험안

필수 문서·Git 상태·runner/CLI/Adapter를 읽고 M1_PRE_C_FIX_PLAN.md 작성. 종료 지연 충돌의 최종 판정, 진단 유효성 검사와 과거 증거 한계, 정리/저장 오류 누적, CLI 경계 입력, CARLA 없는 R01~R14 회귀 시험 구체화. 소스3개·신규 시험2개를 제안하되 구현하지 않음. Controller/경로/평가 기준 유지. STATUS/NEXT 갱신. 코드·설정 수정/테스트 실행/CARLA/설치/commit/push 없음. 기존34개 PASS는 A 당시 실측으로 구분.

## 2026-09-14 C 전 최소 보강 구현·회귀 검증

사용자 승인으로 runner.py/m1_adapter.py close/run_m1.py와 신규 test_m1_runner.py/test_m1_cli.py 구현. 먼저 대역 회귀 시험으로47개 중 실패5·오류2(0.435초,exit1)를 확인하고 종료 판정·정리·진단·CLI 보강 후47개 PASS, 확장62개 PASS, 마지막 부분 로그 쓰기 실패까지63개 PASS(0.775초,exit0). 전체 최종 출력은 M1_PRE_C_TEST_EVIDENCE.json, 설명/시험 매핑은 M1_PRE_C_FIX_RESULT.md. 주행 평가 대역 사용을 명시하고 실제 CARLA 성과로 분류하지 않음.

마지막 충돌·close 이벤트를 최종 판정에 반영, 제동/정리/저장 오류 단계별 보존, 무효 진단은 연결 전 차단, 수동 중단과 계획 주입을 명시적 flag로 구별. prepare/listen/callback/Controller/route/evaluation 변경 없음. manifest 저장 재배치로 실제 cruise override도 저장 전에 반영된 작은 계획 차이를 보고서에 기록. 기존 감사269개 중 승인 소스3개만 변경/266개 일치. 기존 진단 JSON 새 검사 PASS는 읽기 검증이며 현재 코드의 실제 접촉 검증은 아님. 설치/CARLA/WSL 실행/commit/push 없음. HEAD fa7a84e, staged 변경 없음. B/C 실측 보류.

## 2026-09-14 승인된 C 개발 주행1회·지도 복원 실패와 복구

WSL 시작 후 Ubuntu22.04.5/Python3.10.12/carla0.9.16/게이트웨이172.29.80.1/스왑4GiB 활성 확인. 기존 Windows CARLA0.9.16 렌더링 서버PID33056 시작, 초기Town10HD_Opt/차량·보행자·센서0 및 시작 설정/시점 저장. Town02에서 기존 run_m1.py --speed-kmh 10 --capture를1회 실행, exit0/PASS.724표본/MAE0.043415/종점0.249504/충돌0/정리PASS. PNG377장171.43MiB,362장 주행frame와시각 일치. 본체33파일 세션 전후 해시 동일, 과거 원본 보존.

시작 지도 복원 요청에서30초timeout/세션exit1. 프로세스 및포트 부재·서버exit3 확인, 관련 Application 이벤트/로그 원인 근거 없음. 추가 주행 없이 서버1회 재시작PID2408, 기본Town10HD_Opt 확인 후 저장된 설정·날씨·시점 복구RECOVERED/exit0. 최초FAIL과복구를분리. 최종 재조회는 자동승인검토 모델용량초과로거부, 우회하지않고마지막확인18:55:02상태로보고. Windows/WSL Git표시차이원인미확인,설정변경없음. 상세 M1_C_2026-09-14_RESULT.md/SUMMARY.json,원본 results/m1/c-20260914-10kph-01. 최종반복/설치/commit/push없음. 주행한번완료,다음은지도전환/세션종료방침검토.

## 2026-09-14 C 복원 실패 증거 분석·종료 방침 제안

C 원본 helper/시작/결과/복구 JSON을 읽어 객체 정리 후 복원 구간의 timeout과 서버exit3을 대조했다. 호출별 단계/traceback이 없어 load_world 자체로 단정할 수 없는 한계를 M1_MAP_RESTORE_ANALYSIS.md에 명시. Town02 전용 운영·종료 시 불필요한 지도 재로드 생략을 미적용 제안으로 제시. D0 기존 로그 보강 후 필요할 때만 별도 승인 D1 빈 월드 왕복1회 제안. CARLA 접속/시험·코드 수정·설치·commit/push 없음. 과거 PASS/FAIL/RECOVERED 보존.


## 2026-09-14 D0 결과 반영·Town02 전용 운영 계획

CrashContext의 C PID33056/접근 위반과 C 결과 JSON을 읽기 재확인. D0 dump 시각18:52:06 및 Windows 이벤트 조회 결과는 직전 D0 확인으로 출처 구분. M1_TOWN02_OPERATION_PLAN.md 작성, STATUS/NEXT 및 기존 복원 분석에 최신 안내 추가. 주행별 Town02 정리/복원과 세션 종료 정책 분리, 정상3회+편차2회+수동 중단1회 유지, 지도 왕복 진단은 조건부 보류. 운영 계획은 미적용이며 Controller/경로/평가 수치 불변. 문서만 수정하고 테스트/CARLA/설치/commit/push 없음.


## 2026-09-14 Town02 실행 전 준비안 구체화

C helper/runner/CLI/adapter 정적 검토 후 신규5파일 및 P01~P12 검증안 작성. 고정IP/PID 및 종료 지도 재로드 제거, 전경 동일 프로세스 실행/읽기 전후검사/출력 오류 판정 책임 분리 제안. 수동 중단 원본 INTERRUPTED 정정,200MiB 주기검사 한계와 별도 종료 용량 확인 명시. 문서만 수정; 코드/설정/테스트 실행/CARLA/설치/commit/push 없음.


## 2026-09-14 Town02 신규5파일 구현·오프라인 검증

준비안 승인 후 시작PS/세션wrapper/읽기adapter/시험2개 구현. 기존33파일 C해시 불변. 초기87개→보강 후92개 unittest OK(2.177초), PS23검사 PASS. 모든 CARLA/서버 호출은 대역, PID123/exit3/disk full은 시험값. 실제 서버 실행/접속·WSL기동·설치·commit/push 없음. 상세 M1_TOWN02_PREFLIGHT_RESULT.md, 증거JSON. 최종 실측 승인 대기.


## 2026-09-14 N1 실제 실행 승인 범위 정리

현재 시작/세션 코드와 기존92개/PS23개 검증 기록 대조, 기존33+준비5파일 해시 일치 확인. N1 승인안 작성: 기존 서버 무조작, 새 서버 최대1회 및 준비 통과 시 정상 첫1회, 기존 합격 수치/촬영/정리·복원 유지. 실패 시 중지·제한된 기존 crash 자료 읽기만, 재시작·지도재로드·코드수정 제외. 현재 문서만 갱신, CARLA/WSL기동/시험/설치/commit/push 없음.


## 2026-09-14 승인된 N1 준비 중 WSL 권한 오류로 중지

PlanOnly exit0/프로세스·포트0/C59.52GiB·D133.31GiB 및38파일 해시 일치. wsl --list --verbose가 E_ACCESSDENIED 반환, WSL 단독 exit는 미수집(동일 셸 후속Python0). 사용자 실패시 중지 조건에 따라 권한상승/재조회/기동/시험 없이 종료. 서버시작0/주행0/N1 NOT_RUN. 원인 계층 미확인. 상태 문서/차단결과MD·JSON만 기록, 코드/설정/설치/commit/push 없음.


## 2026-09-14 WSL E_ACCESSDENIED 읽기 진단

동일 wsl --list --verbose/번들Python 비교: 제한환경4294967295/E_ACCESSDENIED, require_escalated 환경0/Ubuntu-22.04 Stopped WSL2. 출력UTF16LE·내부반환코드 직접수집. 기존 WslService Running. 실행 권한 경계 관련 실패로 좁혔고 정확한 Windows 접근 검사 원인은 미확인. WSL/CARLA 시작·설정/설치/N1재시도/코드/commit/push 없음.38파일 해시 동일. MD/JSON 증거와 상태 문서 기록.


## 2026-09-14 N1 허용 권한 재개·PowerShell 직접 실행 차단

기존 서버/포트0 및38파일 해시 통과. Ubuntu 실제시작/버전/주소/공간 통과. 셸 command-v는powershell 경로 반환, 이어 wsl --exec powershell.exe Get-Date는execvpe/No such file or directory/exit1. 사용자 조건대로 다른 방식 재시도 없이 중지. CARLA시작0/접속0/N1주행0, Ubuntu종료명령 없음. 코드/설치/설정/commit/push 없음. MD/JSON 증거 및 상태 갱신.


## 2026-09-14 WSL→PowerShell 호출 경로 읽기 진단

고정문자출력 비교4종: wsl직접basename exit1, 절대경로/셸/Python subprocess exit0. 현재 프로젝트와 같은 Python 실행 방식은 성공해 이전 차단이 Codex 준비 점검 방식에서 발생했음을 구분. 내부exec 탐색 원리 및 실제 서버 조회 전체는 미검증.38파일 불변. CARLA/N1재시도/코드/설정/설치/commit/push 없음. MD/JSON 근거와 상태 기록.


## 2026-09-14 N1 서버1회 시작·시각 파싱 차단

기존서버/포트0·38파일해시·환경/공간통과. 새서버PID22860 시작21:02:07,포트2000확인. 세션1회는Windows7자리소수초를Python3.10 fromisoformat이 거부하여exit1. API접속/runner/차량생성0,N1 NOT_RUN.21:03:30 PID응답확인후그대로유지. 실패 후코드/재시도/재시작/설정/설치/commit/push없음. 원본서버영수증과준비결과/오류발췌저장, 타임스탬프 회귀시험 공백 명시.


## 2026-09-14 서버 생성 시각 최소 수정안

실제영수증7자리 CreatedAt과 check_server/test코드 대조.2파일 변경안 및 T01~T12 계획 작성. 소수초를 자르지 않고 UTC초+100ns정수 비교, 잘못된입력 차단/PID·경로·포트검사 유지. 실제Python3.10과 기존전체시험을 후속검증으로 지정. 이번 문서만 갱신, 코드/시험/WSL/CARLA/N1재시도/설치/commit/push없음.38파일해시동일.


## 2026-09-14 시각처리2파일 수정·105개 회귀

Python3.10 실제7자리 fromisoformat 오류exit1 재현 후 parse_server_created_at 구현. UTC초+100ns정수 비교,명시적형식검증/오류라벨,기존식별검사유지. 신규13시험+기존92=105개 WSL12.202초/Windows2.959초 모두exit0. 승인2파일 외36개불변. 새해시증거 별도저장,기존원본보존. 서버/CARLA/N1/설치/설정/commit/push없음.


## 2026-09-14 기존서버 처리·N1 재개 계획

기존파일/영수증/시각수정결과를읽고현재38파일새해시일치확인. 기존PID22860은마지막관찰로만표시. 정확한소유권일치시재사용,없음/다른점유/상태불일치중지,새시작/종료/재시작제외하는N1정상1회승인안작성. 실제서버조회·CARLA접속/조작·WSL실행·N1재시도·코드수정·설치·commit/push없음.


## 2026-09-14 기존서버재사용N1 준비 Exec format 오류

소유권/38파일해시/환경공간통과후세션1회. Python subprocess의powershell.exe실행이Errno8/exit1로실패,API/주행0. 이전python-c성공과차이원인미확인. 실패후추가진단/재시도/서버시작종료재시작/코드설정설치commitpush없음. 결과문서/JSON/오류발췌보존.


## 2026-09-14 새서버승인재개·동일Exec format차단

사용자수동종료알림/이전exit0확인후새시작명시승인. PID2008새서버1회시작,셸경유세션1회exit1/Exec format. 실패후PID응답확인으로CARLA종료만의설명배제. API/주행0,N1 NOT_RUN. 서버유지,추가시도·코드/설정/설치/commit/push없음.38파일불변/원본증거및보고서보존.


## 2026-09-14 WSLInterop 등록 부재 실측

Python3.10/같은경로의성공·실패비교: 성공등록enabled/interpreter-init/MZ,실패등록부재. binfmt마운트및status존재하지만handler없음. 단순출력/실제check_server/절대경로함께errno8. import만의문제/호출방식만의설명수정. 관련설정/서비스읽기(systemdtrue,binfmt서비스조건skip),등록소실원인미확정. 서버조작/CARLA/N1/코드설정설치commitpush없음.38파일불변,진단MD/JSON보존.

## 2026-09-14 Windows 측 서버 확인 분리 후 호출 사전 점검

직전 승인 4파일 구현은 Windows 서버 확인/최종 판정과 WSL 담당 검증을 분리했다. 이번에는 새 PowerShell 7.6.5에서 관리 스크립트 로딩, 기존 WSL 환경·인수 전달·공간·코드 해시만 확인했다. 진단 명령 문자열 오류(exit1)는 명령 구성만 수정한 뒤 Windows/WSL 각각 exit0. 한글·공백·리터럴과 코드40파일 일치, 공간 기준 충족. CARLA 패키지는 메타데이터만 읽었으며 import하지 않았다. 서버 조회/조작·CARLA 접속·N1·코드/설정 변경·설치·commit/push 없음. 상세 M1_WINDOWS_CALL_PREFLIGHT_2026-09-14.md/JSON. 다음은 별도 승인된 기존 서버 신원 읽기 확인이며, N1은 NOT_RUN이다.

## 2026-09-14 22:03:40 KST 기존 Windows 서버 신원 읽기 비교

새 PowerShell7에서 기존 Get-M1ServerEvidence만 실행하여 종료 코드0/PASS. 기존 시작 기록과 PID2008, 생성 시각 2026-09-14T12:22:54.1647760Z, CARLA Shipping 실행 경로, 포트2000 소유자2008이 일치했다. 시작 기록 SHA256은 93993ac33e1cd28c5d01f1fba666411578756f4d19bb63b15228d3afd93886b1. 현재 지도·API 응답·주행은 조회하지 않았다. 서버 조작·WSL 호출·CARLA 접속·N1·코드/설정 변경·설치·commit/push 없음. 상세 M1_WINDOWS_SERVER_IDENTITY_2026-09-14.json. 상태/다음 행동 문서에 조회 시점과 검증 한계를 기록했다.
## 2026-09-14 N1 준비 진단의 -S 옵션 오류로 중지

승인된 기존 서버 재사용 N1 준비에서 코드40파일/서버 신원 검사가 먼저 통과했다. Codex가 작성한 읽기 진단 Python에 -S를 추가하여 site 초기화가 생략됐고, carla 메타데이터 조회가 PackageNotFoundError/exit1로 실패했다. 운영 Get-M1WorkerArguments의 -B -X utf8와 다른 진단 옵션을 쓴 작업 오류다. 직전 동일 가상환경에서 carla0.9.16 메타데이터를 확인했으므로 설치 제거로 단정하지 않는다. 사용자 조건대로 추가 시도 없이 중지. Windows 관리 스크립트 실행/실제 CARLA 접속/주행0, N1 NOT_RUN. 코드·설정·설치·서버 조작·commit/push 없음. 상세 M1_N1_SITE_PREFLIGHT_BLOCKED_2026-09-14.json. 다음 준비에는 운영과 동일한 옵션이 필요하다.
## 2026-09-14 기존 서버 부재로 N1 재개 중지

사용자가 진단 -S 제외 후 재개를 승인했다. 코드40파일 및 미사용 출력 경로 확인 후 Get-Process -Id 2008이 프로세스 없음으로 실패(exit1)했다. WSL 실행 전에 중지되어 -S 제외 후 패키지 재확인도 이번에는 수행하지 않았다. CARLA 접속/주행0, N1 NOT_RUN. 추가 조회/재시도/새 서버 시작/종료/재시작/코드·설정 변경/설치/commit/push 없음. 소멸 원인/시점 및 다른 서버 유무는 미확인. 상세 M1_N1_SERVER_ABSENT_2026-09-14.json.
## 2026-09-14 새 서버1회/N1 세션1회: 실제 지도 불일치

준비 PASS(기존 서버/포트0, 코드40파일, Python3.10.12/carla0.9.16, 공간). 새 서버 PID27484를 Town02 인수로1회 시작하고 기존 Windows 관리 스크립트를 정상1회 실행했다. WSL 실행 및 CARLA API 읽기 성공, 양쪽버전0.9.16. 실제 snapshot.map은 Town10HD_Opt여서 before_snapshot의 validate_snapshot에서 Session version/map mismatch/exit1. 버전은 일치하므로 직접 차단 원인은 지도 불일치다. drive_attempts0, 차량/센서 생성 및 촬영/주행0, N1 NOT_RUN(세션FAIL). 사후 Windows 서버 신원PASS. 지도전환/추가 API진단/재시도/재시작/코드·설정 변경/설치/commit/push 없음. Town02 인수가 실제지도에 반영되지 않은 원인은 아직 미확정. 원본 results/m1/n1-fresh-20260914-01 보존. 서버감독 세션84058은 서버 종료를 기다리며 유지한다.
## 2026-09-14 Town02 명시적 준비 최소 구현

사용자 승인으로 adapter/세션 호출/테스트3파일 변경. 준비 시에만 조건부 load_world('Town02') 최대1회, 반환 world 지도확인 후 기준 상태 저장. 예외/timeout/미확정 지도/기존 actor는 N1 차단. 주행 후 snapshot은 읽기 전용 유지. 관련56개, Windows/WSL 전체119개, PowerShell120+23검사 PASS. 코드37개 불변, 실제 서버/CARLA/N1/설치/설정/commit/push 없음. 새40파일 기준 M1_TOWN02_API_PREP_EVIDENCE.json, 상세 M1_TOWN02_API_PREP_RESULT.md. 과거 지도불일치 FAIL은 보존한다.
## 2026-09-14 N1 준비 명령의 변수명 충돌

코드40파일 기준 통과/Get-M1Environment 반환 뒤, 진단 $mode='NEW'가 기존 start_m1_town02.ps1의 Mode ValidateSet(PlanOnly,Start)와 충돌해 MetadataError/exit1. PowerShell 변수명 대소문자 비구분과 dot-source 범위를 고려하지 못한 Codex 진단 명령 오류다. 신원조회/WSL/CARLA/API 지도로드/N1/새서버시작0. 사용자 지시에 따라 수정 재시도 없이 중지. 코드/설정 변경/설치/commit/push 없음. 원문 M1_N1_MODE_PREFLIGHT_BLOCKED_2026-09-14.json 보존.
## 2026-09-14 22:52 KST 직접 실행 경로 복구1회 PASS

사용자 승인으로 scripts/run_m1_direct_recovery.py 및 tests/test_m1_direct_recovery.py만 신규 구현했다. 기존 Controller/Route/runner/평가/합격 기준/서버 시작 방식은 보존했다. WSL Python 관련17개 오프라인 시험 PASS(1.672s, exit0) 후 서버/포트 부재를 확인하고 기존 고정 스크립트로 서버PID19024 시작1회. 직접 Python 진입점으로 20km/h/동일 경로/capture=false 복구 시험1회 실행(exit0), 최종 N1과 구분한다. 초기 Town10HD_Opt → load_world('Town02') 1회 → Town02 확인 후 기준 저장 → 현재 runner → 저장/정리/복원 모두 PASS. MAE0.14895135197661208m/s, 종점0.2494585287075275m, 최종속도0,420샘플,충돌0. 마지막 성공 restoration, 예외없음, Town02 유지. 재시도/추가 코드 수정/설치/시스템 설정 변경/commit/push 없음. 상세 M1_DIRECT_RECOVERY_2026-09-14.md, 원본 results/m1/direct-recovery-20260914-01. 반복 안정성/최종 N1은 별도 승인과 검증이 필요하다.

## 2026-09-14 직접 복구 이후 남은 M1 범위 정리

기존 계획·실제 복구JSON·현재 진입점/runner/평가를 읽고 정상3회·편차2회·실제 수동 중단1회·원본 재계산/촬영 증거 마감을 유지했다. 복구PASS는 최종 묶음에 합산하지 않는다. 현재 직접 진입점은 capture=false/offset0/정상PASS 고정이므로 최종 검증용 인수/중단 별도 판정/촬영 결과 검사를 연결하는 최소 준비안이 먼저 필요하다. 관리 계층 재도입/Controller·Route·평가 변경은 제안하지 않았다. docs/M1_REMAINING_AFTER_DIRECT_RECOVERY.md, STATUS/NEXT를 문서로만 갱신. 코드 수정/테스트 실행/WSL기동/서버조회·조작/CARLA접속/설치/commit/push 없음. 실제 서버 현재 상태/공간은 미조회이며 과거PASS와 구분한다.

## 2026-09-14 직접 복구 known-good 선별 로컬 커밋 준비

사용자 승인으로 실제PASS 소스/설정 해시 일치를 확인하고 코드·테스트·문서 및 필수 충돌진단/작은 성공JSON4개를 선별했다. 관련Windows오프라인109개PASS(exit0), 코드/실행로직 변경이나 CARLA실행 없음. 설치물/venv/이미지/대용량로그/환경별서버영수증/Windows관리계층·과거진단은 제외한다. .gitignore 유지, 명시적 파일만 stage하며 로컬commit만 승인됨(push없음). 목록/한계는 M1_DIRECT_RECOVERY_KNOWN_GOOD.md. 결과의 과거HEAD/dirty는 당시 증거로 보존한다.

## 2026-09-15 최종 M1 진입점 최소 보완·회귀 오류 중지

사용자 승인으로 직접 복구 진입점과 관련 테스트2파일만 보완. 촬영bool/편차0±0.5/정상·중단 별도 판정/부분로그 및 이미지 증거 확인을 추가했다. Controller·Route·runner·평가·경로·합격 기준은 c9ca5d5와 동일. 기존 WSL 관련66개 회귀 시험은65성공/1오류,8.210s,exit1. 용량 초과 시험의 전역Path.stat Mock이 st_mode 정수를 제공하지 않아 glob에서 TypeError가 발생했다. 용량초과/손상PNG 분기의 실제 시험 완료를 주장하지 않는다. 실패 후 수정/재시험 없이 기록하고 CARLA/N1 이후 모든 실제 시험을 보류했다. 상세 M1_FINAL_ENTRY_OFFLINE_2026-09-15.md. commit/push/설치/설정 변경 없음.

## 2026-09-15 stat 대역 단독 수정과 지정 회귀 검증

사용자 승인 범위대로 tests/test_m1_direct_recovery.py의 stat 대역만 변경했다. 실제 stat_result 형식을 유지하고 PNG st_size만201MiB로 대체하며 나머지 stat은 실값 반환. 단독1/1 PASS(0.006s/exit0)→관련66/66 PASS(7.701s/exit0). production src/config/scripts 작업 전후 해시 일치. CARLA/N1/commit/push 없음. 상세 M1_FINAL_ENTRY_OFFLINE_2026-09-15.md 후속 기록.

## 2026-09-15 14:48 KST 최종 정상 N1 1회 PASS

사용자 N1만 승인에 따라 오프라인66/66 PASS 코드를 유지하고 기존 고정 서버 시작1회(PID23936), 직접 Python 정상 주행1회(exit0)를 수행했다. 초기 Town10HD_Opt→Town02 API load1회→실제지도 확인→기준 저장→20km/h/편차0/capture=true→저장/정리/복원 PASS. 실행ID final-20260915-N1, MAE0.10152602990836657m/s, 횡RMSE0.0010950958758172919m, 종점0.24943991342758715m, 최종속도0, 충돌0. 420샘플/225이미지(107181859bytes), 주행과 일치210이미지. 원본 로그 재계산 일치, 대표frame3145 화면 확인. 자기actor 삭제·설정/날씨/시점 복원·Town02 유지 PASS. production32파일/직접 테스트 실행 전후 해시 동일. 코드 수정/설치/시스템 설정 변경/commit/push/재시도 없음. 정상1/3 PASS이며 N2/N3/편차/중단은 NOT_RUN, M1 전체 완료 아님. 결과 상세 M1_N1_2026-09-15_RESULT.md, 원본 results/m1/final-20260915-N1. 이번 승인 범위대로 여기서 종료한다.

## 2026-09-15 15:27 KST N2 준비 FAIL, 주행 NOT_RUN

N1과 production32파일/직접 테스트 해시 일치 확인 후 동일20km/h/편차0/capture=true 조건으로 직접 진입점1회 실행(exit1). API/버전/Town02/actor부재 및 기준 상태 읽기 성공 뒤 validate_snapshot에서 synchronous_mode=true로 ValueError 발생. N1 종료false/null과 N2 시작true/0.05의 차이는 관측되지만 변경 원인 미확정. last_successful_stage=config, 실패town02_preparation, drive_attempts0, 지도로드0, 재시도0. 결과JSON은 results/m1/final-20260915-N2/recovery-result.json. 주행/촬영/cleanup·복원은 미실행. 실패 후 즉시 중지하고 코드·설정 변경/테스트/서버 조작/설치/commit/push 없음. 상세 M1_N2_2026-09-15_RESULT.md. 정상1/3 PASS 유지, N3 및 이후 미실행.

## 2026-09-15 N2 settings 원인 진단: 미확정 및 서버 부재로 중지

N1 run 환경/cleanup 및 종료 후 별도API settings, N2 before를 비교했다. false/null→true/0.05 차이는 확정하나 변경 주체 미확정. 전체 관련 Python/PowerShell과 tmp/결과 사본에서 설정 적용 경로를 조사했다. N1 close 후 직접 진입점에는 true 재적용 경로가 없고 N2는 지도로드/runner0. 현재 Windows CARLA 프로세스 없음과 기존감독기록 PID23936 종료관측16:06:28/exit1을 확인했다. 현재 읽기API1회는 server_version에서30초timeout/exit1, settings미조회. 코드원인 확인/서버 단독사용 확인 조건이 충족되지 않아 수정/회귀/N2재시도/서버조작/commit/push 없음. production32파일 해시 N1과 동일. 상세 M1_N2_SETTINGS_DIAGNOSIS_2026-09-15.md. 원인 추정으로 자동 비동기 설정 적용하지 않았다.

## 2026-09-15 16:20 KST N2 새 서버 재시도1회 PASS 및 종료 원인 정정

사용자가 PID23936 종료는 본인의 작업 관리자 직접 종료라고 확인하여 진단문서에 정정했다. N1 종료false/null→이전N2 준비true/0.05 변화는 별도 미확정 유지. N1 코드/테스트 해시 불변으로 고정 서버1회PID7764 시작, 지도로드 전 최초Town10HD_Opt/false/null/rendered를 읽어 저장하고 PASS 확인. 기존직접진입점에서 Town02 load1회→새지도/false/null 확인→정상주행1회PASS(exit0). ID final-20260915-N2-retry1, 20km/h/편차0/capture=true, MAE0.20888095843919868, 횡RMSE0.0011308887633574897, 종점0.24749022318909206, 최종속도0,충돌0. 425샘플/227PNG/108152964bytes, 주행일치212장. 원본재계산 및 대표frame8586 화면확인. 저장/cleanup/설정·날씨·시점복원PASS, Town02/false/null 유지. 코드·평가·합격기준 변경/테스트추가·실행/추가주행/설치/commit/push 없음. 이전실패보존, 정상2/3PASS이며 M1전체미완료. 상세 M1_N2_RETRY1_2026-09-15_RESULT.md.

## 2026-09-15 16:28 KST N3 PASS, 정상 반복3/3

N1기준 production32파일/직접테스트 해시 유지. 기존서버 단순API로 Town02/false/null/rendered/차량센서부재 확인 후 지도로드0/서버시작0/기준강제적용0으로 직접N3 정상1회PASS(exit0). ID final-20260915-N3, MAE0.15164052227183447, 횡RMSE0.0011465962358197634, 종점0.24880615989319976, 최종속도0/정지1초/충돌0. 423샘플/226PNG/108069587bytes, 주행일치211장. 저장/cleanup/설정날씨시점복원PASS, 종료Town02/false/null. 세실행 config/hashes일치, 원본MAE/RMSE재계산및정지조건확인, 대표frame201410 화면확인. 정상주행3/3 사전기준PASS. 이전N2준비FAIL과설정원인미확정은보존. 코드수정/파라미터조정/추가주행/편차/commit/push없음. M1전체미완료. 상세 M1_N3_2026-09-15_RESULT.md.

## 2026-09-15 정상3/3 기준점 기록·백업 선별

사용자 승인으로 기존실행JSON/코드해시/회귀기록을 읽어 정상3/3·편차0/2·실제Ctrl+C0/1을 확인했다. Notion9/15일일로그 생성 및 메인요약3/3반영,9/14과거기록보존. README/PROJECT/TEST_PLAN의 오래된 현재상태를 실제검증범위로 갱신했다. 진입점/테스트2개,상태문서,당일결과문서,작은원본JSON7사본과manifest 등23파일선별. PNG678장/원본JSONL/환경별서버기록/무관한과거진단/Windows관리wrapper제외,삭제없음. production해시유지,비밀정보패턴0/대용량0/사본불일치0/형식검사exit0. 기존66/66을재실행하지않고증거로보존. CARLA/추가주행/기능수정/설치없음. 커밋후원격이로컬조상인경우에만정상push하며실제결과는Notion/최종응답참조.

## 2026-09-15 17:25 KST +0.5m 편차 복구 실제1회PASS

정상3/3 c237fd0 코드/설정 불변. 기존서버API 준비PASS 후 kind offset/offset0.5/capturetrue/20kmh로1회실행(exit0), 서버시작/지도로드/재시도0. 최초샘플0.500000112675467m→1.750000026077032s에0.24691547733223787m 진입→21.1s까지19.35s관측유지/완주. 내부개발기준PASS(수업공식아님). MAE0.14514310511102238,횡RMSE0.12935524464351458,종점0.2483868629910594,최종속도0/1초정지/충돌0. 422샘플/226PNG,저장cleanup설정날씨시점복원PASS,Town02/false/null유지. 원본재계산/전체횡오차CSV/복귀요약/대표화면보존. 코드수정/추가시험/-0.5m/commit/push없음. 상세 M1_OFFSET_PLUS05_2026-09-15_RESULT.md. 현재정상3/3·편차1/2·Ctrl+C0/1, M1전체미완료.

## 2026-09-15 -0.5m 준비의 자동 승인 검토 차단

정상3/3 c237fd0 및+0.5m PASS 사용코드/설정해시 일치와 새결과경로부재 확인. WSL Python의 읽기API명령을요청했으나 exec_command CreateProcess 전 자동승인검토가 Selected model is at capacity 오류로거부했다. 사용자실행승인은있었으나도구가실행되지않았으며 CARLA조회/주행0,성능미측정,CSV미생성. 셸exit나ControllerFAIL이아님. 우회/재시도/코드설정수정/서버조작/commit/push없이중지. 정상3/3·편차1/2·Ctrl+C0/1 유지. 상세 M1_OFFSET_MINUS05_PREPARATION_BLOCKED_2026-09-15.md.

## 2026-09-15 -0.5m 재개 승인 후 서비스 차단 재발

사용자 승인 재개에서 코드불변을확인했으나 읽기WSL명령이동일자동승인검토모델용량오류로실행전에거부됐다. 후속요청CARLA접속/주행0,NOT_RUN유지. 프로젝트/CARLA/Controller/Route/WSL실패로분류하지않는다. 같은요청내추가시도/우회/코드설정변경/commit/push없음. 기존차단문서에후속기록추가.

## 2026-09-15 17:38 -0.5m 서버준비PASS 후 주행명령 승인차단

세번째사용자승인요청에서 코드불변확인/서버읽기API1회exit0, Town02/false/null/rendered/actor부재PASS. initial JSON저장. 이어진직접주행명령은자동승인검토Selected model is at capacity로실행전거부, 주행명령실행/차량센서생성/주행0. 이전두차단과달리이번읽기CARLA조회는수행됐으나실제-0.5m시험은여전히NOT_RUN. 추가시도/우회/코드설정변경/commit/push없이중지. 기존차단문서에단계별차이보존.

## 2026-09-15 Ctrl+C 촬영 일관성과 사후 복원 확인 보완

사용자 수동 manual-20260915-ctrlc-01은 핵심 중단/cleanup PASS, 로그161개·정상PNG90장·목록89개로 outer FAIL. 02326678.png 한 장 미등록이며 Ctrl+V 문자열 붙여넣기 후 Ctrl+C1회라는 사용자 관찰을 보존한다. Ctrl+V가 원인이라는 근거는 없다. 이번 승인에 따라 한 장의 저장·검증·공유 inventory 등록까지 SIGINT를 보류한 뒤 전달하고, 손상 파일은 성공 목록에서 제외하되 원본을 삭제하지 않도록 보완했다. runner 촬영 전달 두 곳 및 직접 진입점 evidence/restoration 분리, 공통 PNG 검증 모듈과 신규19개 테스트 추가. 성능 코드/경로/합격 기준 불변. 기본 권한 WSL 접근은 E_ACCESSDENIED로 시험 시작 전 차단됐으나 허용된 실행 권한으로 Python3.10.12 신규19/19(0.385s)→전체85/85(10.049s) PASS, 각각exit0. CARLA 없는 대역시험이며 실제 Ctrl+C 재시험/서버조작/설치/commit/push 없음. 과거 FAIL은 유지, M1전체/실제중단1/1 완료로 주장하지 않음. 상세 M1_CTRLC_CAPTURE_FIX_2026-09-15.md.


## 2026-09-15 마감 후속 — M1 정의 범위 검증 완료

M1 정의 범위 검증 완료: 정상3/3·초기 ±0.5m 편차2/2·실제 Ctrl+C1/1 PASS. Town02 약90m 거의 직선 경로·20km/h·Ground Truth·capture=true 범위이며 전체 자율주행 프로젝트 완료가 아니다. 곡선·신호·앞차·ROS2·OpenSCENARIO는 미검증이다.

사용자 수동 ctrlc-02 outer PASS/INTERRUPTED/141샘플/80PNG/목록80개/evidence·cleanup·사후복원 PASS, 충돌0. ctrlc-01 핵심중단 PASS·PNG90/목록89 outer FAIL → 승인된 촬영 중단 일관성 보완·오프라인19/85 PASS → 수동 재시험 PASS의 이력을 보존한다. 원본 -0.5m 횡오차 재계산은 +0.5m와 같은 방식으로1.75s 진입,19.30s 완주까지 유지로 확인하고 로컬 CSV를 생성했다(+는19.35s).

원본5회 성능 지표 재계산 일치, 모든7회 로그/PNG 구조 검토, 대표2장·SVG4종·작은 결과 JSON·해시를 선별했다. 추가 CARLA/WSL/주행/테스트/기능 수정 없음. 차트는 로컬 SVG를 PNG로 렌더하여 표시를 확인했다. 브라우저 file URL 미리보기는 정책상 차단되어 브라우저 검증으로 기록하지 않는다.

소스 버전의 차이를 명시한다: 정상/편차는 촬영 보완 전, Ctrl+C02는 보완 후. Controller/PID/Route/평가/config/합격 수치 불변. N2 상태변화 실행 주체 미확정·사용자 PID23936 종료·서비스 차단 NOT_RUN은 별개로 보존한다. 상세 [최종 보고](M1_FINAL_VALIDATION_2026-09-15.md). 다음1개: 조교님께 이 결과와 제한 범위를 보여 주고 후속 통합 우선순위를 확인한다.

## 2026-09-16 — M1 이후 설계 발전과 면담 반영 (회고 추가)

아래는 9/16에 작성한 시간순 기록이다. 기존 9/15 로그를 수정한 것이 아니며, 설계 논의를 코드 구현·실제 검증으로 기록하지 않는다.

### 1. 2026-09-15 M1 정의 범위 마감 — 실제 확인된 사실

Town02 약90m 거의 직선·20km/h·GT 기반 Route/Controller 폐루프에서 정상3/3·±0.5m2/2·촬영 보완 후 Ctrl+C1/1 PASS를 확보했다. 정상/편차와 최종 중단 시험의 코드 버전 경계, Ctrl+C01 실패→보완→02 PASS, N2 상태 변화 미확정, 사용자 PID23936 종료와 서비스 차단 NOT_RUN을 그대로 보존한다. 이 성과를 센서 인지·전체 자율주행 완료로 확대하지 않는다.

### 2. 2026-09-15 야간, 면담 전 — 설계 논의

M1을 바탕으로 “경로를 따라가는 것에서 어떤 상황을 인지하고 판단하는 시스템으로 발전할 것인가”를 논의했다. Route와 Scenario의 책임 분리, 미래 사건 정보의 판단 유입 방지, Level 3-like ODD/Takeover/Fallback 상태 구조로 설계 후보가 발전했다. Hard Constraint + Weighted Risk Score, ODD 밖 중단/최소 위험 정지, 다양한 시나리오·반복 평가를 검토했지만 센서 구성·가중치·임계값이나 실제 구현은 확정하지 않았다. 당시 ROS2/OpenSCENARIO 중심 단계와 Autoware 선택 비교 논의도 그 시점의 계획으로 남긴다.

근거: [면담 전 야간 설계 발전 기록](https://app.notion.com/p/3dd5985bbc7d814caa31f14aa3333437).

### 3. 2026-09-16 조교 면담 — 발언과 의견

면담 기록상 12:42 시작, 약24분56초 분량이다. 자동 전사보다 [수정 전사문](https://app.notion.com/p/3dd5985bbc7d8194be8bc0482df342d7)과 [면담 요약](https://app.notion.com/p/3dd5985bbc7d81dd9c10edb607d5b2d0)을 우선했다.

조교는 기본 인지·판단·제어를 현실적인 범위에서 완성하고, 최종 센서 입력과 GT 정답 평가를 구분하며, 도구/기능 수보다 선택 근거·반복 검증·실패 원인 분석을 남기는 방향으로 의견을 제시했다. 다중 센서 통합과 Level 3 범위를 과도하게 잡는 난이도도 논의됐다. 반복 10회~더 많은 실험의 언급은 예시로 보존하며 공식 수업 최소 횟수로 채택하지 않았다. Autoware·Level 3 관련 발언도 개인 조언과 우리 프로젝트 결정으로 구분한다.

### 4. 2026-09-16 면담 후 — 사용자 승인에 따른 설계 재조정

면담 의견을 바탕으로 **우리 프로젝트의 결정**을 명시했다: M2 센서 입력/최소 Perception·Localization, M3 센서 기반 신호·앞차 Behavior, M4 ROS2 후 OpenSCENARIO/ScenarioRunner, M5 반복 평가·재현성·마감. Level 3-like는 Stretch로 이동하고 Autoware는 핵심 범위에서 제외한다. 기존 M0/M1 사실·실패·known-good·Controller/Route를 보존한다.

센서 구성과 순서, LiDAR 채택, 알고리즘, 반복 10회, ODD 가중치·임계값은 확정하지 않았다. 다음1개는 **M2 센서 입력 계약 및 최소 검증 기준 확정**이다. 바로 설치하거나 구현하는 작업으로 넘어가지 않는다.

### 5. 이번 로컬 문서 작업 — 수행 범위

PROJECT/ARCHITECTURE/STATUS/NEXT_ACTIONS와 docs의 DECISIONS/DEVELOPMENT_LOG/TEST_PLAN을 갱신하고, [새 로드맵](ROADMAP_SENSOR_FIRST_2026-09-16.md)과 [M2 입력 계약 초안](M2_SENSOR_CONTRACT_PLAN.md)을 추가했다. 최신 설명과 당시 기록을 날짜·확정 수준으로 분리했다. 기존 9/15까지 본문을 보존하며 야간 정리의 미커밋 변경과 과거 진단 파일도 유지한다.

코드·설정·기존 결과 변경, CARLA/WSL/테스트 실행, 설치, commit/push, Notion 수정은 하지 않았다. 과거 테스트 PASS 수치는 새로 실행한 결과가 아니다. 이번 검토는 문서 diff·원문 보존·변경 범위 확인이다.

## 2026-09-16 후속 — M2-A 센서 계약/오프라인 기반 구현

사용자가 GNSS+IMU 자기 상태/측위 기반 M2 범위를 확정했다. 환경 인지와 Behavior 연결은 M3로 넘기고, GT 평가/감독 경로와 sensor EgoState 경로를 분리한다. 초기 위치/yaw 정답 주입과 가짜 빈 도로 센서 관측은 금지했다. M0/M1 결과와 과거 후보 기록은 보존한다.

공식 CARLA0.9.16 map API/GeoLocation/GeoReferenceParser/IMU 소스를 확인했고 구0.9.15와 투영식 차이가 있어 명시적 버전 프로파일로 제한했다. 신규4모듈(sensor_contract/sensor_coordinates/localization/ground_truth), 신규2테스트 파일을 추가했다. M1 Controller/Route/Behavior/types/runner/adapter/평가/config와 기존 tests는 수정하지 않았다.

Windows 번들 Python3.12.14에서 신규39/39 PASS(0.009s,exit0) → 전체196/196 PASS(3.538s,exit0; 기존157+신규39). 실제 CARLA/WSL/센서 생성·주행·설치 없음. GT observer 반사실 비교와 import 경계, 센서만 사용하는 Route/fixed target/Controller 연결을 오프라인으로 확인했다. 실제 성능 수치·설치된 Town02 좌표 일치는 NOT_RUN이다. 데이터 출처·시간과 오류 초기화·장착 평면 가정·미구현 실제 harness를 명시했다.

상태: M2-A sensor contract/offline foundation implemented; actual CARLA sensor validation NOT_RUN. 성능 Gate는 Shadow 분석 뒤 최종 시험 전에 freeze할 계획이며 수치를 확정하지 않았다. 다음1개는 정적 지도 좌표 교차검증과 최초 capture/Shadow 준비 범위 정리. commit/push·Notion 수정 없음. [상세 보고](M2_A_OFFLINE_2026-09-16.md).

## 2026-09-16 M2-B — 실제 GNSS/IMU 수집과 Shadow 평가

M2-A만16파일 선별: 기존9/15일일기록31줄·STATUS야간2줄·untracked43파일 제외. WSL Ubuntu22.04.5/Python3.10.12 신규39/전체196PASS, stagedcheck/파일크기/비밀정보확인 후 `9e6b800974f523308204367d9240f43cb545cc35` commit. remote main이 이전ba576cb이고 ancestor임을 확인해 정상FFpush, 최종local/remote일치. M2-B는 별도미커밋으로 유지한다.

고정기존시작스크립트로 CARLA0.9.16 서버1회 시작(PID21468), Town02정적6지점변환최대오차9.319479e-10m. 새Shadow adapter/collector와오프라인분포계산을 추가했다. 기존runner는 선택적adapter_factory만 보완했고 GT제어/Route/Controller/평가기준 불변.

실패도보존: 첫WSL테스트명령src경로누락→실행인수보완; 신규동일동작검사가wall_seconds까지동일비교하여214중1FAIL→wall시간만제외하여214PASS. 실제정지01 sensor_tick=.05에서두번째frame294075의GNSS/IMU모두누락,97READY/100,outerFAIL. 자기actor삭제·복원PASS. 결측값조작없이 매frame sensor_tick0으로보완, 신규19PASS→정지02 100쌍/99READY/누락0/복원PASS. 서버내부timer원인은추정이며직접확정하지않았다.

23:24:47~23:25:30 KST, `m2b-20260916-shadow-01`: GT 제어20km/h 정상1회, capture225장, GNSS/IMU각430개. GT 주행 MAE .102470148m/s, 횡RMSE .001073284m, 종점 .247238221m, 최종속도0, 충돌0, PASS. 센서 위치RMSE 8.382039e-10m, 3D속도MAE .018451548m/s, max .507483724m/s, heading 평균오차1.645441e-7rad. valid429/430, age0, pair frame차이0, 초기화 .05s. 무잡음 역변환 자료이므로 현실 측위 성능으로 해석하지 않는다.

2D/3D 동일428쌍비교MAE.018537247/.018491857m/s. 출발·종점감속의50ms해상도최적lag모두0frame이나subframe지연부재를뜻하지않는다. baseline과Performance Gate선택은유보. 위치·속도·heading시간CSV/단계별분포/입력해시를기록했다. 정적진단native객체를별도adapter로옮기고최종전체WSL216/216PASS;Windows전체216PASS. 실제주행manifest26소스·설정해시는현재와전부동일.

정지실패/재시험/Shadow모두GNSS/IMU포함자기actor잔존0,settings/weather/spectator복원PASS,Town02/비동기/rendered유지. 센서추가후실제Ctrl+C시험은NOT_RUN. 이전M1실패·성공/9월과거계획은덮어쓰지않았다. 설치/Notion수정/M2-B commit·push없음. **M2-B actual GNSS/IMU capture and shadow validation completed; M2-C NOT_RUN.** [실제보고](M2_B_SHADOW_2026-09-16.md), [작은요약JSON](M2_B_SHADOW_EVIDENCE_2026-09-16.json).

## 2026-09-16~17 M2-B2 — noisy Shadow / gate freeze / holdout

M2-B 독립14파일을 Windows/WSL 각216/216으로 재확인하고, cached check/차분/비밀정보·크기 확인 후 `0d1e94dd46f37c893f0eff8c71ab89b5ac12b9ab` commit, 정상FFpush·remote일치를 확인했다. 기존 STATUS 야간2줄/9월15일daily31줄/과거untracked43개/야간9월16일daily는 포함하지 않았다.

신규 잡음profile/분포분석/seed·freeze 보호/오류주입·민감도 코드 추가. N0는 기존무잡음원본, N1 low synthetic, N2 stress synthetic로 분리. GNSS각축std2.225mm/22.255mm,altstd.02/.2m; IMUcompass에noise가적용되지않는제한도기록했다. 새 실제7회(정지2/GT제어5)는코드/Controller조정없이모두수집·주행·저장·정리·복원성공. 실제재시도0, sensor closed-loop0. 정지N2실행부터한국시간9/17로넘어갔으며결과의실제시각과원래runID모두보존했다.

Calibration N1 정지2D/3D MAE .079871/.404344, 주행 .059226/.103066; N2정지 .801590/4.046634, 주행 .531563/2.475066m/s. 2D추천/현재3Dprovider유지. 00:03:02 gatefreeze(SHA256 fffc8a598ccaa418ceac958fd524beb4ad36646218dfa6ddfc21bc5c3b5ee044), 이후seed1042 holdout3회각1회평가. N0+.5 PASS/MAE.019052, N1-.5 PASS/.066697, N2 0m위치·속도FAIL/.593770. 최종Gate수치재조정/holdout재시험없음.

오프라인10종오류주입은전부정상상태차단·재초기화PASS. 한단계Controller민감도는종점~.25m부근명령이민감함을보여폐루프안정성을미검증으로남겼다. Windows/WSL 전체228/228(신규12포함)PASS. 보고서조립에서Point metadata(yaw)와Route generator입력2오류발생, 조립전용좌표선택/list전달수정후성공. 오류로그2개·성공로그보존, 주행/원본/Gate변경없음.

새GT주행PNG1124장, 각run raw/JSON/CSV보존. 마지막00:09:31Town02/async/rendered/차량·센서없음,settings/weather/spectator복원PASS. M2-C판정CONDITIONAL:추천2D실제구현/회귀와첫invalid중단경로필요. N2현estimatorNO-GO. M2-B2변경미stage/미commit/미push,Notion·설치없음. [상세보고](M2_B2_ROBUSTNESS_2026-09-17.md), [실측표](M2_B2_MEASUREMENTS_2026-09-17.md), [통합증거](M2_B2_EVIDENCE_2026-09-17.json).

## 2026-09-17 M2-C0 — 준비 구현 / 실제 센서 폐루프 NOT_RUN

M2-B2 checkpoint 전 Windows/WSL228/228을 재확인하고16파일만 선별했다. STATUS 이전 야간2줄 및 unrelated 변경은 제외했다. 부분패치 CRLF 거부와 패치생성 후 cp949 진단출력 오류는 기록하고, LF 패치를 index에 적용한 뒤 cached검사/목록/통계/핵심차분 검토를 완료했다. `67cf6a750c32f65d1fb3ac22ce57aed5bdaf9dce`, `M2-B2 robustness shadow and entry gate validation`, 정상FFpush 및 remote main 일치. C0는 이후 별도 로컬 변경이다.

실제 SensorEgoProvider를 2D수평차분으로 바꾸고 altitude-only는 속도를 올리지 않도록 했다. 과거3D 보고서/raw/고정기준은 불변이다. READY Gate/ABORT latch/기존Controller dry-run/독립집계 Entry CLI를 추가했다. 마지막정상state를 재사용하지 않으며 첫invalid 이후 정상센서가돌아와도정상명령은생성되지않는다. 실제CARLA/actuator연결없이M1의전제동값과같은후보만생성한다.

신규36개 최초PASS, 추가예외/연속결측/재시작3개 포함 Windows267/267(4.186s), WSL267/267(20.458s) PASS. 공유provider 변경에 따른 새Shadow요약의3D 오인 명칭을차원중립키로바꾸고1개회귀추가: **최종 Windows268/268(4.955s), 신규40개 PASS**. 과거출력JSON은수정하지않았다.

최종WSL268 명령은 자동승인검토가 `Selected model is at capacity`로 실행전거부했다. WSL/프로젝트 테스트FAIL이 아니며 **NOT_RUN**, 재시도/우회실행0. WSL267 결과는그때코드의PASS로만기록했다. 실제CARLA 접속·주행0, 설치·Notion수정0, C0 commit/push0. 다음은코드변경없이WSL최종268회귀확인1개다. [구현 보고](M2_C0_READINESS_2026-09-17.md), [작은 검증 증거](M2_C0_OFFLINE_EVIDENCE_2026-09-17.json).


## 2026-09-17 C0 checkpoint 및 C1 첫 실제 N0 FAIL

C0 후속 WSL268/268 PASS(19.534s) 확인, 관련16파일 c783acb 정상FFpush. C1 연결3파일+테스트1파일 구현. 테스트 대역 import/필드누락2건 보존 후 Windows/WSL282 PASS. 최초 sensor closed-loop1회 INITIALIZING1/READY880/invalid0, 센서 명령 재계산 차이0. 종점정지 자체는 관측됐지만 C1 종료·평가로그의 hint누락으로18m에 진행률이 고정돼 capture예산초과 FAIL. 에이전트 SIGINT는 cleanup 이후 evidence검사에 도착해 outerJSON 미생성. cleanup/독립복원 PASS. 실제시험 후 코드수정/재시도0, C1 commit/push0. 상세 docs/M2_C1_FIRST_RUN_2026-09-17.md.


## 2026-09-17 마지막 작업: C1 termination/evidence recovery 미완료 및 종료 정리

센서 hint는 C0 control.hint 재사용, GT hint 별도 유지, capture budget controlled FAIL, post-processing KeyboardInterrupt 및 top JSON 저장 보완. 새8개 포함 Windows290실행/285PASS/5FAIL(정확한0 기대1,JSON tuple/list4) 후 사용자 중지 원칙에 따라 코드 수정/재시험0, WSL/replay NOT_RUN. 실제CARLA 재주행/API접속0. 최초FAIL원본 등472개 hash일치,450PNG/inventory보존. CARLA26344 정상창닫기exit0/감시10420exit0, WSL이미Stopped. 종료 신원검사 시각 정밀도·날짜자료형2차단은 읽기 진단 후원래Ticks일치로 해소했으며 강제종료없음. commit/push/삭제/Notion없음. 다음1개: 현재 recovery 실패/미검증 지점부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다. 상세 docs/M2_C1_RECOVERY_2026-09-17.md.

### 2026-09-17 C1 recovery 후속: 회귀 PASS, 추가 replay probe 미완료

- 기존5실패를 tests/test_m2_recovery.py의 목표속도 기대값 및 JSON-aware 전체 비교로만 수정. production/설정56파일 해시 불변.
- 실패5/5 → recovery8/8 → Windows290/290 → WSL Ubuntu22.04.5/Python3.10.12 290/290 순차 PASS(exit0).
- 최초 raw replay PASS: sensor progress89.760490m,segment44,endpoint0.248093m,target0,20cycle 정지,426cycle 종료. 최초 실제 FAIL을 PASS로 소급하지 않음.
- 추가 GT hint probe도426cycle 종료 및 sensor control trace 동일. 그러나 새 보조 검증35행의 tuple/list 직접 비교에서 AssertionError(exit1). 후속 capture 종료/persistence probe assertion 미실행. 자동 수정·재실행 없이 중지했다.
- 원본 보호472파일 SHA256 불일치0, 실제 CARLA 실행/접속0, retry NOT_RUN, commit/push/Notion0.
- 자료: results/m2/m2c1-recovery-20260917-02 및 docs/M2_C1_RECOVERY_2026-09-17.md 후속 절.
- 다음1개: 추가 replay 보조 검증의 직렬화 비교 오류와 미검증 assertion부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다.

### 2026-09-17 C1 recovery 최종 후속: 오프라인 검증 완료

- 보조 probe의 tuple/list 비교를 JSON 정규화 전체 비교로 수정. 과거 실패 probe/로그는 남기고 새 결과03 디렉터리에 분리. production/설정/기존 테스트75파일 해시 불변.
- probe PASS → recovery8/8 → Windows290/290 → WSL290/290 PASS(exit0).
- raw replay426cycle/20cycle 정지/progress89.760490m. GT hint399회 교란에도 sensor trace/종료 동일. 종료 후 capture 호출0. 원본 종료 프레임까지223PNG/105,422,026bytes로200MiB 이내.
- top-level JSON 생성·parse·전체 비교 PASS. 최초 cleanup/독립 before-after 복원 결과를 출처와 함께 기록. 신규 실제 cleanup/촬영 검증으로 표현하지 않음.
- 최초 FAIL 보호472개 해시 일치. actual CARLA 접속/재주행0, retry NOT_RUN, commit/push/Notion0.
- 상태: M2-C1 first run FAIL preserved; termination/evidence recovery offline validated; retry NOT_RUN.
- 다음1개: M2-C1 최초 FAIL의 termination/evidence 복구 결과를 검토한 뒤, 동일 N0 조건의 C1 retry1회를 수행한다.

### 2026-09-17 M2-C1 N0 retry01 — 실제 실행 PASS / 사후 종합 확인 미완료

- recovery working tree 그대로 실제 sensor closed-loop1회, Windows/WSL290 PASS 기록 및 최초472해시 보존 확인 후 실행. 코드/설정 변경0, GT fallback0.
- runtime FIRST_RUN_PASS/exit0, sensor progress89.760490m,426cycle에서20cycle정지 종료. READY425/426,invalid0,GT종점0.248093m/속도0/충돌0.223PNG/inventory일치/105,133,083bytes,cleanup·복원PASS.
- 보조 사후 분석 exact float 비교가 Windows재계산/WSL저장값의 최대2.78e-16 차이로 실패. 판정항목은동일. 수정·재실행 없이1차진단후중지.
- 기존20cycle정지PASS와정지샘플관측span0.95s를구별. 연속≥1s를확인했다고표현하지않음. 종합FAIL/POSTRUN_VERIFICATION_INCOMPLETE,rawPASS는그대로보존.
- 신규보고 docs/M2_C1_RETRY01_2026-09-17.md. 결과 results/m2/m2c1-20260917-N0-retry01, 진단은별도 -audit 폴더. 추가주행/commit/push/Notion0.
- 다음1개: 사후 수치 비교 오류와20주기정지/연속1초실측의판정차이를검토한다. 추가주행·코드수정은아직수행하지않는다.

### 2026-09-17 C1 validation semantics: 오프라인 보완

- 기존 raw와 합산 경로를 비교: Windows 기본 합산은 최대2.78e-16 차이, 순차 누적은 WSL 저장값과 exact. WSL 기본/순차 재계산 모두 exact. 로그 값 변조가 아님을 확인했다.
- 비교 helper: 명시된 물리 지표 float만 abs1e-15/rel1e-14, frame/status/failure kind/배열 구조는 exact. 첫 Windows 후처리에서 재계산 progress exact 비교 FAIL(최대4.26e-14m)을 기록한 뒤 progress에만 abs1e-13m 적용. 이전 실패 디렉터리 보존.
- StopDuration 후보 구현: timestamp 차이≥1.0s, 조건 이탈 reset, 누락 frame 연속성 중단/역행·NaN 거부. 실제 live C1 종료 전환은 아직 미적용.
- 신규20/20, Windows310/310(5.840s), WSL310/310(25.831s), 양쪽 raw 후처리/legacy replay PASS.
- retry01의20샘플은0.9500000141561031s. 이후 raw 없음. 원본 runtime PASS/assessment FAIL을 그대로 보존하고 연속1초 PASS로 소급하지 않았다.
- 실제 CARLA 접속·재주행/commit/push/Notion0. 상세 docs/M2_C1_VALIDATION_SEMANTICS_2026-09-17.md.
- 다음1개: elapsed-time 후보를 M2-C 센서 종료와 독립 GT 평가에 연결하는 최소 범위를 검토한다. 실제 재주행은 하지 않는다.


### 2026-09-17 C1 stop-duration integration

사용자 승인에 따라 sensor 종료와 독립 GT 평가를 elapsed≥1초로 연결했다. sample 수는 진단이고 정지 이탈/비유효 상태는 hold를 reset한다. 시간 ULP 허용(최대1ps)만 적용. M1 평가 및 Controller/Localization/Route/힌트/예산 불변.

신규12개 포함32/32 → recovery22/22 → Windows322/322 → WSL collection322/322 PASS, 모두exit0. retry01 sensor/GT20샘플·0.9500000141561031초는 새 stop-duration FAIL. 과거 결과는 수정하지 않고 별도 JSON에 재평가. 보호720개 해시 일치, CARLA 접속/재주행/commit/push/Notion0. 상세 M2_C1_STOP_DURATION_INTEGRATION_2026-09-17.md.

다음1개: 통합 결과 검토 후 동일 N0 실제 C1 retry1회 범위 승인.


종료 전 후속 확인: 기존 서버 감시 로그에 PID23632 EXIT_OBSERVED가 추가됨. 이전101바이트 해시가 현재 로그 prefix와 정확히 일치한다. 최종 보호719/720 동일+감시로그1개 append, 최초 FAIL472개 및 실제 retry 원본 불변. 종료 주체/원인 미확정, 이번 작업 서버 조작0. 오프라인 회귀 결과와 분리해 기록한다.


### 2026-09-17 C1 N0 retry02 — elapsed-time 실제 검증 PASS

Windows/WSL322/322재확인후C1관련17파일만77c3523checkpoint/normalFFpush. sandboxHTTPS helper조회실패는승인된Git실행권한으로읽기조회성공,설치·설정변경없음. 기존unrelated/과거FAIL·run원본제외.

기존고정launcher서버1회PID16000,초기Town10HD_Opt에서기존APIload1회Town02준비. 이후코드변경없이retry02정확히1회. 센서제어427cycle,READY426/invalid0,progress89.760490/segment44. sensor/GT독립21샘플·1.0000000149011612초. runtimeFIRST_RUN_PASS/exit0,별도원본재계산RETRY_PASS/failure_kind=null.

speedMAE0.394493,lateralRMSE0.001289,endpoint0.248093,finalspeed0,collision0. PNG223/105231063bytes/목록일치,topJSON/cleanup/복원PASS,actor0,Town02async/rendered. 종료이후촬영frame0,기존finaldrain호출추가bytes0. 최초FAIL472/retry01원본236파일해시일치. 실제추가주행/실행코드수정/결과commit·push/Notion0. 서버종료원인추정안함. 상세M2_C1_RETRY02_2026-09-17.md.

M2-C1 N0 retry02 PASS with elapsed-time stop validation; repeated validation NOT_RUN

다음1개: retry02결과를검토하고동일N0반복검증범위를결정한다.


### 2026-09-17 M2-C2 N0 반복 센서 폐루프 검증 3/3 PASS

R1 retry02 원본235개 및 상세/평가/manifest 보존. HEAD77c3523을 유지해 동일 코드 조건을 명확히 했으며 결과용 commit/push는 생략했다. 기존 서버16000 재사용, Town02/async/rendered/actor0 확인 후 R2를1회 실행했다. 독립 판정PASS·콜백정리·복원·새 초기화 확인 후 R3도1회 실행해PASS. 추가시험0,코드수정0,Notion0.

각INITIALIZING1/READY426/invalid0/GTfallback0,427cycle,progress89.760490/segment44. Sensor/GT각1.0000000149011612초. 순항MAE0.394492799,횡RMSE0.001288763,종점0.248092725,속도0,충돌0. 각PNG223/목록일치/예산이내/JSON/cleanup/복원PASS,actor0. 독립Python과새센서ID,R2after→R3before동일snapshot으로상태유출미관찰.

min/mean/max/표준편차를계산했고핵심주행지표는세run동일했다. N0고정조건반복성만의미하며현실센서강건성으로일반화하지않는다. 최초FAIL/retry01FAIL/R1PASS과거원본유지. 상세M2_C2_N0_REPEATED_VALIDATION_2026-09-17.md,경량M2_C2_N0_SUMMARY_2026-09-17.json.

최종: M2-C2 N0 sensor closed-loop repeated validation 3/3 PASS.
다음1개: 결과검토후다음센서폐루프검증범위하나결정. ±편차/N1/fault/Ctrl+C 자동진행없음.


## 2026-09-17 — M2-C3 N0 초기 횡편차 복구

# 최신 상태 — M2-C3 N0 ±0.5m 복구 2/2 PASS (2026-09-17)

**M2-C3 N0 ±0.5m sensor closed-loop recovery 2/2 PASS**

- C2 경량5파일 checkpoint1940813 / normal FF push 완료. C2 checkpoint의 실행코드는77c3523과 동일.
- offset0 고정 진입점을 기존 spawn-offset 기능에 최소 연결한 뒤 관련38/Windows326/WSL326 PASS. Controller/Route/Localization/평가/센서설정 불변. 두 실제run 동일 코드,각1회PASS/exit0,재시도0.
- 실제 GT와 sensor 초기 ±0.5m를 별도 확인. 5초 이내 band 진입/연속1초 이상/완주까지 유지. sensor·GT 독립 정지≥1초,충돌0,저장·cleanup·복원PASS,잔존actor0.
- C3 변경/결과 미commit·미push. 최초FAIL/retry01/C2 원본해시 보존. N1/N2/fault/Ctrl+C/곡선/Notion0. M2 전체완료 아님.
- [상세 비교·수치](M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md). 다음1개: C3 결과를 검토하고 N1 진입 전 위험과 다음 검증 범위를 결정한다.


실제 GT 복구 시각: +0.5m=1.850000028s, -0.5m=1.850000028s; 내부 기준,공식 수업 기준 아님. Route를 옮기지 않고 spawn만 법선방향 이동했다. 새 실제 실행은 총2회이며 추가시험 없이 중지했다.


## 2026-09-17 — C3 checkpoint와 팀원용 중간 milestone 안내

C3 승인 후 관련9파일만 `aeed1e0c351b356d04559e85859a25e681fc2c8f`로 commit/push했다. 기존 unrelated 변경은 제외하고 Windows/WSL326/326 PASS 당시 코드/테스트 hash와 현재 상태가 같음을 확인했다. 이번 작업은 테스트·CARLA·WSL 재실행,코드/테스트 변경,Notion수정 없이 기록만 수행했다.

README와 docs/00_START_HERE~06_TEAM_WORKFLOW를 추가/정리했다. M1 GT → 조교 면담/팀 Sensor-first 결정 → M2 Shadow/잡음Gate → C1 FAIL/복구/정지 의미 → retry02 → C2 정상3/3 → C3 편차2/2의 이유와 근거를 연결했다. GT의 평가 역할과 기존 중단 감독을 함께 명시하며 M2전체 완료·현실정확도·N1 폐루프 성공을 주장하지 않는다.

원본 상세 문서·과거 FAIL/PASS는 수정하지 않았다. GitHub에서 접근 가능한 tracked 보고서만 안내 링크로 사용하고,로컬 C1 개별 보고서 및 raw 증거는 임의 추가하지 않았다. 신규 clone의 실제 실행에는 로컬 Entry/충돌 증거가 필요하다는 제약과 미확정 팀 리뷰/권한/원본백업 규칙을 남겼다.

다음 기술 검증은 N1 synthetic noise/offset0 sensor closed-loop1회이며 NOT_RUN이다. 현재 N0 고정 경로의 최소 연결·회귀 범위는 다음에 검토한다. 이번 안내문서는 별도 `Add team onboarding and M2 progress guide` commit으로 보존한다.


## 2026-09-17 — C4 N1 최초 센서 폐루프1회

# 최신 상태 — M2-C4 N1 최초 센서 폐루프 (2026-09-17)

**M2-C4 first N1 synthetic-noise sensor closed-loop run PASS; repeated N1 validation NOT_RUN**

- N1 canonical B2 설정·holdout Gate 재확인,seed2042는C2와동일. profile전달/허용목록/표기만최소연결,Windows/WSL333/333 PASS.
- actual1회/exit0,INITIALIZING1/READY434/invalid0/GTfallback0. 순항MAE0.396179m/s,횡RMSE0.001206m,종점0.249077m,충돌0.
- Sensor정지1.000000015s/GT1.350000020s,PNG227/107705888bytes,저장·cleanup·복원PASS,잔존actor0.
- 보조역사해시검사는승인된m2_readiness profile변경1건으로FAIL. 원본검사를보존하고읽기대조로raw증거불변/실행후코드불변을확인. [상세](M2_C4_N1_FIRST_RUN_2026-09-17.md).
- N1한번의가능성확인뿐이며반복/heading잡음/실제fault/Ctrl+C/곡선미검증. M2전체완료아님. commit/push/Notion0.


N0대비noise만변경했다. 기존고정Gate/Controller/Localization/정지/복원알고리즘불변. 보조audit FAIL을수정하거나재실행하지않고별도근거로승인된코드변경과raw보존을구분했다. 다음은결과검토이며반복/N1편차/N2/fault/Ctrl+C는실행하지않았다.


## 2026-09-17 C4 checkpoint / C5 준비



과거 보호목록은 raw 증거와 live source/config가 섞여 있었다. 승인된 m2_readiness.py의 N0/N1 허용목록 변경을 raw 손상처럼 판정한 것이 직접 원인이다. 기존 digest를 바꾸지 않고 2,120개 증거와 7개 개발 파일을 분리했다. 증거 변경 0; 개발 파일의 과거 차이는 Git diff로 보고하며, 테스트 후 실행 코드 해시는 별도로 동결한다. 소스 변경 검사를 없애지 않는다.

새 scripts/evidence_scope.py는 unknown 경로도 보호하고, raw 누락/변경 또는 실행 후 코드 변경이면 실패한다. scripts/assess_m2_n1.py는 C4 사후 판정을 그대로 재사용하며 이 분리를 적용한다. C4 원본 audit는 덮어쓰지 않는다.

## Seed 전달 준비

기존 진입점/adapter/metrics에 있던 seed 2042 고정을 기본값 2042인 명시적 인자로 전달한다. CLI --seed → condition/noise_spec → GNSS/IMU attributes → 평가 metadata로 이어진다. seed 외 noise amplitude, estimator, Controller, Route, elapsed stop, READY/ABORT 및 고정 Gate는 변경하지 않는다. 전체 주행 함수와 주요 알고리즘의 AST/본문 불변을 확인했다.

R1=C4 seed2042, R2=3042, R3=4042를 실행 전에 확정한다. R2 실패 시 R3는 NOT_RUN. 실제 R2/R3 결과는 이 checkpoint에 포함하지 않는다. 현재 준비 시점 R2/R3 NOT_RUN.

## 오프라인 회귀

- audit 및 profile/seed: 13/13 PASS
- Windows Python 3.12.14: 339/339 PASS, 5.170초, exit0
- WSL Ubuntu22.04.5 Python3.10.12: 339/339 PASS, 28.876초, exit0
- C4 canonical B2 N1 definition 및 frozen Gate 불변
- 모든 원본 digest 보존, 새로운 보호 구분만 생성

C4 상세 보고/경량 summary/239파일 manifest를 보존한다. PNG/raw 로그는 Git에 넣지 않는다. 다른 기존 modified/untracked는 제외한다.

## 2026-09-17 C5 실제 실행 전 차단

C4 checkpoint8fa8e16 push성공. R2 seed3042준비snapshot이sync=true/delta=.05로기존시작검사에서차단됐다. R2/R3주행0/NOT_RUN. C4종료false/null기록과다르나변경주체미확정. 설정/코드자동수정·재실행하지않음. [전체보고](M2_C5_N1_BLOCKED_2026-09-17.md).

## 2026-09-17 15:35:53 재개 요청 후 재확인

기존 audit 수정/checkpoint/339회귀를 중복 수행하지 않고 테스트 코드 hash와 원본2,120개 불변을 확인했다. main/local/remote는8fa8e16으로일치,staged0. 읽기전용API1회에서Town02/actor0이나sync=true,delta=.05,rendered 상태가 유지되어 기존 validate_snapshot에서exit1로차단됐다. R2 seed3042/R3 seed4042는여전히NOT_RUN,추가실제주행0. 코드·설정·서버변경0,추가commit/push/Notion0. 변경 주체는 미확정이다.

동기20Hz는 실제주행 운영조건이며 시작전비동기baseline검사와 구분한다. 시작검사를 제거하거나 임의로baseline을 덮어쓰지 않았다. 새snapshot: results/m2/m2c5-20260917-N1-audit/preflight-R2-resume02.json, 판정: resume02-result.json. 이전차단결과는수정하지않았다. 실제측정없으므로R2/R3성능과N0 3회vsN1 3회통계는미확보.

## 2026-09-17 C5 R3 fresh-session isolated run

사용자가 승인한 R2 PASS 이후 R3 전용 세션 검증. SessionObserver에 snapshot identifier(episode ID 아님), frame, simulation timestamp 3필드만 추가했다. 신규3/3, Windows/WSL342/342 PASS 후 기존 launcher로 PID29180 1회 시작. fresh Town10HD_Opt/async/null/rendered/actor0에서 기존 explicit Town02 load 1회, 독립 관측/preflight PASS, N1 seed4042 주행 정확히1회.

R3 runtime FIRST_RUN_PASS(exit0): Sensor 제어429회, invalid0,GT fallback0,collision0,progress89.763862829m,Sensor/GT stop1.000000015s/1.050000016s. PNG225/inventory225,107,143,770bytes,top-level JSON·cleanup·복원 PASS. 다만 기존 사후 감사(exit1) 39항목 중 final_drain_no_extra_bytes FAIL. 마지막 cycle capture_bytes106,663,293과 최종합 차이480,477bytes는 종료 frame8100 이미지1장과 일치. 종료 frame 이후 이미지0/손상·누락0. finalizer에서 큐의 완료이미지를 저장한 뒤 cycle byte기록은 갱신하지 않는 경로를 확인했다. 검사를 완화하거나 코드를 수정하지 않았고 C5 3/3 최종 확정은 보류했다.

사후 독립 Town02/async/null/rendered/actor0 확인 후 전용 서버 정상창닫기. launcher가22:28:08.6098650KST exit0 확인,포트2000~2002 해제. shutdown 보조기록의 Process.ExitTime null 오류도 원본보존하고 launcher receipt로 종료 확인. 서버 종료 후 CARLA 접속0. R1/R2/R3 비교·기술통계는 별도 보고서에 기록하며 세 독립 서버 세션/현실 GNSS/heading noise 강건성으로 일반화하지 않는다.

반복 unexpected sync, in-place recovery 불일치, PID11004 UI hang와 사용자의21:07수동종료는 성능 FAIL과 분리한 원인미확정 session incident다. 이후 fresh-session-per-run 운영을 적용했다. 이전 FAIL/BLOCKED 원본 유지,추가 주행0,commit/push/Notion0. [상세 보고](M2_C5_R3_ISOLATED_2026-09-17.md). 다음 행동1개: final-drain byte 집계/감사 의미를 검토한다.


## 2026-09-17 C5 R3 final-capture semantics / offline re-audit

원본 capture_bytes는 마지막 control cycle의 filesystem 합계이며 별도 최종 누적 counter가 없었음을 확인했다. row/sample flush → cycle save_images/합계 → sensor termination → close → final drain 순서에서 마지막 frame8100 PNG480,477bytes가 cycle합에 반영되지 않았다. 원본106,663,293bytes와 최종107,143,770bytes의 차이가 정확히 일치한다.

저장 완료 commit별 장부와 final drain 후 최종byte/count를 추가하고 PNG/inventory/장부/최종합 및200MiB 검사를 유지했다. cycle==final 비교를 올바른 시점의 final comparison으로 교체했다. 신규15/15,관련72/72,Windows/WSL357/357 PASS(exit0). 실제CARLA0.

원본R3 runtime FIRST_RUN_PASS,최초audit FAIL,237개raw 및기존보고서보존. 보호267개와과거evidence2,359개hash불변. 재감사48/48 PASS: PNG/inventory225/225,107,143,770bytes,종료이후frame0. 당시livecounter는NOT_RECORDED이므로재구성장부임을명시했다. C5 distinct seeds2042/3042/4042 3/3 PASS 확정.28지표통계불변. 새finalizer의실제CARLA검증은NOT_RUN,과거run의소급코드검증주장없음. session incident 원인미확정은별도유지.

[별도 재감사 보고](M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md). commit/push/Notion0,다음행동은C5 checkpoint범위검토1개.

## 2026-09-21 C5 선별 checkpoint 보존

9/17 이후 별도 개발·실행 결과 없이 당시 코드/테스트87개 해시와 기존15/72/357/357 PASS 및재감사48/48 PASS 기록을 확인했다. 새 테스트·WSL·CARLA·Notion은 실행하지 않았다. 기존 증거2,359개/R3보호267개 해시불변을 확인했다.

관측 metadata와final capture 코드/테스트9개를 `bcfedb58bdf5084ad43fbb1ba03c2b6daa27a916` (`Fix final capture accounting and session observation metadata`)로 commit/정상push했다. 주행알고리즘·Localization·Route·합격기준 변경0. 두 번째 checkpoint는 C5 문서/경량 증거14개로 분리한다. raw/자동기록/과거unrelated 파일은 제외·원본보존한다. R3 runtime PASS/최초audit FAIL/corrected PASS, 새counter actual CARLA NOT_RUN 및원인미확정session incident를 유지한다. 상세 목록·증거·후보분류: [checkpoint 기록](M2_C5_CHECKPOINT_2026-09-21.md).

현재 C5 세 seed3/3 PASS이나 M2 전체완료는 미확정. 다음 행동1개는 M2 완료 기준 검토 및 추가 검증 필요 여부 결정이다. 필수후보(dropout/stale,Ctrl+C/lifecycle,새counter 실제검증)와선택(N1편차),현재범위불필요(곡선)를 제안했으며 실제시험을 승인·수행한 것은 아니다.


## 2026-09-21 — C6 실제 availability loss 1회 PASS

C5 checkpoint 승인 후 사용자가 M2 마지막 실제 검증을 단일 sensor availability loss로 제한했다. 기존 정상 drive를 유지하고 시험용 GNSS packet 경계/drop 및 고정제동 관측 harness를 추가했다. 사전 계획 고정→신규12/12→Windows/WSL369/369 PASS→fresh session1회→기존 Town02 load1회→실제1회 순서로 진행했다.

m2c6-20260921-sensor-dropout-abort-01: READY99회 후 cycle101/frame25046 GNSS 입력1개 차단, 동일cycle MISSING_MEASUREMENT/INVALID→ABORT. runtime ABORTED / test PASS18/18. throttle0/brake1/steer0 실제적용 확인,GT정지1.0000000149011612s,최종0m/s,충돌0. live final counter/ledger/inventory/PNG73장·33,537,084bytes 일치. cleanup/복원/독립post PASS,PID25964 10:36:23KST 정상종료exit0/포트해제. 과거원본2359개/R3증거267개/unrelated52개 불변.

정상 완주 evaluation 및 정상 Localization Gate의 미충족 표기는 보존하고 기대 ABORT의 별도 사전 안전기준으로 판정했다. 새 live counter 실제PASS는C6부터이며 C5 과거NOT_RUN을 수정하지 않는다. 추가실험/commit/push/Notion0. M2 완료는 사용자 검토 대기. 상세 docs/M2_C6_SENSOR_LOSS_2026-09-21.md.


## 2026-09-21 — C6 checkpoint 및 M2 공식 마감

사용자가 C6 PASS를 승인하고 M2의 현재정의범위 COMPLETE를 확정했다. runtime ABORTED는 의도한 sensor-loss safety path,test판정은PASS로유지한다. C6코드/테스트4파일을 a3886e6d486098a5e6228e2e9bd2fc66080f199d로선별commit/정상push;핵심Localization/Controller/Route/센서모델/합격기준은그대로다. 기존12/12·Windows/WSL369/369로그와코드hash를확인했으며 이번마감새테스트/주행/WSL0.

공식 docs/M2_COMPLETE_2026-09-21.md와 C6경량결과/87파일manifest,상태문서를 별도결과checkpoint로보존한다. 과거최초C1/retry01/R3audit FAIL,PID11004 incident,unrelated52파일은보존. Gitcheckpoint완료후Notion에공식반영하고재조회한다. M3는구현하지않고최소범위설계검토만다음작업으로둔다.

## 2026-09-21 — 별도 Curve Smoke 준비 실패, M2 완료 유지

사용자 승인 별도 Town04 곡선 시범시험. 최소 지도guard 선택/정적후보조사/harness 추가,신규7 및 Windows/WSL376 PASS. 실제lane centerline108후보에서 road45 lane-4/127.578m/27.568도 선택. freshPID7260,explicitTown04load1회,baseline/preflightPASS.

실행진입1회가 prepare에서 Route map mismatch로FAIL. 차량생성0/제어0/PNG0. get_waypoint 왕복조회 첫불일치0.315054m>기존0.15m,동일road/lane/폭/비junction. 61점중34점 불일치,대부분종방향차이. Controller/Localization/실제곡선추종성능은미검증. 실패후기준완화/코드수정/재주행0. cleanup/독립복원PASS,Town04/async/null/rendered/actor0,server정상exit0/포트0. 결과원본/정적상단뷰/해시보존,상세 docs/CURVE_SMOKE_RESULT_2026-09-21.md. M2 COMPLETE 유지,commit/push/Notion0. 다음은 준비검사의정적지도정합성결과검토1개.

## 2026-09-21 22:23 KST — canonical preflight 및 Town04 실제곡선1회 PASS

사용자 승인으로 기존 road45/lane-4/s380..500/61점 원본을 그대로 사용했다. 정적 route-map 검사를 같은 road/lane/s의 XODR 중심선과 비교하도록 최소 수정하고, 기존 위치0.15m/폭0.05m를 유지했다. nearest 역조회 along/cross 차이는 진단으로 남겼다. Controller/Localization/Route tracking/lookahead/gains/stop/센서 설정 불변. 신규22+기존curve7=29/29,관련143/143,Windows/WSL398/398 PASS. WSL 최초 E_ACCESSDENIED는 실행전권한차단이며 승인호출PASS. 설치map offline Town02 46/Town04 61점 및오류변형거부 확인.

fresh PID26020 → Town10HD_Opt async → explicitTown04 load1회 → 독립async/null/rendered/actor0 → curve-20260921-Town04-N0-02 정확히1회. READY564/INITIALIZING1/INVALID0/GTfallback0,127.329652m(segment59)까지진행,endpoint0.248094m/finalspeed0.000141449m/s,Sensor/GT연속정지각1.000000015s. 순항MAE0.392691m/s,lateralRMSE0.017424m/max0.025765m,충돌0. 292PNG/125,533,392bytes live counter/ledger/inventory/files일치PASS. cleanup/독립복원PASS,raw/resultJSON보존. 마지막 control16504/이미지16503(10Hz촬영),종료후stray0. 최초camera간격3frame1회 이후2frame290회도기록.

서버숨김창으로 CloseMainWindow=false가나와 PID소유UnrealWindow에 WM_CLOSE 정상종료메시지전송;force종료없음/22:22:09 exit0/포트0. 실제주행추가0. 기존curve원본20해시불변,실행source96해시불변,unrelated보존. 기존첫FAIL을덮어쓰지않고 docs/CURVE_SMOKE_RETRY_2026-09-21.md에별도기록. M2 COMPLETE유지,M3미착수,commit/push/Notion0. 다음은이번결과와검사변경검토1개.

## 2026-09-21 — 사용자 승인 Curve Smoke PASS checkpoint

M2 COMPLETE를 유지하고 별도 Town04 mild curve 실제1회 PASS를 사용자 승인 상태로 확정했다. 최초preflight FAIL/control0/NOT_RUN → along-track 분석 → canonical road/lane/s 검사 → 별도retry PASS 이력을 모두 보존한다. 현재source96개/기존22·29·143·Windows/WSL398 PASS로그를 확인한 뒤 curve 코드·테스트9개를 1aa201d77878f09cd1e6db50ce6437792675b568로commit/정상push했다. staged check에서 test_curve_smoke.py 마지막빈줄1개를 정리했고 AST동일/전후hash를 기록했다. 새 테스트·CARLA·WSL기동0.

두 번째결과checkpoint에는 다섯curve보고서와 checkpoint요약,정적route/CSV/SVG/경량JSON·해시,상태/온보딩갱신만선별한다. 최초FAIL·M2원본·292PNG/raw로그·unrelated는변경하지않는다. M2보호2,452개/curve323개hash확인. 최종상태 CURVE SMOKE PASS — actual CARLA curved-road closed-loop validation completed once. 일반곡선전체검증은아니며 sharper/repeated/N1 curve/intersection/roundabout 미검증. 다음은M3최소설계검토이고구현은시작하지않는다. Notion수정0.

## 2026-09-21 — M3 목표 확장 및 설계 문서 갱신

시작 branch main / HEAD 5510e41623f5b45f8ba08700232763c024642f16, staged0. 사용자가 전방 신호/앞차 중심의 앞선 설계를 도시형 최종 Route에 맞춰 확장했다. 회전 준비용 인접 1개 차선변경·좌/우회전·moderate traffic은 Core, 단일 차선 roundabout은 Strong Goal, 높은 밀도·복잡한 gap 상호작용은 Stretch로 구분했다.

기존 GNSS+IMU + 전방 RGB + 전/좌/우/후방 Radar를 Planned 기본 방향으로 기록했다. M3-A~G는 전방 검증과 측후방 Shadow/차선변경을 순서대로 배치한다. 범용 객체 프레임워크는 추가하지 않으며 관측 부재/실패·원 시각/출처·차선 관계·GT 평가 분리를 설계했다. 기존 정적 Route만으로 차선변경/회전 경로가 자동 생성되지 않는다는 연결 과제도 명시했다.

README/온보딩/현재 목표·상태/다음 작업과 [새 M3 설계](M3_SCOPE_MULTI_RADAR_2026-09-21.md), 결정 기록만 갱신했다. 모델·센서 사양·지연·gap/TTC·밀도·반복수는 미정이고 Side RGB/LiDAR는 근거 후 재검토다. M2 완료와 curve 실제1회 PASS 및 과거 FAIL/PASS는 변경하지 않았다. 코드·CARLA/API·센서 생성·설치·학습·새 테스트·WSL·Notion 작업은 하지 않았다. 다음 실제 구현 후보는 M3-A 관측/WorldState 계약의 오프라인 기반 하나이며 후속 승인 전이다.

문서 검토: 대상 Markdown10개 내 상대경로167개 존재 및 코드 fence 균형 확인, diff whitespace 검사 통과. 코드/설정/테스트/스크립트와 작업 전 unrelated를 포함한146파일 SHA256 불변 확인. 기존398/398은 과거 시험이며 이번에는 새 테스트를 실행하지 않았다. unrelated 일일기록/51개 untracked와 raw evidence는 선별 대상에서 제외한다.

## 2026-09-21 — M3-A 관측 계약 / WorldState 오프라인 기반

main/73c7a2adfe1db4796d718c06d1c1e763064c1a00에서 사용자 첨부 구현 요청에 따라 시작했다. 시작 local/remote main 일치, staged0, 기존 unrelated modified1/untracked52를 확인하고 보존했다. 새 m3_world.py는 기존 WorldState 하위 타입과 조립 함수를 제공하며 출처·원 측정 시각·coverage·차선별 앞뒤옆·gap/속도 부호를 검사한다. 필수 실패는 예외로 차단하고 UNKNOWN 신호는 기존 Behavior의 보수적 정지 판단에 남긴다. 기존 types/Behavior/Localization/Controller/Route/runner는 변경하지 않았다.

신규 초기48 PASS 후 교차slot 시계 모순과 GT 입력/import 경계 검토를 추가했고 최종50/50 PASS. 관련187/187, Windows3.12.14 전체448/448, WSL Ubuntu22.04.5/Python3.10.12 전체448/448 PASS(exit0). 실제 RGB/Radar/GT 생산자 연결은 미구현이고 CARLA/API/센서생성/모델설치/주행0. M2 및 곡선 성공 이력은 유지한다. [결과](M3_A_OFFLINE_2026-09-21.md), 로그 results/m3/m3a-offline-20260921/. 이번 변경은 미stage/미commit/미push이며 Notion 수정0이다.

## 2026-09-22 — M3-B0 Front RGB/Radar Shadow 설계

main/local/remote c413a3cfe9a961dfcb1e560394dc26f4fb7c1960와 staged0에서 읽기 검토했다. M3-A 오프라인 PASS는 유지한다. 기존 chase RGB와 전방 인지 카메라를 분리하고, Front만 대상으로 장착/spec 후보·좌표/원 측정 계약·검출/association·gap/radial 변환·시간/GT 경계·Shadow 시나리오/지표를 정리했다. CARLA0.9.16 공식 Radar 소스의 속도 부호와 GPU camera 지연 의미도 읽었다. 기존 결과에 ego box/roof 정적 치수가 없어 mount는 조건부 추천이다.

기존 adapter의 타 차량/신호 거부 및 M2 current-frame collector를 그대로 재사용할 수 없는 연결 과제를 명시했다. actual Camera/Radar tolerance NOT_YET_DEFINED, perception NOT_RUN/NOT_IMPLEMENTED. [B0 설계](M3_B0_FRONT_SENSOR_SHADOW_DESIGN_2026-09-22.md)와 NEXT_ACTIONS만 추가/갱신하는 문서 작업이다. 새 테스트/WSL/CARLA/API/센서/모델/코드/Notion/commit/push0. 다음 구현 후보는 독립 raw collector 오프라인 기반 하나이며 후속 승인 전이다.

## 2026-09-22 — M3-B0 checkpoint 및 M3-B1 raw collector 오프라인 구현

승인된 B0 Markdown3개만 b422422e2e8f3cec172ebbbbbb7d97c78b3dafc3로 commit/push하고 local/remote 일치·staged0 확인 후 B1을 구현했다. m3_raw.py와 m3_shadow_collector.py는 원 SENSOR stamp·arrival time·정적 config 참조와 bounded frame pairing을 분리하며 영상저장/인지/GT/WorldState/제어를 하지 않는다. 기존 M1/M2/M3-A 코드는 변경하지 않았다.

신규58 PASS 후 퇴거된 history의 측정 시간순서 검토에서 60 PASS/1 FAIL을 확인했다. high-frame timestamp를 payload와 별도로 보존하는 B1 내부 최소 보완 후 신규61/관련255/Windows509/WSL509 PASS(exit0). 실패/성공 로그는 results/m3/m3b1-offline-20260922/에 각각 보존했다. Actual Front RGB/Radar CARLA collection NOT_RUN, actual perception NOT_RUN/NOT_IMPLEMENTED, actual timing tolerance NOT_YET_DEFINED. 이번 WSL은 오프라인 회귀만이며 CARLA/API/센서생성/모델설치/Notion0. [B1 보고서](M3_B1_SHADOW_COLLECTOR_OFFLINE_2026-09-22.md). B1 변경은 미commit/미push로 사용자 검토 대기, 다음은 M3-B2 실제 연결 사전 계약 검토 하나다.

## 2026-09-22 — M3-B1 checkpoint 승인

사용자 승인 후 기존61/255/509/509 검증 로그·현재 source hash 일치를 확인하고 코드3개를 d2a1bf6081b07330c6d65d95a49dc89be04a3c34로 commit/push했다. B1 문서/상태5개는 별도 checkpoint로 보존한다. unrelated modified1/untracked52와 raw는 제외하며 새 테스트/WSL/CARLA/모델/Notion 작업은 수행하지 않는다. 다음은 B2 실제 센서 연결 전 계약을 문서로 검토하는 단계다.

## 2026-09-22 — M3-B1 checkpoint 완료 및 B2 연결 사전 계약

B1 코드3개 d2a1bf6081b07330c6d65d95a49dc89be04a3c34, 문서/상태5개 dcb2dea33f7af51fa6cf1505873ac9db3a7f6f31를 각각 commit/push했다. 기존 신규61/관련255/Windows509/WSL509 로그와 source hash 일치를 확인했으며 새 테스트·WSL은 실행하지 않았다. 기존 unrelated modified1/untracked52와 raw는 제외했다.

B2는 [연결 사전 계약](M3_B2_ACTUAL_SENSOR_CONNECTION_PREFLIGHT_2026-09-22.md)만 작성했다. B1 lock 범위, 기존 prepare의20 tick, close의stop/destroy/cleanup tick, CARLA0.9.16 stop/unsubscribe 소스를 읽었다. 작은 ingress+단일consumer, clock-domain 분리, partial-start/active callback/seal/drain 경계, 짧은 연속 raw window 및 empty-road bring-up을 추천했다. 실제 API/actor/코드 변경/테스트/모델/Notion0. B2 문서·NEXT_ACTIONS·본 로그 변경만 미commit/미push이며 actual collection NOT_RUN이다. 다음은 callback/ingress/drain 오프라인 경계 구현 하나다.

## 2026-09-22 — B2 설계 checkpoint와 M3-B2A 오프라인 연결 기반

시작 main dcb2dea33f7af51fa6cf1505873ac9db3a7f6f31. 사용자 승인 범위 B2 설계·NEXT_ACTIONS·본 로그3개만 ace8edc8cc6b566780f8e0088e7c5006d0a8d36e로 commit/push했다. local/remote 일치·staged0 확인 후 B2A를 구현했다. unrelated modified1/untracked52는 포함하지 않았다.

새 bridge/ingress/evidence-handoff3모듈과 신규테스트1파일을 추가했다. callback에서 payload credit 예약/immutable 변환, published tick 기반 단일consumer, final frame/late window/active callback Condition 대기, B1 finish 이후 selected writer drain을 검증했다. 실제 writer/PNG/CARLA API/actor/detector/association/모델/GT evaluator/Notion은0회다. 기존 M1/M2/M3-A/B1 source/기대값 변경 없음.

최초 신규60 PASS 후 동시성/종료 경계6개 추가로 최종66/66 PASS(0.043s), 관련255/255 PASS(1.047s), Windows3.12.14 전체575/575 PASS(6.071s), WSL Ubuntu22.04.5/Python3.10.12 전체575/575 PASS(37.363s), 모든 exit0. 실패0이며 순서별 원 로그·source hash는 results/m3/m3b2a-offline-20260922/에 보존한다. 기존 보호149개 및 B1 source/test3개 hash 일치. B2A는 미commit/미push·staged0이다.

최종 M3-B2A callback / ingress / shutdown-drain offline foundation PASS. Actual Front RGB/Radar CARLA collection NOT_RUN, actual timing tolerance NOT_YET_DEFINED. M2 COMPLETE/curve 실제1회 PASS를 변경하지 않는다. [B2A 결과](M3_B2A_SENSOR_INGRESS_DRAIN_OFFLINE_2026-09-22.md). 다음은 B2A 결과를 검토하여 첫 actual empty-road 수집의 운영 계약·adapter 연결 범위를 확정하는 작업 하나다.

## 2026-09-22 — B2A checkpoint 및 B2B 실제 정지 raw 수집 중단

B2A 코드4개 f538f21b1ef496fcfacb0e99dd9a675e1c6b0d76, 문서5개 1dfd2d2450abe8f9628e49c39357b19db72729a9를 각각 commit/push했다. 기존 unrelated modified1/untracked52 제외, main/remote 일치. B2B 신규 adapter/writer/runner/test와 사전 운영 계약을 추가했고 기존 제어/측위/경로/B1/B2A 알고리즘은 변경하지 않았다. 신규23/관련321/Windows598/WSL598 PASS, 모두 exit0 및 source hash 기록 후 실제 시도했다.

13:31:21 KST 전용 PID7560 시작, 최초 Town10HD_Opt async baseline 확인 후 기존 Observer로 explicit Town02 load1회. 13:32:48~51 run m3b2b-20260922-front-empty-01는 정지 prepare에서 Radar frame17892 INVALID_RADAR_DETECTION으로 중단했다. RGB/Radar actor 생성과 각19callbacks/accepted18,18same-frame pairs, staticBGRA2개7,372,800bytes 수신. 거부된 packet의 세부 값은 미기록이므로 근본 원인 미확정. ingress failure 뒤 정상 finish 미완료/진단 callback1개 잔존/final=None 후처리TypeError도 보존했다. actual control cycles0, actual driving NOT_RUN. 실패 후 source 수정/실제재시도0.

actor 제거와 settings/weather/view복원·독립 Town02 async/null/rendered/actor0 확인. Front finalization 실패 때문에 종합cleanup은 PASS로 쓰지 않는다. 서버는 PID 한정 정상 창닫기로13:33:53 exit0/port0. 최초 보조 조회 import 경로 오류(API호출 전)와 수정도 별도 실행관리 이력으로 남겼다. [B2B 상세](M3_B2B_RAW_BRINGUP_2026-09-22.md). 보호149개 및 검증된 B2B sourcehash 불변. B2B는 미commit/미push, Notion0. 다음 행동은 Radar 거부 진단과 failed-ingress 종료/후처리 보존 경계의 오프라인 보완 범위 검토 하나다.

## 2026-09-22 — M3-B2B-R diagnostics / failure finalization offline recovery

사용자 승인 범위에서 Radar 거부 진단, failure-only partial, primary/secondary 오류 분리 및 cleanup 세분화를 구현했다. 최초 B2B 소스/보고서9개 사본과 hash는 별도 results/m3/m3b2br-offline-20260922/before에 보존했으며 새 checkpoint commit은 만들지 않았다. 원본 run의 BLOCKED/제어0/frame17892/각19callback·18accepted/18pair/후처리TypeError를 변경하지 않는다.

공식 Radar.cpp 분석에서 depth≤range가 모든 ray hit에 보장되지 않을 가능성을 확인했으나 과거 offending value가 없어 원인은 미확정이다. validation threshold·packet rejection·사양·queue/window·제어/측위/경로는 유지했다. 최초 신규31개 중30PASS/1ERROR는 fake drive의 run 하위폴더 미생성으로 결과 저장이 막힌 경계였다. 원 로그를 남기고 하위 결과 저장을 독립 보호했다. 최종신규33PASS(0.103s),B2A66/B1 61/M3-A50/B2B23/capture15/coordinates12/localization27/shadow20PASS. Windows631/631(6.638s),WSL631/631(39.296s),모두exit0.

[복구 보고](M3_B2B_RECOVERY_2026-09-22.md). M3-B2B recovery diagnostics and failure-finalization offline foundation PASS; Actual Front RGB/Radar raw collection remains NOT_VERIFIED. 이번 CARLA/API/actor/재주행0,commit/push/Notion0. 다음 행동은 동일 B2B empty-road 진단 재실행1회 승인 여부 결정 하나다.

## 2026-09-22 — B2B diagnostic rerun 1회, raw depth 범위 거부 재현

사용자 승인으로 code/tests checkpoint 41ff4357e1bdc48cd39a7fa83ebcf26d482bc2d6, 첫 BLOCKED/복구 문서 checkpoint 390a974ce89aa0cd01530582b91a6e49bc2ee39a를 선별 commit/push했다. unrelated modified1/untracked52와 raw evidence 제외. 기존 Windows/WSL631 PASS source hash 일치 확인, suite 재실행 없음.

fresh PID15944에서 최초 Town10HD_Opt async baseline → explicit Town02 load1회 → 독립 async/null/rendered/actor0 확인 후 14:06:30~32 KST m3b2b-20260922-front-empty-diagnostic-02를 정확히1회 실행했다. static frame14316/index38/40의 depth60.12261199951172m > range60m가 INVALID_RADAR_DETECTION을 일으켰다. 초과량0.12261199951171875m, 정확한 tuple/source/frame/time을 보존했다. 실제제어0회/Camera view 승인NOT_REACHED. validator/사양/queue/window/제어코드 수정 및 추가재실행 없음.

각19callbacks/18accepted,18pair/710detections,accepted gap/duplicate/out-of-order/overflow0. 이번에는 callback38/38 및 PARTIAL이 저장됐고 이전 TypeError는 재발하지 않았다. 정상 FINAL은 없고 secondary finalization 두 항목과 종합cleanup ok=false를 유지한다. CARLA actor 제거와 독립 world/settings/weather/view복원은 성공했으며 전용server14:07:29 exit0/port0. 최초16파일 hash 불변. 새 run/분석/보고서는 미commit/미push, Notion0. [진단 재실행 보고](M3_B2B_DIAGNOSTIC_RERUN_2026-09-22.md).

최종 M3-B2B ACTUAL RAW SENSOR BRING-UP BLOCKED; actual driving NOT_RUN. M2 COMPLETE/curve1회 PASS 유지. 다음 판단 하나는 CARLA radial depth와 configured range의 의미를 검토하여 validation contract 최소 수정안을 결정하는 것이다.

## 2026-09-22 — M3-B2B-V Radar geometry 계약 수정 / offline validation

사용자 승인 범위에서 m3_raw.py의 공유 depth validator만 수정했다. 기존 radial depth<=range 대신 sensor-local forward 상한을 검사하며 float32 projection용 epsilon 및 비전방 ray guard를 명시했다. bridge/ingress/adapter/runner/실패 PARTIAL/cleanup 코드는 변경하지 않았다. 기존 recovery 테스트3개의 계약 기대값을 갱신하고 신규 geometry 테스트23개를 추가했다.

actual offending tuple은 validator/bridge/collector에서 PASS, 같은 각도의 ray endpoint+1mm와 negative/NaN/Inf/invalid angle/type/identity는 FAIL 검증. 신규23/관련307 PASS; Windows Python3.12.14 전체654/654(5.763s), WSL Ubuntu22.04.5/Python3.10.12 전체654/654(39.347s), 모두exit0, 이번 최초 테스트 실패0. 이전28,561조합과 확장3,780조합의 판정 차이를 geometry/rounding/non-forward로 분류했다. 과거 원본각16파일 hash불변, 과거BLOCKED/제어0/최초TypeError/두번째PARTIAL 보존.

[새 계약 보고](M3_B2B_RADAR_DEPTH_CONTRACT_2026-09-22.md). 최종 M3-B2B Radar depth validation contract corrected and offline verified; Actual Front RGB/Radar raw collection remains NOT_VERIFIED. 실제CARLA/API/actor/commit/push/Notion0. M2 COMPLETE/curve1회PASS 유지. 다음 행동은 결과 검토 후 동일 B2B actual bring-up1회 승인 여부 결정 하나다.

## 2026-09-22 — M3-B2B geometry contract checkpoint / actual raw Shadow PASS

Radar 계약 코드/테스트3개7c9e76faa6cd350c0677f6fa9add6124373bc76c 및 관련Markdown6개e445899367b7bfcbbf70b809bdb7e4ac455a4e3e를 각각commit/push했다. 기존654 PASS source109개 hash일치 확인, unrelated modified1/untracked52 보존. 이번 새 테스트/코드변경 없음.

process/port0 확인→canonical fresh PID29156(14:35:11KST)→실제Town10HD_Opt async→explicit Town02 load1회→독립async/null/rendered/actor0→m3b2b-20260922-front-empty-geometry-03를14:36:13~14:37:08 정확히1회 실행했다. static30tick 수집 이후 실제 Camera preview를 확인·승인하고 ego sensor control로 진행했다. INITIALIZING1/READY426/INVALID0/GTfallback0,progress89.760997m,endpoint0.247585m,Sensor/GT stop각1.000000015s,충돌0.

FrontRGB/Radar각457callback/457accepted,457pairs,19,606detections. rawdepth>60m303개 모두geometryPASS,forwardmax59.999565m,reject0. 정상FINAL/드레인0pending/22BGRA81,100,800bytes집계일치/전체90,221,375bytesbudgetPASS/JSON12parsePASS. cleanup/독립settings·weather·spectator복원PASS,postactor0,전용server14:37:44 exit0/port0. 중복unsubscribe warning4줄은 원콘솔에 보존했고예외/잔존actor0이다.

최초Radarframe13461의40detections에서rawvelocity2122.156~3070.814m/s가 관측됐고 이후값은-6.127133~0.000980m/s다. 원본값삭제/필터/새합격기준추가없음. 원인미확정이며raw수집PASS와속도/Perception의미검증을구분한다. [상세결과](M3_B2B_GEOMETRY_BRINGUP_2026-09-22.md). 기존두BLOCKED각16hash불변. runtime원본RUNTIME_PASS_PENDING_SERVER_EXIT를수정하지않고별도final-assessment에서serverexit까지결합해PASS기록.

최종M3-B2B ACTUAL RAW SENSOR BRING-UP PASS; Actual Front RGB/Radar raw Shadow collection verified. M2 COMPLETE/curve1회PASS 유지. 새로운actual결과미commit/미push,Notion0,추가run0,Perception구현0. 다음행동하나는저장된rawRadar의시작packetvelocity과도값과radialvelocity부호·좌표의미를오프라인으로검토하는것이다.

## 2026-09-22 — B2B 성공 checkpoint / M3-B2C startup velocity offline review

승인된 성공 기록 Markdown4개만 `7babf32245993e134a3ca314052c2cbeadace02b` / `Record M3-B2B actual raw sensor bring-up`로 commit/push했고 remote main 일치 확인. 초기 sandbox의 Git HTTPS helper 조회 실패는 권한 범위 내 정상 Git 환경에서 조회/push하여 해결했으며 프로젝트 실행 실패가 아니다. unrelated modified1/untracked52는 제외했다.

기존 geometry-03의457packet/19,606detections를 읽고 packet별 min/mean/P5/P50/P95/max/maxabs 및 첫40개 tuple/frame/time을 별도 CSV/JSON으로 기록했다(14:57:31KST 집계, 분석exit0). 큰 속도는 첫 frame13461/time18.691299077123404s의40개뿐,2122.156006~3070.813721m/s. 다음456packet -6.127133~0.000980m/s. static30개GNSS 수평위치 동일,첫frameGT속도/measurement Radar transform/서버PrevLocation은 미기록. 공식Radar.cpp의위치차분구조와현재raw복사경로를확인했으며startup transient는가장강한가설이나확정하지않았다.

같은frameGT speed>1m/s의372packet/14,789detection은모두음수로source부호와일치하는정황. hitID/target별GT가없어물체별속도정확도검증은아니다. 첫20분포/기록한계/후속A~D 비교는 [B2C 보고서](M3_B2C_RADAR_VELOCITY_REVIEW_2026-09-22.md). C안velocity만startup-invalid를추천하되미구현/N값미정. IMUframe13462의기존accel과도값도참고로남겼고범위확장하지않았다.

실제CARLA/API/WSL/새테스트/production변경/필터/Notion0. raw원본에쓰기없음,새분석은별도results/m3/m3b2c-velocity-review-20260922에저장. 이번분석기록은미commit/미push. 다음행동은Radar raw와velocity-derived observation의startup validity를분리하는오프라인계약설계1개다.

## 2026-09-22 — B2C checkpoint / M3-B2D startup validity offline foundation

사용자 승인으로 B2C Markdown4개만 b961e3ab20c5e5eeb4d5316db317415afc82e3f1 (Record M3-B2C Radar startup velocity analysis)로 commit/push했다. DECISIONS에는 당시 B2C 변경이 없어 제외했다. unrelated modified1/untracked52 및 raw evidence는 포함하지 않았다.

기존 B1 collector를 재사용하는 m3_radar_startup.py, 신규 unittest39개, actual 첫5packet/202detections fixture를 추가했다. raw validity/finite field/startup eligibility 분리, 같은generation의 더 작은 accepted frame/time 확인, 늦은 RGB pairing의 원래 판정 보존, 새instance reset을 검증했다. 기존 source/테스트111파일 hash불변이며 기존654 PASS 대상109파일도 불변이다. live ingress/adapter/M3-A/Controller/Localization/Route 및 기존 기대값 변경0.

최초 신규39/39(0.019s), 관련330/330, Windows Python3.12.14 전체693/693(5.752s), WSL Ubuntu22.04.5/Python3.10.12 전체693/693(39.548s), 모두exit0. 최초실패0. 기존914 rawpacket replay는 Radar457/19,606detections 중 첫1개 STARTUP_NO_PREDECESSOR, 후속456개 STARTUP_ELIGIBLE,457pair/raw상태/값 모두동일. 최초BLOCKED16/진단BLOCKED16/성공42파일 및 unrelated53파일 hash불변 확인. 별도 results/m3/m3b2d-offline-20260922에 로그/replay/sourcehash/verification을 남겼다.

최종 **M3-B2D Radar startup velocity validity offline foundation PASS**. **Actual Radar longitudinal relative-speed accuracy = NOT_VERIFIED**. B2D live통합NOT_RUN, 이번CARLA/API/actor/detector설치/Notion0, B2D미commit/미push·staged0. 과거B2B raw actualPASS/M2 COMPLETE/curve1회PASS 유지. Startup 원인NOT_CONFIRMED도 유지한다. [결과 보고](M3_B2D_RADAR_STARTUP_VALIDITY_2026-09-22.md).

다음 Perception 첫 구현 작업 하나는 저장된 Front RGB 기반 최소 차량 후보 검출 Shadow 인터페이스의 오프라인 구현이다. 착수 시 모델/알고리즘·설치 범위를 확정하며 이번에는 진행하지 않는다.

## 2026-09-22 — B2D checkpoint / M3-B3A vehicle-candidate interface offline

기존 신규39/관련330/Windows·WSL693 PASS sourcehash와 현재 파일 일치 확인 후 B2D 코드·테스트·경량fixture3개 f970486a0a1b044b86ba4b1d09960417d47134ce, Markdown5개 66d818b76a3ba6d5eb150446f1b44d636aaf2737을 선별 commit/push했다. 실제 local/remote main 일치, staged0, unrelated modified1/untracked52 제외. B2D 실제 relative-speed NOT_VERIFIED는 유지한다.

신규 m3_vehicle_detection.py와 test_m3_vehicle_detection.py를 추가했다. 기존 RGB raw validation을 재사용해 BGRA shape/stride/immutable/reference 경계, 별도 RGB/BGR 버퍼, 모델 독립 batch/candidate/provenance/진단 계약을 구현했다. Bbox는 원영상 반열림, out-of-frame reject, malformed는 전체batch FAILURE, class/confidence 정상필터링과 구분. 실제 detector/모델/NMS/resize/association/GT평가/Behavior 구현 없음. 기존 raw/collector/ingress/측위/제어/경로/테스트 수정0.

신규55/55(0.008s), 관련369/369, Windows Python3.12.14 전체748/748(5.823s), WSL Ubuntu22.04.5/Python3.10.12 전체748/748(40.268s), 모두exit0. 최초실패0/기존기대값완화0. 저장된 actual B2B BGRA22개81,100,800bytes는 원본 hash/shape/channel/frame/time만 읽기검증했다. 실제 detector 호출0이며 영상의 차량부재 성능검증이 아니다. 로그/환경/이미지검사/sourcehash는 results/m3/m3b3a-offline-20260922에 별도로 남긴다.

**M3-B3A Front RGB vehicle-candidate detection interface offline foundation PASS; Actual vehicle detector inference = NOT_IMPLEMENTED / NOT_RUN.** B2B actual raw PASS/B2D offline PASS/M2 COMPLETE/curve1회PASS 유지. B3A미commit/미push·staged0. 이번CARLA/API/actor/설치/모델다운로드/Notion0. 다음 작업 하나는 lightweight pretrained 차량 detector 후보를 비교·선택하기 위한 요구사항 확정이며 이번에 모델을 선택하지 않았다. [상세 보고](M3_B3A_VEHICLE_DETECTION_INTERFACE_OFFLINE_2026-09-22.md).

## 2026-09-23 기록 — 09-22 M3-B3B1 설치·저장영상 inference

B3B0 Markdown4개만 9e939361c2600a5ec62b5c5f68dcb450ed61ebf1로 선별 commit/push했다. 이후 전용 WSL venv에 Nano만 설치, 기존 project venv freeze --all 불변. 준비 최초200MB임시상한은 공식weight366,287,238bytes와 달라 exit1; metadata로 동일Nano의 정확한 size/MD5를 확인해정정, 최초plan/실패를보존했다. 추가model0.

새 dependency-free m3_rfdetr.py/test_m3_rfdetr.py와 별도 benchmark script를 추가했다. 신규22/관련424/Windows전체770(5.837s)/WSL전체770(41.437s) 모두collected=executed,exit0. 기존114source변경0. 23:59:15.390080~23:59:32.308664 KST(09-22)에 CUDA모델 load2.410800s/최초inference1517.785ms, warm-up10/같은frame50/22장×2=44를분리해총105calls,22/22입력B3A성공/exception0. actualmodel384×384/원bbox1280×720/원stamp보존, peakallocated160.441MiB/reserved186MiB. steadyimagesmean24.200/P9550.042/max58.044ms.

raw2517/차량후보253/nonvehicle2264, 차량confidence0.050054~0.262711이며 대표영상 배경오탐확인. AccuracyNOT_VERIFIED,productionconfidenceNOT_DEFINED. 환경보존보조검사는 before freeze --all / after기본freeze 옵션차이로최초exit1; 별도동일옵션검사PASS,원실패보존. DINO구조/OpenCVfallback/unoptimized경고기록. B2B16+16+42파일/unrelated53개hash불변.

**RF-DETR Nano offline inference benchmark PASS; CARLA vehicle detection accuracy NOT_VERIFIED.** B3B1미commit/미push·staged0. 이번CARLA/API/actor/newscene/Behavior/fallback/Notion0. 자정이후는문서및보존검사만수행했다. 다음결정하나는 single-lead Shadow detector처리주기/latest-frame정책 승인이다. [상세결과](M3_B3B1_RFDETR_NANO_BENCHMARK_2026-09-22.md).

## 2026-09-23 — B3B1 checkpoint / M3-B3B2 scheduler offline foundation

기존22/424/Windows·WSL770 PASS 기록과 sourcehash를 확인한 후 B3B1 코드3개 d2de46fed046038d8f6764b45b837841968c0cd8, Markdown5개 4360cfed610404f036d38c0fb0bf0bbd6e23ec87을 선별 commit/push했다. 문서 staged diff check는 보고서의 Markdown trailing spaces만 최초 exit2였고 공백만 정리 후 PASS했다. 프로젝트 테스트 FAIL은 아니다. Weights/venv/raw/unrelated는 제외했다.

새 m3_detector_scheduler.py와 test_m3_detector_scheduler.py를 추가했다. Model-independent B3A backend 기반으로 measurement-frame cadence, 단일 worker/pending1개, 상태 분리, 원stamp/monotonic 진단, warm-up, bounded history, shutdown cancellation/timeout/late-result seal을 구현했다. 기존 production source/tests/config 및 실제 adapter는 수정하지 않았다. Accepted RGB의 actual runner handoff와 Radar paired-frame retention은 후속 설계가 필요하며 이번에 연결했다고 주장하지 않는다.

신규 최초41/41(0.156s), 미완료 active frame 진단 보완 후41/41(0.152s), 관련446/446, Windows Python3.12.14 전체811/811(6.005s), WSL Ubuntu22.04.5/Python3.10.12 전체811/811(40.828s), 모두exit0/collection=execution. 테스트 최초실패0/기존기대값완화0. 실제100ms 초과 fake 지연 중 pending peak1/49개superseded/101과201만처리한 case는 backlog 정책의 단위검증이며 actual RF-DETR/CARLA 처리율 검증이 아니다. 로그/환경/보존 검사는 results/m3/m3b3b2-scheduler-20260923에 별도로 남긴다.

**M3-B3B2 detector scheduling/latest-frame offline foundation PASS. Actual single-lead vehicle detection Shadow = NOT_RUN.** 이번CARLA/API/actual추론/새모델다운로드/positive scene/association/Behavior/Notion0. B3B2미commit/미push·staged0. 다음 작업 하나는 A안 기반 single-lead detector Shadow actual runner의 최소 연결·실행 전 계약을 설계하고 승인받는 것이다. [보고서](M3_B3B2_DETECTOR_SCHEDULER_OFFLINE_2026-09-23.md).

## 2026-09-23 — B3B2 checkpoint / B3B3 single-lead runner preflight 설계

기존B3B2 final-preservation과현재source/doc해시가일치하고41/446/Windows·WSL811 collected=executed PASS기록을확인했다(재시험0). 코드2개7fb7622c7c62592535db74b6be58f6d8fea29f99,Markdown5개aa0ad72c8335a7c5beba28bcd30a1910f090c8c3를각각 staged list/diff/check/stat 확인후commit/push했다. 실제remote main일치/staged0,unrelatedmodified1/untracked52/raw/weights/venv 제외.

00:57:12~00:57:19KST 두WSLvenv의metadata/import/CUDA가시성을읽었다. perception에는carla가없어unified환경BLOCKED; project에는carla0.9.16만있고ML미설치인원래분리를확인했다. 두환경의autonomy.__file__은동일workingtree,Python3.10.12/CPython3.10ABI동일. torch2.10.0+cu128/vision0.25.0+cu128/rfdetr1.10.1/CUDA12.8·RTX4060Ti 확인. model생성/추론/socket접속/설치없음. 기존inference-freeze에기록된76개버전도현재metadata와일치한다. 진단process exit0은증거저장성공이며unifiedPASS는아니다.

Source 검토로 prepare의 traffic0 전제, supervisor의 모든 다른 차량 차단, raw consumer의 RGB payload handoff 부재를 확인했다. 같은 frame의 GT 보관, output 지속 저장 경계, lead 소유권과 cleanup도 설계에 반영했다. 정적 Town02.xodr/기존 route/bbox로 lead 진행 가능 길이를 계산하고8초 관측 window를 추천했다. 도로조회 API는 사용하지 않았다. 이번 보고서/STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG만 수정했으며 실행코드/설정/테스트/README 변경0.

B3B3 design reviewed; unified environment preflight BLOCKED by missing CARLA client; Actual single-lead vehicle detection Shadow NOT_RUN. 새로운suite/CARLA/API/actor/모델추론/설치/다운로드/association/Behavior/Notion0. B3B3미commit/미push·staged0. 다음하나는계약검토후 unified environment preflight + single-lead Shadow runner 최소offline연결구현이다. [상세보고](M3_B3B3_SINGLE_LEAD_SHADOW_RUNNER_PREFLIGHT_2026-09-23.md).


## 2026-09-23 M3-B3B4 unified single-lead Shadow — actual 1회, 전체 FAIL 보존

B3B3 문서 checkpoint b86c42c9b29c28dbc118e922e64d64e65321829f commit/push. Perception venv에 carla0.9.16만 추가, 기존 ML/project venv 불변 확인. 최소 consumer bridge/lead scenario/GT2D evaluation/8초 window/종료 연결 구현. 신규40·관련453·Windows/WSL각851 PASS 후 actual `m3b3b4-20260923-single-lead-01` 1회 실행. staticwarmup10, observation8.000000119s, eligible/processed79/79, visible/positive79/79, rawRGB/Radar222/222. INITIALIZING1/READY191/INVALID0/GTfallback0/collision0, Sensor/GTstop1.000000015/1.050000016s.

전체 FAIL 직접조건은 lead_absent=false(get_actor cached actor-description 조회). 독립post는Town02/async/null/rendered/actor0이며기존cleanup/restoration/drain PASS. 공식CARLAsource상cachedlookup이liveabsence검사가아닌것이강한설명. 원본FAIL유지,실행후코드수정/재주행0. 전용PID25676정상WM_CLOSEexit0/port0. Positive vehicle detection observed=YES와infrastructureFAIL분리,accuracy/threshold미검증. 원본55파일97,577,178bytes/200MiB이내. [고정기준·전체결과·원인·evidence](M3_B3B4_SINGLE_LEAD_SHADOW_2026-09-23.md). B3B4미commit/staged0/Notion0. 다음한가지:leadcleanup판정의offline보완범위검토.


## 2026-09-23 B3B4 cleanup 의미 보완 / immutable offline re-audit

기존 destroy 이후 get_actor(None) 검사를 actor-description cache와 생존의 혼동으로 분리했다. 새 cleanup은 owned IDs/destroy 결과, current world enumeration, 독립 SessionObserver enumeration을 보존하며 예상 밖 actor도 FAIL이다. action 실패/absence 성공은 각각 기록하고 observer 누락은 UNVERIFIED. 실제 제어·Localization·Controller·Route·sensor/threshold 변경 없음.

신규30/M3관련483/lifecycle134/Windows·WSL각881 PASS(exit0), immutable 원본55/55 유지하며 corrected re-audit25/25 PASS. 원본 overall FAIL/lead_absent=false와 원본보고서를 그대로 보존하고 corrected infrastructure PASS를 별도로 기록했다. lead139/child140 destroy bool은 직접 기록 부재이므로 실행 source SHA와 빈 오류목록의 추론이라고 명시한다. 독립 post actor0는 직접 관측근거다. 새 live cleanup actualNOT_RUN, 이번 CARLA/API/재주행/commit/push/Notion0. 후보4795개/positive79/79는 정확도검증이 아니다. [상세보고](M3_B3B4_CLEANUP_REAUDIT_2026-09-23.md).


## 2026-09-23 B3B4 corrected verdict 승인 및 checkpoint

사용자가 original overall FAIL / corrected cleanup PASS / infrastructure CORRECTED PASS / positive YES / new live verifier NOT_RUN / production accuracy NOT_VERIFIED의 분리를 승인했다. 코드·테스트11개는 3b72885323d6d558e08b4e09e7d0f566c648479a로 commit/push. 문서6개를 별도 checkpoint하며 raw55/weights/venv/unrelated53개는 제외한다. 실제 diff가 새 runner/adapter와 cleanup 모듈에 연결돼 두 code commit을 인위적으로 나누지 않았다. 기존881 Windows/WSL PASS sourcehash일치, source변경/재시험 없이 checkpoint. 후속 B3B5는 기존 JSONL만 재사용하는 offline calibration이며 실제주행/새 inference/production threshold 적용을 승인한 것이 아니다. 원본 보고서는 변경하지 않았다.

## 2026-09-23 M3-B4A minimal Radar-camera association

사용자 축소 범위에 따라 same-frame matching, polar→local Cartesian, static Radar→Camera projection, bbox membership, overlap AMBIGUOUS, bounded Radar64frame(최대256 point/frame), B2D 원 startup eligibility 보존만 구현했다. Association 입력 threshold0.10은 적용하되 detector raw0.05는 유지한다. 기존 single consumer에서 처리하고 기존 runner --association으로 선택 연결, 종료 drain 뒤 마지막 결과/별도JSONL/summary/top-level 검사까지 준비했다. GT는 평가에만 있고 association/제어로 전달하지 않는다.

신규36/M3관련552/Windows·WSL전체각950 PASS(exit0). 초기33 PASS 후 추가GT독립성 fixture에서 서로 다른 임시session 이름을 비교해1 FAIL; fixture session을 동일하게 수정했다. 실패로그보존, production 수정으로 기대값을 맞추지 않았다. B3B4 원본55/unrelated53 SHA불변. 신규 module/test 2개와 기존 adapter/runner 최소연결 외 algorithm/config 변경없음. Historical replay복원·clustering·bbox expansion·gap·relative speed·새calibration 없음.

Actual Radar-camera association Shadow=NOT_RUN. CARLA/API/새inference/staging/commit/push/Notion0. 다음하나: 결과검토 후 fresh-session single-lead actual association Shadow1회. [상세](M3_B4A_MINIMAL_ASSOCIATION_2026-09-23.md).

## 2026-09-23 M3-B4B actual association Shadow 1회

B4A9개선별checkpoint85c79796380bb689a85e595e5d1d99f2b9ae2ba9 push; B3B5미커밋/관련없는파일보존. 전용PID16420 fresh→Town02명시load1회→8초single-lead --association1회. Run m3b4b-20260923-single-lead-01. Thresholdassociation0.10/raw0.05·기존모델/센서/제어/30m조건불변.

Processed79/same-frame79/missing0, GTbestpositiveIoU79 중 Radar evidence79(100%); IoU≥0.5 diagnostic73/73. 내부824점 중822ambiguous/2unique이므로uniqueidentity/productiongap검증아님. Rawdepthmean36.323/P95 37.913/max59.763m. Candidate ASSOCIATED50/AMBIGUOUS750/NO_RADAR_EVIDENCE643. Point전체3880, unique62/ambiguous902/unmatched2916. GT는사후평가전용.

Runtime18/18/exit0, INITIALIZING1/READY191/INVALID0/GTfallback0/collision0, Sensor/GTstop1.000000015/1.050000016s, cleanup/restore/independentactor0/newliveownedIDverificationPASS/serverexit0. 원run57/기존B3B4원55/unrelated53hash불변. 보조audit Path/string TypeError1회만helper에서수정/기록; production수정·actual재시도0. M3-B4B ACTUAL RADAR-CAMERA ASSOCIATION SHADOW PASS. 결과미commit/미push/Notion0. 다음하나:저장point로최소gap대표값·혼입처리검토. [상세](M3_B4B_ACTUAL_ASSOCIATION_2026-09-23.md).


## 2026-09-23 — M3-B4C gap offline calibration

B4B checkpoint 2f5faef push 후 저장79frame만 분석. Rigid extrinsic/ego bbox clearance 및 min/P10/P25/median 구현. GT lead 3D 미저장으로 reference0/79, errors=null, INSUFFICIENT_EVIDENCE. 신규18/M3관련570/Windows·WSL968 PASS. WSL 최초 E_ACCESSDENIED는 테스트 미시작, 권한 확장 후 exit0. B4B57/B3B4 55/unrelated53 원본 불변. CARLA/inference/Notion0, B4C 미commit. [보고서](M3_B4C_GAP_CALIBRATION_2026-09-23.md).


## 2026-09-23 — M3-B4D actual gap Shadow FAIL / harness guard

B4C2852c7bcheckpoint push 후 same-frame GT 기록/lead15 mode 최소 추가。Actual1회4.6s에서새ego>6m/s감독ABORT(6.028864m/s, gap30.255255m). B4B정상max6.109467m/s이력을사전에반영하지못한harness조건오류; Controller/association성능실패아님. RuntimeFAIL/ABORTED원본보존, 재시도0. Partial45/45GT/association, minMAE0.019951m;30m이상만있어temporaryINSUFFICIENT_EVIDENCE. Cleanup/restoration/postactor0/serverexit0PASS, stop1s미검증. 관련102/WindowsWSL976PASS;fixture인자순서2error테스트수정로그보존. 원B4D55/B4B57/B3B4 55/unrelated53hash불변. 결과미commit/Notion0. 다음하나:6m/s감독조건검토. [보고서](M3_B4D_ACTUAL_GAP_2026-09-23.md).


## 2026-09-23 — B4D corrected actual gap Shadow PASS

6m/s신규상한은기존B4Bmax6.109467/M2N0max6.122784와충돌한harness제약이므로predicate제거/새숫자교체0. Adapter/runnerpreflight/test3파일만수정,관련102/WindowsWSL976PASS. Correctedgap-02actual1회8.000000119s/79Camera=Radar=GT,collisionINVALIDfallback0,stopdraincleanuprestorationactor0/serverexit0PASS. Originalgap-01FAIL62hash보존. Minimum−0.772536moutlier/maxjump1.201775로채택보류;P10MAE0.027550/RMSE0.033880/P950.064769/max0.114139m로temporaryShadow추천. Production/holdout아님,GT-bestbbox평가용. Gap26.182~33.373m,point1029전부ambiguous/startupeligible. 다음하나:저장radialvelocity의부호/투영검토. Actual추가0/relative-speed구현0/FOLLOW0/commitpush0/Notion0. [상세](M3_B4D_CORRECTED_GAP_2026-09-23.md).


## 2026-09-23 — M3-B4E relative-speed offline validation

**M3-B4E minimal relative-speed interpretation offline validation PASS.** 저장 B4D corrected 79 frame만 분석. Temporary gap=P10 유지; temporary relative-speed=eligible bbox raw radial velocity median. Scalar proxy MAE0.033187/RMSE0.052929/P950.104485/max0.207110m/s, 부호79/79. 실제 순간 GT velocity vector 미저장: scalar proxy와 position-derived interval reference를 분리했으며 production=NOT_VERIFIED/actual relative-speed Shadow=NOT_RUN. 신규11/관련243 PASS(exit0), CARLA/inference/Notion0. B4D checkpoint17e3307 main push 완료, B4E미commit. 원본FAIL55/correctedPASS57 hash불변. Median은한run의GT-bestbbox평가용임시안이며정확한순간종방향GT검증은다음actual에서필요. [보고서](M3_B4E_RELATIVE_SPEED_2026-09-23.md).


## 2026-09-23 — M3-B4F actual gap + relative-speed Shadow

**M3-B4F ACTUAL GAP + RELATIVE-SPEED SHADOW PASS.** Actual1회/8.000000119s/79 Camera=Radar=exact GT. P10 gap MAE0.027558/RMSE0.033897/P950.064769/max0.114139m; median relative-speed MAE0.033151/RMSE0.052912/P950.104473/max0.207109m/s, 부호79/79. Same-frame ego/lead GT velocity 벡터 평가 전용 기록. Collision/INVALID/GTfallback0, Sensor/GTstop1.000000015/1.050000016s, drain/cleanup/restoration/postactor0/serverexit0 PASS. 신규9/관련252/WindowsWSL996 PASS. B4Echeckpoint2a58354 push완료; B4F미commit. Production추정기NOT_VERIFIED/FOLLOW NOT_RUN, M2 COMPLETE유지. 전용PID24712 fresh→Town02명시load1회→19/19runtimePASS→independentasync/null/rendered/actor0→정상WM_CLOSEexit0. Source136hash/원FAIL55/corrected57/unrelated보존. 다음하나:GT-free LeadVehicleObservation 최소연결. [보고서](M3_B4F_ACTUAL_GAP_RELATIVE_SPEED_2026-09-23.md).

## 2026-09-23 — M3-B4G sensor-only lead actual Shadow FAIL

B4F f6165c7 checkpoint main push 후 sensor-only typed selector + 별도 GT evaluator 연결. 신규15/관련267/Windows·WSL1011 PASS; GT input/type/source 경계, same-frame sensor EgoState, nearest P10+route relevance, median/startup/absence/failure/tie 검증. Actual1회8.000000119s/79 validlead, overlap79/79이나frame7289 낮은IoU0.092453 bbox의5점에서19.689695m nearhit가P10을22.677373m로내림(GT26.509581m,error−3.832208m). GapMAE0.075827/RMSE0.432960/maxjump3.951513m;relativeMAE0.033145m/s. Infrastructure20/20 및stop/drain/cleanup/restoration/actor0/serverexit0 PASS, 최종selectionFAIL 분리. PID19632 fresh정상→Town02명시load1회→run1회→WM_CLOSEexit0; 추가run/튜닝0. B4F59/originalB4D55/correctedB4D57/unrelatedhash불변. B4G미commit/staged0/Notion0. 다음하나:저장frame7289의후보선택/relevance최소보완검토. [보고서](M3_B4G_SENSOR_ONLY_LEAD_2026-09-23.md).

## 2026-09-23 — B4G duplicate suppression replay: no effective correction

기존79frame no-suppression 전체selection exact재현. Confidence-ordered directNMS IoU0.3/0.5/0.7만비교,GT는evaluator전용. 문제candidate10↔GT-best1 bboxIoU0.047401/maxotherIoU0.080552로모든기준에서singleton유지. 셋모두gapmax3.832208m/frame7289선택동일. NMS0.3의GTIoU≥0.7은28→75frame으로개선하지만핵심outlier해소실패라채택안함. 신규8/관련275PASS(exit0),분석첫시도Routeyaw추가field TypeError는utility의xyz명시로해결. Productionselector/estimator변경0,actual/inference/commitpush/Notion0. OriginalFAIL원run63개hash보존. 다음하나:낮은IoU후보의혼합Radar지지구분최소기준검토. [보고서](M3_B4G_DUPLICATE_REPLAY_2026-09-23.md).

## 2026-09-23 — B4G point-level lane relevance insufficient

저장79frame/두규칙만비교,baseline79전체selection원본일치. SensorEgoState+정적Route+기존4m폭에서각Radar점투영. Frame7289nearhit clearance19.689695m/egox22.129597m/laneoffset−0.763361m로IN;far-tail만제거돼P10 22.677373→21.930454m/error−4.579127m. Bbox포함unique1166point중98제거,전체3992중1941제거. Frame7153에서support1 candidate31로바뀌어GTIoU0/maxerror6.435956m. OverallMAE0.165463/RMSE0.889480/P950.084302m,valid79/overlap78. 신규5포함관련133PASS(exit0),original63hash불변. Production/actual/inference/commitpush/Notion0. 다음하나:minimumRadar support/coherence gate검토(미구현). [보고서](M3_B4G_POINT_LANE_REPLAY_2026-09-23.md).

## 2026-09-23 — B4G minimum support-only offline replay

전체candidate1475개support/confidence/P10/selected집계;GT-best79개support min6/P57.9/P2510.5/median13/P7515/P9518.1/max22. 확정7289문제후보support5,lowIoU진단8개는support3~16으로GTidentity와구분. ≥2/3baseline동일,≥4/5outlier잔존,≥6은79/79lead유지하며7289candidate1/gap26.526934/error+0.017353m. GapMAE0.028157/RMSE0.039953/P950.066222/max0.210600m,relativeMAE0.033152m/s. 7153lanefilter실패는재현하지않고원래정상candidate8유지. 신규7포함관련135PASS(exit0),original63hash불변. Temporary Shadow minimum support6추천,production/runtime actual검증아님. 이번은utility/tests/docs만,actual/inference/commitpush/Notion0. 다음하나:승인후support6최소연결+correctedactual1회. [보고서](M3_B4G_MIN_SUPPORT_2026-09-23.md).


## 2026-09-23 — B4G support6 corrected actual Shadow

**M3-B4G CORRECTED SENSOR-ONLY LEAD OBSERVATION SHADOW PASS.** Support6만runtime추가,actual1회8초/valid79/absence0/invalid0. GapMAE0.027588/RMSE0.036261/P950.071404/max0.139268m,relativeMAE0.033143m/s,maxgapjump0.530523m. 355candidate reject/GT overlap79;collision0/cleanup복원actor0/serverexit0. 관련651PASS,original63hash보존. Temporary support6 actual1회/production NOT_VERIFIED/FOLLOW NOT_RUN. Local checkpoint0068794;push자동승인차단/새변경미commit. [보고서](M3_B4G_CORRECTED_SENSOR_ONLY_LEAD_2026-09-23.md).

## 2026-09-23 — M3-D first sensor FOLLOW actual1회

**M3-D FIRST SENSOR-BASED FOLLOW CLOSED-LOOP PASS.** Actual1회8초,CRUISE120→FOLLOW37cycles(frame6152/elapsed6.15s),validlead79/79,controlvalid157+startupwait3,stale/invalid/collision0. 기존Behavior/Controller불변,target5.5556→4.9144m/s,egoFOLLOW시작5.1608→마지막4.4198m/s. 정지포함minGTgap10.209499m,stop/drain/cleanup복원actor0/serverexit0. 신규9/전체1058PASS,원B4G두run126hash불변. B4Gcheckpoint e2cbbd7 push완료;M3-D미commit. FOLLOW37주기/undershoot관측으로production/장기안정성미검증. [보고서](M3_D_FIRST_FOLLOW_2026-09-23.md).

Freshness0.25s=기존B4Gage0.10+detector0.10+control0.05. 초기gap12m로기존FOLLOW진입11.333m를통과하도록구성하고12mShadow-onlyGTguard는FOLLOW에서제외;기존collision/route감독유지. 신호는scenario-disabled이며sensor인식으로위장하지않음. Generic sensor-lead-summary의고정FOLLOW NOT_RUN문구는metadata불일치로원본보존/최종보고명시.

## 2026-09-23 — M3-D sustained sensor-based FOLLOW

- First-run checkpoint55aa52588380983f637e2435a0cd0156714ba627 commit/push 완료, raw/unrelated 제외.
- Scenario-only gap/window 전달과 sustained elapsed-time 판정 보완. 신규·관련13/13, Windows1062/1062 PASS(exit0); WSL전체unit suite 재실행 없음.
- 실제 run m3d-20260923-follow-sustained-01 정확히1회. Town02/N0/seed2042/ego20·lead15/실제초기간격9.997271m/window10.000000149s. FOLLOW115주기 중 연속109주기5.400000080s, CRUISE82, startupwait3. 중간 mode전환2회는 앞차초기출발/ego접근으로 설명되며 sustained중전환0.
- Validlead99, stale/INVALID/GTfallback/collision0, minGTgap9.586026m. Target변화와ego응답 확인; sustained undershoot1.409238m/s도 보존. Raw22/81,100,800bytes accounting일치, 전체104,280,619bytes. Drain/cleanup/restoration/actor0/서버PID24656 exit0/port해제PASS.
- 원firstFOLLOW63+originalB4G63+correctedB4G63hash불변, 실행전source108hash일치. 공용evaluator의stale FOLLOW NOT_RUN문구와unsubscribe경고는원본보존/보고서에구분.
- M3-D SUSTAINED SENSOR-BASED FOLLOW PASS; production NOT_VERIFIED; 반복검증M5유보. 이번새변경미commit/미push/Notion미수정. [상세](M3_D_SUSTAINED_FOLLOW_2026-09-23.md).

## 2026-09-23 — M3-D2 stopped-lead actual1회 FAIL

Sustained checkpoint11파일 a079634a8a9b248522e2c05473a9ab8d825137fb push완료. D2는기존Behavior/Controller·freshness0.25/P10/median/support6불변,lead7초cruise후1m/s²감속·window18초·initial10m로사전고정했다. 신규5포함관련18/M3 669/Windows1067 PASS(exit0) 후fresh PID22468로actual정확히1회.

Window+10.650s/frame3231에서age0.250000003725s(frame3226)의strictfreshness위반으로INVALID→ABORT. Lead완전정지이전이어서정상stopped-lead응답PASS가아니다. Target감소/ego감속은확인;ABORT후brake1·finalspeed0·hold1s·collision0·minGTgap6.285480m·drain/cleanup/settings-weather-spectator복원·actor0·serverexit0. Runtime no_invalid는Localization에한정되며leadcontrolINVALID1별도기록. Frame3228후속결과는drain에존재하나제어반영지연원인은미확정;3.725ns 경계차이만을유일원인으로단정하지않는다.

원본FAIL/ABORTED60파일과manifest보존,기존FOLLOW두run/B4Gcorrected189hash불변. 실제실패후수정·튜닝·재시도0. D2미commit/미push/Notion0. 다음하나:저장된관측전달/소비timing과freshness경계진단. [상세](M3_D2_STOPPED_LEAD_2026-09-23.md).


## 2026-09-23 — D2 freshness boundary minimal offline diagnosis

**D2 freshness boundary offline correction verified.** Frame3226→3231은5ticks이고age0.250000003725s는5×float32(0.05)다. 기존inclusive0.25s 경계의수치구현문제를국소수정했다. 단RGB3227 arrival186.8ms/ingress지연 및3228추론58.7ms도실측되어순수FLOAT_BOUNDARY로단정하지않는다. Timestamp기준/약3.725ns표현오차만허용,0.30s완화없음. 신규포함관련19/M3 674PASS,원60hash불변. OriginalD2FAIL/ABORTED·stopped-leadNOT_VERIFIED·sustainedFOLLOW PASS유지. CARLA/commit/push/Notion0. [진단](M3_D2_FRESHNESS_DIAGNOSIS_2026-09-23.md).

## 2026-09-23 — corrected D2 actual1회와 meaningful stale

**M3-D2 CORRECTED SENSOR-BASED STOPPED-LEAD RESPONSE FAIL / runtime ABORTED.** Corrected actual1회 `m3d2-20260923-stopped-lead-02`. Frame1633/source1628 age0.250000003725s는허용됐고,1634의6ticks/0.300000004470s는정상INVALID→ABORT. RGB1630 arrival287.333ms,다음결과는abort보다5.846ms늦어실제pipeline지연이다. FOLLOW123/CRUISE87,정상lead/ego정지NOT_REACHED;ABORT후stop hold1s/collision0/GTfallback0/cleanup복원actor0/serverexit0. Original60hash보존. Freshness checkpointbf15cfd push완료,관련94/Windows1073PASS. 추가완화·재시도없음. SustainedFOLLOW PASS유지,stopped-leadNOT_VERIFIED/M2 COMPLETE. [보고서](M3_D2_CORRECTED_STOPPED_LEAD_2026-09-23.md).

5tick표현오차구제는실제작동,6tick거부도유지됐다. 정상FOLLOW정지와ABORT정지를분리한다. 지연의정확한root actor는미확정이며0.30s확대의근거로사용하지않는다. Timing보강/actual결과는미commit,Notion수정없음.

## 2026-09-23 — D2 client-side completed-result handoff

**D2 critical-path ordering fix offline verified; actual revalidation NOT_RUN.** 1628 결과는 다음 tick1630 시작28.082ms 전에 이미 완성됐지만 기존 runner는 tick/수집 후에만 관측을 조립했다. 316.517ms는 생성→assembly 시작 구간이며 단일 lock/IO 원인은 미확정이다. FOLLOW cycle 입구에 완료 결과 poll을 추가하고 기존 제어 전 poll도 유지했다. timestamp/source/freshness0.25s 불변. 신규2/관련96/M3 677PASS. run01 FAIL(float경계+delay)/run02 FAIL(6tick실제지연)/sustainedFOLLOW PASS 유지. Checkpoint faab0df push 완료, 새 순서 수정은 미commit. [진단](M3_D2_CRITICAL_PATH_2026-09-23.md).

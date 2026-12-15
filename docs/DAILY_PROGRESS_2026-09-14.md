# 일일 진행상황 — 2026-09-14

## 날짜
한국시간 2026-09-14, 원본/Git 집계 cutoff 23:16:28 +09:00. 밤23:30 정기 실행 전 초기 기록이며 이후 같은 날짜의 새 사실은 이 문서에 추가한다. 야간 기록 작업은 읽기와 문서/Notion만 수행했고 코드/테스트/CARLA/WSL/설치/시스템 설정/commit/push를 실행하지 않았다. 오늘 앞선 사용자의 별도 승인으로 수행한 작업과 구분한다.

## 오늘의 목표
M1 미검증 변경과 실패 근거를 복원하고, 주행 결과 신뢰성 보강과 Town02 전용 운영을 거쳐 실제 직접 경로를 복구한다. 성공한 상태를 known-good 로컬 커밋으로 보존하고 남은 최종 시험 범위를 분리한다.

## 실제로 수행한 작업
- A 재개 검토, C 전 runner/cleanup/저장 실패 보강, 운영 진입점·시각 해석·Windows 확인 분리와 Town02 조건부 API 준비 구현.
- 18:50~18:55 C 개발 시험:10km/h 촬영 주행1회 PASS, Town10 복원 중 최초세션FAIL, 서버 재시작1회 후 상태RECOVERED(추가 주행0).
- N1 준비 과정의 권한/WSLInterop/시각/진단명령/서버부재/지도 불일치를 단계별로 기록. N1 정상 주행은0회.
- 22:51:53~22:52:22 직접 복구:20km/h 동일 경로 capture=false1회 PASS. Town10HD_Opt→Town02 load1회, 확인 후 기준 저장, 현재 runner→저장→정리·복원 확인.
- 23:09:48 기존 승인에 따른 로컬 known-good commit c9ca5d5911b29b2323f18b3c79f614fb42ef0069 생성(33파일). 자동 야간commit이 아니며 push없음.
- 이번 기록 작업에서 매일23:30 한국시간의 기록 전용 자동화를 등록했다. 새 기능/시험/commit/push는 자동화 권한에서 제외한다.

## 검증된 결과 — A 실제 검증됨
실제 CARLA와 오프라인 시험을 구분한다. 오늘 확인된 주행은 C1회+직접복구1회로 총2회이며 최종 N1은NOT_RUN이다. 서버 시작 횟수나 읽기 API 연결을 주행 횟수로 합산하지 않는다.

기존 테스트 기록: A34개PASS(exit0), C 전 보강의 초기47개 중 실패5/오류2(exit1)→수정 후63개PASS(exit0), Town02 운영 준비92개PASS 및PowerShell23검사, 시각 수정 후Windows/WSL105개PASS(exit0), Town02 API 준비Windows/WSL119개PASS와PowerShell120+23검사, 직접 복구 관련WSL17개PASS(exit0), known-good 선별Windows109개PASS(exit0). 서로 다른 시점/범위이므로 수를 합산해 고유 테스트 총수나 실제 CARLA 검증 개수로 주장하지 않는다. 119개/PowerShell 수치는 해당 보고서 근거이며 이번 재실행 없음. disk full 출력은 저장 실패 주입 테스트이며 실제 디스크 부족이 아니다.

## 주요 수치
단위는 속도m/s, 거리m. 미측정은 추정하지 않는다.

| 항목 | C 개발 시험 | 직접 복구 |
|---|---|---|
| 실행ID | c-20260914-10kph-01 | direct-recovery-20260914-01 |
| 주행지도 | Town02 | Town02 |
| 목표속도 |10km/h |20km/h |
| 실제주행횟수 |1 |1 |
| 주행/세션 |PASS / 최초FAIL→별도RECOVERED |PASS / PASS |
| 순항 speed MAE |0.04341521882883169 |0.14895135197661208 |
| 횡오차 RMSE |0.0008968943012655579 |0.0011084912435094035 |
| 최대 횡오차 |0.004143577552614737 |0.004170576246358909 |
| 종점XY거리 |0.2495042951201754 |0.2494585287075275 |
| 최종속도 |0 |0 |
| 충돌이벤트 |0 |0 |
| 표본/순항표본 |724/562 |420/216 |
| 결과JSON 저장 |성공 |성공 |
| 주행cleanup |PASS |PASS |
| 주행 settings/weather/spectator 복원 |모두true |모두true |
| 시점 위치/각도 오차 |0.0000305176 /0도(보고서 반올림) |0 /0도 |
| 세션종료 지도복원 |Town10 복원timeout·서버종료, 재시작후RECOVERED |Town02유지·사후확인PASS |
| capture |true,PNG377장171.43MiB |false,저장영상/이미지없음 |

어제 dev-20kph-02(MAE0.1471748314946927, 종점0.24964153783752285)는9/13 실행이다. 오늘 비교/커밋됐다고 오늘 주행으로 세지 않는다. 단1회 비교로 통계적 개선을 주장하지 않는다.

## 구현됐지만 실제 검증되지 않음 — B
- Town02 준비의 이미Town02 무재로드/실패차단 분기는 오프라인 확인이며 오늘 직접복구에서 실제 실행한 것은 Town10→Town02 단일 로드다.
- 기존 offset·중단 기능/판정 코드의 존재와 대역시험PASS는 최종 실제±0.5m/사용자Ctrl+C 시험PASS가 아니다.
- Windows 관리 계층에는 수정/대역시험이 있으나 최종 정상 주행 완료 증거는 없다. 직접 복구 성공은 그 경로를 우회한 것이며 전체 관리 계층을 고쳤다는 뜻이 아니다.
- 실제 직접 복구는 거의 직선 경로다. 곡선/센서 인식/신호·앞차 대응은 검증하지 않았다.

## 계획 또는 미확정 — C
최종 정상0/3, 편차0/2, 실제수동중단0/1. 직접 진입점은촬영off/편차0/정상판정 고정이므로 최종 시험용 최소 인수·판정 연결안을 먼저 구체화한다. ROS2/ScenarioRunner/OpenSCENARIO는후속. D1최종확정/과거crash근본원인해결/전체M1완료는주장하지 않는다.

## 발생한 실패와 원인
각 행의 마지막성공→실패/직접원인/확정범위/재시도/끝상태를 구분한다.

| 분류/목표 | 마지막성공→실패 | 직접원인·확정범위 | 재시도 및 끝상태 |
|---|---|---|---|
| 코드 신뢰성 회귀 | 테스트 실행→초기47개중5실패2오류 | 종료충돌/진단무효/구독불량/복합cleanup 예외 처리 공백, 대역으로확인 | 승인된 최소수정후63PASS. 실제충돌시험아님 |
| C 서버/지도복원 |10km/h주행·자기actor정리PASS→Town10복원30초timeout | PID33056서버종료(exit3), D0자료0xc0000005접근위반. 정확한엔진근본원인미확정 | 해당과거세션에서재시작1회, 상태RECOVERED/추가주행0. 최초FAIL보존 |
| WSL조회권한 |Windows기초준비→배포판열거거부 | E_ACCESSDENIED. 후속동일조회 제한환경FAIL/허용환경PASS로권한경계관련확인 | 실패세션재시도0, 별도진단후진행. 주행0 |
| WSL호출경로 |셸에서경로탐색→직접basename실행실패 | execvpe No such file. 탐색과실행차이확인, 설치부재확정아님 | 해당세션중지, 후속허용된경로진단. 주행0 |
| 시각해석 |서버PID22860시작·포트확인→server_check | Python3.10에서Windows소수초7자리Invalid isoformat확인 | 당시재시도0. 별도승인13개회귀보강후105PASS |
| WSLInterop |서버신원/환경일부확인→PowerShellsubprocess | errno8 Exec format. 후속진단에서WSLInterop등록부재상태확인, 소멸원인미확정 | 승인별재개에서도재발. 셸경유만으로해결안됨. 최종직접경로에서우회 |
| 진단명령 |코드/Windows확인→carla metadata조회 | 진단에-S추가하여site초기화제외. 패키지미설치근거아님 | 해당세션재시도0, N1 NOT_RUN |
| 기존서버재사용 |코드/출력확인→PID2008조회 | 해당PID부재확인. 소멸시각/원인미확정 | 추가조회/재시도0, N1 NOT_RUN |
| 지도준비 |새PID27484·API0.9.16연결→before_snapshot | 실제Town10HD_Opt. 시작인수전체경로와실제맵불일치, 엔진이무시한원인미확정 | 당시주행0. 후속Town02준비구현/직접복구에서load1회PASS |
| PowerShell준비변수 |코드40파일·환경조회→$mode='NEW' | dot-source Mode ValidateSet와이름충돌, Codex명령구성오류확인 | 재시도0/주행0. 이후직접경로우회 |
| 기록용도구 |일부읽기→rg경로글롭/문서patch/자동화최초호출오류 | Windows글롭형식, patch줄접두사, 자동화destination누락 | 읽기/문서/등록호출만정정후성공. 코드/CARLA실패아님 |

이번자동화등록중범위가불명확한디렉터리읽기가지연되어중단하고명시적설정폴더로제한했다. 프로젝트/시스템변경없음. 위 도구오류를 주행 실패로 합산하지 않는다. 원격제어 가능 일정 변경은 작업 접근 정보이며 문제해결 사례가 아니다.

## 오늘 변경한 주요 파일
오늘commit은HEAD부모에서33파일 변경을 포함하지만 파일 생성/기능작성 모두가오늘이라는 뜻은 아니다. Controller·Route는9/13개발이력에서이어받았고 오늘직접복구에서내용유지.
- runner.py/m1_adapter.py/run_m1.py 및tests/test_m1_runner.py/test_m1_cli.py: C전 신뢰성보강.
- m1_session_adapter.py/run_m1_session.py/test_m1_session.py: Town02준비·세션검사/시간형식 등후속.
- scripts/run_m1_direct_recovery.py/tests/test_m1_direct_recovery.py: 최소직접복구신규.
- docs/M1_DIRECT_RECOVERY_2026-09-14.md, M1_DIRECT_RECOVERY_KNOWN_GOOD.md: 실측·명령·선별commit근거.
- STATUS/NEXT/DEVELOPMENT_LOG/DECISIONS: 진행상태/이력. 이번야간작업은별도일일문서와Notion만기록하며기능수정0.

수정시각기준오늘docs45개(md29/json16),results419개(png377/json31/jsonl2/log7/py2)를확인했다. 이는수정시각목록이지실행횟수아님. 결과JSON의started_at와status를대조했다.

## 현재 프로젝트 위치 및 Git
main / HEAD c9ca5d5911b29b2323f18b3c79f614fb42ef0069. cutoff시점modified3(PROJECT.md/README.md/docs/TEST_PLAN.md),untracked42,staged0. 일일문서추가뒤untracked는증가한다. 오늘known-goodcommit은33파일; 필수충돌진단과작은결과JSON4개만선별했고대용량원본제외. 원격push/원격상태조회는이번에하지않았다.

불일치: PROJECT/README의M1미착수, TEST_PLAN의실제M1 NOT_RUN, 기존Notion9/13상단은현재9/14실제JSON/STATUS와다르다. 과거표기/누적문서임을명시하고이번일일기록에최신증거를제시한다. 과거기록을삭제하거나실패를PASS로바꾸지않는다. 알려진서버PID의현재생존/디스크여유는이번미조회.

## Git 안전과 commit 권장
tracked검사에서exe/zip/vhd/vhdx/iso/swap/png/mp4/pem/key확장자유입은발견하지못했다. .gitignore는venv/설치물/vhdx/results를제외하나일반*.swap/*.iso및results밖raw이미지에대한포괄규칙은없다. 누락가능성보고만하며수정하지않는다. known-good선별시비밀패턴0개였지만이것이전체인증정보부재보장은아니다. 기존untracked진단전체는그검사범위밖이므로일괄commit보류.

권장: 이일일문서와검증된상태문서의작은문서변경만사용자검토후별도commit. 추천message: Docs: record verified daily progress for 2026-09-14. 기존미커밋Windows관리코드/대량진단/오래된상태표기는자동포함하지않는다. staged/commit/push를이번기록작업에서하지않음.

## 아직 미검증인 항목
최종반복/편차/수동중단/최종촬영증거, 곡선, ROS2/SR, 과거crash근본해결. mock PASS를실제성공으로격상하지않는다. 기존충돌진단은9/13근거이며오늘충돌유발시험미실행.

## 다음 작업 1개
known-good기준으로최종M1검증용직접진입점최소변경안과오프라인회귀시험안을구체화한다. 아직구현/CARLA실행하지않는다.

## 근거
docs/M1_RESUME_A_RESULT.md, M1_PRE_C_FIX_RESULT.md, M1_C_2026-09-14_RESULT.md와SUMMARY.json, M1_TOWN02_OPERATION_PLAN.md(D0), M1_N1_*실패기록, WSL_ACCESS_DIAGNOSIS_2026-09-14.md, WSL_INTEROP_REGISTRATION_DIAGNOSIS_2026-09-14.md, M1_TIMESTAMP_FIX_RESULT.md, M1_TOWN02_API_PREP_RESULT.md, M1_DIRECT_RECOVERY_2026-09-14.md, M1_DIRECT_RECOVERY_KNOWN_GOOD.md, M1_REMAINING_AFTER_DIRECT_RECOVERY.md。원본results/m1/c-20260914-10kph-01 및direct-recovery-20260914-01의result/session/recovery JSON。오래된원본은덮어쓰지않았다.

## 기록 반영 확인
한국시간 매일23:30 기록 전용 자동화가 ACTIVE로 등록됨(automation ID: automation). 이번일일로그 Notion 쓰기 후 재조회로수치·실패·known-good 해시를확인했고 부모의9/13과거기록도보존했다.
Notion: https://www.notion.so/3db5985bbc7d81049aeeea622ad69810
로컬문서추가후Git modified3/untracked43/staged0,HEAD유지. 추가소형텍스트130개의비밀키/토큰패턴검사후후보0,조회한Git대상1MiB초과파일0. 탐지의한계는유지한다. 이번수행은문서/Notion/자동화등록뿐이며새테스트·commit·push없음. STATUS와NEXT_ACTIONS의현재핵심상태/다음작업은이미정확하여중복수정하지않았다.


## 23:30 정기 기록 후속 — GitHub 백업 완료

재확인 cutoff: 2026-09-14T23:30:25+09:00. 초기 일일 로그 이후 기능·설정·테스트·결과 파일의 새 수정은 확인되지 않았다. HEAD의 소스/설정/스크립트/테스트와 작업 파일의 tracked diff도 없다. 이번 자동화는 새 테스트나 CARLA/WSL을 실행하지 않았다.

**A 실제 확인:** 사용자 별도 승인으로 known-good main을 23:23:47 KST에 정상 push한 로컬 origin/main reflog(update by push)를 확인했다. 앞선 승인 작업의 push 종료0 및 GitHub ls-remote 재조회 결과도 c9ca5d5911b29b2323f18b3c79f614fb42ef0069였다. 현재 읽은 로컬 HEAD와 origin/main은 같은 해시다. 이번 자동화에서는 원격에 재접속하거나 push하지 않았으므로 23:30 시점의 독립 원격 실측으로 표현하지 않는다. 초기 기록의 'push 없음'은 23:16 cutoff 당시 상태이며 이후 별도 승인 백업으로 갱신된 것이다.

**B/C 유지:** 오늘 직접 복구의 실제 PASS, C 최초 세션복원 FAIL, 오프라인 한정 검증, 최종 N1/편차/중단 및 ROS2/SR 미실행 상태는 기존 기록 그대로다. 새 주행/성능 수치는 없다.

**Git/보안:** 읽기 시작 시 main/HEAD c9ca5d5, modified3/untracked43/staged0, 확인 범위 lock 없음. 앞선 push 검사에서 커밋 전체87파일778,606바이트, 최대49,161바이트, 비밀패턴·위험경로·1MiB초과0이 확인됐다. 이는 앞선 검사 결과이며 무제한 보안 보증이 아니다. .gitignore 변경 없음. 작은 결과JSON4개만 tracked, 대용량/이미지/환경별 진단은 제외 상태를 유지한다.

이번 기록은 기존 일일문서에 추가하고 STATUS에 백업 완료를 덧붙인다. NEXT_ACTIONS의 가장 가까운 작업은 변하지 않아 수정하지 않는다. 새 코드/설정/commit/push 없음. 권장 commit 범위는 일일문서와 이번 STATUS 후속 문구만이며 추천 메시지는 'Docs: record daily progress and known-good backup'. 미검토 untracked 코드·진단 전체를 합치지 않는다. 다음 작업은 known-good 기준의 최종 M1 검증용 최소 변경안/회귀 시험안 구체화 한 가지다.


# 마지막 반영 지점 대비 누적 차이표

작성2026-10-27 KST. 시작 로컬/GitHub d5ee2cd 일치, source 기준13979d9 throughresume22. 표의 Git/GitHub는 **작업 시작 시점**이며 새 commit/push 완료는 최종 저장영수증과 별도로 대조한다. Notion은 각 페이지·주제별 독립 조회 결과를 따른다(이 표만으로 반영 완료를 선언하지 않음).

| 항목 | 실제 개발/실행 기록 시점 | 원본 근거 | 로컬 Git 시작 | GitHub 시작 | Notion 시작 | 이번 조치/제외 사유 |
|---|---|---|---|---|---|---|
| M3속도PAUSED/Baseline·C1~3FAIL/C4미검증 | 10/10~12 | M3보고서·DECISIONS | 이미포함 | 이미포함 | 독립조회 | 현재상태 재확인; 결과변경없음 |
| Urban/Endpoint 제한actual | 10/2~10 | 기존Urban/Endpoint보고서 | 이미포함 | 이미포함 | 독립조회 | 제한범위 유지; 소급확대없음 |
| 다차선환경B 경로·위험producer/Adapter | 10/12 | lane_change*·M3센서보고서 | 이미포함 | 이미포함 | 독립조회 | CLEAR/EXECUTE NOT_READY; DDS B와구별 |
| 초기ROS2 Humble DDS5사례·SR격리환경/hook | 10/12 | M4환경/DDS보고서 | 이미포함 | 이미포함 | 독립조회 | 설치/import/DDS/차량통합 수준구별 |
| SRActor안착·마찰Actor·동일World·정리 | 재개06~18 | M4보고서·actual | 이미포함 | 이미포함 | 독립조회 | 충돌/timeout OPEN 보존 |
| 재개19 FOLLOWFAIL·분류소실·날씨UNKNOWN·22WeatherGate | ~10/14 이전체크포인트 | resume19~22 | 이미포함 | 이미포함 | 독립조회 | FAIL/UNKNOWN→과거PASS로변경금지 |
| 23~25 WSLStopped/주소미확인→유지세션·STOP문제 | 10/14 | resume23~25 | 미반영 | 미반영 | 독립조회 | 운영dispatch/경량실패근거 COMMIT; 시스템원본LOCAL_ONLY |
| 26 ClearNoon BRAKE_ONLY·Restore취소→별도원복PASS | 10/14 | resume26 | 미반영 | 미반영 | 독립조회 | 최초FAIL과후속원복 둘다보존 |
| 27BLOCKED/28승인분기·직접FOLLOW163readback actualPASS | 10/14 | resume27/28,run28 | 미반영 | 미반영 | 독립조회 | source/tests/docs·평가요약 COMMIT; RGB/rawLOCAL_ONLY |
| 29 단일Core/tick/actuation 설계 | 10/14·10/26 | resume29및review-2026-10-26 | 미반영 | 미반영 | 독립조회 | 공식ROSBridge와자체ThinWrapper구별,설계기록반영 |
| 30codec·독립로컬체크포인트970파일 | 10/26 | resume30 | 미반영 | 미반영 | 독립조회 | codec/test/report COMMIT,332MB복원사본LOCAL_ONLY |
| 31request추적·실패latch·worker소유 | 10/26 | resume31 | 미반영 | 미반영 | 독립조회 | source/test/결정반영 |
| 32ScenarioDDS adapter·독립guard | 10/26 | resume32 | 미반영 | 미반영 | 독립조회 | source/test/계약반영;당시actualNOT_RUN |
| 33실행argv실패→34고정Bootstrap수정 | 10/26 | resume33/PHASE2_RESULT·34 | 미반영 | 미반영 | 독립조회 | 실패원본유지/entry도구·테스트반영 |
| 35smoke10 실제DDS | 10/26 | resume35 | 미반영 | 미반영 | 독립조회 | 10request/명령/상태/RTT요약COMMIT,당시cwd미기록유지 |
| 36A163 실제DDS | 10/26 | resume36/phase2 | 미반영 | 미반영 | 독립조회 |163request별일치·통계COMMIT,당시source한정 |
| 37원본162간격·deadline경쟁2FAIL | 10/26 | resume37 | 미반영 | 미반영 | 독립조회 | 원본시간표·최초FAIL근거COMMIT |
| 38공통admission/abort·동일2PASS/107PASS | 10/26 | resume38 | 미반영 | 미반영 | 독립조회 | 최소보호수정·tests/한계COMMIT,과거Aactual소급금지 |
| 39Phase1 B감독기·판정93PASS | 10/27 | resume39 | 미반영 | 미반영 | 독립조회 | 운영분기·test·초기FAIL·정리/시간판정COMMIT |
| 39Phase2 Bactual4consume/5publish·step | 10/27 | resume39/phase2 | 이번신규 | 이번신규 | 이번신규 | EXPECTED_FAIL_CLOSED 제한PASS·정리·타이밍·요청별근거COMMIT |
| C장애주입·ROS2차량통합·M5 | 미실행/미완료 | 최신HANDOFF/M4 | 과거상태보존 | 과거상태보존 | 독립조회 | 다음C준비만인계;actual추가0 |
| 조교면담·ODD/모듈성 | 기존9/16근거 | DECISIONS324~349·연결전사 | 이미포함 | 이미포함 | 독립조회 | 확인된이력유지;신규확정요구생성0 |

## 분류 정책

- **COMMIT:** 누적 관련 자체source/tool/test/document40개와 이번경량패키지/최종종료문서. 기존staged0, 파일별선별목록을root가stage직전재확인한다.
- **LOCAL_ONLY:** 실제raw/RGB/영상/dump/model/env/970파일복원사본/과거실행승인영수증/큰분석원본. 작은선별파생본만이패키지에포함. 구체경로·원본SHA는evidence-references와기존manifest참조.
- **EXCLUDE:** 자격증명·불필요개인정보·무관한파일·캐시. 이번canonical40개 중해당없음; 이전전체제외목록은유지. 요약본은불필요owner/approval/PID/계정경로를제거했다.
- **REVIEW_REQUIRED:** 이번canonical및새ignored분류시점0. 이후생성되는종료영수증·Notion기록은최종단계에서추가분류한다.

미반영파일을삭제하거나전체stage로가려내지않았다. 이전전체원본9GB를다시감사하지않고 기존manifest와신규변경집합을사용했다. GitHub/Notion접근이나push/readback이실패하면기술시험상태와분리해미완료로기록한다.


## 최종 반영 확인 — 2026-10-27

위표는시작기준점이다. 선별관련코드/도구/테스트/상태문서와경량근거는기술체크포인트c8de74bd9f7a5b4c476eeb271dc80673decf73c0로local/GitHub main일치확인. 루트·01·02·03·04와새M4상세에서각해당주제누적갱신/재조회PASS,핵심누락0. 페이지별시작점·반영범위·URL은SYNC_STATUS.json,그원본완료영수증은LOCAL_ONLY sync/notion/completion.json. 이번종료문서후속커밋/최종원격확인은최종보고와로컬final-receipt.json으로분리한다. LOCAL_ONLY원본은선별요약외원격업로드하지않았으며외부백업NOT_VERIFIED. 추가시험0,다음하나는C오프라인준비다.

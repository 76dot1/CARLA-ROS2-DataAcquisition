# M4 재개39 종료 체크포인트 — 누적 개발 근거

작성일 2026-10-27 Asia/Seoul. 개발·실행일은 아래 원본별 구분을 따른다. 약2주 시험기간은 사용자 설명이며, 기록 없는 날짜에 활동/중단 이유를 만들지 않았다.

## 현재 기술 상태

**B 원본간격 실제 DDS 시험: EXPECTED_FAIL_CLOSED / 해당 안전중단 범위 PASS.** 정상 consume4개(frame112727~112730), publish5개·Controller.step5개. 5번째는 core 지역 deadline 전에 계산됐지만 peer STREAM_TIMEOUT으로 consume하지 않았다. 총159개가 정상 완료되지 않았고, 이 중158개(request6~163)는 미발행이다. 이를163개 완료 또는159개 모두 미발행이라고 쓰지 않는다.

peer anchor12.414817305 / deadline12.614817305 / 최초 latch12.614851575초. actual RTT4개0.013689329~0.014585422초. 실제 발행간격 오차2.586~5.130ms로 사전10ms기준 이내, 누적drift최대15.043ms는 별도 기록. 첫 원본0.2초초과gap이나 오프라인56개를 실제 중단 개수로 하드코딩하지 않았다. 최초5개 중4개에 대한 정상 명령·목표/direct상태 일치, 요청당step/consume≤1, 만료후신규계산·정상결과소비0, 자동재개0.

core/peer exit0, 강제종료0, 소유잔존0, cleanup PASS, WSL 최종Stopped. 사례3.723212362초. source 변경0. CARLA/차량적용/새추론/UAC/설치0. 기한 전에 승인된 계산 강제취소나 실제 차량 제동 성공을 주장하지 않는다. decode 내부시각은 NOT_VERIFIED.

**M4 전체는 미완료**. 다음 하나는 **C 장애주입 시험의 범위·판정·소유권 준비**이며 별도 승인 전 actual을 실행하지 않는다. ROS2 경유 CARLA 실제 제어는 NOT_RUN. 오늘 추가 B 재시도·C actual·CARLA/모델/PI/환경B 개발 없이 종료한다.

## 저장 기준점과 이번 범위

- 시작 로컬 main HEAD `d5ee2cd3da9906111880d63cc96d5e5c07f30a13`, staged0. source 체크포인트 `13979d9020ab876ad9f46b040a1918740ea104aa`는 M3 및 M4 재개22까지 포함한다.
- 시작 실제 GitHub origin/main도 독립 ls-remote로 d5ee2cd 확인. 단순 origin/main 캐시를 근거로 삼지 않았다.
- 이번 파일차이: 재개23~39 누적 source/tool/test/document40개를 COMMIT 대상으로 분류. 시험기간 이전 재개23~28(10월14일)도 포함했다. GitHub 새 반영은 실제 commit/push/readback 영수증으로 별도 확정한다.
- Notion은 별도 도구로 페이지별 마지막 내용 확인 후 갱신한다. Git에 있던 M3~22가 Notion에도 모두 있다고 간주하지 않는다. Notion 결과 및 최종 커밋은 상위 종료 기록/최종 영수증에서 확인한다.
- 이 패키지는 작은 요약·manifest·타이밍·요청별 검증이다. RGB/영상/dump/모델/가상환경/백업/실행 승인 영수증은 새 업로드 대상이 아니다. 큰 원본은 LOCAL_ONLY이고 외부 동기화는 NOT_VERIFIED다.

## 증거 인덱스

| 자료 | 의미 |
|---|---|
| [누적 반영표](CUMULATIVE_DELTA.md) | 마지막 Git/GitHub 기준점 대비 항목별 차이, Notion과 독립 구분 |
| [파일 분류 요약](file-classification-summary.json) | 기존40개 관련 파일과 새 ignored 경로 분류. 작업 시작분과 최종생성분 구분 |
| [원본 참조와 해시](evidence-references.json) | 선별54개 원본 경로·SHA256 및 파생본 해시. 원본은 그대로 유지 |
| [재개28 actual](evidence/resume-28/final-assessment.json) | ROS2 미경유 직접FOLLOW163readback·정상정지·환경/정리 PASS |
| [재개35 smoke actual](evidence/resume-35/assessment.json) | 실제 DDS10개; Linux cwd 직접계측은 당시 NOT_VERIFIED 유지 |
| [재개36 A163 actual](evidence/resume-36/phase2/assessment.json) | 당시 소스에서163개 일치·실제cwd·DDS·정리 PASS |
| [A163 요청별 결과](evidence/resume-36/request-verification.json) | command/target/direct상태·step/consume/RTT163개 |
| [원본162간격](evidence/original-timing-162.json) | lead 검증 시작간격이며 DDS RTT/센서 생성간격이 아님 |
| [재개37 경쟁 결함](evidence/resume-37/race-probe.json) | 최초 안전조건2FAIL 보존 |
| [재개38 보완](evidence/resume-38/assessment.json) | 동일2FAIL→2PASS, 관련107PASS; 실제 B 미실행 당시 기록 |
| [재개39 Phase1](evidence/resume-39/assessment.json) | 오프라인93PASS; 초기 실패·수정 증거와 구분 |
| [이번 B actual](evidence/resume-39/phase2-assessment.json) |4정상/5발행·계산, EXPECTED_FAIL_CLOSED|
| [B 요청별 결과](evidence/resume-39/request-verification.json) |5계산 중4consume, request5 결과폐기|
| [B 정리](evidence/resume-39/process-cleanup.json) |프로세스·WSL 상태 및 종료코드|
| [소스 버전 경계](evidence/source-version-boundaries.json) | smoke/A actual과 재개38 이후 B 실제 소스 구별 |

각 JSON은 설명·검증용 파생본이다. 승인·owner/PID/불필요한 로컬 계정 경로는 가능한 범위에서 제외/가렸고, 판정과 수치를 보존했다. 실행 승인 파일로 사용할 수 없다. SHA256은 원본/파생본 각각 다르며 이를 혼동하지 않는다. 텍스트의 Git 줄바꿈 변환과 원본 바이트 해시도 별개다.

## 과거 결과와 미완료 사항

- Urban/Endpoint는 정의된 ego-only·신호·경로·정지 범위의 actual 근거이며 일반 도심자율주행 완료가 아니다.
- Baseline 유지, 속도제어 PAUSED. C1/C2/C3 성능FAIL, C4actual미검증, overshoot/anti-windup OPEN.
- 다차선 **평가환경 B**는 경로·센서 위험 Adapter 오프라인 구현, 실제 CLEAR/EXECUTE NOT_READY. 이 항목과 **DDS 원본간격 시험 B**를 구별한다.
- 재개19 car→suitcase 소실·FOLLOW NOT_PASSED, 재개28 ClearNoon 직접FOLLOW PASS 모두 보존. 조명과 오분류의 인과 UNKNOWN, RGB timeout/Unreal 충돌 근본원인 OPEN.
- 재개36 실제 A PASS는 당시 소스의 결과다. 재개38 수정된 보호 코드가 그 과거 actual에서 검증됐다고 소급하지 않는다. 이번 B는 수정 후 소스의 별도 실제 제한 검증이다.
- M0~M2 정의범위완료, M3부분완료, M4통합 및 M5평가 미완료. 동일코어/평가환경A·B/최종35km/h/정상IN_ODD90%는 미달성 목표.

## 복원과 제외

GitHub clone은 현재 자체 코드·설정·테스트·선별문서를 복원한다. 재개28 전체 commands1,071,770bytes/front8,926,351bytes 및 RGB·원본 타임라인은 LOCAL_ONLY다. raw를 읽는 회귀검사는 별도 보존 원본을 해당 프로젝트 상대경로에 복원하고 hash를 검증해야 한다. 이 패키지만으로 전체 raw 재생 가능하다고 주장하지 않는다.

기존 외부 CARLA/ROS2/WSL/ScenarioRunner/RF-DETR 환경의 버전·복원 원칙은 [10월14일 체크포인트](../../GIT_CHECKPOINT_2026-10-14.md)를 따른다. 이번 패키지를 근거로 설치·서버/WSL 기동·과거 승인 재사용을 수행하지 않는다.

기존2026-10-14 전체분류를 재사용하고, 새 ignored 파일 이름만 대조했다. 큰 raw 전체를 재복사·재해시하지 않았다. 새2675개 LOCAL_ONLY 목록은 `results/analysis/2026-10-12-m4-system-integration/resume-39/sync/git-audit/file-classification.json`에 있으며 최종종료생성물은 별도 최종manifest에 누적한다. 재개30의970파일 로컬체크포인트는 그대로 보존한다. OneDrive 위치만으로 외부백업 성공을 추정하지 않는다.

조교면담은 기존9/16 전사·요약·방향결정 기록(DECISIONS.md 및 연결된 Notion)의 구분을 유지한다. 기존 기록을 새 면담·공식 채점규칙으로 만들지 않았다. ODD/모듈성 조언을 최종 기능·정량 목표 변경으로 확대하지 않는다.

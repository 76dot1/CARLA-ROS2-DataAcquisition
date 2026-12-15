# 1차 계획 발표 준비 패키지

작성 기준: 2026-10-03. **PPT 이전의 내용·기술 이해·팀 교육 자료**다. 발표 범위와 Storyboard는 사용자 검토 전 제안이며, 추가 개발이나 실제 실행 승인이 아니다.

## 먼저 읽을 결론

- [ORIENTATION] 이번 발표는 **5주차 계획 발표**다. 주제·일정·역할·시뮬레이터 선택을 확정하고 계획서와 GitHub 저장소를 제시한다. 9주차 중간 시연의 요건을 이번 필수요건으로 앞당기지 않는다.
- [INFERENCE] 본편은 **왜 이 문제인가 → 무엇을 어디까지 하는가 → 어떤 구조로 만드는가 → 확보한 선행 근거 → 일정·역할**로 구성한다. 이미 구현한 것을 아직 만들지 않은 것처럼 말하지도, 제한된 성공을 전체 완성이라고 말하지도 않는다.
- [ACTUAL] 가장 최근 근거는 `m3urban-20261002-ego-only-02`의 **URBAN EGO-ONLY LIMITED ACTUAL PASS**다. 앞차 없는 지정 Town02 경로의 두 신호·한 번 좌회전이다.
- [PROJECT-DOC] 기능 개발은 일시 중지다. 곡선 앞차 인지는 RESEARCH / PAUSED, overshoot는 OPEN ISSUE, M3 전체 완료가 아니다.

## 읽는 순서와 산출물

| 문서 | 쓰임 | 우선 독자 |
|---|---|---|
| [01 Orientation 요구](01_ORIENTATION_REQUIREMENTS.md) | 원본 페이지·발표 단계·평가표 | 모두 |
| [02 현재 상태](02_PROJECT_CURRENT_STATE.md) | 최초 계획 대비 실제 범위·성과·ODD·목표 | 모두 |
| [03 발표 범위](03_PRESENTATION_SCOPE.md) | 제목·20–30초 소개·본편/부록·금지 표현 | 발표자 |
| [04 Storyboard](04_STORYBOARD.md) | 짧은/보통 구성, 슬라이드별 메시지·근거 | 사용자와 함께 검토 |
| [05 기술 설명](05_TECHNICAL_BRIEFING.md) | 실제 코드·수식·GT 경계·안전 처리 | 발표자 필독 |
| [06 팀원 교육](06_TEAM_ONBOARDING.md) | 5분/20분/발표자 수준 학습 | 모두 |
| [07 코드 지도](07_CODE_MAP.md) | 질문에서 실제 구현까지 찾아가는 위치 | 기술 담당 |
| [08 근거 지도](08_EVIDENCE_MAP.md) | 주장·수치·run·원본·제약 | 자료 담당 |
| [09 시각자료 계획](09_VISUAL_PLAN.md) | 기존 자료와 새로 만들 자료 구분 | 자료 담당 |
| [10 Q&A](10_QA_BANK.md) | BASIC / TECHNICAL / CRITICAL, 짧은·심화 답변 | 발표자·팀원 |
| [11 리허설 체크](11_REHEARSAL_CHECKLIST.md) | 이해 검증·표현 검수·전달 준비 | 모두 |
| [12 미확정 사항](12_OPEN_ITEMS.md) | 시간·팀 역할·제출 방식·후속 결정 | 사용자 |

최소 읽기: 01 → 02 → 03 → 04. 팀원: 06 → 05 필요한 부분 → 10. 발표자: 전체를 읽고 11의 구두 확인을 통과한다. 문서 준비 완료와 사람이 이해한 상태는 별개다.

## 출처와 기준점

| 표기 | 뜻 |
|---|---|
| [ORIENTATION] | 원본 수업 PDF의 요구. PDF 순서 1부터 센 페이지 번호 사용 |
| [PROJECT-DOC] | 저장소 문서·상태·기존 결정. 당시 기록과 최신 요약 구분 |
| [CODE] | 현재 실제 파일에서 확인한 구현. 단위·기본값과 실행 override 구분 |
| [ACTUAL] | CARLA 실제 실행 기록. 시뮬레이션이며 실차 검증 아님 |
| [OFFLINE] | 기존 unit/replay/synthetic 결과. 센서 실제 성능 검증 아님 |
| [EXTERNAL] | 공식 기술자료의 일반 설명. 우리 결과를 대체하지 않음 |
| [INFERENCE] | 발표 구성·설계 해석·앞으로의 제안. 확정 요구와 구분 |

[PROJECT-DOC] 문서/코드 저장소 기준 `main / 8f9914a86d1f831563b457260b7f434609dbcb03`. Urban 실행 source는 `4613276a88ec9794520aaa08860a603aaa9d2f43`, 최종 actual 기록 checkpoint는 `6468719b17422f3c27cc511a8636a1cff6305159`다. 최신 문서 SHA를 실제 실행 SHA로 바꾸어 말하지 않는다. Urban actual 전후 source/config/test 282개 불변은 기존 실행 검증 기록이며 이번에 raw 전역 재해시하지 않았다.

주요 원본: [Orientation.pdf](../../../../Orientation.pdf), [COURSE_REQUIREMENTS](../../COURSE_REQUIREMENTS.md), [PROJECT](../../../PROJECT.md), [STATUS](../../../STATUS.md), [NEXT_ACTIONS](../../../NEXT_ACTIONS.md), [DECISIONS](../../DECISIONS.md), [DEVELOPMENT_LOG](../../DEVELOPMENT_LOG.md), [상세 handoff](../../../CHATGPT_HANDOFF.md), [Urban 최종 보고서](../../M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md).

README/PROJECT의 아래 과거 본문, 초기 ARCHITECTURE 및 코드의 오래된 미구현 설명은 현재 완료 상태의 근거로 쓰지 않는다. 현재 동작은 함수 본문, 실제 실행 설정과 최종 보고서를 우선 대조했다. 역할 확인은 로컬 문서와 [Notion 프로젝트 루트](https://www.notion.so/3ce5985bbc7d81969642dac929cfc928)를 읽었으나 확정 이름별 분담표를 찾지 못해 ROLE_ASSIGNMENT_REQUIRED로 남겼다. Git 작성자는 역할의 증거가 아니다.

## 이번 작업의 경계

새 준비 Markdown 13개만 작성한다. 기존 README·상태문서·handoff·코드·config·raw는 보존한다. PPT/PPTX·슬라이드 디자인·CARLA actual·모델 추론·튜닝·commit/push·Notion 수정은 하지 않는다. 로컬 raw는 Git에 포함되지 않으며 OneDrive는 OUT_OF_SCOPE다. 이후 시각자료 제작·발표 파일 생성은 사용자 검토 후 별도 범위다.

**다음 행동: 발표 Storyboard와 범위를 사용자와 함께 검토한다.**

## 준비 패키지 확인 결과

- 지정 Markdown13개를 작성했고 Q&A44문항 각각에 짧은 답변과 심화 문안을 넣었다.
- 로컬 문서·코드·근거 링크의 존재를 정적 확인했다. 외부 설치나 actual을 실행한 검사가 아니다.
- 작업 전 기록한 기존 파일593개의 SHA256과 대조해 내용 변경0을 확인했다. 기존 modified/untracked, handoff와 프로젝트 문서를 보존했다. raw 전체 재해시는 하지 않았다.
- HEAD `8f9914a86d1f831563b457260b7f434609dbcb03` 유지, staged0. 새 문서는 미commit이다.
- PPT/PPTX0, CARLA actual0, 모델 추론0, 튜닝0, 기능 코드 변경0, commit/push0, Notion 수정0. 원본 PDF 읽기·주요 페이지 확인과 문서 정적 검사만 수행했다.
- 발표 시간·역할·사람의 숙달 상태는 여전히 미확정/미평가다. 패키지 완성으로 발표 준비의 모든 조건이 충족됐다고 선언하지 않는다.

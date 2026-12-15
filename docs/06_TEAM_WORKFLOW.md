# 팀원이 수정하기 전에 지킬 최소 규칙

이 문서는 현재 저장소의 증거 보존 원칙을 팀 참여용으로 정리한 작업 방식이다. GitHub branch protection이나 PR 승인 규칙이 서버에 설정되어 있다고 주장하지 않는다. 팀원 역할·검토자·권한은 아직 합의가 필요하며 이름을 임의 배정하지 않는다.

지금 팀원은 우선 [브리핑](00_START_HERE.md)을 읽고 프로젝트를 이해하면 된다. 아래 규칙은 향후 직접 수정할 때 적용한다.

## 변경을 시작할 때

1. [CURRENT_STATUS](03_CURRENT_STATUS.md), [NEXT_ACTIONS](../NEXT_ACTIONS.md), [AGENTS](../AGENTS.md)를 읽는다.
2. 현재 branch/HEAD/미커밋·untracked·staged 파일과 Git 작업/lock 흔적을 확인한다. 다른 사람의 변경을 포함하거나 덮어쓰지 않는다.
3. 이번 작업의 구현 범위,실제 시험 필요 여부,중단 조건을 먼저 정한다. 여러 사람이 같은 CARLA world를 동시에 tick하지 않는다.

## Branch와 PR

- **main의 이력 덮어쓰기와 force push는 금지**한다. 기존 기록을 없애는 reset/clean/revert를 정리 수단으로 사용하지 않는다.
- 팀원 변경은 기본적으로 별도 작업 branch → 작은 commit → PR(검토 요청) → 확인 후 main 반영 순서를 권장한다. Codex가 새 branch를 만들 때 기본 접두사는 `codex/`다. 팀원 branch 이름 규칙은 팀에서 합의한다.
- 현재까지는 사용자 승인 아래 main에서 선별 checkpoint commit과 정상 fast-forward push를 수행했다. 이를 모든 팀원의 검토 없는 main 직접 push 허용으로 해석하지 않는다. 향후 예외는 명시적으로 합의한다.
- PR은 문제·변경 이유·검증 환경/명령/결과·미검증 범위를 적는다. 구현 변경과 결과 기록을 구분하여 리뷰할 수 있게 한다.
- 원격에 받지 않은 새 commit이 있으면 덮어쓰지 말고 차이를 확인한다. 자동 merge나 강제 push로 해결하지 않는다.

## Commit 단위와 증거

하나의 설명 가능한 변경 또는 하나의 milestone checkpoint 단위로 묶는다. 소스·관련 테스트·필요 문서·작은 요약만 명시적으로 stage하고 `git diff --cached --check`,목록,stat,실제 diff를 검토한다. unrelated 파일까지 포함하는 일괄 add를 피한다.

토큰·비밀번호·개인 인증정보,venv,WSL 이미지/swap,CARLA 설치물,대용량 PNG/영상/raw 로그는 Git에 넣지 않는다. 원본은 로컬 `results/`에 보존하고 Git에는 run ID·조건·지표·판정·manifest hash 같은 경량 근거를 남긴다. **GitHub push가 로컬 원본 백업까지 완료했다는 뜻은 아니다.** 원본 보관 위치와 공유 책임은 팀에서 별도로 정한다.

## FAIL과 NOT_RUN을 보존한다

- 원본 결과를 삭제하거나 같은 output에 덮어쓰지 않는다. 수정 후 시험은 새 run ID를 사용한다.
- `문제 → 관찰 근거 → 원인 확정/추정 → 최소 수정 → 재검증`을 기록한다.
- 과거 FAIL을 새로운 결과로 PASS로 바꾸지 않는다. 사후 재평가는 별도 파일에 원래 판정과 새 판정의 범위를 함께 적는다.
- 서비스 승인 차단처럼 명령 자체가 실행되지 않은 경우는 NOT_RUN이다. 실제 주행 성능 실패로 누적하지 않는다.
- offline/mock/replay PASS와 실제 CARLA PASS를 구분한다. M1 GT·B2 Shadow·C3 sensor closed-loop의 성과를 서로 바꿔 부르지 않는다.
- 테스트 수집 수·실행 수·종료 코드,실제 run 조건·시각·frame·cleanup·복원을 남긴다. 결과를 본 뒤 기준을 완화하지 않는다.

## 지금 팀에서 결정할 것

| 항목 | 아직 정할 내용 |
|---|---|
| 역할과 리뷰 | 기능 담당자,PR 검토자,merge 담당자 |
| Git 운영 | branch 이름,main 직접 push 예외,GitHub protection 적용 여부 |
| 실제 시험 소유권 | CARLA 실행 예약,동시 작업 방지,실행 중 중단 연락 |
| 증거 공유 | 로컬 원본 백업·접근 권한·manifest 전달·새 PC 실행 전제 |
| 다음 기술 범위 | M3 신호·전방차량 Perception/Behavior 최소 범위 설계; 구현은 별도 결정 |

이번 안내 작업은 코드/테스트/시스템 설정·GitHub 보호 규칙·Notion을 변경하지 않았다. 현재 M2는 완료됐고 다음 기술 작업은 [CURRENT_STATUS](03_CURRENT_STATUS.md)의 M3 설계 검토다. 당장은 팀원 이해와 저장소 공유 준비가 우선이며 기술 작업을 자동 실행하지 않는다.

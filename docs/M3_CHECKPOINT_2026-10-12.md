# M3 체크포인트 및 개발 방향 전환

## 2026-10-12 최신 — 속도제어 보류 / 환경 B 개발로 우선순위 전환

사용자 결정: C4 actual 비교와 추가 속도제어 개발은 **PAUSED**, 완료가 아니다. C1/C2/C3 실제 성능FAIL, C4 오프라인92PASS·actual NOT_VERIFIED, overshoot OPEN, 기본Baseline 유지. 최종35km/h·대표환경A/B·정상IN_ODD 성공률90% 목표 유지. M0/M1/M2는 정의된 범위 완료, M3부분완료, M4 ROS2/ScenarioRunner·M5반복평가 미완료다.

기존 Urban ego-only 신호/회전 및10/10 Endpoint 실제PASS를 보존한다. 다음은 **환경B 인접 같은방향 차선변경 경로·측후방 관측 유효성 기반 허용/거부의 최소 오프라인 구현**이다. 측후방 관측 미구현이면 NOT_READY로 actual 차선변경을 차단한다. 이번CARLA 서버/Client/RPC/실제주행·센서실배치·튜닝은 승인되지 않았다.

코드 체크포인트 `e99788835ff2b39ba2391293acfcf555d6285eb7`: 관련56개 소스/설정/테스트 선별커밋. HEAD 아카이브와 선별파일로 만든 별도 복원 작업사본에서 핵심62PASS/exit0, 커밋 내용과 검사사본 일치 확인. C4를 정식 성능PASS로 승격하지 않았다. 경량근거 `docs/checkpoints/M3_CHECKPOINT_2026-10-12.json`. GitHub main 사전조회는 기존HEAD8f9914a와일치했으며 아래 문서커밋 후 정상push 결과를 별도 기록한다. raw/영상/모델/환경/임시물은 로컬보존이며GitHub백업범위가 아니다. 새다차선코드는 이체크포인트와분리한다.

아래는 이전시점의계획·상태이며C4 actual 실행승인으로재사용하지않는다.

---


선별 기준: 기존 Urban/Endpoint와속도제어 실험/실행복구 의존코드56개, 관련 M3 경량보고서, 활성상태문서와V1원문을보존한다. 무관한과거미추적진단·발표자료·raw·환경은등록하지않고남긴다. 기존미커밋파일삭제·stash/reset/force/자동merge/rebase없음. 복원검사는합성입력오프라인이며새actualPASS가아니다.


## 최종 저장 결과

코드e99788835ff2b39ba2391293acfcf555d6285eb7(56파일), 문서3fab800880613b4078c5a4f3629f2e76c90996cc(47파일), V1 byte 보완1a41596742b8e3f911b3768eb3d0894581fc3fce. 세 커밋 모두 일반push 완료, 실제GitHub main과 최종HEAD일치. 최초 원격조회/기본push 환경은 getaddrinfo 스레드 오류로 실패했으나 승인된 네트워크 권한으로 정상 처리했다. 원격주소 변경/force/reset/merge/rebase 없음.

V1 로컬원문은 항상 유지했다. Git의 줄바꿈 정규화를 확인해 `.gitattributes`에 V1 한 파일만 `-text`로 지정하고 별도 보완 커밋으로 원문519340bytes/SHA256 fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94와 Git blob까지 일치시켰다. 이전 커밋을 재작성하지 않았다.

Notion 기존 프로젝트 루트(3ce5985b-bc7d-8196-9642-dac929cfc928), 목표(3d85985b-bc7d-812b-ab73-d3d07408f4ad), 다음 단계(3d85985b-bc7d-8170-836d-f2a0833328a9)3페이지를 갱신하고 재조회했다. 루트/다음단계에는 후속 차선변경 오프라인 결과도 별도 추가했다.

동기화 영수증 `docs/checkpoints/M3_CHECKPOINT_SYNC_2026-10-12.json`; 선별 경로/복원 검사 원본은 `results/checkpoints/2026-10-12-m3-before-multilane/`. 새다차선 코드와 최종 상태문서는 해당 체크포인트에 섞지 않고 미커밋으로 남겼다. 전체로컬 raw가 GitHub에 저장된 것은 아니다.

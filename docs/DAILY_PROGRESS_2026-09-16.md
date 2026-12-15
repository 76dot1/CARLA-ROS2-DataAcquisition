# 2026-09-16 일일 진행상황 — M2-A 기준점과 M2-B Shadow 검증

## 날짜와 근거 범위
대상일 2026-09-16 KST. 읽기 cutoff: 2026-09-16T23:39:07.9625896+09:00. 이 야간 작업은 기존 파일·Git·Notion 읽기와 Markdown/Notion 기록만 수행한다. 새 테스트·WSL 기동·CARLA API 접속·주행·서버 조작·기능 수정·stage·commit·push는 하지 않았다.

## 오늘의 목표
조교 면담 후 Sensor-first 방향을 구체화하고, M2-A 센서 계약/오프라인 기반을 보존한 뒤 실제 GNSS·IMU의 계약·좌표변환·Localization을 Shadow Mode에서 확인했다. M0/M1의 기존 GT 기반 검증과 실패 기록은 보존했다. Level 3-like는 Stretch, 주변 RGB/LiDAR 인지와 Behavior 연결은 M3로 둔다.

## 실제로 수행한 작업
- 낮/저녁 개발 작업: M2-A 계약·정적좌표·GNSS 차분속도·sensor EgoState·별도 GT observer 구현과 오프라인 검증. 사용자 승인으로 23:09:13 KST 전용16파일 commit `9e6b800974f523308204367d9240f43cb545cc35` 생성.
- 개발 보고서에는 정상 fast-forward push와 원격 재조회 일치가 기록돼 있다. 이번 야간 확인은 local HEAD와 로컬 origin/main의 동일 hash를 확인했으며 원격 서버를 다시 조회하지 않았다.
- M2-B: Town02 정적6위치 교차검증, 정지 실제 수집2회(첫 FAIL 보존), GT 제어 정상 Shadow 주행1회, 2D/3D 속도와 단계별 오차 분석.
- 이번 야간 기록: 원본 result/summary/after JSON·기존 테스트 로그·diff를 다시 읽고 이 일일 로그와 Notion 현황만 작성한다. STATUS/NEXT_ACTIONS는 이미 M2-B 최신 상태라 중복 수정하지 않는다.

## 검증된 결과 — A
### 오프라인 검증
기존 결과 기록: M2-A Windows39/전체196, WSL Python3.10.12 신규39/전체196 PASS. M2-B Windows 전체216/216 PASS(5.792s), 최종 WSL Ubuntu22.04.5/Python3.10.12 전체216/216 PASS(20.927s). 이번 자동화에서 테스트를 재실행하지 않았다.
근거: `results/m2/offline-windows-final.log`, `results/m2/offline-wsl-boundary-final.log`, `docs/M2_A_OFFLINE_2026-09-16.md`.

### 실제 CARLA 검증
- `m2b-20260916-map-01`: Town02 정적6점 PASS, 최대 roundtrip 오차9.319478522229474e-10m. actor 생성 없는 map 진단.
- `m2b-20260916-stationary-01`: 실제 정지100frame 수집 FAIL. INITIALIZING2/READY97/MISSING1, GNSS·IMU 각1개 누락. cleanup/독립 restoration PASS, capture=false.
- `m2b-20260916-stationary-02`: 정지 재검증 COMPLETED/Contract PASS. GNSS·IMU 각100개, READY99/초기화1, 누락·중복·역순0, 20Hz. cleanup/복원 PASS, capture=false.
- `m2b-20260916-shadow-01`: 23:24:47.255393~23:25:30.569299 KST, 실제 주행1회, M2-B COMPLETED/Contract PASS 및 내부 GT trial PASS. Town02 약90m·20km/h·편차0·capture=true. 차량 제어는 기존 M1 GT이고 센서 추정값은 로그/평가 전용이다.

## 주요 수치
Shadow GT 주행: cruise speed MAE **0.10247014759295367m/s**, lateral RMSE **0.0010732838770864575m**, endpoint error **0.24723822145132238m**, final speed **0m/s**, collision **0**. 기존 endpoint_stop 등 평가 check 전부 true. 유효 주행로그420개, PNG225장/106431780bytes, JSON·로그·촬영 증거 PASS. cleanup/차량·GNSS·IMU·RGB·collision센서 삭제/부재 확인 PASS, settings/weather/spectator 및 독립 restoration PASS.

종료 후 저장 관측: Town02, synchronous_mode=false, fixed_delta_seconds=null, no_rendering_mode=false, vehicle/walker/sensor 목록 빈 배열. 현재 서버 생존을 이 과거 관측으로 추정하지 않는다.

Shadow 센서값: 각430측정(주행420+brake/drain10), READY429/430=99.76744186046511%, 첫쌍→초기화0.05000000074505806s. 위치 수평 RMSE8.382038781279652e-10m/P95 1.3716771718463858e-9m/max1.410306538505109e-9m. 기존3D속도 추정 MAE0.018451547750987438m/s/bias -0.0006100173522324011m/s/max0.5074837244436159m/s. Heading 절대오차 mean1.6454414747492745e-7rad/P95 4.5913960144972066e-7rad/max6.945289112714192e-7rad. 상태 age/frame 차이0, duplicate/out-of-order/missing/callback error0.

동일428표본의 2D/3D 속도 MAE는0.01853724747835482/0.018491856768810083m/s. 표본이429개인 기존 estimator 수치와 구분한다. 무잡음·기준점장착·단일 평탄 경로 자료이므로 현실 GNSS 정확도나 노이즈 강건성을 입증하지 않는다. Performance Gate와 baseline 선택은 미확정이다.

## 발생한 실패와 원인
### 센서 수집 계약
목표: 매frame GNSS/IMU 정지수집. 마지막 성공: 차량·센서 생성과100tick 수집. 실패: 두 번째 frame294075에서 두 센서 모두 미수신하여 계약 FAIL. 직접 관측: sensor_tick=.05에서 missing2건, 198callback, 미소비0. 서버 내부 timer 초기 위상은 추정이며 확정하지 않았다.
보완/재시험: 누락자료를 유지하고 sensor_tick=0.0 매frame 수집으로 변경, 신규 오프라인19개 PASS 후 정지02 재시험 PASS. 이후 Shadow 정상주행1회 PASS. Controller/Route 성능 실패가 아니다.

### 실행·오프라인 검증
- 기본 sandbox의 WSL E_ACCESSDENIED/Git index 권한 문제는 개발 기록에 있으며 승인된 실행 권한으로 진행했다. 시스템 설정 변경으로 해결한 것이 아니다.
- 첫 신규 테스트 호출의 src 검색경로 누락으로 ModuleNotFoundError → 실행 인수 보완.
- 신규 동일동작 테스트가 wall_seconds까지 같다고 요구해214중1FAIL → 벽시계 시간만 비교에서 제외, 제어명령·시뮬레이션값 비교 유지 → 214PASS, 후속 추가검사 포함 최종216PASS.
- 기존 테스트 출력의 “Session save failed: disk full”은 의도한 저장 실패 대역시험이며 실제 디스크 장애가 아니다.
이 항목들은 개발 보고서의 복원 기록이며 이번 야간 작업에서 재현 시험하지 않았다.

## 오늘 변경한 주요 파일
- M2-A commit16파일: PROJECT/ARCHITECTURE/STATUS/NEXT_ACTIONS, docs/DECISIONS/DEVELOPMENT_LOG/TEST_PLAN/M2_SENSOR_CONTRACT_PLAN/ROADMAP_SENSOR_FIRST_2026-09-16/M2_A_OFFLINE_2026-09-16, sensor_contract/sensor_coordinates/localization/ground_truth, test_m2_coordinates/test_m2_localization.
- M2-B tracked: runner의 선택적 adapter_factory만 추가, STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG 기록.
- M2-B 신규7코드/테스트: `scripts/check_m2_georeference.py`, `scripts/run_m2_shadow.py`, `scripts/analyze_m2_shadow.py`, `src/autonomy/adapters/m2_map_adapter.py`, `src/autonomy/adapters/m2_shadow_adapter.py`, `src/autonomy/shadow_metrics.py`, `tests/test_m2_shadow.py`.
- 신규 문서/작은증거: `docs/M2_B_SHADOW_2026-09-16.md`, `docs/M2_B_SHADOW_EVIDENCE_2026-09-16.json`(58039bytes).
- 이번 야간 작업은 이 일일 Markdown과 Notion 기록만 추가한다. 과거9/15 일일문서31줄·STATUS야간2줄·untracked43파일은 오늘 구현분에 합치지 않는다.

## 현재 프로젝트 위치
**M0/M1 기존 완료 유지. M2-B actual GNSS/IMU capture and shadow validation completed. M2-C NOT_RUN. M2 전체 완료 아님.**
GT가 운전하고 센서는 병렬 측정한 실행이다. 센서 기반 자율주행 성공으로 표현하지 않는다.

## 아직 미검증인 항목 — B / C
- B: 센서 actor 추가 후 실제 Ctrl+C/중간오류 cleanup, 유잡음·다중조건, 새 m2_map_adapter로 이동한 정적진단 CLI의 실제 재실행은 미검증이다. 관련 단위검증 PASS는 A의 오프라인 범위이며 실제통합 검증을 대신하지 않는다.
- C: M2-C sensor closed-loop, 성능임계값 freeze, 2D/3D baseline 채택, 노이즈조건·반복수·독립평가 데이터 계획.
- C: RGB/LiDAR 환경 인지, 신호/앞차, ROS2, OpenSCENARIO, ODD/Takeover. 과거곡선 미검증도 유지한다.

## 문서/증거 불일치
- PROJECT.md 상단은 M2-A 시점의 “actual CARLA sensor validation NOT_RUN”을 현재형으로 남기고 있지만 STATUS.md와 실제9/16 23:25 결과는 M2-B 완료다. 과거기록을 소급 삭제하지 않고 문서 최신요약 시점 차이로 명시한다. 이번 야간 작업에서 PROJECT 원문은 변경하지 않았다.
- `gt_trial/run/manifest.json`의 status=FAIL은 runner가 시작 시 저장한 기본 상태다. 완료 판정은 같은 실행의 `run/result.json` PASS 및 `recovery-result.json` PASS, outer M2-B result COMPLETED를 함께 읽어 확인했다. manifest의 시작값을 덮어쓰지 않았다.
- Notion 부모 상단은 읽기 시작 시9/15 M1 상태였다. 오늘 로그/현황을 추가하며9/15 내용은 그 시점 기록으로 보존한다.

## Git 상태·보안·Commit 제안
Cutoff: main / HEAD `9e6b800974f523308204367d9240f43cb545cc35`, staged0, modified6, untracked52(기존43+M2-B9), Git lock0. 기존 daily31줄을 제외한 M2-B 후보는 tracked5+new9=14파일이다. 야간 일일기록 생성은 여기에 untracked1을 추가한다.
Tracked5MiB 초과 파일 없음, PNG/raw는 `results/*` ignore, venv/설치물/zip/vhd/비밀키 규칙을 읽어 확인했다. .gitignore는 수정하지 않았다. 후보의 민감정보 탐지는 패턴 점검이며 완전 부재 보장은 아니다. 원본PNG225장·raw·OpenDRIVE·환경별서버로그·기존 무관43파일을 commit에서 제외한다.
**Commit 권장: 권장 — 실제 Shadow와216개 회귀 근거를 갖춘 M2-B 후보만 사용자 검토 후 선별.** 추천 범위는 위14파일과 이 일일기록이며 과거daily/STATUS 변경은 분리한다. 추천 message: `M2-B GNSS IMU capture and shadow validation`. 이번 자동화는 stage/commit/push하지 않는다.

## 다음 작업 1개
M2-B 분포를 기준으로 M2-C의 Performance Gate·센서 운영조건·독립 검증 범위를 결정한다. 센서 폐루프는 아직 실행하지 않는다.

## 근거 경로
- `docs/M2_B_SHADOW_2026-09-16.md`, `docs/M2_B_SHADOW_EVIDENCE_2026-09-16.json`.
- `results/m2/m2b-20260916-map-01/result.json`.
- `results/m2/m2b-20260916-stationary-01/{result.json,shadow-summary.json}`.
- `results/m2/m2b-20260916-stationary-02/{result.json,shadow-summary.json}`.
- `results/m2/m2b-20260916-shadow-01/{result.json,shadow-summary.json,after.json}`.
- 동일 실행 `gt_trial/run/result.json`, `gt_trial/recovery-result.json`, `sensors/*.jsonl`, `offline-analysis/phase-speed-comparison.json`.
- 모든 경로는 로컬 프로젝트 루트 기준이다. Notion에 대용량 원본이나 인증정보를 업로드하지 않는다.

## 야간 기록 반영 확인 — 2026-09-16 23:43 KST

- [Notion 9/16 일일 로그](https://app.notion.com/p/3dd5985bbc7d8196acb2ec056721d080) 생성 후 재조회하여 실측 수치·검증 경계·실패·다음 행동 반영을 확인했다. 동일 날짜 기존 일일 로그가 없음을 부모/검색으로 확인한 뒤 생성했다.
- [프로젝트 부모](https://app.notion.com/p/3ce5985bbc7d81969642dac929cfc928)의 현황/다음 행동/개발 로그에 최신 항목을 추가하고 재조회했다. 9/15와 기존 child 페이지는 보존했다.
- 이번 야간 로컬 변경은 이 Markdown1개뿐이다. 마감 main/HEAD9e6b800, staged0, modified6, untracked53(기존43+M2-B9+일일1), lock0. diff check PASS.
- 후보15파일의 민감값 패턴 점검에서 일치 파일0. 결과값/개인 인증정보를 출력하거나 저장하지 않았다. 기존 results 무시규칙/대용량 제외를 유지한다.
- 기존 server 기록 폴더에는 server-plan/server-started 두 파일이 있으며 종료 기록은 없었다. 현재 프로세스 상태를 조회하거나 생존을 단정하지 않았다.
- 새로운 기능·시험·CARLA접속·WSL기동·시스템변경·Git stage/commit/push는 수행하지 않았다.

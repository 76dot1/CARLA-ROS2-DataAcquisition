# 2026-09-15 일일 개발 로그 — M1 정의 범위 검증 완료

최신 상태는 맨 아래 마감 후속 및 [최종 보고](M1_FINAL_VALIDATION_2026-09-15.md)를 따른다. 아래 정상3/3 시점 기록은 과거 상태로 보존한다.

## 오늘의 목표
M1 정상조건 반복성 검증. CARLA 기반 모듈형 자율주행 시스템의 직접 판단·제어와 정량 평가를 위한 첫 경로 검증이다. M1 전체 완료를 뜻하지 않는다.

## 실제로 수행한 작업
- 최종 직접 진입점에 capture 선택, 초기 편차 선택, 정상/실제 중단 구분, 촬영 파일·로그 검증을 최소 보완했다.
- Controller/Route/runner/평가/합격 기준은 변경하지 않았다.
- 최초 오프라인66개 중65성공/1오류: Path.stat 테스트 대역이 정수 st_mode를 제공하지 않아 TypeError. 테스트 대역만 실제 stat_result 형태로 보완하여 단독1/1 PASS 후 관련66/66 PASS(7.701초, exit0).
- WSL Python → CARLA API → Town02 확인(다르면 load_world 최대1회) → 새 world 지도 재확인 → settings/weather/spectator 기준 저장 → 기존 runner → 저장/cleanup/복원 확인 경로를 유지했다.
- N1 PASS, 첫 N2 준비FAIL/주행0, 새 서버 N2 재시도PASS, 기존 서버 재사용 N3 PASS. 정상 주행은 합계3회이며 모두 사전 기준 PASS다.

## 검증된 결과와 주요 수치
동일 코드·설정 파일, CARLA0.9.16, Town02 약90m 거의 직선 경로, 목표20km/h, 초기 편차0m, capture=true.
| 항목 | N1 | N2 재시도 | N3 |
|---|---|---|---|
| 속도 MAE(m/s) | 0.101526 | 0.208881 | 0.151641 |
| 횡오차 RMSE(m) | 0.001095 | 0.001131 | 0.001147 |
| 종점 오차(m) | 0.249440 | 0.247490 | 0.248806 |
| 최종 속도(m/s) | 0 | 0 | 0 |
| 1초 정지 유지 | PASS | PASS | PASS |
| 충돌 이벤트 | 0 | 0 | 0 |
| 촬영 이미지 | 225장 | 227장 | 226장 |
| JSON·로그 저장 | PASS | PASS | PASS |
| 차량·센서 cleanup | PASS | PASS | PASS |
| settings/weather/spectator 복원 | PASS | PASS | PASS |
기준: speed MAE≤0.50m/s, lateral RMSE≤0.50m, endpoint≤1m, 최종속도≤0.2m/s를1초 유지, 충돌0, 저장/cleanup/복원 성공. 숫자 차이에 따라 기준을 변경하지 않았다.
실행ID: N1=final-20260915-N1, N2=final-20260915-N2-retry1, N3=final-20260915-N3.
각 종료 후 실제 Town02, synchronous_mode=false, fixed_delta_seconds=null, no_rendering_mode=false, 자기 차량·센서 부재를 확인했다. 로컬 촬영678장을 보존했다. 같은 실행의 원본 로그와 이미지 frame/시각이 연결된다.

## 발생한 실패와 원인
첫 N2(final-20260915-N2)는 Town02 읽기에 성공했으나 동기 모드true/고정 시간 간격0.05가 발견되어 기존 준비 검사에서 차단됐다. ValueError: Session must be asynchronous and rendered. runner/차량·센서 생성/주행0. 성능 FAIL과 구분한다.
N1 종료 후 별도 API 관측 false/null → 첫 N2 준비 true/0.05의 변경 주체는 미확정이다. 코드원인으로 추정해 수정하거나 검사를 완화하지 않았다.
PID23936의16:06:28 종료는 사용자가 Windows 작업 관리자에서 직접 종료했다고 확인했다. 자발적 CARLA crash로 기록하지 않는다.
후속 새 서버 최초 Town10HD_Opt/false/null/rendered → Town02 load1회 후 false/null/rendered 확인 → N2 주행PASS. N3는 서버 재사용, 지도reload0, 정상PASS. 이 성공을 앞선 설정 변화 원인의 해결로 주장하지 않는다.

## 오늘 변경한 주요 파일
- scripts/run_m1_direct_recovery.py: 최종 검증 인수 및 결과 증거 확인.
- tests/test_m1_direct_recovery.py: 회귀 사례와 stat 대역 수정.
- STATUS.md/NEXT_ACTIONS.md/README.md/PROJECT.md/docs/TEST_PLAN.md: 실제 상태·한계 반영.
- docs/M1_FINAL_ENTRY_OFFLINE_2026-09-15.md, N1/N2/N2_RETRY1/N3 결과 문서와 N2 설정 진단.
- docs/evidence/m1-normal-2026-09-15/: 작은 원본 JSON 사본7개와 해시 manifest. 대용량 원본 JSONL·PNG·서버 임시 기록은 Git 제외.

## 현재 프로젝트 위치와 미검증
**M0 완료 / 1A·1B·1C PASS / M1 정상조건3/3 PASS / 편차0/2 / 실제Ctrl+C0/1.**
편차·실제 중단 인수/판정은 구현·오프라인 검증됐지만 해당 실제 CARLA 시험은 NOT_RUN이다. 최종 그래프·발표 증거 마감과 곡선 경로 검증도 미완료다. ROS2·OpenSCENARIO 통합은 미실행이다. M1 전체 완료로 표시하지 않는다.
9/14의 정상0/3 기록은 당시 상태로 보존한다.

## 다음 작업 1개
+0.5m 초기 횡편차 복구 시험1회. 이후 -0.5m1회 → 실제Ctrl+C 검증 순서이며 이번 기록·백업 작업에서 추가 시험은 하지 않는다.

## 재현과 작은 증거의 보존
새 기준점은 기존 c9ca5d5911b29b2323f18b3c79f614fb42ef0069의 자손 커밋으로 보존한다. 현 문서는 커밋에 포함되므로 자기 자신의 최종 해시를 기록하지 않는다. 실제 commit/push 결과는 Notion 일일 로그와 작업 최종 응답에서 확인한다.
Notion: https://app.notion.com/p/3dc5985bbc7d815585fcfb897a104eb3

### 오프라인 회귀 재현 명령
기존 WSL Python3.10에서 실행했던 관련66개 명령이다. 이번 백업 중 재실행하지 않았다. 총19개 직접진입점 +9개 Town02 준비 +38개 runner/CLI/M1 단위 테스트다.
```sh
python -B -X utf8 -c "import sys,unittest; sys.path[:0]=['src','tests']; suite=unittest.defaultTestLoader.loadTestsFromNames(['test_m1_direct_recovery','test_m1_session.Town02PreparationTests','test_m1_runner','test_m1_cli','test_m1']); result=unittest.TextTestRunner(verbosity=1).run(suite); sys.exit(not result.wasSuccessful())"
```

### 정상 주행 재현 조건
CARLA0.9.16과 기존 WSL Python3.10/carla0.9.16 환경이 별도로 필요하다. Git clone만으로 설치 환경이 생기지 않는다. 기존 서버의 Town02/비동기/렌더링/actor부재 확인 또는 기존 고정 서버 시작 후 최초 설정 읽기 → 기존 Town02 명시적 준비를 따른다. 다른 세션이 점유 중이거나 준비 조건이 다르면 강제로 수정하지 않는다. 아래 명령은 재현 문서이며 이번 작업에서는 실행하지 않는다.
```sh
python -B -X utf8 scripts/run_m1_direct_recovery.py --host <Windows-host> --output <new-output-directory> --kind normal --offset 0 --capture true
```
합격/cleanup·저장 실패 판정은 현재 코드 그대로 유지한다. 실제 실행별 명령/경로/수치는 각 결과 문서를 참조한다.

### 이번 커밋 선별
총23파일 후보:
- 기존 변경8개: README.md, PROJECT.md, STATUS.md, NEXT_ACTIONS.md, docs/TEST_PLAN.md, docs/DEVELOPMENT_LOG.md, scripts/run_m1_direct_recovery.py, tests/test_m1_direct_recovery.py.
- 오늘 결과 문서6개: M1_FINAL_ENTRY_OFFLINE_2026-09-15.md, M1_N1_2026-09-15_RESULT.md, M1_N2_2026-09-15_RESULT.md, M1_N2_RETRY1_2026-09-15_RESULT.md, M1_N2_SETTINGS_DIAGNOSIS_2026-09-15.md, M1_N3_2026-09-15_RESULT.md.
- 이 일일 기록1개.
- docs/evidence/m1-normal-2026-09-15의 JSON8개: N1/N2실패/N2재시도/N3의 session 결과4개, 성공3회의 run 결과3개, manifest1개.
변경 없는 Controller/Route/runner/adapter/config 및 기존 필요 테스트는 c9ca5d5에 이미 들어 있으므로 재수정하지 않고 상속한다.

JSON7개는 원본 바이트 그대로 복사했다. manifest에 원본 경로/사본 경로/크기/SHA256과 사용 코드해시, 로컬 samples.jsonl 해시를 기록했다. 작은JSON에 이미지별 frame/시각 목록과 평가/cleanup/기준상태가 남는다. PNG678장과 대용량 원본 JSONL은 로컬에 보존하며 Git에 포함하지 않는다. 따라서 원본 로그 재분석·사진열람은 별도 로컬 자료가 필요하다.

제외: 9/14의 무관한 진단·인계 기록, 미사용 Windows 관리 wrapper/테스트, 환경별 임시 server JSON, CARLA설치물/WSL·swap/venv/토큰/비밀번호/인증정보/영상/전체PNG. 삭제/이동하지 않는다. .gitignore는 변경하지 않는다. 설치물과 주요비밀/결과 경로는 제외 규칙에 포함되지만 PNG나swap 일반 확장자를 전역 제외하는 규칙은 없으므로 이번처럼 명시적 경로 선별을 유지한다.

### 범위와 백업 정책
오늘 검증 기록을 보존하는 이번 작업에서는 코드·설정·합격 기준 수정, CARLA 실행/접속, 추가 테스트/주행/설치를 하지 않는다. secret/대용량/경로 검사 후 명시한 파일만 커밋하며, 원격main이 로컬의 조상임을 확인한 경우에만 정상 push한다. force push 금지. 과거 실패와 9/14 당시0/3 기록은 보존한다.


### 선별 검사 결과

커밋 후보23개, 검사 시점395154바이트(이 후속 기록 추가 전), 최대 파일 DEVELOPMENT_LOG.md 55391바이트. 허용 확장자 md/py/json, 1MiB 초과0, 비밀키·GitHub/API 토큰·비밀번호 대입 패턴 검출0, 원본JSON 사본 불일치0. 패턴 검색만으로 모든 비밀정보 부재를 보장하는 것은 아니므로 변경내용/경로도 검토했다. Git diff 형식 검사 exit0. 오프라인66/66 및 실제3회 PASS는 기존 실행 증거이며 이번 백업에서 새 테스트를 실행하지 않았다. Notion 일일 로그 생성 및 메인3/3 요약 반영 확인 완료, 9/14 과거 로그는 수정하지 않았다.


## 2026-09-15 마감 후속 — M1 정의 범위 검증 완료

M1 정의 범위 검증 완료: 정상3/3·초기 ±0.5m 편차2/2·실제 Ctrl+C1/1 PASS. Town02 약90m 거의 직선 경로·20km/h·Ground Truth·capture=true 범위이며 전체 자율주행 프로젝트 완료가 아니다. 곡선·신호·앞차·ROS2·OpenSCENARIO는 미검증이다.

사용자 수동 ctrlc-02 outer PASS/INTERRUPTED/141샘플/80PNG/목록80개/evidence·cleanup·사후복원 PASS, 충돌0. ctrlc-01 핵심중단 PASS·PNG90/목록89 outer FAIL → 승인된 촬영 중단 일관성 보완·오프라인19/85 PASS → 수동 재시험 PASS의 이력을 보존한다. 원본 -0.5m 횡오차 재계산은 +0.5m와 같은 방식으로1.75s 진입,19.30s 완주까지 유지로 확인하고 로컬 CSV를 생성했다(+는19.35s).

원본5회 성능 지표 재계산 일치, 모든7회 로그/PNG 구조 검토, 대표2장·SVG4종·작은 결과 JSON·해시를 선별했다. 추가 CARLA/WSL/주행/테스트/기능 수정 없음. 차트는 로컬 SVG를 PNG로 렌더하여 표시를 확인했다. 브라우저 file URL 미리보기는 정책상 차단되어 브라우저 검증으로 기록하지 않는다.

소스 버전의 차이를 명시한다: 정상/편차는 촬영 보완 전, Ctrl+C02는 보완 후. Controller/PID/Route/평가/config/합격 수치 불변. N2 상태변화 실행 주체 미확정·사용자 PID23936 종료·서비스 차단 NOT_RUN은 별개로 보존한다. 상세 [최종 보고](M1_FINAL_VALIDATION_2026-09-15.md). 다음1개: 조교님께 이 결과와 제한 범위를 보여 주고 후속 통합 우선순위를 확인한다.

## 23:32 야간 기록 후속 — M1 완료 유지 / 이후 서버 종료 관찰

대상2026-09-15 KST, 읽기 cutoff `2026-09-15T23:32:02.5500404+09:00`. AGENTS/PROJECT/STATUS/NEXT_ACTIONS, Git, 오늘 커밋, 기존 결과7회의 recovery-result.json, 최종 summary.json, 촬영 보완 테스트 기록, .gitignore, Notion 부모/같은 날짜 로그를 대조했다. docs/results에서18:48:30 커밋 이후 cutoff까지 수정된 파일은 아래 서버 관찰 JSON1개였고 내부 ObservedAt도 확인했다. 수정시각만으로 주행을 추정하지 않았다.

### A. 실제 검증됨 — 기존 증거 확인, 새 실행 없음

- 오프라인: 기존66/66 및 보완 후 신규19/전체85 PASS 기록 확인. 실제 CARLA 성과와 구분하며 이번 테스트 실행0.
- 실제 CARLA: 정상3/3·편차2/2·Ctrl+C 보완 후1/1 PASS. 원본 실행7회는 정상/편차5회와 중단2회이며 Ctrl+C01 outer FAIL도 포함한다. 실행 시각: N1 14:47~14:48, N2 재시도16:20, N3 16:28, +편차17:24~17:25, -편차17:47, Ctrl+C01 17:55, Ctrl+C02 18:25 KST. 주요 수치는 위 표와 최종 보고를 유지한다.
- Ctrl+C02: PASS/INTERRUPTED/interrupt_check PASS/errors[],141샘플/80PNG, evidence·cleanup·독립restoration PASS, 충돌0. 마지막 사후 관측18:25:34는 Town02/false/null/rendered/자기 actor 없음. 이 시점의 복원과 이후 서버 종료는 다른 사실이다.
- Git: 오늘17:16:53 c237fd0,18:48:30 ba576cb 커밋 확인. 현재 main/HEAD `ba576cbe718f010590ea700585cfaf87afd84424`. 시작 staged0/unstaged0/untracked43/lock0. Notion의 이전 정상 push 및 HEAD/remote 일치 기록 확인; 이번 원격 재조회 없음.

### B. 구현됐지만 실제 통합 검증이 남는 부분

촬영 보완 후 정상/편차 오프라인 회귀는 PASS지만 그5개 실제 주행을 새 코드로 재반복한 것은 아니다. 최종 코드의 실제 중단검증은 Ctrl+C02 PASS다. 과거 실제 결과를 보완 후 코드로 소급하지 않는다. 새 구현은 없다.

### C. 계획·미확정 및 새 관찰

- 곡선/신호/앞차/센서 인식/ROS2/OpenSCENARIO 미검증. 다음 행동은 조교님께 M1 범위와 증거를 보여 주고 후속 우선순위를 확인하는 것1개로 유지한다.
- 첫 N2 동기모드 변경 주체 미확정, PID23936의 사용자 작업 관리자 종료 정정은 유지한다.
- **새 관찰:** `results/m1/final-20260915-N2-retry1-server/server-observation.json`(954바이트)에 State=`EXIT_OBSERVED`, ServerPid=`7764`, ObservedAt=`2026-09-15T20:13:17.0021027+09:00`, ExitCode=`-1073740791`. 생성 시각은 `2026-09-15T07:19:16.4985939Z`. 기존 시작 기록이 남긴 종료 관찰이며 새 주행 결과가 아니다.
- 목적/마지막 성공: N2 이후 재사용한 서버에서 최종 중단검증18:25:34 PASS까지 증거가 있다. 이후20:13:17 서버 종료가 관찰됐다. 직접 관찰은 종료 상태/숫자 코드뿐이며 종료 동작·주체·근본원인 및 그때의 지도/settings는 미확정이다. 숫자 코드만으로 자발적 crash 또는 사용자 종료라 단정하지 않는다. PID23936 종료와 별개다.
- 이번 재시도·서버 조회/조작·CARLA API 접속·WSL 기동0. 현재 프로세스 유무도 미조회. M1 PASS를 유지하고 다음 실제 작업 때 서버 생존을 가정하지 않는다. 자동 재실행/원인분석은 시작하지 않는다.

### 이번 기록 변경·Git 안전·추천 범위

낮의 개발 변경과 이번 야간 기록을 구분한다. 야간은 STATUS.md와 이 일일 로그 및 동일 날짜 Notion에 후속을 추가한다. NEXT_ACTIONS는 다음 행동이 같아 수정하지 않는다. 문서 쓰기 전 해시/미커밋 상태를 재확인했고 동시 편집 흔적은 없었다. 최초 Markdown 패치가 문장 기호 불일치로 적용되지 않아 원문을 다시 읽고 정확한 기호로 적용했다. 프로젝트 실행 실패는 아니며 코드/결과 파일은 영향 없다.

기존35파일 검사(비밀정보 패턴0·1MiB초과0) 기록 및 현재 추적 경로 확인. 추적 PNG는 대표2장뿐이며 설치물/ZIP/WSL디스크/swap/venv/전체 PNG/raw는 추가하지 않았다. .gitignore의 results/tmp/설치물/비밀정보 제외를 유지한다. PNG/swap 일반 확장자의 전역 제외는 없어 향후 명시적 선별이 필요하다. 민감값 수집·출력·.gitignore 변경 없음. untracked43개는 과거 진단/미사용 관리 파일로 이번 후보에서 제외. 서버 관찰 JSON도 환경별 로컬 원본으로 보존한다.

Commit 권장 여부: **권장 — 사용자 검토 후 이번 기록2파일만**. 추천 메시지 `docs: record nightly M1 closeout and later server exit observation`. 새 기능 변경이 없어 테스트를 실행하지 않았다. staging/commit/push0. Notion 위치는 [9월15일 일일 로그](https://app.notion.com/p/3dc5985bbc7d815585fcfb897a104eb3), 기존 M1 완료/백업 내용은 보존한다.

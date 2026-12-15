# M3 직선 PI 파일럿 — 실행 전 연결 계약 불일치로 중단

2026-10-11. **E — BLOCKED_PRECHECK / NOT_RUN.**

이번 사용자 승인은 새 서버 최대 2개, Baseline 최대 1회, Baseline 게이트 통과 뒤 Candidate 최대 1회의 실제 파일럿이었다. 그러나 서버를 시작하기 전 소스 대조에서 승인된 연결 조건과 실제 runner의 연결값이 다름을 확인했다. 승인문 3절의 **“코드·설정 변경이 필요한 경우, 승인 없이 수정하지 말고 BLOCKED_PRECHECK로 보고”** 조건에 따라 중단했다. 서버·Client·RPC·runner·차량·센서·tick·주행은 모두 0회다.

이번 차단은 새로운 RPC timeout 또는 실제 주행 실패가 아니다. 10/11 단일 RPC 진단의 RPC_READ_ONLY_PASS / SERVER_EXIT_PASS를 취소하지 않으며, 과거 10/10 파일럿의 BLOCKED_PRECHECK / NOT_RUN도 수정하지 않는다.

## 1. 실행 수량 및 판정

| 항목 | Baseline | Candidate |
|---|---|---|
| 새 서버 시작 | 0 | 0 |
| Runner 호출 / actual attempt | 0 / 0 | 0 / 0 |
| 차량·센서 생성 / tick | 0 / 0 | 0 / 0 |
| 실제 주행·안전 판정 | NOT_EXERCISED | NOT_EXERCISED |
| 성능자료 | NOT_MEASURED | NOT_RUN |
| 공정한 실제 비교 | 성립하지 않음 — BLOCKED_PRECHECK | CANDIDATE_NOT_RUN_BASELINE_GATE_FAILED |

Candidate를 생략한 이유는 Baseline 주행이 안전·성능에 실패해서가 아니라 **공통 정적 사전검사에서 차단되어 Baseline 자체를 실행하지 않았기 때문**이다. BASELINE_VALID_FOR_COMPARISON은 부여하지 않았다. 실험 유효성은 BLOCKED_PRECHECK, 후보 성능은 NOT_RUN, 최종 판정은 E다. 실제 데이터를 얻지 못해 D(주행 후 NOT_COMPARABLE)나 C(실제 안전/기능 FAIL)로 분류하지 않는다.

## 2. 확인한 연결 불일치

| 경계 | 승인된 조건 | 현재 소스의 실제 호출 |
|---|---|---|
| 실행 전 snapshot | 127.0.0.1:2000 | scripts/run_m3_pi_straight.py:50에서 snapshot('localhost') |
| 차량 adapter 연결 | host 127.0.0.1, port 2000, timeout 30초 | runner:53에서 a.connect() — 인자를 전달하지 않음 |
| 상속된 connect 기본값 | 위 연결값 필요 | src/autonomy/adapters/m1_adapter.py:39: host='localhost', port=2000, timeout_s=10 |
| 정리 후 복원 검사 | 승인된 동일 host | runner:126에서 snapshot('localhost') |
| CLI | 기존 옵션으로 지정 가능한지 확인 | --config, --output, --actual-authorized만 존재 |
| 실행 JSON | 연결값 지정 가능 여부 | host/port/timeout 키 없음; validate_plan은 미정의 키를 거부 |

상속 경로는 `StraightPIAdapter → EmptyRoadRgbAdapter → M3FrontAdapter → M2ControlAdapter → CarlaAdapter`다. 중간 클래스들에 connect 재정의가 없어 마지막 기본값이 그대로 적용된다. 이는 추측이 아니라 파일의 클래스 정의와 호출문을 정적 분석한 결과다.

SessionObserver는 입력 host로 Client를 만들며 port 2000, 전체 관찰 예산 60초, 개별 호출 timeout `min(30, remaining)`을 사용한다. 주행 adapter의 기본 연결 timeout 10초와는 별개다. 이번 불일치를 해결하기 위해 기존 cleanup의 별도 짧은 timeout이나 tick 인자를 일괄 변경해서는 안 된다.

`localhost`가 실제로 127.0.0.1로 해석될 가능성은 있지만, 이번 승인 조건과 동일하다고 가정하지 않았다. **연결 timeout 10초도 승인된 30초와 다르다.** DNS/hosts/환경변수 변경이나 연결 탐침으로 우회하지 않았다. 과거 invoke_once.py도 원래 CLI를 그대로 호출하고 host/timeout을 전달하지 않는다.

runner에는 테스트용 adapter_factory/observer_factory 주입 지점이 있지만, live 연결을 강제로 바꾸는 새 wrapper/subclass/monkey patch는 현재 검증된 실행 경로에 대한 변경이다. 이를 코드 변경이 아닌 것처럼 취급해 우회 실행하지 않았다.

## 3. 사전검사 항목별 결과

| 항목 | 결과 |
|---|---|
| Git branch / HEAD | main / 8f9914a86d1f831563b457260b7f434609dbcb03, 기존 기준과 일치 |
| 시작 작업 트리 | modified 11 / untracked 120 / staged 0 / Git lock 0 |
| 마지막 오프라인 검증본 일치 | tests-04-final/result.json의 소스·설정·테스트 303개 SHA256 전부 일치, 차이 0 |
| 이전 시험 결과 | 마지막 시험 전용 35 PASS/FAIL0/ERROR0/SKIP0/exit0 기록 확인. 이번에 재실행한 결과가 아님 |
| Baseline/Candidate 설정 차이 | controller_integral_policy 하나만 다름 |
| 시나리오·평가 정의 | 기존 JSON·runner·평가기·관련 테스트를 읽어 확인. 임의 변경 없음 |
| 최신 성공 연결과 runner 대조 | FAIL — host 및 adapter connect timeout 불일치 |
| 서버 시작 전 OS 프로세스/포트 검사 | NOT_RUN — 앞선 정적 차단으로 실제 시작 단계에 진입하지 않음 |
| 240–300초 startup 관측 | NOT_RUN — 새 서버 없음 |
| 실제 지도·빈 actor·정지선·junction·241개 점 일치 | NOT_VERIFIED / NOT_RUN |
| 실제 bbox·physics·차체 여유·초기 pose/velocity | NOT_VERIFIED / NOT_RUN |
| GNSS/IMU READY·실제 source/frame/time·Controller 초기화·명령 적용 | NOT_EXERCISED |
| 사용자 관찰 준비/소유 CARLA 창 표시 | NOT_REQUESTED / NOT_RUN — 실행이 이미 차단됐으므로 준비 응답을 요청하지 않음 |
| 서버 종료·cleanup·복원 | N/A — 시작하거나 변경한 서버/actor/world 없음. 정상 종료 PASS로 기록하지 않음 |

정적 시나리오는 Town02 road12/lane-1/section0, s25→145, 약120.006m, 목표20km/h, dt0.05, NO_CATCH_UP, 기존 bounded PI다. 공간0–40.1m·시간0–15초·후기10–15초와 기존 종점 감속 분리 정의를 유지한다. 경로·차체의 정적 여유를 실제 주행 보장으로 바꾸지 않는다.

## 4. 설정·평가기 동결 확인

| 항목 | SHA256 또는 값 |
|---|---|
| 기준 JSON 파일 | bbad24ab2ce7c10f1e18209a46d4fa58489802ed824f411292f96cf84752535c |
| src/autonomy/m3_pi_metrics.py | 51b740f2034dc2e4d6132da5f5f99484e3760e7d16d4e10fe8d142bee9f90d92 |
| Baseline 정책 | baseline |
| Candidate 정책 | release_positive_on_target |
| 두 JSON의 다른 값 | 위 정책 한 항목뿐 |

파일 SHA256과 평가기가 정규화된 JSON에 계산하는 digest는 서로 다른 정의다. 파일 보존용 해시를 평가 내부 digest인 것처럼 사용하지 않았다. runner/config/route/evaluator/tests의 전체 파일별 SHA256은 before.json 및 static-precheck.json에 기록했다.

후보 절대 기준은 공간창과 시간창 각각의 센서/GT peak≤21km/h, GT 초과 ZOH≤1초, GT 도달≤5초, 불필요 제동0 및 기존 진동 조건이다. 8개 비교는 각 창×센서/GT×도달 후 MAE/RMSE이며 소수6자리 반올림 후 후보≤새 Baseline이다. Baseline peak가 21km/h를 넘는 것 자체는 무효화 사유가 아니다. 이번에는 관측값이 없으므로 이 기준을 실제 평가한 것은 아니다.

## 5. 요청된 실제 결과 항목의 미실행 상태

| 결과 항목 | 이번 상태 |
|---|---|
| 실제 초기조건·vehicle/physics/센서·seed 적용 | NOT_RUN; 설정값을 실측값으로 대체하지 않음 |
| 실행 frame / simulation time / 주행 wall time | NOT_RUN |
| 첫 정상 throttle·상대 진행량 원점 | 없음 |
| 공간창·시간창·후기창 확보 | 모두 NOT_RUN |
| 센서/GT 최고속도·초과속도·초과율 | NOT_MEASURED |
| GT 초과 ZOH·목표 도달시간 | NOT_MEASURED |
| 시간 가중 MAE/RMSE·후기 추종오차·정착 | NOT_MEASURED |
| throttle/brake 직접·유의 전환·진동·불필요 제동 | NOT_MEASURED |
| 실제 경로 추종·차체 최소 여유 | NOT_MEASURED |
| 종점 위치·속도·연속 정지시간 | NOT_EXERCISED |
| collision·INVALID·ABORT | 평가 대상 주행 없음; 실제 안전 PASS를 뜻하는 0사건으로 제시하지 않음 |
| 명령 시도·반환·완료 | 모두 0 — runner 미실행 |
| cleanup·설정/spectator 복원·Runner/Server exit | N/A — 실행 없음 |

원본 주행자료가 없으므로 속도/throttle/brake/오차 그래프를 만들지 않았다. 과거 Urban·합성 데이터를 이번 파일럿 곡선으로 채우지 않았다. 출력 경로도 checks만 만들었고 Baseline/Candidate actual 및 server 폴더는 만들지 않았다.

## 6. 증거와 기존 상태 보존

새 근거: `results/m3/m3pi-20261011-straight-pilot-checks/`의 approval.txt, before.json, static-precheck.json, 문서5개 원문 사본, preservation-after.json, output-manifest.json.

코드 정적 분석과 SHA256 대조 명령은 `D:/CARLA/client-check/Scripts/python.exe -B -X utf8 -`에서 Python 표준 라이브러리만 사용했고 exit0이다. CARLA import/Client 생성은 하지 않았다. 이 exit0은 검사 결과 저장 성공이며, 기록된 파일럿 판정은 E/BLOCKED_PRECHECK다. 기존 테스트·설정 검증 CLI·실제 runner를 새로 실행하지 않았다.

시작 Git 가시 파일639개, 소스·설정·테스트303개, 선정된 과거 증거와 최근 RPC 진단192개를 보존 대조 대상으로 기록했다. 전체 대용량 raw를 새로 복제/전수검사한 것은 아니다. 이번 보고서1개와 새 checks 근거만 추가하고 상태문서5개는 이전 바이트를 보존하며 누적한다. 공용 소스·설정·테스트·기존 실행 원본 변경은 0이다. 종료 Git 및 파일 대조의 최종 수치는 preservation-after.json을 따른다.

기존 Baseline Endpoint actual PASS, Candidate Urban 기능PASS/공식 성능NOT_EVALUATED/종합D, 10/10 직선 파일럿 BLOCKED_PRECHECK/NOT_RUN, 10/11 단일RPC PASS와 정상 종료를 유지한다. 기본Controller Baseline/후보 미채택, Overshoot·신호ROI OPEN ISSUE, Curve Lead RESEARCH/PAUSED, M3 전체·M4·M5 미완료다. 원격main NOT_VERIFIED, OneDrive 클라우드 OUT_OF_SCOPE. Git stage/commit/push/reset/clean/stash·설치·튜닝·Notion 변경 없음.

## 7. 다음 한 가지 권장 작업 — 현재 미승인

**직선 runner의 연결 인자 전달만 최소 오프라인 수정·회귀검증하도록 별도 승인받는 것을 권장한다.** 수정안은 다음과 같으며 이번에 적용하지 않았다.

1. scripts/run_m3_pi_straight.py의 execute/CLI에서 host·port·connect timeout을 명시적으로 전달할 수 있게 하고, 실행 전 snapshot·adapter.connect·정리 후 snapshot에 같은 host를 사용한다. 승인 실행에서는 127.0.0.1:2000/30초를 명시하고 결과에 실제 연결 설정을 남긴다.
2. 공용 CarlaAdapter 기본값, SessionObserver 전체/개별 deadline, cleanup/tick timeout, 제어/센서/경로/평가기준은 유지한다. 실행 JSON의 정책 비교 조건을 넓히지 않는다.
3. tests/pi_straight_support.py의 connect 테스트 대역과 tests/test_m3_pi_straight.py에 명시적 인자 전달·전후 observer 동일 host·잘못된 연결 인자의 접속 전 거부·미승인 기본 진입 차단 회귀를 추가/조정한다. synthetic 테스트를 실제 연결 PASS로 부르지 않는다.
4. 관련 오프라인 회귀와 기존 303개 기준 대비 변경목록을 보고한다. 수정 후 actual은 수정 소스 해시와 함께 다시 확인받으며, 이번 승인으로 자동 재개하지 않는다.

이것은 PI 개선이나 timeout 확장을 통한 재시도가 아니다. 승인된 연결 조건을 runner가 실제로 사용하도록 만드는 별도 수정안이다. 현재 사용자 지시가 코드 변경 시 중단을 요구하므로 여기서 멈춘다.

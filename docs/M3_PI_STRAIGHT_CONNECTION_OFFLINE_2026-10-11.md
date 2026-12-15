# M3 직선 PI — 연결 인자 오프라인 구현·회귀검증

작업일: 2026-10-11(KST). **A — OFFLINE CONNECTION WIRING VERIFIED.**

명시적 연결 값을 사전 snapshot(서버 상태 관측), 실제 직선 Adapter의 상속된 connect, 사후 snapshot까지 전달하는 구조를 오프라인에서 확인했다. 실제 서버 연결 성공이나 주행 성능 PASS가 아니다. 이번 CARLA 서버·실제 Client 접속·실제 RPC·actor 생성·tick·주행은 각각 0회다. 과거 actual 승인은 재사용하지 않았다.

## 1. 변경 파일과 범위

| 파일 | 변경 이유·함수 |
|---|---|
| `scripts/run_m3_pi_straight.py` | `connection_options`: 세 옵션 전체 지정/전체 생략 및 값 검증. `connection_call`: 호출·반환·예외 기록. `execute`: 같은 설정을 pre/adapter/post에 전달하고 명시적 호출 근거를 기록. `main`: 기존 CLI를 함수로 옮기고 세 옵션과 중복 지정 거부 추가 |
| `src/autonomy/adapters/m1_session_adapter.py` | 공용 `SessionObserver.snapshot`에 keyword-only `port=2000`, `rpc_timeout_s=30` 추가. 실제 생성자 인자와 성공한 set_timeout 값 기록. 기존 60초 관측 한도와 호출 순서 유지 |
| `tests/test_m3_pi_connection.py` (신규) | 외부 CARLA 경계 기록 대역으로 실제 생성자·상속 connect·snapshot·runner와 오류 경로를 검증하는 25개 테스트 |
| 이 보고서 (신규) | 새 결과와 향후 actual 승인 계획 분리 |
| `STATUS.md`, `NEXT_ACTIONS.md`, `CHATGPT_HANDOFF.md`, `docs/DEVELOPMENT_LOG.md`, `docs/DECISIONS.md` | 기존 바이트를 그대로 뒤에 보존하고 최신 결과를 앞에 누적 |

추가 작업 근거는 `results/analysis/2026-10-11-pi-straight-connection-offline/`에만 생성했다. `before.json`, `backup/`, 수정 diff 2개, `run_tests.py`, 테스트별 로그·result, `verification-summary.json`, 최종 `preservation-after.json`, `output-manifest.json`이 있다. 과거 실제 결과 디렉터리에 새 파일을 쓰지 않았다.

공용 CarlaAdapter.connect는 이미 host/port/timeout_s를 지원하므로 **수정하지 않았다**. StraightPIAdapter와 나머지 상속 클래스, Controller, 신호·센서 처리, 다른 runner, launcher, JSON 설정, 평가기는 변경하지 않았다. 생산 코드에 monkey patch, 주소 재시도, Client 교체를 넣지 않았다.

## 2. 입력과 전달 경로

다음은 **향후 승인 후 사용 가능한 인자 예시이며 이번 actual 실행 명령이 아니다**.

```text
--host 127.0.0.1 --port 2000 --connect-timeout 30
```

세 옵션은 모두 지정하거나 모두 생략한다. 공백뿐인 host, 정수가 아니거나 범위 밖인 port, NaN/무한대/0/음수 timeout, bool 수치, 부분 지정은 출력 폴더·Client 생성 전에 거부한다. CLI에서 연결 옵션을 두 번 쓰는 것도 거부한다. JSON에 연결 키를 추가하지 않았으며 미정의 키 거부 계약을 유지한다. `--actual-authorized` 없이 CLI를 호출하면 설정 검증만 하고 `CONFIG_VALID_ONLY_NO_CLIENT`를 반환한다.

| 경계 | 명시적 인자 | 모두 생략한 기존 경로 |
|---|---|---|
| pre | `snapshot('127.0.0.1', port=2000, rpc_timeout_s=30)` | `snapshot('localhost')` |
| 주행 Adapter | `connect(host='127.0.0.1', port=2000, timeout_s=30)` | `connect()` → localhost:2000 / 10초 |
| post | pre와 같은 설정 | `snapshot('localhost')` |

`CLI main → execute → connection_options → snapshot(pre) → StraightPIAdapter 생성 → 상속 CarlaAdapter.connect → prepare/제어/정리 → snapshot(post)` 순서다. 실제 Python 생성자·connect·snapshot을 실행하고 CARLA 모듈만 시험 범위 안에서 기록용 대역으로 제공했다. 기록 대역은 `Client(host, port) → set_timeout(30) → get_client_version → get_server_version → get_world` 순서를 확인한다. 이 이름의 **대역 메서드 호출은 실제 RPC가 아니다**.

SessionObserver는 각 관측 요청 전에 `min(rpc_timeout_s, 남은 관측시간)`을 적용한다. 따라서 요청값 30과 실제 set_timeout 값은 잔여 한도에 따라 다를 수 있으며 둘을 구분해 기록한다. 기존 관측 전체 한도 60초는 유지한다. 기본 pre/post timeout 상한 30초와 주행 connect 기본 10초는 원래 서로 달랐고 그대로다. world.tick(10), dt 0.05초, cleanup Client timeout 2초, freshness, 서버 준비 관측시간을 변경하지 않았다.

## 3. 연결 기록과 실패 처리

명시적 모드만 `result.connection`을 추가한다. 과거 기본 실행의 결과 필드와 성공 의미는 유지한다.

- `requested`: 사용자가 요청한 host/port/timeout_s.
- `pre/post.call_arguments`: snapshot에 실제 전달한 인자.
- `pre/post.used.client_arguments`: Client 생성자가 반환한 뒤 기록한 host/port.
- `pre/post.used.applied_timeouts_s`: set_timeout이 반환한 실제 값 목록. 실패한 호출을 적용 성공 목록에 넣지 않는다.
- `adapter.call_arguments`: 기존 connect에 실제 전달한 host/port/timeout_s. `reported_endpoint`는 connect 성공 후 기존 adapter.metadata에서 읽은 host/port와 비교한다. 불일치하면 prepare 이전에 FAIL이다. Adapter timeout은 기존 connect 구현과 기록 대역에서 최초 RPC 전 적용을 검증했으며, 실서버 timeout을 조회했다는 의미의 필드는 만들지 않았다.
- `status`: NOT_ATTEMPTED / ATTEMPTED / RETURNED / FAILED 등 호출 상태다. `RETURNED`는 네트워크 검증 완료 표지가 아니다. `network_verification=NOT_VERIFIED`, `evidence_scope=SYNTHETIC_OFFLINE`을 이번 합성 실행에서 유지한다.

정상 종료, 주행 예외, interrupt, connect 실패, 센서 prepare 실패, cleanup 실패, result 저장 실패 모두 같은 연결 값으로 post를 수행하는 것을 검사했다. pre 자체가 실패하면 post는 `NOT_ATTEMPTED / PRE_SNAPSHOT_UNAVAILABLE`로 남기며 원래 오류를 함께 보존한다. post 실패 때 다른 주소로 재접속하지 않는다. 결과 저장 실패의 별도 save-failure 기록에도 연결 근거를 보존한다. 원래 emergency brake/cleanup/secondary error 처리와 성공 판정 조건은 유지한다.

## 4. 실제 실행한 오프라인 검사

인터프리터: `D:/CARLA/client-check/Scripts/python.exe`, Python 3.12.14. 모든 명령에 `-B -X utf8`를 사용했다. 테스트 임시 경로는 각 새 시험 폴더의 `temp/`로 프로세스 안에서만 지정했다. 전역 환경·시스템 권한은 바꾸지 않았다.

실행 진입점: `results/analysis/2026-10-11-pi-straight-connection-offline/run_tests.py`.

| 출력 폴더 / 실제 인자 | PASS | FAIL | ERROR | SKIP | exit |
|---|---:|---:|---:|---:|---:|
| `legacy-35 test_m3_pi_straight test_m3_pi_metrics test_m3_pi_straight_map test_m3_pi_boundaries` | 35 | 0 | 0 | 0 | 0 |
| `connection-01 test_m3_pi_connection` | 24 | 0 | 1 | 0 | 1 |
| `connection-02 test_m3_pi_connection` | 25 | 0 | 0 | 0 | 0 |
| `regression-final` + 이전 regression-01/result.json의 동일 35개 모듈 목록 | 528 | 0 | 0 | 0 | 0 |

첫 새 테스트의 ERROR는 실제 로그 필드가 `target`인데 테스트가 `motion_target`을 읽은 KeyError다. 새 테스트만 올바른 필드로 수정했고 생산 코드를 완화하지 않았다. 첫 로그·실패 소스 사본·종료 코드 1은 `connection-01/`에 보존했다. 회귀 실행에서 출력된 “Session save failed: disk full”은 기존 저장 실패 테스트가 주입한 메시지이며 실제 디스크 장애나 실패 건수가 아니다.

최종 **528 + 신규 25 = 고유 553개, PASS 553 / FAIL 0 / ERROR 0 / SKIP 0**다. 35개 직선 시험은 528개에 포함하므로 더하지 않는다. 회귀 로더가 가져온 중복 ID 8개를 제거했고, 반복 실행도 합산하지 않았다. 최종 고유 ID 목록과 모든 개별 result 경로는 `verification-summary.json` 및 각 폴더에 보존했다. 마지막 소스 해시가 회귀 실행의 manifest와 일치하는지 대조했다.

새 25개는 CLI 전달·생략·중복·잘못된 입력, 실제 StraightPIAdapter 생성과 inherited connect, 최초 RPC 전 timeout, default 30/10/30, 비기본 port/timeout, pre/post, 오류 7종, 적용 누락 차단, 두 정책의 통신 조건 동일성, 연결 옵션 유무에 따른 명령·MotionTarget 동일성, 60초 deadline 및 timeout cap을 포함한다. 기록 대역 외 실제 Client 생성은 차단한다. 설치된 CARLA Map을 사용한 기존 정적 지도 검사는 네트워크나 주행을 실행하지 않는다. 테스트 프로세스의 차단 대역은 생산 코드의 전역 교체와 무관하다.

## 5. 기존 기능·증거 보존

Baseline 저장 171행 중 STARTUP 4행을 제외한 **167개 명령과 timestamp 재현 검사 PASS**. 새로운 합성 runner 비교에서도 연결 옵션 유무에 따른 명령과 MotionTarget이 동일했다. 이것은 실제 차량의 속도 응답을 새로 측정한 결과가 아니다.

두 직선 JSON의 유일한 값 차이는 `controller_integral_policy`다. Controller 기본 Baseline과 후보 opt-in, PI gain/정책, 측위·신호·센서·Endpoint·Urban runner, 속도·성공 기준은 변경하지 않았다. 전체 source/config/script/test 기존 303개 중 의도한 두 파일만 변경했고, 새 테스트 하나가 추가되어 304개가 됐다.

| 보존 파일 | 작업 전·후 동일 SHA256 |
|---|---|
| `config/m3_pi_straight_criteria.json` | `bbad24ab2ce7c10f1e18209a46d4fa58489802ed824f411292f96cf84752535c` |
| `src/autonomy/m3_pi_metrics.py` | `51b740f2034dc2e4d6132da5f5f99484e3760e7d16d4e10fe8d142bee9f90d92` |

시작: main / `8f9914a86d1f831563b457260b7f434609dbcb03`, modified 11 / untracked 121 / staged 0 / lock 0. 종료 상태 상세는 `preservation-after.json`에 기록한다.

10/11 RPC_READ_ONLY_PASS / SERVER_EXIT_PASS, 10/11 E — BLOCKED_PRECHECK / NOT_RUN, 10/10 RPC timeout, Baseline Endpoint actual PASS, Candidate Urban 기능 PASS / 성능 NOT_EVALUATED / 종합 D와 모든 과거 PASS/FAIL을 보존한다. 이전 보고서를 성공으로 소급 수정하지 않는다. 시작 Git 가시 640파일과 선정 과거 증거 192개를 해시 대조한다. 상태문서 5개는 시작 원문 전체가 새 파일의 suffix로 그대로 남는지도 검사한다. 최종 허용 변경 목록 외 차이나 삭제는 없어야 A 판정을 유지한다.

Git stage/commit/push/reset/clean/stash/restore/checkout, 설치·추론·튜닝·Notion·OneDrive 설정 변경은 하지 않았다. 원격 main NOT_VERIFIED, RPC 문제 근본원인 NOT_CONFIRMED, Overshoot/ROI OPEN, 곡선 lead RESEARCH/PAUSED, M3 전체·M4·M5 미완료 유지.

## 6. 다음 승인 요청 — 아직 실행하지 않음

**새 연결 설정을 적용한 Baseline 최대 1회 → 안전·자료 게이트 통과 시 Candidate 최대 1회** 실제 파일럿의 새 승인을 요청한다. 이번 승인으로 actual을 실행하지 않는다. 예전 관찰 준비 답변도 재사용하지 않는다.

승인 후에는 변경된 소스·테스트를 반영한 새 manifest를 고정하고, 같은 `127.0.0.1:2000 / connect timeout 30`을 세 경계에 전달한다. Windows 호스트·CARLA 0.9.16·Town02 road12/lane-1/section0·기존 직선 경로/20km/h/두 정책 외 동일 설정을 대조하고, 새 출력 경로·서버 소유권·포트·관측 준비·센서 READY·화면 관찰 가능 여부를 먼저 확인한다. 기존 파일럿의 안전·자료·정상 정리·서버 종료 게이트를 유지하고 자동 재시도하지 않는다.

Baseline 연결/자료/안전/cleanup/restoration/server-exit 게이트 실패 시 Candidate는 NOT_RUN이다. 두 유효 결과가 생길 때만 기존 고정 평가기로 비교한다. 평가창·Candidate 최고속도 ≤21km/h·GT 초과시간 ≤1초·목표 도달시간 ≤5초와 추종/진동/제동 기준은 기존 기준파일을 그대로 적용한다. 연결 옵션 추가는 RPC 장애 재발 방지나 Candidate 성능 개선을 보장하지 않는다.

## 최종 보존 대조 결과

시작 modified 11 / untracked 121 → 종료 modified 12 / untracked 123. HEAD·branch 불변, staged0 / lock0. 기존 640파일 중 의도한 소스2+문서5만 변경, 새 테스트1+보고서1 추가. 기존 파일 삭제0·예상 밖 변경0. 과거 증거 202개(이전192개와 직전 사전검사 산출물 합집합) SHA256 일치, 상태문서5개 이전 원문 바이트 전체 보존, 최종 검사 소스304개 해시 일치. 상세는 preservation-after.json.

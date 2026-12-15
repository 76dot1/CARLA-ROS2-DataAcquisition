# RED512 선별 checkpoint — 2026-10-01

코드·설정·테스트 commit `1fc71c28681ddbdbaf3104c1758e2769bd76775d` (16파일). 문서·경량 근거는 후속 commit으로 분리한다.

기준 main `471bf103610304c0f7cc41d445372a1e00e27396`에서 승인된 성공 구성과 진단 의존성을 보존한다. 이번 checkpoint 작업의 actual / 모델 추론 / 튜닝은 모두 **0회**다. M2 COMPLETE, 앞차 제한적 1차 통합 완료, 신호 단독 제한적 PASS를 유지한다. **M3 전체 완료·production512 채택·일반 실시간 보장 아님.** 과거 FAIL은 그대로이며 RenderThread exact root cause는 NOT_CONFIRMED다.

## 서로 전이하지 않는 검증 범위

| 실행 | 입력 / scenario | 제한된 실제 검증 |
|---|---|---|
| `m3combined-20260930-lead-signal-02` | 기본384 / `m3_combined_road15_scenario.json` | GREEN+정지 앞차 보호2.000s, 재출발2.165743m. 최종 sensor .055545 / GT .035078m/s, exact0 아님 |
| `m3combined-20260930-red-moving-lead-512-01` | 명시적512 / `m3_combined_red_scenario.json` | 앞차506/506, 독립 신호제한7sample/.300s·lead 실제 .060059m 이동·ego 감속, 정상 RED 정지6.20s, 정지선 여유1.997512m, 예정 lead 제동 후 별도 종료hold |

RED 실행 최종 sensor/GT속도0은 해당 실행 사실이다. GREEN의 잔여속도와 일반적인 완전 정지 품질을 덮어쓰지 않는다. 부분 bbox가 남았고, 7289/7153 원본이 없어 해당512 회귀는 NOT_VERIFIED다. [RED 상세](M3_COMBINED_RED_512_2026-09-30.md), [원본 RED FAIL](M3_COMBINED_RED_ACTUAL_2026-09-30.md), [진단 재실행 FAIL](M3_COMBINED_RED_DIAGNOSTIC_2026-09-30.md), [384/512 비교](M3_DETECTOR_RESOLUTION_COMPARISON_2026-09-30.md)를 구분한다. 복사한 과거 보고서의 next-action/commit0는 당시 기록이며 현재 승인이 아니다.

## 코드와 실행 원본 대응

RED scenario/확장 인지 route, phase/evaluator/adapter/runner/준비 분석, selector·association trace, scheduler publication, bounded source 원본/lead-loss bundle, detector 입력 override, 관련 tests를 함께 포함한다. 기존 공용 Behavior/Controller/Localization 수식·추정기·gain 변경 없음.

실행 source/config/test manifest **214개가 checkpoint 시작 시 byte hash 일치**했다. 214개 전체를 신규 stage하지 않는다. [원본 manifest](evidence/m3_red512_2026-09-30/run-source-manifest.json), [Git snapshot 대응](evidence/m3_red512_2026-09-30/source-correspondence.json), [runtime import closure](evidence/m3_red512_2026-09-30/import-closure.json) 참조. 실제 runner의 로컬 import closure57파일은 모두 실행본과 동일하며 LF/CRLF 표현 차이만 허용했다. 실행 config5개의 원본 hash는 [보존 receipt](evidence/m3_red512_2026-09-30/preservation.json)에 남겼다.

옛 SignalShadowAdapter RGB isolation 옵션, DX11/logging launcher 옵션, recovery scripts, B3B5 분석 등16개 manifest 항목은 제외 파일 또는 제외 변경이다. runtime closure에 없고 기존 기본 launcher의 실제 인자는 동일하다. 원본 launcher 계획의 renderer override0/로그추가0와 기존 Git 기본 경로를 대조했다. 제외된 변경은 working tree에 보존한다. 이는 manifest 전체가 Git과 byte 동일하다는 주장이 아니다.

## 독립 snapshot 검사

선별 index tree `8f996af139f3b50e21142b14c127b9fae7231786`를 별도 경로에 export했다. 원래 working tree의 미추적 파일이나 raw results를 복사하지 않았다. Windows 기존 Python에서 다음 집합을 **한 번,52/52 PASS**: `test_m3_detector_input`, `test_m3_combined_red.RedTests`, `test_m3_combined_runner`, `test_m3_rfdetr`, `test_m3_lead_loss_evidence`. [실제 로그](evidence/m3_red512_2026-09-30/snapshot-tests.log).

default384/명시512 CLI→adapter→backend, warmup10과 normal의 같은 shape, 원 source/frame 및 bbox좌표, FP32/JSON, RED 실제 startup/normal/apply_control/차량 명령 변환, phase·독립제한 evaluator, 진단 ON/OFF 선택 동일성, 관측상실→안전 처리→원본/FAIL 저장을 확인했다. 모델/서버는 제한된 대역이며 실제 인지 성능의 재검증이 아니다. config 참조4개 모두 snapshot에 존재하고 runtime의 results 분석모듈 import는0이다. 테스트가 만든 임시 산출물은 과거 실제 evidence가 아니다.

기존 실제 WSL52 PASS 로그와 실행214 source hash를 재확인했다. 기존 Windows52 PASS는 당시 보고서 기록이며 별도 Windows 원시 로그는 checks에 없다. 이번 snapshot Windows52를 그 과거 로그로 소급하지 않는다. 같은52를 환경별로 합산해 고유104로 쓰지 않는다.

전체 Windows/WSL suite, 모델 추론, CARLA 서버, installed-map LocalMapTests, 과거 raw replay/20장 비교/60회 benchmark는 **이번에 실행하지 않았다**. `scripts/prepare_m3_combined_red.py`는 준비 분석용으로 로컬 Town02 XODR 및 과거 GREEN/signal result를 필요로 한다. 실제 runner가 이 스크립트를 import하지 않으며 versioned config로 실행한다. 원본 영상 비교 재실행은 로컬 `results/m3/resolution-comparison-20260930/`의 분석 코드·plan·provenance와 원본 BGRA/Radar/pose를 필요로 한다. Git만으로 그 raw replay를 재현할 수 있다는 주장이 아니다.

## 512 재개 명령과 외부 환경

기존 WSL Ubuntu-22.04 perception Python3.10.12 `/home/taeho/.venvs/m3-perception-rfdetr/bin/python`, CARLA0.9.16, RF-DETR1.10.1, torch2.10.0+cu128, RTX4060Ti. 외부 weights `/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth`, SHA256 `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d`. Windows 신호 단독 환경만으로 통합 실행이 보장되지 않는다. 새 설치/다운로드 없음.

공용 기본384·모델생성384·요청512·실제 forward `[1,3,512,512]` FP32를 구분한다. **`--detector-input 512`가 필요하다.** 동일 RFDETRNano 생성 후 공식 predict shape만 변경하며 RGB1280×720/원영상 bbox좌표/HSV ROI는 유지한다. raw .05 / association .10 / support6 / P10 / eligible median / inclusive freshness .25 / distinct fresh GREEN2, nominal10Hz latest-frame 유지. 제어 route는 `config/m3_combined_road15_route.json`, 인지 route는 `config/m3_combined_red_perception_route.json`; target/HSV는 scenario의 versioned 참조를 사용한다.

아래는 [실제 invocation](evidence/m3_red512_2026-09-30/invocation.json)의 재개 형식이며 **다음 actual 승인이나 자동 실행 지시가 아니다**. 새 출력 디렉터리와 현재 WSL→Windows host를 재확인해야 한다. 과거 gateway/IP/PID/actor ID를 고정값으로 재사용하지 않는다.

```bash
PYTHONPATH=src /home/taeho/.venvs/m3-perception-rfdetr/bin/python -B scripts/run_m3_combined_red.py results/m3/<NEW_RUN_ID> --host <CURRENT_WINDOWS_HOST> --weights /home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth --scenario config/m3_combined_red_scenario.json --detector-input 512
```

기존 [launcher·baseline·종료 절차](M3_COMBINED_CHECKPOINT_2026-09-30.md)를 따른다. 기본 `scripts/start_m1_town02.ps1`, renderer override없음/RHI UNVERIFIED RECORD_ONLY, dynamic spectator-follow ON, no-catch-up, 자연신호 mutation0. 종료는 runner drain/cleanup/독립post 후 소유권·경로·UTC생성시각을 확인한 정상 WM_CLOSE와 launcher exit receipt/ports 확인까지 별도 수행한다. 실제 당시 `-checks/close.ps1` 및 그 로컬 `scripts/run_m1_windows_session.ps1` identity helper는 과거 로컬 운영 자료이며 이번 runtime 의존성이 아니다. 이를 새 자동 종료 스크립트로 배포하거나 과거 강제종료 승인을 재사용하지 않는다.

## 경량 원격 근거와 로컬 원본

원본 `result.json`의 **PASS_PENDING_SERVER_EXIT는 수정하지 않는다**. [최종 assessment](evidence/m3_red512_2026-09-30/assessment.json)는 서버 exit0까지 결합한 LIMITED ACTUAL PASS이며, [server receipt](evidence/m3_red512_2026-09-30/server-observation.json)와 [당시 OS 종료 확인](evidence/m3_red512_2026-09-30/os-final.json)을 구분해 보존한다. PID20312 exit0, owned135–142 absence/복원/postactor0/ports해제 PASS 기록 확인. 새 서버나 Client RPC 없음.

Git 보존은 코드/config/tests/보고서/경량 assessment·manifest·receipt다. 모든 실행 데이터 원격 백업이 아니다. 로컬 원본은 `results/m3/m3combined-20260930-red-moving-lead-512-01/`와 대응 `-checks/`, `-server/`; 원본 RED01 및 diagnostic02도 그대로다. snapshot/검사 기록은 `results/m3/red512-checkpoint-20261001/`. Raw RGB/Radar/ROI/대용량로그/crash/weights/환경/CHATGPT_HANDOFF/autosave/DAILY_PROGRESS/B3B5와 unrelated hunks는 제외한다. 대용량 evidence 전역 재해시 없이 기존 receipt와 필요한 source·경량 근거만 확인했다.

다음 행동 하나: 이 checkpoint와 GREEN384/RED512의 분리된 검증 범위를 검토한 뒤 다음 작업을 별도로 승인한다. 자동 실제 실행·다음 기능 착수 없음.

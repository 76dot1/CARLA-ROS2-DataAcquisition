# 앞차 + RGB 신호 통합 checkpoint / 2026-09-30

코드 commit `a1957ab754907a48497c87316a898763b2f4cb81`. 원본 combined01 FAIL과 corrected combined02 LIMITED ACTUAL PASS를 시간순으로 함께 보존한다. 이번 checkpoint 작업은 actual/API/모델추론/튜닝/새기능0, Notion0이다.

## 보존 범위와 판정

M2 COMPLETE, 앞차 LIMITED FIRST INTEGRATION COMPLETE, 신호 단독 LIMITED ACTUAL PASS 유지. GREEN+정지앞차 보호 ACTUAL PASS(2.000000s), 움직인 앞차 뒤 sensor-only재출발 ACTUAL PASS(GT2.165743m). RED+움직이는앞차 OFFLINE_ONLY, M3전체완료 아님. command시도647/반환647/완료647=STARTUP4+NORMAL643. 최소GTgap2.982772m와 최종3.266706m는 서로 다르며 “항상3m 이상”이 아니다. 최종sensor.055545m/s, GT.035078m/s로 기존≤.2m/s≥1s기준만 충족; exact0미검증. 과거RenderThread exactrootcause NOT_CONFIRMED와 현재 성공운용은 별개다.

- [원본 FAIL](M3_COMBINED_LEAD_SIGNAL_2026-09-29.md) / [경량 판정](M3_COMBINED_ORIGINAL_ASSESSMENT_2026-09-30.json)
- [Corrected PASS](M3_COMBINED_CORRECTED_2026-09-30.md) / [경량 판정](M3_COMBINED_CORRECTED_ASSESSMENT_2026-09-30.json)
- [실행 source 대 Git snapshot 대응](M3_COMBINED_CHECKPOINT_PROVENANCE_2026-09-30.json)
- [다음 RED 설계 메모](M3_COMBINED_RED_PLAN_2026-09-30.md)

코드9파일: CombinedAdapter·m3_combined, SignalControl lead활성 연결, Natural exact scenario actor allowlist, corrected runner, 조합/실제runner경계 tests2, route/scenario config2. 앞선 checkpoint에 있는 detector/scheduler/association/P10/median/HSV/명령변환은 재사용하며 불필요하게 수정하지 않았다. lead_enabled 기본False인 신호단독모드와 Behavior의 기본True 검사 모두보존.

## 독립성 확인

실행source203/203 SHA256 및 기존Windows59/WSL59로그 확인(동일집합;118로합산금지). 선택된 Git tree `5eb2ecd85cfa4a31ab83e22cfbbf2d6bc4b778bb`를 별도 archive snapshot으로 내보내 핵심32/32 PASS를 한 번 수행했다. 실제runner startup/normal cycle·상속apply_control/steer변환·조합제약·정상JSONL/result·주입예외FAIL보존 포함. 이는 scripted sensor/actor 오프라인검증이며 실제인지/동역학재시험 아님.

로컬import closure53모듈과 config4개 존재 확인. 실행본과snapshot은 normalized text/AST 또는 JSON내용동일; LF/CRLF 표현차이는 provenance에각각hash로구분했다. 원본M3results/제외untracked 없이테스트했다. Snapshot에HEAD부터추적되던 M1 경량results5개는있지만이검사의입력아니다. 초기준비검사의 “results폴더자체없음” 가정은그기존파일때문에맞지않았으며, 검사대상을“원본M3results/제외파일의존없음”으로확인했다. 소스수정이나테스트재실행없음. 전체suite/launcher전체검사/WSL반복없음.

## 환경과 재개 명령 위치

오프라인핵심검사는표준Python과저장소만사용한다. Actual은외부Windows CARLA0.9.16와기존WSL perception Python3.10.12(`/home/taeho/.venvs/m3-perception-rfdetr/bin/python`), RF-DETR1.10.1/CUDA 및외부weight가필요하다. 신호단독Windows3.12.14만으로통합실행을보장하지않는다. Weight SHA256 `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d`. 새설치/다운로드는하지않았다.

다음은 **기존 GREEN 성공구성**의 실제명령 형식이다. 오늘 실행하지 않으며 RED대안용 명령으로 오인하지 않는다. 새runID/폴더와현재WSL→Windowshost를정하고 process/ports0 → canonical freshserver → 독립snapshot → 필요시Town02load1회 → async/null/rendered/actor0 확인이먼저다. Unexpectedbaseline 자동repair금지. launcher renderer override없음, dynamicfollowON/no-catch-up/RHIrecordonly.

```powershell
./scripts/start_m1_town02.ps1 -Mode Start -OutputDirectory results/m3/<NEW_RUN_ID>-server
```

저장소루트의기존WSL환경에서(아래HOST는현재gateway재확인):

```bash
PYTHONPATH=src /home/taeho/.venvs/m3-perception-rfdetr/bin/python -B -u scripts/run_m3_combined.py results/m3/<NEW_RUN_ID> --host <WINDOWS_HOST> --weights /home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth --scenario config/m3_combined_road15_scenario.json
```

종료시runner의drain/cleanup/post와별도launcher신원확인정상종료/ports확인을완료해야한다. 기존서버PID7556 exit0/ports해제receipt확인완료. 새서버강제종료권한없음. 다음REDactual은메모의범위/기하문제해결과별도승인필요.

## 로컬 원본과 제외

Git에는코드/config/tests/보고서/경량assessment/provenance만보존한다. 전체실행데이터원격백업이아니다. 로컬raw는 `results/m3/m3combined-20260930-lead-signal-02/`, 비교원본FAIL은 `results/m3/m3combined-20260929-lead-signal-01/`, 각각 `-checks/`의source/evidence manifest와 `-server/` receipt. 기존204개/42개evidence해시검증receipt를재사용했고이번에대용량전역재해시를반복하지않았다. Snapshot/log는 `results/m3/combined-checkpoint-20260930/`.

Handoff/raw영상·RGB/Radar/ROI/crash/weights/환경, 실패isolation·DX11옵션, B3B5/autosave/DAILY_PROGRESS및상태문서의unrelated구간은제외하고working tree에보존한다. 현재성공구성은유지하며추가actual/tuning/새기능은자동실행하지않는다.

신규 문서 링크의 누락은 0개다. STATUS/NEXT_ACTIONS의 기존 HEAD에 있던 M1/M2 과거 자료 링크 13개는 아직 로컬 미추적 자료를 가리킨다. 이번 통합 checkpoint의 실행 의존성은 아니므로 범위 밖 파일을 추가하지 않고 기존 상태를 유지했다.

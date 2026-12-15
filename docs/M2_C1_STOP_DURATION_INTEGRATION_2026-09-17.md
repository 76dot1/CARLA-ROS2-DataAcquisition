# M2-C1 stop-duration integration — 2026-09-17

## 승인된 변경과 실제 범위

M2-C 이후 새 종료 계약은 유효 sensor-derived EgoState의 simulation timestamp 기준으로 정지 조건이 연속 1.0초 이상 유지되는 것이다. 속도 ≤0.2m/s, 기존 종점/remaining ≤1m 조건은 유지한다. sample count는 진단이며 성공 기준이 아니다. 관측 사이 물리 상태를 연속 측정했다고 과장하지 않고, 정상 frame 연속성 아래 관측된 정지 시간을 뜻한다.

**M2-C1 elapsed-time stop criterion integrated and offline validated; actual retry NOT_RUN**

실제 CARLA 접속/재주행 0회. commit/push/Notion 변경 0. M1 및 과거 M2 결과는 당시 계약의 원본으로 보존한다.

## 변경 파일

- `src/autonomy/validation_semantics.py`: StopDuration 후보를 공식 elapsed_time_v1으로 전환. 극소 시간 표현 오차 처리, 명시적 reset, 분리된 진단 필드.
- `src/autonomy/m2_closed_loop.py`: drive의 stop_ticks>=20을 sensor_stop.passed()로 교체. sensor EgoState stamp만 사용. GT 전용 update_gt_stop/evaluate_m2 추가. 공용 M1 evaluate는 그대로 두고 M2 endpoint_stop만 elapsed 판정으로 대체.
- `scripts/run_m2_closed_loop.py`: sensor_stop/gt_stop 요약을 사후 증거 검사 전에 top-level record에 복사. 최종 PASS는 두 stop criterion PASS도 요구.
- `tests/test_m2_stop_duration.py`: 신규 12개. 실측 provider를 쓰는 offline adapter로 실제 drive 종료 연결, GT 독립성, reset, 캡처 호출 종료 확인.
- `tests/test_validation_semantics.py`: strict nextafter 경계 기대값을 승인된 표현 오차 처리로 변경. 1e-12초 부족은 FAIL 유지.
- `tests/test_m2_recovery.py`: 완료 시 진단 sample 수 20→21, 실제 elapsed 1초 assertion 추가.
- STATUS.md/NEXT_ACTIONS.md 최신 절 추가, docs/DEVELOPMENT_LOG.md/docs/DECISIONS.md 누적, 이 보고서 신규.
- 별도 results 폴더의 reanalyze.py/JSON/시험 로그. 기존 results 경로는 쓰지 않음.

## 종료·평가 구조

이전 sensor 종료 위치는 m2_closed_loop.drive의 stop_ticks 누적 및 >=20 분기였다. 이전 GT 평가는 evaluation.evaluate의 tail=samples[-20:]였다. 후자는 M1 호환용으로 수정하지 않았다.

sensor_stop와 gt_stop는 서로 다른 StopDuration 인스턴스다. sensor_stop는 decision.ego.stamp와 sensor_progress.stopped만 받는다. GT의 speed/time/hint는 sensor timer로 전달되지 않는다. GT timer는 평가용 sample.simulation_seconds/frame/speed/endpoint/remaining만 받는다. 마지막 GT 평가도 저장 샘플에서 독립 재계산한다.

정지 조건을 벗어나면 hold의 시작·기간·count를 reset한다. READY가 아니면 sensor hold를 비운다. frame 누락도 연속성을 끊고, 역행·중복·NaN 시간은 거부한다. 기존 READY/INVALID/ABORT 정책은 변경하지 않았다. GT 감독기의 기존 ABORT 권한도 유지한다.

run/result.json과 top-level result.json에 sensor_stop, gt_stop를 따로 보존한다. 각 객체는 consecutive_stop_samples, stop_start_timestamp_s, stop_end_timestamp_s, stop_hold_duration_s, status, required_s, time_tolerance_s를 제공한다. control-cycles에는 sensor_stop를 GT 조회 전에, shadow에는 두 타이머를 기록한다. 기존 sensor_stop_ticks/sample_count_20_pass는 호환용 진단 별칭이며 성공 판정에 사용하지 않는다.

## 시간 표현 오차

ULP는 해당 float에서 인접한 표현값 사이 간격이다. 첫 timestamp/마지막 timestamp/duration/required_s의 ULP를 각각 하나씩 합산하여 입력 표현과 뺄셈 반올림의 작은 오차만 허용한다. 큰 timestamp가 기준을 완화하지 않도록 최대 1e-12초(1ps)로 제한한다. 상대 오차 허용은 사용하지 않는다. 원래 duration을 반올림하거나 1초로 덮어쓰지 않는다.

retry01의 실제 timestamp 규모에서 허용치는 7.438494264988549e-15초다. 부족한 약 0.05초와는 명확히 다르다. nextafter(1,0)는 표현 오차로 통과하지만 1-1e-12는 실패하는 시험을 포함했다. 기존 지표용 numeric tolerance는 변경하지 않았다.

## 오프라인 검증

| 순서 | 검증 | 결과 | exit |
|---|---|---|---|
| 1 | 신규 integration 12 + 기존 semantics 20 | 32/32 PASS | 0 |
| 2 | C1 recovery 8 + closed-loop 14 | 22/22 PASS | 0 |
| 3 | Windows Python 3.12.14 전체 | 322/322 PASS | 0 |
| 4 | WSL Ubuntu 22.04 / Python 3.10.12 전체 | collection 322, 322/322 PASS | 0 |

명령은 `PYTHONPATH=src;tests` (Windows) 아래 `python -B -X utf8 -m unittest test_m2_stop_duration test_validation_semantics -v`, `... test_m2_recovery test_m2_closed_loop -v`, `... discover -s tests -v` 순서다. WSL은 기존 Ubuntu-22.04/taeho, `/home/taeho/.venvs/carla-project/bin/python`에서 동일 discover를 실행했다. 로그는 results/m2/m2c1-stop-duration-20260917-01/*-tests.log.

20샘플이면 종료하지 않고 21번째 유효 정지 샘플에서 종료한다. 속도 이탈 후 다시 1초 필요, irregular timestamp는 sample 수가 아닌 elapsed 사용, GT speed/time 변경에도 sensor 제어 명령·종료 시점 동일, sensor state 변경과 GT 재평가 독립, INVALID 시 stale hold 제거를 검증했다. projection hint/예산 실패/partial logs/cleanup/restoration/최상위 JSON 저장 중 interrupt 회귀도 유지됐다.

## 기존 retry01 새 기준 재평가 (원본 유지)

| 항목 | Sensor | GT |
|---|---:|---:|
| 연속 샘플 | 20 | 20 |
| 시작 timestamp | 24.61673241108656 | 24.61673241108656 |
| 마지막 timestamp | 25.566732425242662 | 25.566732425242662 |
| 실제 duration | 0.9500000141561031s | 0.9500000141561031s |
| 새 stop criterion | FAIL | FAIL |
| 마지막 frame | 35133 | 35133 |

정지 외 기존 주행 checks는 모두 true. 원본 FIRST_RUN_PASS와 원래 assessment FAIL은 그대로 보존한다. 새 분석 파일만 STOP_DURATION_BELOW_1S를 기록한다. 원본 이후 유효 샘플이 없으므로 최소 한 cycle 이상 더 필요하다고만 말할 수 있고 추가 cycle의 상태나 PASS는 만들어내지 않는다. 기존 replay 스크립트는 current drive를 호출하므로 이제 구기준의 426cycle 성공을 재현하는 용도로 쓰면 안 된다. 구 replay 결과는 당시 증거로 보존하고 이번에는 원본 범위까지만 재평가했다.

분석 재현: `python -B -X utf8 results/m2/m2c1-stop-duration-20260917-01/reanalyze.py`. 별도 retry01-stop-reassessment.json 저장 및 parse 확인. 재평가 당시 보호 대상720개 SHA256 일치. 최종 종료 검사에서는719개 동일, 기존 서버 감시 로그1개에 종료 관측이 추가됨(아래 참조). 최초 FAIL472개 및 retry 주행 원본은 동일.

## 남은 위험 / 다음 행동

새 elapsed 종료 연결의 실제 CARLA 수행은 아직 NOT_RUN. 추가 유효 cycle, 실제 촬영 queue drain, cleanup/복원/사후 증거 저장은 다음 승인된 1회에서 확인해야 한다. 기존 Controller/Localization/2D speed/Route/M1 평가/센서 설정/속도/힌트/예산은 변경하지 않았다.

다음 행동 1개: elapsed-time 통합 결과를 검토한 뒤 동일 N0 조건의 실제 C1 retry 1회 범위를 승인한다. 승인 전에는 실제 주행하지 않는다.


## 종료 검사에서 발견된 외부 로그 추가

오프라인 시험/재분석 완료 후 기존 `results/m2/m2c1-20260917-N0-retry01-audit/server-console.log`에 EXIT_OBSERVED 기록이 추가됐다. 이전101바이트가 현재1058바이트의 정확한 prefix임을 SHA256으로 확인했으므로 이전 내용의 삭제/치환이 아닌 추가다. PID23632, 관측 시각2026-09-17 11:48:43+09:00, exit code -1073740791이 적혀 있다. 이번 작업의 서버 시작/종료/API 접속은0회이며 종료 주체·원인은 미확정이다. crash라고 확정하지 않는다.

마지막 보존 판정은 최초 FAIL472/472 동일, 전체 보호 목록719/720 동일+감시 로그1개 append다. retry 주행 raw/PNG/JSON/assessment는 모두 동일하다. 처음720개 동일이라는 재분석 시점의 기록은 시간순 증거로 보존한다. 보존 불일치를 숨기려고 baseline hash를 갱신하지 않았다. 보조 CIM 조회는 권한 거부, 제한된 Get-Process 조회에는 해당 CARLA 프로세스가 표시되지 않았다. 추가 재접속/시작은 수행하지 않았다.

`external-server-log-change.json`에 이전/현재 해시와 prefix 검증을 보존했다. 새 실제 retry 전에는 서버 준비 상태도 다시 확인해야 한다. 현재 reanalyze.py의 strict 보존 검사는 이 추가를 의도적으로 감지하므로, 분석 재현 시 외부 로그 추가 사실을 함께 검토해야 한다.

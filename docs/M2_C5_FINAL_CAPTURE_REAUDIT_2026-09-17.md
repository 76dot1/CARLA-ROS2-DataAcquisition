# M2-C5 R3 final-capture semantics 및 오프라인 재감사 — 2026-09-17

## 최종 상태

**M2-C5 N1 synthetic-noise sensor closed-loop 3/3 PASS across distinct seeds**

- R1 seed2042 PASS / R2 seed3042 PASS / R3 seed4042 corrected offline re-audit PASS.
- 원본 R3 runtime `FIRST_RUN_PASS`와 최초 auxiliary audit `FAIL`은 그대로 보존.
- 이번 재감사 48/48 PASS. 실제 CARLA 실행·접속·재주행 0회.
- M2 전체 완료가 아니며 N1 편차/fault/Ctrl+C/N2로 자동 진행하지 않았다.

최초 auxiliary audit는 cycle-level byte field와 final-drain byte total의 의미 불일치로 FAIL했으며, 원본은 보존했다. 이후 집계 semantics를 수정한 오프라인 재감사에서 PASS를 재확인했다.

## 1. 원래 필드와 호출 순서: 가설의 확인 및 정정

원본 `capture_bytes`는 **마지막 control cycle에서 directory scan으로 계산해 result에 덮어쓴 값**이다. PNG가 저장될 때 자체적으로 누적되는 counter가 아니었다. `control-cycles.jsonl` row에는 capture_bytes가 없으며, 별도의 최종 subsystem counter도 당시에는 없었다. 따라서 '최종 counter가 증가했지만 result에 복사되지 않았다'는 가설은 정확하지 않다.

현재 파일 위치(주행 loop는 이번에 변경하지 않음):

1. `src/autonomy/m2_closed_loop.py:165-167`: control row / sample을 JSONL에 flush.
2. 같은 파일 `:169`: adapter.save_images()가 현재 도착한 이미지 큐를 비움.
3. `:170`: check_capture_budget()가 그 시점 PNG의 stat 크기 합계를 result.capture_bytes에 저장. `:68-72`는 기존 cycle budget 계산.
4. `:186-188`: sensor_stop.passed()이면 COMPLETED 및 break. 다음 control cycle은 없음.
5. `scripts/run_m2_closed_loop.py:108-112`: finally에서 close(센서 중지/삭제/복원) 후 save_images()로 잔여 큐를 비움.
6. 과거 구현은 이 final drain 이후 capture_bytes를 다시 계산하지 않았음. 그 뒤 run/result.json 및 top result가 저장됨.

R3 마지막 PNG는 `00008100.png`, frame8100, simulation time30.236827433109283이다. termination frame/time과 동일하다. 마지막 cycle 합계106,663,293 + 해당 PNG480,477 = 최종합107,143,770이 정확히 성립한다. 원래 control loop의 종료 뒤에 새 simulation frame을 촬영한 증거는 없다. callback의 정확한 wall-clock 도착 시각은 NOT_RECORDED이므로 이를 만들어내지 않는다.

원본 필드를 rename/rewrite하지 않았다. 문서상 `capture_bytes_at_last_cycle`로 설명하고 새 분석 필드에만 이 명칭을 사용한다.

## 2. 최소 구현

|파일|변경|
|---|---|
|src/autonomy/final_capture.py|완료 이미지 commit별 byte 장부, final 집계 검증, historical ledger replay|
|src/autonomy/adapters/m1_adapter.py|PNG 검증·inventory 기록과 같은 Ctrl+C 지연 경계에서 장부 갱신, snapshot 제공|
|scripts/run_m2_closed_loop.py|close/final drain 뒤에만 finalize_capture 호출, run/top JSON에 최종 byte/count 보존|
|scripts/assess_m2_n1.py|cycle==final 비교 대신 최종 장부·inventory·PNG·result 비교; 감사 파일 overwrite 차단|
|scripts/reaudit_m2_final_capture.py|원본 보호 해시를 확인하는 별도 과거 실행 재감사 진입점|
|tests/test_final_capture.py|신규 15개 테스트|
|tests/test_m2_recovery.py|기존 중단/persistence 테스트 대역에 유효한 PNG와 장부 제공|

새 실행에서는 PNG가 완전히 저장·검증된 순간 read_bytes 길이를 장부에 누적한다. 이 값은 final directory stat 합을 result에 그대로 복사한 것이 아니다. final drain 후 장부 snapshot을 고정한 뒤 다음을 검증한다.

`final_capture_bytes == subsystem commit counter == ledger entry sum == inventory가 가리키는 파일 크기 합 == 별도 glob/stat PNG 합`

이름·frame·simulation time·순서·개수·중복·각 파일 byte를 검증하며 완전한 PNG 검사도 유지한다. 기록된 `final_capture_file_count`가 실제 파일 수와 같아야 한다. termination 이후 frame은 실패이며, R3 재감사에서는 종료 frame8100 이미지 존재도 필수로 확인했다.

최종 budget은 **final_capture_bytes <=209,715,200(200MiB)**이다. 기존 cycle budget은 조기 차단용으로 유지한다. final drain에서 budget이 초과되면 FAIL을 기록하며 cleanup/restoration과 top-level 저장 경로는 독립적으로 계속된다. 실패시 측정된 최종 장부/합계도 결과에 남긴다.

Controller, Localization, 2D speed, Route, 센서 조건, termination criterion, performance threshold는 수정하지 않았다. M1 촬영 writer에 장부만 추가됐으며 기존 이미지 inventory key 구조와 중단 처리 의미는 유지했다.

## 3. Historical R3 재감사의 정직한 한계

당시 실제로 기록된 final subsystem counter는 **NOT_RECORDED**다. 이번 코드가 과거에 실행됐다고 주장하지 않는다.

재감사 장부는 immutable PNG를 기존 inventory 순서로 검증·읽어 누적한 **OFFLINE_RECONSTRUCTED_COMPLETED_IMAGE_COMMITS_NOT_LIVE_MEASUREMENT**다. inventory/stat 합과 독립 directory scan을 교차확인하고, 최초 manifest와 감사결과 hash로 원본 동일성을 확인했다. 이는 서로 독립된 취득 시점 측정 3개가 아니라, 동일 불변 증거에 대한 다른 집계 경로의 일치다.

|근거|bytes|
|---|---:|
|원본 마지막 cycle capture_bytes|106,663,293|
|종료 frame PNG (재구성 final drain 증가분)|480,477|
|완료 PNG payload 길이의 재구성 누적 counter|107,143,770|
|재구성 ledger entry 합|107,143,770|
|inventory가 가리키는 PNG stat 합|107,143,770|
|독립 glob/stat 실제 PNG 합|107,143,770|
|budget|209,715,200|

PNG/inventory225/225, 약102.180262MiB, 손상/중복/누락0, 종료 이후 frame0. 새 final field는 **별도 corrected-reaudit.json**에만 저장했고 과거 result에는 삽입하지 않았다.

## 4. 오프라인 검증

|검증|결과|exit|
|신규 capture/final-drain|15/15 PASS|0|
|관련 audit/capture/recovery/stop|72/72 PASS|0|
|Windows Python3.12 전체|357/357 PASS|0|
|WSL Ubuntu22.04.5 Python3.10.12 전체|357/357 PASS|0|
|R3 corrected offline re-audit|48/48 PASS|0|

Case A 모든 파일이 cycle 내 저장: 동일 cycle/final 합 PASS.
Case B pending 최종 이미지1개: final만 해당 byte 증가, cycle값 보존 PASS.
Case C 개별 byte 불일치(총합 같아도), counter/파일 누락·중복·손상: FAIL 확인.
Case D cycle은 budget 이내지만 final drain 후 초과: FAIL 확인. 정확한 budget 경계는 허용.
추가로 stray frame, 종료 frame 누락, 실패시 final값 보존, 과거 replay 비변경, Ctrl+C commit, CLI close→drain→account→JSON 저장 순서까지 검증했다.

실행 명령:

```text
python -B -X utf8 scripts/run_tests.py
python -B -X utf8 scripts/reaudit_m2_final_capture.py --run results/m2/m2c5-20260917-N1-R3 --original-audit results/m2/m2c5-20260917-N1-R3-isolated-audit/m2c5-20260917-N1-R3-assessment.json --preservation results/m2/m2c5-r3-final-capture-reaudit/before.json --output results/m2/m2c5-r3-final-capture-reaudit/corrected-reaudit.json
```

원본 R3 237파일 포함 이번 보호대상267개 hash 불변, 이전 보호목록의 evidence2,359개도 불변. 최초 audit FAIL 파일 hash `f197ff4dbc436ea369b27ecace329f073730d5a049f9dc5da825f573d1c32432` 유지. 주행/Entry/stop/cleanup/post-session 기존 판정은 원본·감사 hash가 일치하는 상태에서 유지하고 수치 평가·Localization·증거는 다시 계산했다.

## 5. C5 최종 판정과 통계

|항목|R1 seed2042|R2 seed3042|R3 seed4042|
|---|---:|---:|---:|
|Localization speed MAE m/s|0.066138178|0.064810336|0.061034057|
|Cruise MAE m/s|0.396179240|0.403657730|0.395839047|
|Lateral RMSE m|0.001206360|0.001084347|0.001150612|
|Endpoint m|0.249076890|0.249092298|0.246055935|
|Termination cycle|435|435|430|
|Sensor stop s|1.000000015|1.000000015|1.000000015|
|GT stop s|1.350000020|1.550000023|1.050000016|
|최종 유효성|PASS|PASS|corrected re-audit PASS|

|지표|min|mean|max|population std|
|---|---:|---:|---:|---:|
|Speed estimate MAE m/s|0.061034057|0.063994191|0.066138178|0.002162187|
|Cruise MAE m/s|0.395839047|0.398558672|0.403657730|0.003608252|
|Lateral RMSE m|0.001084347|0.001147106|0.001206360|0.000049873|
|Endpoint m|0.246055935|0.248075041|0.249092298|0.001427737|
|Termination cycle|430|433.333333|435|2.357023|

전체28지표 통계를 재계산했고 기존 비교표와 정확히 일치했다. 각 run의 원본 evaluation/localization 값도 다시 대조했다. 상세는 동명 JSON 및 `results/m2/m2c5-r3-final-capture-reaudit/c5-final-summary.json`.

3개 synthetic noise seed의 제한된 관측이다. 3 independent server sessions, 현실 GNSS 성능, compass heading-noise robustness라고 일반화하지 않는다. 세션 incident(unexpected sync 반복, in-place recovery 불일치, PID11004 UI hang/사용자 수동종료, root cause unresolved)는 성능 판정과 분리해서 계속 유지한다. 최초 R3 audit FAIL도 삭제하지 않는다.

## 6. 남은 범위 및 Git

새 live final counter/finalizer는 오프라인 검증 완료이며 이 변경 상태로 실제 CARLA는 NOT_RUN이다. 기존 R3의 성능 인정은 원본 증거 재감사에 근거한다. 과거 주행이 새 코드를 검증한 것으로 표현하지 않는다.

main HEAD8fa8e16386cee97e45bb53fe7e31e215806c4328 유지, staged0,commit/push/Notion0. 기존 unrelated 변경은 보존한다. 새 기준점 후보는 사용자 검토 후 선별한다.

다음 행동1개: C5 재감사와 최종3/3 결과를 검토한 뒤 checkpoint 포함 범위를 결정한다. 추가 주행하지 않는다.

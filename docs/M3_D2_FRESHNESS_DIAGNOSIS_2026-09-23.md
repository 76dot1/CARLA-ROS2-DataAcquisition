# D2 frame3226–3231 freshness minimal offline diagnosis

Original D2 FAIL/ABORTED, safe brake, collision0, cleanup/serverexit0는 그대로 보존했다. 원본60파일 hash 불변. Sustained FOLLOW PASS 유지, stopped-lead response NOT_VERIFIED. CARLA/API/새 inference/WSL/commit/push/Notion 실행 없음.

## 핵심 결론

**Inclusive freshness 경계 구현 문제는 확인됐으며, 관측 전달 지연도 실제로 있었다.** 두 사실을 분리한다. Frame3226→3231은 정확히5 simulation ticks이다. Nominal0.25s까지 포함하려는 정책에서 float32로 표현된0.05s를5회 누적한0.2500000037252903s를 거부했다. 다만 관측이 그 경계까지 오래 유지된 현상까지 FLOAT_BOUNDARY로 설명하지 않는다.

## Timeline

Sim은 simulation seconds, queue/start/end 및 RGB arrival/consume은 동일 client process의 monotonic seconds이다. 두 시간축을 빼서 age를 만들지 않는다. Detector queue는 RGB ingress 이후 별도 단계다.

| Control/Camera frame | Sim timestamp | RGB arrival / ingress consume | Detector queue / start / end | 제어가 소비한 observation frame / timestamp | Age(s) |
|---|---:|---|---|---|---:|
|3226|16.895608767867|98.577431 / 98.578309|98.579077 / 98.579158 / 98.600131|3224 / 16.795608766377|0.100000001490|
|3227|16.945608768612|98.800510 / 98.810050|odd-frame CADENCE|3226 / 16.895608767867|0.050000000745|
|3228|16.995608769357|98.828172 / 98.831681|98.833093 / 98.833199 / 98.891938|3226 / 16.895608767867|0.100000001490|
|3229|17.045608770102|98.838451 / 98.839919|odd-frame CADENCE|3226 / 16.895608767867|0.150000002235|
|3230|17.095608770847|98.855807 / 98.858533|ABORT/seal 전 schedule 없음|3226 / 16.895608767867|0.200000002980|
|3231|17.145608771592|98.863638 / 98.864599|ABORT/seal 후 schedule 없음|3226 / 16.895608767867|**0.250000003725**|

Control frame 열은 해당 cycle의 실제 소비 로그를 대응시킨 값이다. **새 LeadVehicleObservation 생성 monotonic 시각과 control consume monotonic 시각은 NOT_RECORDED**다. Frame3228의 관측은 최종 drain 파일에 있으나3231 이전 제어에 전달됐다고 주장하지 않는다. 최종 결과를 과거cycle에 소급 적용하지 않는다.

## 관측이3226에 머문 이유

- 10Hz cadence 때문에3227/3229는 schedule 대상이 아니다. 정상cadence만으로 이번5-tick 유지를 설명할 수 없다.
- RGB3227 arrival-since-tick은 **186.784807ms**, ingress consume까지 추가 약9.540ms다. Radar3227도 arrival98.615683→enqueue98.803790→consume98.810818로 arrival→enqueue 약188.107ms다. 실제delivery/ingress 지연은 확인되지만 OS/GPU/lock 등 근본 주체는 단정할 수 없다.
- GNSS arrival3227→3228은 약198.767ms, 이후3228→3231은 약36.706ms다. Runner의 `max(0,planned_wall−now)` pacing과 일치하는 catch-up 진행이 관측됐다.
- 다음eligible RGB3228은 queue98.833093, inference58.739ms, end98.891938이다.3226의 약20.973ms보다 길었다. Final scheduler105/105성공, superseded0/skipped_busy0/failure0/result eviction0.
- 대상6frame의 Camera/Radar packet 모두 보존됐고 same-frame association105/105성공이다. Detector/Radar 내용 손상이나 packet 누락을 원인으로 볼 증거는 없다.
- 3228의 completion-reference는3229지만 scheduler의 **마지막 caller-published clock**이다. Control cycle3229에 결과가 사용 가능했다는 증명이 아니다. `_results.append`는 inference end후 실행되고, adapter.consume_sensor_lead→follow.step은 control cycle에서 별도로 실행된다.
- RGB3230/3231은 raw ingress에 있지만 bridge 종료 후 detector schedule이 없었다. 정확한 control consume 시각은 복원할 수 없다. 경계를 허용했을 때3232이후 실제 성공 여부를 추정하지 않는다.

## Age와 원래 의도

원래 근거는 `M3_D_FIRST_FOLLOW_2026-09-23.md`의 publication age약0.10s + cadence0.10s + control0.05s다. `Stamp.fresh`는 `0 <= now−stamp <= max_age`라는 inclusive 비교로 nominal0.25초를 포함하려는 의도에 맞는다.

`17.14560877159238−16.89560876786709 = 0.2500000037252903 = 5×0.05000000074505806`.
저장된 각tick 차이는binary32(0.05)와 일치한다. Binary64 뺄셈 반올림만의 문제가 아니다. Nominal값과 차이는3.725290298ns이며0.30초로 확대하지 않았다.

## 추천·구현한 최소 수정

**A: timestamp 기준 inclusive 비교 + 표현 오차만 허용**을 채택했다. `m3_follow.py`의 observation stamp 검사에만 `follow_stamp_fresh`를 추가했다. 공유`types.Stamp`, Behavior/Controller, scenario, detector/association은 변경하지 않았다.

기존 검사에서fresh이면 그대로 사용한다. 경계 구제는frame delta0~5에 한정하고 tolerance는 `ticks×abs(float32(0.05)−0.05) + binary64 operands/subtraction ULP allowance`다. ULP(표현 가능한 수 사이 간격) 항은1ps 상한으로 제한했다. 이번 총 허용 오차는 약 **3.725297446ns**다. 이 범위를 넘는 timestamp age는5frame이어도 거부한다. 기존invalid/source/future timestamp/future frame 검사는 유지한다.

B(frame-only)는 채택하지 않는다. 같은5frame이어도 가변dt·시각불연속·다른session이면 같은age가 아니고, frame만으로session reset/reload를 식별할 수 없다. A도 episode identity를 새로 보장하지 않으며 기존run-local sensor generation/provenance 관리가 전제다. Frame역전은 기존future-frame 검사가 거부한다.

## Offline 검증과 실행 준비

신규5개 포함 관련19/19, M3 regression674/674 PASS(exit0). 0.20/정확0.25/actual tuple 경계는fresh, 0.250001/6-tick0.30은invalid다. Invalid stamp/future/역전/NaN을 거부한다. 실제5-tick tuple을SensorFollowControl에 넣으면FOLLOW, 다음6-tick은INVALID→safe brake다. 이것은 단위검증이며 원run 재판정이 아니다. Windows전체/WSL전체 suite는 이번에 재실행하지 않았다.

**D2 직접 실패 트리거 = inclusive freshness boundary implementation bug. 경계에 도달한 배경 = 실측delivery/ingress 지연 + 다음 결과가 제어에 아직 미반영.** Freshness bound전체가 충분한지는1run으로 일반화하지 않는다. 경계 보정 후corrected D2 actual1회로 진행할 준비는 가능하지만 별도 승인이 필요하며, 진짜 지연이면 기존처럼ABORT한다. 성공 보장이나 원FAIL의PASS 전환은 하지 않는다.

근거: 원run의 `run/evaluation.jsonl`, `front/packets.jsonl`, `front/callbacks.jsonl`, `scheduler-events.json`, `detections.jsonl`, `sensor-lead-observations.jsonl`. 파생timeline.csv/json, assessment.json, tests.log, regression.log는 `results/m3/m3d2-freshness-20260923/`에 저장했다. 최소변경은 `src/autonomy/m3_follow.py`, `tests/test_m3_follow_freshness.py`와 본기록/상태문서다. Staged0/미commit, 원FAIL은 수정하지 않았다.

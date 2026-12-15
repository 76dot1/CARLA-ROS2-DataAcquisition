# B4G corrected sensor-only LeadVehicleObservation Shadow — 2026-09-23

**M3-B4G CORRECTED SENSOR-ONLY LEAD OBSERVATION SHADOW PASS.**

## 범위 / 원본 / checkpoint

Original m3b4g-20260923-sensor-only-lead-01 FAIL은 그대로 보존. Duplicate suppression 및 point-level lane filtering은 insufficient로 runtime 미적용. Original63파일 hash 불변. M2 COMPLETE/B4F PASS 유지.

기존 B4G 코드/테스트/분석/보고서 및 STATUS/NEXT의 관련 부분18개를 로컬 checkpoint `006879451da60df4263f9f3a7e32c1465d3df7ce`로 보존했다. B3B5/unrelated/autosave/raw 제외. Push는 자동 승인 검토가 명시적인 원격 대상/payload 승인이 부족하다고 차단하여 미실행. 이번 runtime 수정과 corrected 결과는 미commit.

## Runtime 수정 / 검증

`select_lead`에 minimum_support 인자(기존 baseline/replay 기본1)를 추가하고 실제 sensor-only adapter만6을 명시 전달. Numeric validity 검사는 그대로 수행한 뒤 support<6 후보 제외, support reject 진단을 저장한다. 이후 기존 route relevance/nearest positive P10/eligible velocity median/confidence0.10/tie 규칙 그대로. 정책 JSON에 temporary6 / production NOT_VERIFIED 기록. No NMS/lane filter/coherence/bbox/temporal rule.

5/6/7 경계, 가까운5점 후보 대신 먼6점 후보 선택, sensor failure와valid absence 의미를 검증했다. 관련 M3 unittest 651/651 PASS(exit0); 기존 baseline 회귀 포함. 전체Windows/WSL suite는 이번 재실행하지 않음. 실행 중 source hash 불변.

## Actual 단1회

Run `m3b4g-20260923-sensor-only-lead-02`. Town02, same-lane MKZ2020 ego20/lead15km/h, initial gap 약30m, ClearNoon/N0/seed2042, FrontRGB/Radar 기존설정, rawconfidence0.05/association0.10, P10/median/support6. Observation8.000000119s.

Process/port0→canonical fresh PID24932→fresh snapshot→explicit Town02 load1회→독립Town02 async/null/rendered/actor0→preflight→prepare sync0.05→화면 mount 확인→run→close→독립post(14:29:54KST)async/null/rendered/actor0→WM_CLOSE 정상종료14:30:59KST exit0→process/port0. 자동repair/retry0.

## 결과

- Processed Camera/Radar/GT79/79/79; validlead79/absence0/invalid0.
- Support gate rejects355 candidate-frame instances in73frames: support1=162,2=84,3=42,4=29,5=38. 기존 no-point 후보제외는 이 gate reject와 구분한다.
- Selected support min6/mean10.974684/P9518/max20.
- GT overlap79/79; IoU≥0.3/0.5/0.7=76/60/39. MinIoU0.109739이므로모든bbox가고품질이라고주장하지않음.
- Gap bias0.024062/MAE0.027588/RMSE0.036261/P950.071404/max0.139268m.
- Relative-speed bias0.014157/MAE0.033143/RMSE0.052902/P950.104490/max0.207109m/s.
- Max adjacent gap change0.530523m. Frame-local candidate index changes72는object hopping72회가아님. 전frame gap max0.139268m와overlap79/79에서이전3.83m false-near현상재발없음. Tracking identity 자체검증은아님.
- B4F GT-best reference gap MAE0.027558/RMSE0.033897/max0.114139m와근접. Production accuracy threshold 새로추가하지않음.
- INITIALIZING1/READY191, collision/INVALID/GTfallback/stalereuse0.
- Sensorstop1.000000015s / GTstop1.050000016s; finalGTspeed0.000336836m/s.
- Runtime infrastructure20/20 PASS, drain/cleanup/settings-weather-spectator restoration PASS.
- RGB/Radar222/222, stored raw22, live final=ledger=inventory=actual81,100,800bytes; hash/budget/final-frame/no-stray PASS. Result JSON 정상 저장.

## 해석 / 다음 하나

Temporary Shadow minimum Radar support=6 actual 단1회 검증. Production support/gap/relative-speed/lead selector NOT_VERIFIED. FOLLOW actual NOT_RUN. Sensor-only observation을 입력으로 하는 최소 FOLLOW 연결을 다음 작업으로 진행할 근거는 확보했으나, 기존 Shadow max_age3.2s를 제어 freshness 기준으로 그대로 쓰면 안 된다. Control용 stale/loss safe policy와기존Behavior 연결은다음작업에서확인하고이번에구현/주행하지않음.

다음 행동 하나: 사용자 검토 후 sensor-only LeadVehicleObservation의 최소 FOLLOW 연결 및 안전 경계를 구현·검증한다.

근거: results/m3/m3b4g-corrected-preparation/final-assessment.json, corrected-manifest.json, tests.log 및 run sensor-lead-observations/evaluation/summary, result, independent-post; server-observation.json. 원본 FAIL은 overwrite하지 않았다.


후속 기록: 0068794는 사용자 명시 승인 후 정상 push 완료. 아래 M3-D 착수 전 corrected B4G 코드/경량 결과를 별도 checkpoint로 보존한다. 기존 FAIL과 production NOT_VERIFIED 유지.

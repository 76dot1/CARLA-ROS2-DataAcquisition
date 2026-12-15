# M3-B4F — actual gap + relative-speed Shadow validation

**M3-B4F ACTUAL GAP + RELATIVE-SPEED SHADOW PASS**

Actual run은 정확히 **1회**. Run ID: `m3b4f-20260923-single-lead-gap-velocity-01`.
Runtime `RUNTIME_PASS_PENDING_SERVER_EXIT` / 19개 검사 PASS / runner exit0를 원본 그대로 보존하고, 별도 final assessment에 server exit0와 독립 검산을 합쳐 최종 PASS로 기록한다. 정확도 합격 임계값을 사후 추가하지 않았다. M2 COMPLETE 유지, M3 전체 완료 아님.

## Checkpoint와 최소 연결

B4E checkpoint: **`2a58354014f1986091c41574b6ad7533d97af8c1`** — `Validate temporary Radar relative-speed estimator`. 7개 코드/테스트/Markdown만 commit/push, local main=remote main 및 staged0 확인 후 진행했다. 기존 B3B5/autosave/raw/unrelated는 제외했다.

이번 B4F 변경은 다음뿐이다.

- `src/autonomy/adapters/m3_detector_adapter.py`: 기존 gap Shadow GT에 same-frame ego/lead world velocity vector와 unit forward 및 exact dot-product reference 추가. 기존 detector/association final drain 후 frame별 결합값과 summary 저장.
- `src/autonomy/m3_gap_velocity_shadow.py`: 승인된 P10 gap + eligible radial median을 sensor-only 함수로 계산. 별도 평가 함수에서 GT-best-IoU bbox 선택과 exact reference 비교. production lead selection이나 Controller 입력이 아니다.
- `scripts/run_m3_detector_shadow.py`: estimator/reference 의미 기록 및 same-frame comparison 완료 검사 추가.
- `tests/test_m3_gap_velocity_shadow.py`: 핵심 9개 검사 추가.

Localization / Controller / Route / gain / 센서 설정 / detector threshold / association / 기존 gap 계산 변경 없음. 기존 6m/s 상한을 되살리거나 다른 상한을 추가하지 않았다. 새로운 FOLLOW/Behavior/TTC 없음.

## 실행 조건과 사전 기준

Town02, ego/lead `vehicle.lincoln.mkz_2020`, 동일 lane, initial gap **29.997273m**, ego20km/h / lead15km/h, ClearNoon, N0/seed2042, offset0, synchronous20Hz, Camera20Hz/every-frame, detector nominal10Hz, raw confidence0.05 / association0.10. RF-DETR Nano 기존 weight/environment 고정.

8초 관측, P10 longitudinal clearance와 eligible raw radial median 고정. 명령속도 기준 최소 예상 잔여 gap **18.388889m**, 기존 gap<=12m supervisor보다 커 preflight PASS. 명령속도 계산이 물리 안전 보장이라는 주장은 하지 않으며 실제 기존 lane/collision/sensor/gap 감독을 유지했다.

사전 PASS: 8초 완료, same-frame Camera/Radar/GT, 두 추정값 유효, exact longitudinal GT 비교 가능, collision/INVALID/GTfallback0, 정상 stop/drain/cleanup/restoration/actor0/server exit0. Accuracy threshold 없음. `results/m3/m3b4f-20260923/plan.json`에 actual 이전 저장했다.

## 검증과 세션 시각 (KST)

- 신규9 포함 관련 **252/252 PASS**, Windows 전체 **996/996 PASS**, WSL 전체 **996/996 PASS**, 모두 exit0.
- 첫 WSL 요청은 `E_ACCESSDENIED`로 테스트 시작 전 차단됐다. 권한 확보 후 같은 회귀 exit0. 테스트 FAIL이 아니며 두 로그 보존.
- 13:11:34 process/port0, C 약72.78GB / D 약131.79GB 여유 확인.
- 13:11:54.851 전용 CARLA PID **24712** 기존 launcher로 1회 시작. RPC2000~2002 모두 같은 PID 소유.
- 13:13:04.815 fresh independent snapshot: Town10HD_Opt / async / null / rendered / actor0. Launcher 지도 인수를 실제 지도 증거로 사용하지 않았다.
- 기존 explicit Town02 load **1회** 후 13:13:07.556 독립 Town02 / async / null / rendered / actor0 확인. 그 뒤 기존 preflight와 adapter prepare만 실행.
- Current mount-preview를 직접 확인: 도로/앞차 시야 확보, ego hood/roof 가림 없음. 설정 보정 없이 기존 visual gate 통과.
- Observation frame13116→13276, simulation time5.834754225→13.834754344: **8.000000119s**.
- 13:13:45.686 independent post: Town02 / async / fixed_delta=null / rendered / vehicle0/walker0/sensor0. Settings/weather/spectator 복원 모두 PASS.
- 종료 신원 검사 첫 시도는 PowerShell timestamp 자동 변환의 소수초 손실로 멈췄다. 이때 종료 메시지 미전송. 원본 timestamp 문자열로 exact ticks 재확인 후 13:15:11.330 해당 PID UnrealWindow에 정상 WM_CLOSE, 13:15:12.778 **server exit0**. 강제종료/재시작 없음.
- 13:15:38.716 잔존 process/port0. 서버 종료 후 CARLA API 재접속 없음.

## Same-frame 비교 결과

Processed Camera **79** / matching Radar **79** / exact GT **79**. Raw RGB/Radar 222/222 packet 및 pair222. Frame별 confidence, ambiguity, support, Camera/Radar frame, GT vectors/axis, 두 추정값·오차를 같은 JSONL row에 기록했다.

GT reference: **`dot(lead_velocity - ego_velocity, ego_forward_unit)`**. 세계 좌표와 same ActorSnapshot frame을 사용한다. Scalar speed magnitude difference는 별도 보조 필드다. GT는 sensor-only representatives 함수나 기존 차량 제어에 전달하지 않았다. Bbox 선택만 evaluation oracle이며 production lead selection으로 표현하지 않는다.

| 항목 | 값 |
|---|---:|
| 관측 시작→끝 GT gap | 29.997273→26.182461m |
| 전체 8초 GT gap min/max | 26.182461 / 33.373403m |
| Processed79 GT gap min/max | 26.295887 / 33.368908m |
| Processed79 exact GT relative-speed min/max | −1.941966 / +4.167366m/s |
| 실제 ego GT speed min/max (8초) | 0 / 6.109467m/s |
| 실제 lead GT speed min/max (8초) | 0 / 4.167503m/s |

| Estimator | Valid | Bias | MAE | RMSE | P95 abs error | Max abs error |
|---|---:|---:|---:|---:|---:|---:|
| P10 longitudinal gap (m) | 79/79 | +0.027558 | 0.027558 | 0.033897 | 0.064769 | 0.114139 |
| Median raw relative radial speed (m/s), exact longitudinal GT 비교 | 79/79 | +0.014176 | 0.033151 | 0.052912 | 0.104473 | 0.207109 |

Relative-speed 부호 **79/79 (100%) 일치**. 부호 반전·cosine 보정 없음.
최대 인접-frame 변화 **1.347907m/s** (frame13118→13120); 같은 구간 exact GT 변화 **1.347824m/s**. 초기 실제 속도 변화와 함께 발생한 것이며 이를 고립된 추정 불안정으로 해석하지 않는다.

- Supporting Radar points **1,028점**, frame별 min/mean/max **6 / 13.012658 / 22**.
- Ambiguity가 있는 frame **79/79**. 겹치는 bbox라는 이유만으로 point를 버리지 않았다.
- 분석한 8초 processed window에서 velocity-ineligible excluded point **0**. 전체222 Radar packet 중 첫1개는 `STARTUP_NO_PREDECESSOR`, 나머지221 eligible. 최초 packet은 processed window 이전이며 median에 포함되지 않는다. Geometry/gap과 velocity eligibility는 별개로 유지했다.
- 실제 Radar local X+mount−ego front 및 P10을 독립 재계산하고, raw median과 저장 GT vectors의 dot-product를 각각 비교하여 **79/79 검산 PASS**. float 재계산 허용오차 abs1e-9 / rel1e-12, frame/ID는 exact. 원본 값을 수정하지 않았다.

## Safety / evidence / lifecycle

- INITIALIZING1 / READY191 / INVALID0, GT fallback0 / stale reuse0 / collision0.
- 의도한 8초 window 종료 후 Sensor stop **1.000000015s**, GT stop **1.050000016s**, final GT speed **0.000336836m/s**. Route endpoint completion 시험이 아니다.
- Sensor/consumer/detector drain PASS. 콘솔의 이미 unsubscribe된 stream 경고는 보존했다. 최종 worker/drain/cleanup error 없으며 owned8개 destroy와 current/independent enumeration absence 모두 PASS.
- Live final raw image bytes = ledger = inventory = actual **81,100,800 bytes**, **22 files**. Hash/count/final-frame-boundary/budget PASS. Detector overlay PNG5장 보존.
- 전체 run evidence **59 files / 100,575,662 bytes**, 200MiB 이내. Result 및 comparison JSON 정상 parse.
- 별도 final assessment: `results/m3/m3b4f-20260923/final-assessment.json`.
- 원 run: `results/m3/m3b4f-20260923-single-lead-gap-velocity-01/`.
- 결합 row: `gap-relative-speed.jsonl`, 지표: `gap-relative-speed-summary.json`, 정확한 GT: `gt-projection.json`.
- 대표 실제 이미지: [frame13198](../results/m3/m3b4f-20260923-single-lead-gap-velocity-01/overlays/00013198.png). Cyan GT / yellow detector이며 인식 정확도 완전 검증을 의미하지 않는다.
- 신규59개 manifest와 기존 B4D original FAIL55 / corrected PASS57 hash 보존. 실행 전후 source136개 hash 동일, unrelated 보존. 첫 B4D FAIL과 corrected PASS 판정 변경 없음.

## 다음 연결 가능 범위

**LeadVehicleObservation의 Shadow 연결로 바로 진행할 데이터 근거는 확보됐다.** Gap+relative-speed와 source frame/confidence/ambiguity/validity를 묶되 현재 GT-best bbox 선택은 평가 전용으로 남겨야 한다. Production에서는 sensor-only in-path lead 선택과 freshness/invalid 처리가 필요하다.

**FOLLOW 구현 준비 단계로 진행할 수 있지만, 실제 FOLLOW 제어를 지금 바로 실행할 상태는 아니다.** 이번에는 앞차를 보고 감속하는 제어를 하지 않았다. 기존 EgoState Controller는 고정20km/h를 추종했고 앞차는15km/h 환경 actor였다. 다음 한 작업은 **GT를 판단 입력에서 제외한 LeadVehicleObservation 최소 연결**이며 새 Shadow 반복·FOLLOW 실행은 이번 범위에 포함하지 않았다.

Temporary gap=P10 / temporary relative-speed=median 유지. Production gap 및 relative-speed는 **NOT_VERIFIED**. 한 scenario/한 run의 actual 비교 성공을 일반 교통·횡방향 운동·다중차량·모든거리 성능으로 확대하지 않는다. Notion0, B4F 변경/결과는 미commit·미push, staged0.

# 다음 행동 — D2 최소 handoff 수정의 실제 재검증 승인 검토

저장 로그에 근거한 tick 전 완료 결과 소비 수정과 오프라인 결과를 검토하고 동일 D2 actual1회 승인 여부를 결정한다. 성공 보장 없음, freshness0.25s 유지. 자동 재주행·scheduler 변경·새 기능 없음.

---
아래는 이전 기록이다.

# 다음 행동 — D2 실제 관측 전달 지연 원인 검토

저장된 corrected D2 frame1630 RGB 전달 지연과 control-side assembly/소비 및 catch-up 진행 경로를 진단한다. Inclusive0.25s 유지,추가완화·튜닝·actual retry·새기능은 자동 시작하지 않는다. 정상stopped-lead response는NOT_VERIFIED다.

---
아래는 이전 기록이다.

# 다음 행동 — corrected D2 actual1회 승인 검토

Freshness 경계 최소수정 결과를 검토한 뒤 동일시나리오 corrected D2 actual1회 진행 여부를 결정한다. 원FAIL유지,성공보장없음,실제지연은안전ABORT. 추가offline설계·튜닝·재주행을자동시작하지않는다.

---
아래는 이전 기록이다.

# 다음 행동 — D2 freshness 경계와 관측 전달 지연 진단

저장된 D2 frame3226–3231의 callback/publication/control consumption 시점과0.25초 freshness 경계를 읽기 전용으로 진단한다. 새기능·threshold완화·gain튜닝·actual retry는 자동 진행하지 않는다. D2는FAIL/ABORTED로보존하며 기존sustained FOLLOW PASS를유지한다.

---
아래는 이전 기록이다.

# 다음 행동 — 센서 기반 앞차 정지 대응 범위 검토

지속FOLLOW actual1회(연속5.40초) 결과 검토 후 **앞차 정지에 대한 sensor-based 감속·정지 검증의 최소 범위**를 결정한다. 이번 시나리오 종료 정지는 lead-stop Behavior 검증이 아니다. 추가 구현/실행은 아직 하지 않는다. 여러seed/반복 재현성은 M5로 미루며 gain튜닝·추가FOLLOW run을 자동 진행하지 않는다.

---
아래는 이전 기록이다.

# 다음 행동 — FOLLOW 지속·반복검증 범위 결정

기존 gain을 유지한 FOLLOW 지속·반복검증의 최소 범위를 결정한다. 이번 first integration은 PASS지만 FOLLOW37주기뿐이며 자동 추가실행·튜닝하지 않는다.

---
아래는 이전기록이다.

# 다음 행동 — 최소 FOLLOW 연결과 안전 경계

사용자 검토 후 sensor-only LeadVehicleObservation을 기존 FOLLOW에 최소 연결하고 control freshness/loss 안전 경계를 검증한다. 이번 실제 FOLLOW는 NOT_RUN.

---
아래는 이전 기록이다.

# 다음 행동 — 최소support6 corrected B4G 1회 검증

**승인 후 최소Radar support≥6만runtime에연결하고 corrected actual B4G sensor-only lead Shadow를정확히1회검증한다.** Runtime최소연결·회귀·preflight는아직미수행이며이번에는저장79frameoffline비교만했다. 추가coherence/중복제거/lanefilter/FOLLOW를함께넣지않는다. [근거](docs/M3_B4G_MIN_SUPPORT_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — 최소 Radar support/coherence gate 검토

**저장된 B4G evidence에서 minimum Radar support/coherence gate 하나를 검토한다.** Nearhit도기존lane corridor안이므로lane폭축소나추가조건을넣지않았다. 이번gate는아직구현하지않았으며correctedactual/FOLLOW는보류한다. [근거](docs/M3_B4G_POINT_LANE_REPLAY_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — 혼합 Radar 지지 후보 구분 기준 검토

**저장된 frame7289에서 낮은-IoU 후보에 혼입된 Radar 지지를 sensor-only로 구분할 최소 선택 기준 하나를 검토한다.** Duplicate suppression만으로큰gap이상치가해소되지않아corrected actual/FOLLOW는보류한다. [근거](docs/M3_B4G_DUPLICATE_REPLAY_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — sensor-only lead 선택 이상치 검토

**저장된 B4G frame7289의 혼합 Radar 지지를 허용한 후보 선택·route relevance의 최소 보완안을 검토한다.** Actual1회 결과를 보존했으며 자동 수정·재주행은 하지 않는다. FOLLOW closed-loop 진입은 보류한다. [원인과 근거](docs/M3_B4G_SENSOR_ONLY_LEAD_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — LeadVehicleObservation 최소 연결

**GT를 판단 입력에서 제외하고 P10 gap + median relative speed를 LeadVehicleObservation에 최소 연결한다.** 이번 actual79frame 비교는 PASS이나 GT-best bbox는 평가 전용이다. Sensor-only in-path 선택과 source/frame/validity/freshness 경계를 유지한다. 이번 작업에서 FOLLOW 구현·실제 제어·추가run은 하지 않았다. [근거](docs/M3_B4F_ACTUAL_GAP_RELATIVE_SPEED_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — actual relative-speed Shadow 1회 검토

**승인 후 gap=P10 / relative-speed=median으로 actual single-lead relative-speed Shadow 1회를 수행한다.** 같은 frame ego/lead GT velocity 벡터와 ego axis를 평가 전용으로 기록해 순간 종방향 상대속도와 직접 비교한다. 추가 offline milestone·FOLLOW는 시작하지 않는다. [임시 선택과 한계](docs/M3_B4E_RELATIVE_SPEED_2026-09-23.md).

---
아래는 완료된 이전 다음 행동이다.

# 다음 행동 — 저장된 Radar radial velocity의 relative-speed 해석 검토

**P10을임시Shadow후보로두고동일frame Radar radial velocity와GT속도로부호·투영관계를검토한다.** B4Dcorrected8s/79framePASS,minimum이상치보존,P10은production검증아님. 이번에는상대속도변환/FOLLOW/추가actual에착수하지않았다. [근거](docs/M3_B4D_CORRECTED_GAP_2026-09-23.md).

---
아래는완료된이전다음행동이다.

# 다음 행동 — B4D safety supervisor 조건 검토

**추가한6m/s상한이기존정상속도과도응답을차단한harness조건을검토한다.** Actual1회FAIL/45frame부분GT분석보존, 자동수정·재실행·relative-speed/FOLLOW확장없음. [직접원인과근거](docs/M3_B4D_ACTUAL_GAP_2026-09-23.md).

---
아래는이전다음행동기록이다.

# 다음 행동 — same-frame GT gap 기록을 포함한 actual gap Shadow 계획 검토

**평가 전용 same-frame GT bumper gap 기록을 최소 추가하는 actual single-lead gap Shadow 계획을 검토한다.** B4C는79frame의 sensor clearance를 계산했으나 GT0/79여서 temporary estimator를 선정하지 않았다. 추가 historical 복원/복잡한 offline milestone 없이 다음 승인 범위에서 GT와 네 후보 비교를 함께 확보하는 안이다. 이번 작업에서 adapter 수정·actual 실행은 하지 않았다. [근거](docs/M3_B4C_GAP_CALIBRATION_2026-09-23.md).

---
아래는 완료된 이전 다음 행동 기록이다.

# 다음 행동 — 저장된 association point의 최소 gap 추정 방식 검토

**B4B 저장 point를 사용해 lead 거리 대표값 선택과 혼입 처리의 최소 방식을 검토한다.** Actual association은79frame 반복관측PASS지만 lead-matched bbox 내부824점 중822ambiguous이며 depth최대59.8m다. 그대로production gap/FOLLOW에입력하지않는다. 추가CARLA/새confidence/calibration/Behavior를자동진행하지않는다. [결과](docs/M3_B4B_ACTUAL_ASSOCIATION_2026-09-23.md).


---
아래는 B4B 이전 기록이다.

# 다음 행동 — actual single-lead Radar-camera Shadow 1회

**최소 association 결과를 검토한 뒤, 기존 fresh-session single-lead 조건에서 `--association`을 켜 actual Radar-camera Shadow 1회를 수행한다.** 이번 actual은 NOT_RUN이며 자동 실행하지 않는다. 원 Camera frame 대응 Radar point가 실제 vehicle bbox 안에 투영되는지와 UNIQUE/AMBIGUOUS/누락 수를 확인한다. 임시0.10은 association 입력에만 적용하고 raw0.05·제어·센서 조건은 유지한다. 신규36/M3관련552/Windows·WSL각950 PASS. [구현과 근거](docs/M3_B4A_MINIMAL_ASSOCIATION_2026-09-23.md).


---
아래는 B4A 이전 기록이다.

# 다음 행동 — M3-B3B5 offline confidence calibration

**B3B4 immutable 79frame/4795candidate로 IoU0.3/0.5/0.7별 confidence sweep와 frame-level lead retention을 분석한다.** Temporary Shadow threshold 제안 또는 INSUFFICIENT_EVIDENCE로 구분하며 production threshold는 확정하지 않는다. CARLA/API/새 inference/association/Behavior/Notion은 하지 않는다.

---
아래는 완료된 다음 행동 기록이다.

# 다음 행동 — B3B4 corrected re-audit 검토

**corrected re-audit를 검토하고 B3B4 checkpoint 보존 범위를 결정한다.** Original FAIL 보존 / corrected infrastructure PASS / 새 cleanup actual NOT_RUN을 구분한다. 재주행·추가모델·FP calibration·Radar association·FOLLOW·commit/push·Notion은 자동 진행하지 않는다. [재감사 결과](docs/M3_B3B4_CLEANUP_REAUDIT_2026-09-23.md).

---
아래는 이전 다음 행동 기록으로 보존한다.

# 다음 행동 — B3B4 lead cleanup 판정 의미 검토

**B3B4 원본FAIL과 independent actor0 증거를 검토하고, cached actor-description 조회 대신 생존 상태를 확인하는 cleanup 판정의 최소 offline 보완 범위를 결정한다.** 실제Shadow1회/positive79frame을 확보했으나 전체FAIL은 유지한다. 자동수정·재주행·confidence calibration·Radar association·FOLLOW·추가설치·commit/push·Notion은 진행하지 않는다. [결과와 근거](docs/M3_B3B4_SINGLE_LEAD_SHADOW_2026-09-23.md).

---
아래는 완료/차단 이전의 다음 행동 기록이다.

# 다음 행동 — unified single-lead Shadow runner offline 연결

**B3B3 추천 계약을 검토한 뒤 unified environment preflight + single-lead Shadow runner의 최소 offline 연결을 구현한다.** Perception venv에 carla0.9.16 추가는 설치 계획만 작성했으므로 별도 승인 전 설치하지 않는다. A안/lead exact-ID allowlist/static RGB warm-up/동일frame GT평가/결과writer와8초 관측범위를 먼저 고정한다. Actual single-lead Shadow는 계속NOT_RUN이며 offline 회귀 및 별도 actual 승인 전 CARLA를 실행하지 않는다. [연결 설계와 필수 선행사항](docs/M3_B3B3_SINGLE_LEAD_SHADOW_RUNNER_PREFLIGHT_2026-09-23.md).

---
아래는 B3B3 설계 전의 다음 행동 기록이다.

# 다음 행동 — single-lead detector Shadow actual runner 연결 설계

**A안 기반 single-lead detector Shadow actual runner의 최소 연결·실행 전 계약을 설계하고 승인받는다.** 격리 perception venv의 runner+단일 worker를 우선 추천하며 accepted RGB handoff, warm-up 입력/횟수, drain timeout, bounded retention/persistence, simulation clock publication 및 CARLA 의존성을 먼저 확정한다. 실제 환경 연결·설치·주행은 아직 시작하지 않는다.

B3B2 신규41/관련446/Windows·WSL전체각811 PASS. Actual single-lead vehicle detection Shadow=NOT_RUN. B1의 paired Radar payload는 즉시 제거되므로 향후 association에는 원 Camera frame F에 대응하는 bounded history가 필요하다. 최신 Radar 대체·association/gap/speed/Behavior 구현은 포함하지 않는다. [오프라인 결과와 미결정 사항](docs/M3_B3B2_DETECTOR_SCHEDULER_OFFLINE_2026-09-23.md).

---
아래는 B3B2 구현 전의 다음 행동 기록이다.

# 다음 행동 — single-lead Shadow의 detector 처리 정책 검토

**single-lead Shadow에 사용할 detector 처리 주기와 최신 frame 처리 정책을 승인한다.** 추천 검토안은 warm-up 완료 후 detector10Hz + latest-frame(최신1장만 대기)이며 아직 구현하지 않았다. 단독 stored-image 평균24.200ms/P95 50.042ms/max58.044ms 결과이므로 CARLA 동시20Hz를 보장하지 않는다.

RF-DETR Nano offline benchmark PASS, CUDA/B3A변환22/22·신규22/관련424/Win·WSL770 PASS. Primary candidate는 유지하되 production 확정 아님. collection confidence0.05와 production NOT_DEFINED를 구분하며 positive/negative Shadow calibration이 필요하다. CARLA vehicle detection accuracy NOT_VERIFIED. 이번 이후 설치/actual scene/association/Behavior/스케줄러로 자동 진행하지 않는다. [측정과 위험](docs/M3_B3B1_RFDETR_NANO_BENCHMARK_2026-09-22.md).

---
아래는 B3B1 실행 전의 다음 행동 기록이다.

# 다음 행동 — RF-DETR Nano 설치 범위 검토 및 승인

**Primary RF-DETR Nano와 WSL2 Python3.10 별도 inference 환경의 설치 범위를 검토한다.** 정확한 weights/license/의존성·CUDA 조합·용량·자동다운로드 경계를 확인한 뒤 승인된 설치와 offline smoke로 넘어간다. Fallback은 weights 이용조건 확인을 전제로 한 torchvision SSDLite320이다. [B3B0 비교와 측정 계획](docs/M3_B3B0_DETECTOR_SELECTION_2026-09-22.md).

이번에는 공식 자료 조사·설계만 했다. 설치/weights 다운로드/inference/CARLA/새 테스트0. Actual vehicle detector inference=NOT_IMPLEMENTED/NOT_RUN. Camera20Hz와 detector rate, production confidence/latency 기준은 별도 benchmark 후 결정한다. association/Behavior 자동 진행 없음.

---
아래는 B3B0 후보 선택 전의 다음 행동 기록이다.

# 다음 행동 — 실제 차량 detector 후보 선택을 위한 요구사항 확정

**Lightweight pretrained 차량 detector 후보를 비교하고 하나를 선택하기 위한 요구사항을 확정한다.** 대상 class, 라이선스/의존성, CPU/GPU·허용 지연, 입력크기/원영상 좌표 역변환, 실패/timeout 정책과 평가자료 범위를 먼저 정한다. 이번에는 모델을 선택·설치·다운로드·추론하지 않았다. 실제 confidence threshold는 모델+CARLA lead Shadow 평가 후 정하며 unittest0.5를 production 기준으로 쓰지 않는다.

B3A 신규55/관련369/Windows·WSL전체각748 PASS. Actual vehicle detector inference=NOT_IMPLEMENTED/NOT_RUN이며 Radar association/gap/speed/Behavior/live 연결은 자동 진행하지 않는다. [오프라인 결과와 미결정 사항](docs/M3_B3A_VEHICLE_DETECTION_INTERFACE_OFFLINE_2026-09-22.md).

---
아래는 B3A 착수 전의 다음 행동 기록이다.

# 다음 행동 — 저장된 Front RGB 기반 차량 후보 검출 Shadow 인터페이스

**다음 Perception 단계의 첫 구현 작업은 저장된 Front RGB를 입력으로 하는 최소 차량 후보 검출 Shadow 인터페이스의 오프라인 구현이다.** 착수 시 모델/알고리즘·설치 범위를 먼저 확정한다. 이번 B2D에서는 시작하지 않았으며 Radar association/gap/longitudinal conversion/Behavior를 자동 포함하지 않는다.

B2D 신규39/관련330/Windows·WSL전체각693 PASS. 저장된 실제457 Radar packet으로 startup 전환 정책을 검증했으므로 이를 다시 보기 위한 actual bring-up 반복은 제안하지 않는다. Actual Radar longitudinal relative-speed accuracy=NOT_VERIFIED, live startup boundary 통합=NOT_RUN. [결과와 남은 경계](docs/M3_B2D_RADAR_STARTUP_VALIDITY_2026-09-22.md).

---
아래는 B2D 착수 전의 다음 행동 기록이다.

# 다음 행동 — Radar startup velocity validity 계약 설계

**Radar raw 보존과 velocity-derived observation의 startup validity를 분리하는 오프라인 계약을 설계·검토한다.** B2C에서 첫 packet만 큰 속도인 사실은 확인했지만 위치 초기화 원인은 미확정이다. C안(velocity만 startup-invalid)이 추천 후보이며 N값/해제조건은 아직 정하지 않았다. 추가actual run·필터·detector/association 구현은 시작하지 않는다. [분석 및 후속 정책 비교](docs/M3_B2C_RADAR_VELOCITY_REVIEW_2026-09-22.md).

---
아래는 B2C 분석 전의 다음 행동 기록이다.

# 다음 행동 — 실제 raw Radar velocity 의미 검토

**저장된 첫 packet velocity 과도값과 이후 radial velocity의 부호·좌표 의미를 오프라인으로 검토한다.** actual raw Shadow bring-up은1회PASS했지만 첫 frame의 큰 finite velocity를 포함하여 raw를 longitudinal speed나 Behavior 입력으로 해석하는 단계는 미검증이다. 추가run/필터/association/detector 구현으로 자동 진행하지 않는다. [실제 결과와 남은 경계](docs/M3_B2B_GEOMETRY_BRINGUP_2026-09-22.md).

---
아래는 actual bring-up 전의 다음 작업 기록이다.

# 다음 행동 — 새 Radar 계약 검토 및 actual bring-up1회 승인 여부 결정

**Radar geometry 계약 수정과 오프라인 결과를 검토하여 동일 B2B actual bring-up1회 승인 여부를 결정한다.** 신규23/관련307/Windows·WSL654 PASS지만 실제 Front 수집 완료는 NOT_VERIFIED다. 두 과거 BLOCKED는 유지하며 승인 전 추가 실행·detector/association/Behavior 진행 없음. [수정 계약과 근거](docs/M3_B2B_RADAR_DEPTH_CONTRACT_2026-09-22.md).

---
아래는 계약 수정 전의 다음 작업 기록이다.

# 다음 행동 — Radar depth/range validation contract 의미 검토

**CARLA Radar의 radial depth와 configured range 의미를 검토하여 validation contract의 최소 수정안을 결정한다.** 진단 재실행1회는 static frame14316 depth60.1226119995m > range60m에서 BLOCKED, 실제 제어0회다. raw tuple·PARTIAL을 확보했고 actor/world복원·server exit0을 확인했다. 아직 validator 수정이나 추가 재실행은 진행하지 않는다. [실제 진단 결과](docs/M3_B2B_DIAGNOSTIC_RERUN_2026-09-22.md).

---
아래는 진단 재실행 전의 다음 작업 기록이다.

# 다음 행동 — 동일 B2B 진단 재실행1회 승인 여부 결정

**오프라인 보완 결과를 검토한 뒤 동일 B2B empty-road 진단 재실행1회 승인 여부를 결정한다.** 신규33/Windows·WSL전체631 PASS이나 actual raw collection NOT_VERIFIED. 기존 검사·사양·queue·window 유지로 재차 BLOCKED될 가능성이 있으며, 재발 시 offending field/value를 보존할 준비만 검증했다. 사용자 승인 전 CARLA 실행·detector/association 진행 없음. [복구 보고](docs/M3_B2B_RECOVERY_2026-09-22.md).

---
아래는 B2B-R 오프라인 보완 전의 다음 작업 기록이다.

# 다음 행동 — B2B Radar 거부/종료 실패의 오프라인 보완 범위 검토

**거부된 Radar 값의 원인별 진단과 failed-ingress 종료/후처리 보존 경계를 오프라인으로 보완할 범위를 검토한다.** 첫 실제 시도는 static prepare에서 INVALID_RADAR_DETECTION으로 BLOCKED, 실제 제어0회다. 거부값 세부사항 미기록, collector finish 미완료, final=null 후처리 오류를 보존했다. 코드 수정·재시도·detector/association은 자동 진행하지 않는다. [B2B 결과](docs/M3_B2B_RAW_BRINGUP_2026-09-22.md).

---
아래는 B2B 실제 시도 전의 다음 작업 기록이다.

# 다음 행동 — 첫 actual empty-road Front 센서 수집 운영 계약 검토

**M3-B2A 오프라인 결과를 검토하고, 첫 empty-road Front RGB/Radar bring-up의 운영 계약과 adapter 연결 범위를 확정한다.** mount/spec, count/byte/history/timeout cap, 선택 저장 window·deadline, tick publication, 실제 stop/partial-start cleanup, raw writer·전체 예산 연결이 남았다. 신규66/관련255/Windows·WSL전체575 PASS이며 실제 수집 NOT_RUN, actual timing tolerance NOT_YET_DEFINED다. 실제 actor 생성·CARLA 실행은 아직 시작하지 않는다. [B2A 결과와 미결정 사항](docs/M3_B2A_SENSOR_INGRESS_DRAIN_OFFLINE_2026-09-22.md).

---
아래는 B2A 구현 전의 다음 작업 기록이다.

# 다음 행동 — M3-B2 callback/ingress/drain 오프라인 경계

**B2 연결 사전 계약을 검토한 뒤, callback bridge + bounded ingress + shutdown/drain coordinator의 순수 Python 오프라인 기반을 구현·검증한다.** B1 두 checkpoint는 push 완료. 실제 Front RGB/Radar 수집 NOT_RUN, actual timing tolerance NOT_YET_DEFINED다. 실제 센서 생성·runner 실행은 아직 시작하지 않는다. [B2 설계·남은 운영 결정](docs/M3_B2_ACTUAL_SENSOR_CONNECTION_PREFLIGHT_2026-09-22.md).

---
아래는 B2 사전 계약 검토 전의 다음 작업 기록이다.

# 다음 행동 — M3-B2 실제 Front 센서 연결 사전 계약 검토

**M3-B1 오프라인 결과를 검토한 뒤, M3-B2 Front RGB/Radar actual attachment의 장착·수집/저장 window·callback/drain 종료 순서를 확정한다.** 신규61/관련255/Windows·WSL전체509 PASS이며 실제 센서 수집/인지 NOT_RUN, 실제 timing tolerance NOT_YET_DEFINED다. B0와 B1 결과는 사용자 승인되었으며 B1 코드·문서 checkpoint를 분리 보존한다. [B1 결과 및 남은 결정](docs/M3_B1_SHADOW_COLLECTOR_OFFLINE_2026-09-22.md). 아직 actor 생성이나 실제 CARLA 실행을 시작하지 않는다.

---
아래는 B1 구현 전의 다음 작업 기록이다.

# 다음 행동 — M3-B 전방 Shadow raw collector 오프라인 기반

**M3-B0 추천 설계를 검토한 뒤, Front RGB/Radar raw packet·정적 장착 metadata·원 frame/timestamp를 보존하는 독립 Shadow collector의 오프라인 기반을 구현한다.** 아직 구현/actor 추가는 시작하지 않았다. 기존 M2 current-frame 수집기와 Camera history를 분리하고 bounded queue·capture window·원본/평가 경계를 먼저 다룬다. mount/spec은 조건부 추천, 실제 Camera/Radar tolerance는 NOT_YET_DEFINED다. [B0 설계와 미결정 항목](docs/M3_B0_FRONT_SENSOR_SHADOW_DESIGN_2026-09-22.md).

---
아래는 B0 설계 검토 전의 다음 작업 기록이다.

# 다음 행동 — M3-B 전방 Shadow 계약 검토

**M3-A 결과를 검토한 뒤, M3-B Front RGB + Front Radar Shadow의 입력·기록·평가 계약을 확정한다.** M3-A 신규50/관련187/Windows·WSL전체448 PASS이며 실제 RGB/Radar Perception은 NOT_RUN / NOT_IMPLEMENTED다. 센서 장착/coverage, 필수 source, association/geometry, callback 시간 처리와 Shadow 지표를 먼저 정한다. 실제 센서·CARLA·모델 설치는 아직 진행하지 않는다. [오프라인 결과와 미결정 항목](docs/M3_A_OFFLINE_2026-09-21.md).

---
아래는 M3-A 구현 전의 다음 작업 기록이다.

# 다음 행동 — M3-A 관측 계약의 오프라인 기반 (설계 변경 후, 구현 승인 전)

**다음 실제 구현 작업 하나: M3-A의 lane-relative Observation/WorldState 계약과 부재·실패·시간·출처·앞뒤 간격/속도 부호의 오프라인 테스트 기반을 구현한다.** 이번에는 [RGB + Multi-Radar / Route-driven lane-change 설계](docs/M3_SCOPE_MULTI_RADAR_2026-09-21.md)만 갱신했으며 실제 구현은 후속 승인 전이다. 센서 생성·모델 설치·CARLA·M3-B 이후 실행을 먼저 시작하지 않는다. M2 COMPLETE 및 Town04 mild curve 실제1회 PASS는 유지한다.

---
아래는 직전 설계 검토 시점의 기록이다.

# 다음 행동 — M3 최소 범위 설계 검토 (curve checkpoint 후)

**M3 신호·전방차량 Perception/Behavior 최소 범위 설계.** 이번 작업은 승인된 curve 코드/결과 checkpoint 보존까지만 수행했다. M2 COMPLETE 유지, Town04 완만한 곡선 실제1회 PASS. M3 구현·추가curve/N1/roundabout 실행은 시작하지 않는다. [checkpoint](docs/CURVE_CHECKPOINT_2026-09-21.md).

---
아래는 작성 당시의 다음 작업 기록이다.

# 다음 행동 — 별도 Curve Smoke 실제1회 PASS 검토 (2026-09-21)

**Town04 단일 곡선 PASS 결과와 canonical preflight 변경사항을 검토한다.** [결과](docs/CURVE_SMOKE_RETRY_2026-09-21.md). M2 COMPLETE 유지. 기존 Controller/Route tuning 없이 실제1회 PASS했으며 추가curve/N1/M3/commit/push는 자동 진행하지 않는다.

---
아래는 당시 다음 작업 기록으로 보존한다.

# 다음 행동 — 별도 Curve Smoke 준비 실패 검토 (2026-09-21)

**Town04 차로 중심선의 CARLA 왕복조회와 기존 0.15m 준비 검사 불일치 결과를 검토한다.** 자동 수정·재시도는 하지 않는다. M2 COMPLETE는 유지하며 Controller/Route tuning이 필요하다는 주행 증거는 없다. [결과](docs/CURVE_SMOKE_RESULT_2026-09-21.md).

---
아래 M3 계획은 유지하되 이번 별도 시험 결과 검토를 먼저 한다.

# 다음 작업 — M3 설계 검토 (2026-09-21)

**M3 신호·전방차량 Perception/Behavior 최소 범위 설계.**

M2는 사용자 승인으로 현재 정의 범위 COMPLETE다. 이번에는 기록·checkpoint만 마감하며 Camera/LiDAR 구현이나 CARLA 주행을 시작하지 않는다. 선택확장을 M2 필수시험으로 다시 늘리지 않는다. [M2 공식 요약](docs/M2_COMPLETE_2026-09-21.md).

---
아래는 당시 다음 작업 기록이며 소급 변경하지 않는다.

# 다음 행동 — M2 최종 완료 여부 검토 (2026-09-21)

**C6 결과를 검토하고 현재 정의 범위에서 M2 최종 완료 여부를 결정한다.**

[검증 보고](docs/M2_C6_SENSOR_LOSS_2026-09-21.md): 실제 GNSS packet loss→INVALID/ABORT 및 live final capture accounting PASS. runtime ABORTED와 시험 PASS를 구분한다. 전용 서버는 종료됐다. 추가 실험·M3·commit/push·Notion을 자동 진행하지 않는다. 별도 Ctrl+C는NOT_RUN/optional,N1편차optional,곡선범위밖이라는 최신 사용자 결정을 적용하며 아래 과거 제안은 보존한다.

---
아래는 당시 다음 작업 기록으로 보존한다.

# 다음 행동 — M2 완료 기준 검토 (2026-09-21)

**M2 완료 기준 검토 및 추가 검증 필요 여부 결정.**

C5 세 seed 3/3 PASS와 최초 audit FAIL 이력은 보존한다. 새 live final capture counter의 실제 CARLA 검증은 NOT_RUN이다. 센서 이상 시 안전 중단, Ctrl+C/lifecycle, 새 counter 검증의 필요 범위를 우선 검토하고 N1 편차·곡선을 임의로 필수화하지 않는다. 이는 검토 후보이며 실제 시험 승인이 아니다. [checkpoint 및 후보 분류](docs/M2_C5_CHECKPOINT_2026-09-21.md).

---
아래는 당시 다음 작업 기록으로 보존한다.

# 다음 행동 — C5 완료 기준점 범위 검토

**C5 final-capture 재감사와 세 seed 3/3 PASS 결과를 검토한 뒤, checkpoint에 포함할 코드·테스트·경량 증거 범위를 결정한다.**

원본 R3 runtime PASS / 최초 audit FAIL / corrected re-audit PASS를 함께 보존한다. 새 final counter는 offline 검증357/357까지이며 실제 CARLA NOT_RUN. 자동 commit/push·추가 주행·Notion 수정은 하지 않는다. [보고서](docs/M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md).

---
아래는 당시 기록을 보존한다.

# 다음 행동 — R3 final-drain 감사 의미 검토

**R3 종료 frame의 정상 PNG와 `capture_bytes` 차이를 검토하고, cycle/final byte 집계와 final-drain 판정의 최소 보완 범위를 정한다. 실제 재주행하지 않는다.**

R3 runtime PASS / 사후 감사 FAIL 원본을 유지하며 전체 C5 3/3 확정은 보류한다. 상세: [R3 보고서](docs/M2_C5_R3_ISOLATED_2026-09-17.md). 전용 서버는 정상 종료됐다. 자동 수정·주행·commit/push·Notion은 하지 않는다.

---
아래는 당시 기록을 보존한다.

# 다음 행동 — C5 서버 상태 읽기 전용 진단

C4 종료false/null과 C5 두 차례 준비true/.05의 차이를 기존 기록·프로세스 정보로 읽기 전용 진단한다. 설정 덮어쓰기나 R2 재시도는 하지 않는다. 15:35 재확인에서도 조건은 미해소다.

---
아래는 당시 기록을 보존한다.

# C5 재개 전 읽기 전용 상태 변화 확인 — 2026-09-17

C4 종료false/null과 C5 준비true/.05 사이 world settings 변경 원인을 읽기 전용으로 확인한다. 원인·소유상태 검토 전 설정 덮어쓰기나 R2 재시도는 하지 않는다.

---
아래는 당시 기록을 보존한다.

# C5 N1 서로 다른 seed 반복검증 — 2026-09-17

checkpoint 보존 후 R2 seed3042를 1회 실행하고, 모든 기준 PASS 시에만 R3 seed4042를 1회 실행한다. 추가 시험은 하지 않는다.

---
아래는 당시 기록을 보존한다.

# 다음 시작 행동 — N1 첫 실행 결과 검토 (2026-09-17)

**N1 첫 실행 결과와 명령 변동·정지 추정 속도 흔들림을 검토하고 반복검증 범위를 결정한다. 자동 추가 주행은 하지 않는다.**

docs/M2_C4_N1_FIRST_RUN_2026-09-17.md를 먼저 읽는다. 요청된 N1 주행 기준 PASS,별도 보조audit FAIL은 승인된 profile 코드 변경을 과거 원본보호로 비교한 범위 문제로 확인했다. 원본audit과독립검토를함께보존한다. N1반복·편차·N2·fault·Ctrl+C는미실행,새변경/결과는미commit·미push다.

---
아래는당시다음행동을그대로보존한다.

# 다음 기술 작업 — N1 단일 센서 폐루프 검증 (2026-09-17)

**N1 synthetic noise 조건에서 정상 offset0 sensor closed-loop 1회. 현재 NOT_RUN.**

C2 N0 정상3/3 및 C3 ±0.5m2/2 중간 milestone은 보존했다. 현재 M2 실행 진입점/Entry 검사/센서 adapter는 N0 고정이므로,N1 실행 전 최소 연결 변경 범위·고정profile/seed·회귀·중단 조건을 검토한다. 기존 N0 명령에 없는 CLI 인자를 추가한 것처럼 안내하거나 N1 시험으로 부르지 않는다. 이번 문서 정리에서 N1 구현·실행은 하지 않았다.

팀원은 [README](README.md) → [START_HERE](docs/00_START_HERE.md) → [구조](docs/01_PROJECT_OVERVIEW.md) → [발전 과정](docs/02_PROGRESS_TIMELINE.md) → [현재 상태](docs/03_CURRENT_STATUS.md)를 먼저 읽는다.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — C3 편차 복구 결과 검토 (2026-09-17)

**C3 ±0.5m 2/2 결과를 검토하고 N1 진입 전 위험과 다음 검증 범위를 결정한다. 승인 없는 추가 실제 주행은 하지 않는다.**

docs/M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md를 확인한다. C2 checkpoint1940813 push완료,C3 최소 offset 연결·테스트·결과는 미commit. N0 좌우 각각1회PASS이며 M2전체 완료가 아니다. N1 잡음·heading robustness·실제 fault/Ctrl+C·곡선 위험이 남아 있다.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — N0 3/3 결과 검토 (2026-09-17)

**N0 3/3 결과를 검토하고 다음 센서 폐루프 검증 범위 하나를 결정한다. 자동 추가 주행은 하지 않는다.**

기존retry02 + R2/R3 각각1회 모두PASS. 동일checkpoint77c3523,조건/코드불변. Sensor/GT각1.0000000149011612초,세run저장·cleanup·복원PASS. 이번결과미commit/미push. 센서폐루프±편차/N1/fault/Ctrl+C/곡선은미검증이다. docs/M2_C2_N0_REPEATED_VALIDATION_2026-09-17.md부터검토한다.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — retry02 결과 검토 (2026-09-17)

**retry02 결과를 검토하고 동일 N0 조건 반복 검증의 범위를 결정한다. 자동 추가 주행은 하지 않는다.**

checkpoint77c3523push완료,actualretry02한번RETRY_PASS. sensor/GT각1.0000000149011612s,427cycle,PNG223,저장·cleanup·복원PASS. 새결과는미commit/미push. 동일코드반복/N1/편차/Ctrl+C/fault확장NOT_RUN. docs/M2_C1_RETRY02_2026-09-17.md부터확인한다.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — elapsed-time 통합 결과 검토 (2026-09-17)

**elapsed-time 통합 결과를 검토한 뒤 동일 N0 조건의 실제 C1 retry 1회 범위를 승인한다. 승인 전 실제 주행은 하지 않는다.**

sensor/GT 독립 elapsed≥1초 연결 및 Windows/WSL322/322 PASS. retry01은20샘플·0.950000014초이므로 새 기준 FAIL, 원본 보존. 새 코드의 실제 추가 cycle/촬영 종료/정리·복원은 미실행. 기존 서버 감시 로그에 종료 관측이 추가됐으므로 승인된 실제 retry 전 서버 준비 상태 확인도 필요하다. docs/M2_C1_STOP_DURATION_INTEGRATION_2026-09-17.md 참조.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — elapsed-time 후보 연결 범위 검토 (2026-09-17)

**elapsed-time 후보를 M2-C의 센서 종료 및 독립 GT 평가에 연결하는 최소 변경 범위를 검토한다. 실제 재주행은 아직 하지 않는다.**

수치 비교/StopDuration 후보/후처리/Windows·WSL310개 검증은 PASS. 기존 live 종료는 아직20샘플 기준이다. 연결 시 센서 timestamp 차이≥1.0s, 조건 이탈 reset, sample count 진단, GT 타이머 분리를 유지할 것. M1 과거 결과/평가를 변경하지 않는다. retry01은0.950000014s로 연속1초 PASS로 올릴 수 없으며 후속 raw도 없다. 이번 단계의 새 actual run은0회다. docs/M2_C1_VALIDATION_SEMANTICS_2026-09-17.md 참조.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — retry 사후 판정 검토 (2026-09-17)

**사후 수치 비교 오류와20주기정지/연속1초실측의 판정 차이를 검토한다. 추가 주행이나 코드 수정은 아직 수행하지 않는다.**

retry01 실제 주행은 raw FIRST_RUN_PASS/exit0이나 보조 분석의 exact float 비교 오류와 연속1초 실측 미확인으로 종합 검증은 미완료다. 수치 차이는 최대2.78e-16, 기존 판정 항목은 동일. 기존20cycle 계약은 통과했고 정지 샘플 timestamp span은0.95s다. 기준을 임의 변경하거나 FAIL 원본을 덮어쓰지 않는다. docs/M2_C1_RETRY01_2026-09-17.md 및 retry-assessment.json을 먼저 검토할 것. 실제 추가 retry/반복/±편차/N1/fault는 NOT_RUN.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — recovery 검토 후 동일 N0 retry (2026-09-17 최종 후속)

**M2-C1 최초 FAIL의 termination/evidence 복구 결과를 검토한 뒤, 동일 N0 조건의 C1 retry 1회를 수행한다.**

이번 작업에서 실제 retry는 NOT_RUN. probe/recovery8개/Windows290개/WSL290개 모두 PASS하고 원본472파일 해시가 일치했다. 실제 재주행은 별도 승인 후 진행하며, 실제 촬영 callback queue drain·종료/cleanup·복원·최상위 저장을 확인해야 한다. 오프라인 PNG 예산 확인은 원본의 종료 프레임까지인223장에 대한 분석이며 실제 새 촬영 결과가 아니다. 상세는 recovery 보고서 최종 후속 절과 results/m2/m2c1-recovery-20260917-03/recovery-result.json.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — 추가 replay 검증 보조 코드 확인 (2026-09-17 후속)

**추가 replay 보조 검증의 직렬화 비교 오류와 미검증 assertion부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다.**

기존5실패/recovery8개/Windows290개/WSL290개는 모두 PASS. 기본 raw replay도 PASS했다. 추가 offline-isolation-probe.py의35행에서 메모리 tuple과 JSON list를 직접 비교해 중단됐다. 실행 코드의 실패로 단정하지 않으며 촬영 종료·top-level persistence의 뒤따르는 probe 확인은 미완료다. 보조 비교만 검토한 뒤 별도 output으로 미검증 항목을 확인할 것. 현재 원본472개 해시 일치, production 코드 불변. 상세는 recovery 보고서 후속 절을 참조한다.

---
아래는 당시 다음 행동을 그대로 보존한다.

# 다음 시작 행동 — recovery 미완료 지점 재개 (2026-09-17 종료 인계)

**현재 recovery 실패/미검증 지점부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다.**

먼저 새 Windows 회귀5실패(종점 경계 target의 정확한0 기대1건, JSON tuple/list 비교4건)를 검토한다. 오늘은 자동 수정/재시험을 하지 않았다. WSL 전체 회귀와 최초 C1 raw offline replay는 아직 NOT_RUN이다. 모든 기준·기존 실패원본을 유지한다.

상세: docs/M2_C1_RECOVERY_2026-09-17.md. 실제 CARLA 재시도·N1/N2·튜닝으로 넘어가지 않는다.

---
아래는 당시 다음 행동을 보존한다.

# 다음 행동 — C1 최초 실패의 최소 수정안 검토 (2026-09-17)

실제 시험1회는 FAIL이며 자동 수정/재시도를 하지 않았다. C0 센서 Controller는 종점 정지했지만 새 C1 종료·기록 경로의 projection hint 누락으로 종료하지 못했다. 촬영예산 초과와 사후 SIGINT의 outer결과 저장 누락도 보존한다.

**다음 작업1개:** 센서 종료/실제 target 로그에 순차 hint를 공유하고 GT평가에는 독립 hint를 유지하는 최소 변경안과 사후 검사 중단에도 결과 저장을 보장하는 회귀 시험안을 검토한다. 현재 코드를 즉시 바꾸거나 CARLA 재실행하지 않는다.

다음 작업 시작 문장: “C1 첫 실패 원본을 기준으로 projection hint와 사후 결과 저장의 최소 수정안·다중 구간 회귀 시험안을 정리해 줘. 아직 실제 주행은 하지 마.”

---
아래는 과거 다음 행동을 보존한다.

# 현재 다음 행동 — M2-C0 최종 WSL 회귀 확인 (2026-09-17)

**다음 작업1개:** 승인서비스가 사용 가능할 때 현재 코드를 변경하지 않고 WSL 전체268개 회귀만 실행한다. 최종 Windows268 PASS, WSL은 직전267 PASS이며 마지막 요약 명칭 보완+신규1개를 포함한 실행은 capacity 차단으로 NOT_RUN이다.

그 후 실제 sensor closed-loop 승인 범위를 따로 검토한다. C0는 후보 명령과 ABORT latch 구현만 끝났고 CARLA adapter 접합·실제 제동/정리·완주 검증은 아직 없다. 최초 실제 조건 N0만 허용하며 N1은 N0 반복 검증 후 별도 승인, N2는 제외한다. 고정 Entry/Completion 숫자와 M1 Controller/Route는 유지한다.

다음 작업 시작 문장: “M2-C0 현재 코드를 변경하지 말고, 승인서비스로 차단됐던 WSL 전체268개 오프라인 회귀만 재개해 줘. CARLA 접속·주행·commit/push는 하지 마.”

---
아래는 이전 시점의 다음 행동을 보존한다.

# 현재 다음 행동 — M2-C 조건부 진입 준비 검토 (2026-09-17 M2-B2 후속)

**다음 작업1개:** [M2-B2 CONDITIONAL 보고](docs/M2_B2_ROBUSTNESS_2026-09-17.md)를 기준으로 **2D speed baseline 선택 및 READY/invalid/abort를 강제하는 M2-C 최소 진입점 변경안**을 검토한다. 현재3D provider와 기존M1 경로를 무단 변경하거나 센서 폐루프를 시작하지 않는다.

N0/N1 holdout은 사후2D 기준PASS이나 실제2D provider 미구현, 첫invalid 제동/ABORT 실제 미검증이다. N2는 현 단순 차분으로 NO-GO. `config/m2_entry_gates_v1.json` 고정값은 유지하며 Entry와 실제 Completion을 혼동하지 않는다. 센서제어 실제 시험은 후속 승인 범위에서만 수행한다.

Git 기준점은 M2-B `0d1e94d`(push완료). 이번B2 source/test/docs/config와 기존unrelated 변경은 모두 로컬에 보존되어 있다. 다음 commit은 B2 범위 별도검토가 필요하다.

다음 작업 시작 문장: “M2-B2의 고정 Gate와 CONDITIONAL 결과를 기준으로 2D baseline 및 M2-C READY/invalid/abort 진입점의 최소 변경안을 정리해 줘. 아직 실제 센서 폐루프는 실행하지 마.”

---
아래는 이전 시점의 다음 행동을 보존한다.

# 현재 다음 행동 — M2-C 진입 전 성능 Gate·운영조건 결정 (2026-09-16 M2-B 후속)

**다음 작업1개:** [M2-B 실제 Shadow 보고](docs/M2_B_SHADOW_2026-09-16.md)의 무잡음 위치·속도·heading·시간 분포와 감속 max오차를 검토해 M2-C Performance Gate, 센서노이즈/속도정의, 별도검증 데이터·중단조건을 결정한다. 아직 sensor-derived EgoState로 제어하지 않는다.

정상 Shadow1회는 기존 M1 GT가 제어한 결과다. M2-B 완료를 센서 자율주행 완료로 쓰지 않는다. 3D/2D baseline은 자동변경하지 않았고 실제 허용수치·반복수도 미정이다. 결정 후 폐루프 최종 시험 전에 freeze하고 개발용Shadow자료와 다른 데이터로 검증한다. M2-C의 명시적 Route+fixed target 경로, READY전제어금지, 오류중단, GT감독 개입시ABORTED 구분을 계획에 포함한다.

이번 M2-B 새 변경사항은 로컬에만 있고 commit/push하지 않았다. 기준점 main은 M2-A `9e6b800`이며 기존M1결과/과거진단/실패기록을 유지한다.

다음 작업 시작 문장: “M2-B Shadow 실측을 기준으로 M2-C의 성능 Gate와 센서 운영조건·독립 검증 범위를 제안해 줘. 아직 센서 폐루프 주행은 하지 마.”

---
아래는 이전 시점의 다음 행동을 그대로 보존한다.

# 현재 다음 행동 — M2-A 이후 최초 실제 입력 검증 범위 정리 (2026-09-16 후속)

**다음 작업 1개:** [M2-A 결과](docs/M2_A_OFFLINE_2026-09-16.md)를 기준으로 정적 지도 API의 좌표 변환 교차검증과 첫 GNSS/IMU capture/Shadow 준비안을 정리한다. M2-A에서 실제 CARLA 센서를 실행하거나 폐루프를 시작하지 않았다.

준비안에는 설치된 map의 정적 georeference/고정 좌표 검증, timestamp/frame 주기와 장착 조건, READY 이전 제어 금지, sensor/GT 기록 분리, 운영 timing 값과 종료/정리 범위를 포함한다. 성능 임계값은 첫 Shadow 분석 후 최종 시험 전에 freeze하며 동일 개발 데이터를 최종 합격 증거로 쓰지 않는다. 반복 수는 아직 미정이다.

다음 작업 시작 문장: “M2-A 오프라인 PASS를 기준으로 정적 지도 변환 확인과 첫 센서 capture/Shadow의 최소 실행 범위를 정리해 줘. 실제 실행은 아직 하지 마.”

---
## 아래는 M2 범위 확정 전 다음 행동


# 현재 다음 행동 — M2 센서 입력 계약 및 최소 검증 기준 확정 (2026-09-16)

**가장 가까운 작업 1개:** [M2 센서 계약 초안](docs/M2_SENSOR_CONTRACT_PLAN.md)을 검토해, 최소 센서 구성·GT/지도 허용 경계·시간/좌표 계약·측정 지표와 합격 기준을 확정한다. 센서 설치나 코드 구현부터 시작하지 않는다.

다음 설계 검토에서 결정할 내용:

1. 현재 EgoState의 위치·속도·방향과 향후 신호/앞차 관측에 필요한 센서 정보. GNSS+IMU, RGB, LiDAR를 후보로 비교하되 조합과 도입 순서는 아직 선택하지 않는다.
2. 정적 Route/지도·좌표 기준·초기 정렬의 허용 범위와 동적 GT의 평가 전용 경계.
3. 측정 시각/frame/source/validity와 파생 상태 출처, 지연·누락·역순 입력·대상 없음 처리. 현재 Controller 계약을 임의 완화하지 않는다.
4. 센서 원시값 확보 → 정답과 독립 비교 → 최소 센서 기반 폐루프 검증의 완료 조건. 오차·지연·반복 횟수는 근거를 갖춰 사전에 정한다.
5. 실제 시험 전 안전한 중단·자기 actor 정리·복원·기록과 단일 tick 주체 확인. 향후 구현·시험은 그 범위를 정한 후 진행한다.

설계 결과물은 계약 결정표와 최소 검증 기준이다. 현재 문서의 필드 이름·알고리즘·10회 반복 예시는 구현 승인이나 최종 요구사항이 아니다.

보존할 기준: M0/M1 사실·실패 기록·known-good 커밋·현재 Controller/Route/평가와 합격 수치. M1 재실행이나 ROS2 선행 설치를 이번 다음 행동에 포함하지 않는다.

새 단계 순서는 [M2~M5 로드맵](docs/ROADMAP_SENSOR_FIRST_2026-09-16.md)을 따른다. 아래는 면담 전의 다음 행동 기록이다.

---

# 2026-09-15까지의 다음 행동 — 과거 원문 보존


# 현재 다음 행동 — 조교님께 M1 결과와 범위 확인 (2026-09-15)

[최종 검증 보고](docs/M1_FINAL_VALIDATION_2026-09-15.md)와 [발표 자료](docs/evidence/m1-final-2026-09-15/README.md)를 조교님께 보여 주고, 다음 통합 우선순위를 확인한다.

M1 정의 범위 검증 완료: 정상3/3·초기 ±0.5m 편차2/2·실제 Ctrl+C1/1 PASS. Town02 약90m 거의 직선 경로·20km/h·Ground Truth·capture=true 범위이며 전체 자율주행 프로젝트 완료가 아니다. 곡선·신호·앞차·ROS2·OpenSCENARIO는 미검증이다.

## 다음 작업 시작 문장
“보존한 M1 결과와 한계를 기준으로 조교님 논의 내용을 정리하고 다음 단계의 최소 범위를 제안해 줘. 구현·설치는 아직 시작하지 마.”

아래는 당시 계획이며 완료된 ±편차/Ctrl+C를 자동 재실행하지 않는다.

# 지금 할 행동 — Ctrl+C 보완 결과 검토 후 수동 실제 재시험 준비

docs/M1_CTRLC_CAPTURE_FIX_2026-09-15.md의 신규19/19·전체85/85 오프라인 PASS와 변경 범위를 확인한다. 실제 재시험은 아직 하지 않았다. 다음 최소 작업은 새 output을 사용하는 수동 Ctrl+C 명령·절차 준비다. 기존 manual-20260915-ctrlc-01 FAIL과 모든 증거를 보존하며 자동 재실행하지 않는다. 정상3/3·양방향 편차의 기존 성공을 새 코드의 실제 검증으로 소급하지 않는다.

다음 작업 시작 문장: “Ctrl+C 촬영 일관성 보완의 오프라인 PASS 결과를 바탕으로 수동 실제 재시험 명령과 절차만 정리해 줘. CARLA 직접 실행·코드 수정·commit/push는 하지 마.”

# 과거 행동 — 승인 검토 서비스 복구 후 -0.5m 시험 재개

17:38 후속: 서버읽기준비는PASS했지만주행명령의승인검토가용량오류로차단됐다. 실제주행0/NOT_RUN. 이번initial JSON은과거관측으로보존하며다음재개시새현재관측파일명으로검사한다. 같은요청내추가시도없음.

사용자 승인된 -0.5m 시험은 서버 읽기 명령 실행 전에 자동 승인 검토 서비스 모델 용량 오류로 차단됐다. 코드/설정 불변 확인은 완료, 실제 서버조회/주행은 NOT_RUN이다. 서비스 복구 후 같은 범위로 재개하며 검사 우회·강제설정·Ctrl+C 자동 진행은 하지 않는다. 이번에는 재시도 없이 중지했다. 상세 docs/M1_OFFSET_MINUS05_PREPARATION_BLOCKED_2026-09-15.md.

# 과거 행동 — -0.5m 초기 편차1회 범위 확인

+0.5m 시험은 현재코드로1회PASS(1.75초내영역진입,19.35초유지,완주/기존기준충족)했다. 다음 후보는 동일20km/h/경로/capture=true에서 -0.5m편차1회다. 이번승인은+0.5m뿐이므로 추가시험하지않았다. 내부기준과기존합격수치를유지한다. 상세 docs/M1_OFFSET_PLUS05_2026-09-15_RESULT.md. 이후실제Ctrl+C/최종증거마감이남는다.

# 과거 행동 — +0.5m 초기 편차1회 범위 확인

N1/N2/N3 정상3/3이 동일 코드·기존 합격 기준을 충족했다. 다음 후보는 기존 경로/20km/h/capture=true를 유지한 +0.5m 편차1회다. 내부 기준은5초이내 횡오차≤0.25m 진입 및1초유지, 완주와 기존 속도·종점·충돌·정리 기준도 충족하는 것이다. 이번 승인은 N3뿐이므로 편차시험은 실행하지 않았다. 이후 -0.5m/실제Ctrl+C/증거마감이 남아 M1전체미완료다. 상세 docs/M1_N3_2026-09-15_RESULT.md.

# 과거 행동 — 동일 코드·조건 N3 정상1회

N2 새 서버 재시도 PASS로 정상2/3 완료. 다음 후보는 동일 코드/20km/h/기존경로/편차0/capture=true N3 정상1회다. 실행 전 서버 실제 설정을 확인하고 예상과 다르면 강제 적용/재시도 없이 중지한다. 이번에는 N2만 수행하여 N3는 NOT_RUN이다. 이전 N1~N2 사이 설정 변화 원인은 별도 미확정으로 보존하며, PID23936 종료는 사용자 직접 종료로 정정했다. 상세 docs/M1_N2_RETRY1_2026-09-15_RESULT.md.

# 과거 행동 — 설정 변화 구간의 다른 실행·서버 종료 경위 확인

읽기 진단으로 N1 종료 false/N2 시작 true는 확인했으나 변경 주체는 미확정이다. 현재는 서버 종료 기록과 API timeout으로 실제 settings도 읽지 못한다. 다음은 N1~N2 사이 다른 CARLA 실행/지도 조작 및 이후 서버 종료 경위를 확인해 단독 사용 상태를 확정하는 일이다. 코드나 설정을 임의로 고치거나 N2를 재시도하지 않는다. 상세 docs/M1_N2_SETTINGS_DIAGNOSIS_2026-09-15.md.

# 과거 행동 — N2 준비 당시 서버 설정 차이의 읽기 전용 진단

N2는 Town02 확인 후 서버 synchronous_mode=true로 기존 준비 검사에서 차단되었다. N1 종료 시 false였던 설정이 달라진 원인은 미확정이며 Controller/Route 주행 실패가 아니다. 코드/설정 변경이나 재실행 대신 기존 기록으로 변경 원인부터 확인하는 것이 다음 후보다. 이번에는 실패 후 중지했고 진단/복구/재시도를 더 하지 않았다. 상세 docs/M1_N2_2026-09-15_RESULT.md.

다음 작업 시작 문장: “N1 종료 후 N2 준비까지 서버 설정이 바뀐 원인을 기존 기록으로 읽기 전용 진단해 줘. 코드·설정 변경과 CARLA 재실행은 하지 마.”

# 과거 행동 — 동일 조건 N2 정상 1회

N1 final-20260915-N1이 촬영/저장/정리/복원까지 PASS했다. 현재 정상1/3 PASS이며 M1 전체 완료가 아니다. 다음 후보는 코드·경로·20km/h·편차0·capture=true를 유지한 N2 정상1회다. 이번에는 N1만 승인되어 N2는 실행하지 않았다. 이후 N3 → ±0.5m 각1회 → 실제 Ctrl+C 및 증거 마감을 순차 검증하며 실패하면 이후 시험을 중지한다. 상세 docs/M1_N1_2026-09-15_RESULT.md.

다음 작업 시작 문장: “N1 PASS 코드와 촬영 조건을 유지하고 N2 정상 주행 1회만 수행해 줘. 실패 시 수정이나 재시도 없이 중지해 줘.”

# 과거 행동 — 오프라인 66/66 PASS 기준 N1 재개 범위 확인

테스트 stat 대역만 보완하여 단독1/1 및 관련66/66 PASS. production code/평가/합격 기준 변경 없음. 이번 승인에는 CARLA/N1 실행이 없으므로 실제 검증은 시작하지 않았다. 다음은 현재 고정 코드로 최종 정상 N1의 승인 범위를 확인하는 일이다. 상세 docs/M1_FINAL_ENTRY_OFFLINE_2026-09-15.md 후속 절 참조.

# 과거 행동 — 오프라인 용량 초과 테스트 대역 보완 검토

최종 진입점 보완 후 관련66개 시험에서1개 오류가 발생하여 실제 검증을 시작하지 않았다. Path.stat 전체 Mock 대신 디렉터리 stat 정보를 보존하고 대상 PNG 크기만 대체하는 최소 테스트 수정이 필요하다. 현재 코드 수정/재시험을 더 수행하지 않았으며 Controller/Route/runner/평가/기준은 유지한다. 상세 docs/M1_FINAL_ENTRY_OFFLINE_2026-09-15.md. 회귀 전체 PASS 전 N1 금지.

## 다음 작업 시작 문장

“용량 초과 회귀 테스트의 stat 대역만 최소 보완하고 관련 오프라인 테스트를 실행해 줘. CARLA는 아직 실행하지 마.”

# 과거 행동 — 최종 검증용 직접 진입점 최소 준비안 확인

직접 복구 PASS 이후 남은 검증은 정상3회·편차±0.5m 각1회·실제 수동 중단1회 및 증거 마감이다. 현재 복구 진입점은 capture=false/offset0/정상 판정 고정이므로 즉시 최종6회를 실행할 수 없다. 직접 경로를 유지하면서 촬영·편차 인수/중단 별도 판정/촬영 증거 검사를 연결하는 최소 변경안과 회귀 시험 범위를 먼저 확정한다. 이번에는 문서만 정리했으며 코드 수정/테스트/WSL/CARLA/서버 조회·조작 없음. 상세 docs/M1_REMAINING_AFTER_DIRECT_RECOVERY.md.

## 다음 작업 시작 문장

“직접 실행 구조를 유지하면서 최종 M1 검증에 필요한 진입점 최소 변경안과 오프라인 회귀 시험안을 구체화해 줘. 아직 코드 수정이나 CARLA 실행은 하지 마.”

# 과거 행동 — 직접 복구 PASS 결과 확인

direct-recovery-20260914-01이 실제20km/h/capture=false/동일 경로에서 PASS했다. Town02 API 로드1회 및 확인 후 기준 저장, 주행·충돌 상태·저장·정리·복원 확인까지 성공했다. 최종 N1로 계산하지 않으며 추가 실행은 승인하지 않은 상태다. 다음에는 이 최소 경로를 기준으로 남은 M1 검증 범위만 정리한다. 실행 관리 계층을 자동 재도입하거나 추가 서버 조작/시험을 수행하지 않는다. 상세 docs/M1_DIRECT_RECOVERY_2026-09-14.md.

## 다음 작업 시작 문장

“직접 복구 PASS 결과를 기준으로 남은 M1 검증 범위를 정리해 줘. 아직 코드 수정이나 CARLA 실행은 하지 마.”

# 과거 행동 — 준비 명령 변수 충돌 확인

준비 명령 $mode가 기존 스크립트의 Mode 매개변수와 충돌해 N1 전에 중지했다. 프로젝트 코드 수정 없이 진단용 변수명을 고유하게 바꿔야 하지만 이번에는 재시도하지 않았다. 현재 서버 신원/지도는 확인되지 않았다. 실제 재개에는 별도 요청이 필요하며 현재40파일 코드 기준은 M1_TOWN02_API_PREP_EVIDENCE.json이다.

# 과거 행동 — Town02 준비 구현 결과 확인

Town02 조건부 API 로드와 새 지도 확인 후 기준 상태 저장을 구현했고 오프라인119개/Powershell120+23검사가 통과했다. 실제 서버 상태/지도 로드/N1은 이번에 확인하지 않았다. 후속 준비 해시는 docs/M1_TOWN02_API_PREP_EVIDENCE.json의 new_baseline_sha256(40파일)을 사용한다. 이전 기준을 덮어쓰지 않는다.

## 다음 작업 시작 문장

“Town02 준비 구현 결과를 기준으로 기존 서버 재사용과 N1 정상1회의 승인 범위를 정리해 줘. 아직 서버 조작·CARLA 접속·N1은 하지 마.”

# 과거 행동 — 실제 시작 지도 불일치 검토

새 서버PID27484, Windows→WSL→CARLA API 연결은 성공했으나 실제 Town10HD_Opt로 N1 주행 전 중지했다. 서버/포트 부재 문제가 아니며 버전0.9.16도 일치한다. Town02 시작 인수와 실제 지도 불일치의 원인을 기존 시작 기록·엔진 로그·호출 코드를 읽어 분석하는 것이 다음 후보이다. 지도변경/재시작/추가 접속/재시도는 자동 수행하지 않는다.

## 다음 작업 시작 문장

“Town02 시작 인수와 실제 Town10HD_Opt 지도가 다른 이유를 기존 기록·로그·코드로 분석해 줘. 서버 조작·CARLA 접속·코드/설정 변경·N1 재시도는 하지 마.”

# 과거 행동 — 기존 서버 부재 확인

기존 시작 기록의 PID2008이 없어 재사용 N1 준비를 중지했다. 기존 서버 재사용 승인으로 새 서버를 시작하지 않는다. 다음 후보는 새 Town02 서버 시작1회에 필요한 승인 범위 정리이며, 실제 시작 전 다른 서버/포트 점유를 새로 확인해야 한다. N1 NOT_RUN.

## 다음 작업 시작 문장

“기존 서버가 없는 상황에서 새 Town02 서버 시작1회와 N1 정상1회를 위한 승인 범위를 정리해 줘. 아직 서버 시작이나 CARLA 접속은 하지 마.”

# 과거 행동 — 준비 명령 오류 확인

진단 명령에만 추가된 -S 옵션 때문에 carla 메타데이터 조회가 실패해 N1 미실행으로 중지했다. 프로젝트 코드 수정/재설치는 필요하다고 확인되지 않았다. 재개 시 운영 스크립트와 동일한 -B -X utf8 옵션(-S 없음)을 사용하며 실패 시 중지 조건을 유지한다. 이번에는 수정 재시도하지 않았다.

## 다음 작업 시작 문장

“진단 명령의 -S를 제외하고 실제 운영과 동일한 옵션으로 기존 서버 재사용 N1을 재개해 줘. 준비 통과 시 정상1회만 수행하고, 서버 없음·불일치·실패 시 멈춰 줘. 서버 시작·종료·재시작·코드/설정 변경·설치·commit/push는 하지 마.”

# 과거 행동 — 서버 신원 비교 결과 확인

기존 기록과 현재 PID2008·생성 시각·실행 경로·포트2000 소유자가 일치했다(22:03:40 KST). 서버는 조작하지 않았다. 실제 지도/API/주행은 미검증이며 N1은 NOT_RUN이다. 다음 실제 실행은 별도 승인 후, 최신 신원·공간·코드 기준을 다시 확인하고 정상1회만 수행하는 범위다. 서버 없음/불일치/실패 시 자동 시작·재시도 없이 중지한다.

## 다음 작업 시작 문장

“기록과 일치하는 기존 서버 재사용으로 N1 정상1회를 진행해 줘. 준비 통과 시에만 주행하고, 서버 없음·불일치·실패 시 추가 시도 없이 멈춰 줘. 성공 후 Town02를 유지하고, 새 서버 시작·종료·재시작·코드/설정 변경·설치·commit/push는 하지 마.”

# 과거 행동 — 호출 사전 점검 결과 확인

PowerShell 7→기존 WSL의 환경·인수 전달·공간·40파일 코드 기준 확인 통과. 서버 현재 상태는 미조회이며 N1은 NOT_RUN이다. 관리 스크립트에 준비 전용 모드가 없으므로 -Run을 준비 점검으로 사용하지 않는다.

## 다음 작업 시작 문장

“기존 시작 기록과 현재 Windows 서버의 PID·생성 시각·실행 경로·포트 소유자를 읽기 전용으로 비교해 줘. 서버 시작·종료·재시작·CARLA 접속·N1 재시도·코드/설정 변경은 하지 마.”

# 과거 행동 — WSLInterop 진단 결과 확인

등록부재상태에서Windows프로그램실행이거부됨을확인했다. 같은N1재시도대신등록복구·유지방안과Windows측신원확인분리안의최소변경/검증범위를비교한다. 현재적용/재실행승인없음.

## 다음 작업 시작 문장

“WSLInterop 등록 문제의 복구안과 Windows 측 서버 확인 분리안을 비교하고 최소 변경안을 제안해 줘. 아직 코드·설정 변경·설치·서버 조작·N1 재시도는 하지 마.”

# 지금 할 행동 — 동일 연동 오류 원인 검토

서버실행중/셸경유에서도Exec format오류. 같은N1명령재시도보다현재WSL→Windows실행조건의읽기진단또는최소경계변경안검토가다음이다. 현재PID2008은마지막관찰이며자동조작/추가시도없음.

## 다음 작업 시작 문장

“같은 N1을 다시 실행하지 말고, 실제 세션에서 powershell.exe가 실행되지 않는 원인을 읽기 전용으로 진단해 줘. 서버 조작·코드/설정 변경·설치는 하지 마.”

# 지금 할 행동 — WSL 실행 조건 차이 검토

기존서버재사용세션에서powershell.exe Exec format 오류로중지. 단순출력성공과실제파일실행실패의차이를함께검토하는읽기진단이후보다. N1자동재시도없음.

## 다음 작업 시작 문장

“성공했던 단순 호출과 실패한 세션 호출의 WSL 실행 조건을 묶어서 읽기 전용으로 진단해 줘. 서버 조작·CARLA 접속·코드/설정 변경·설치·N1 재시도는 하지 마.”

# 지금 할 행동 — 기존 서버 재사용 범위 확인

docs/M1_N1_EXISTING_SERVER_RESUME_SCOPE.md를 확인한다. 기록과일치하는전용서버만재사용/서버없으면중지/새시작·종료·재시작제외/정상1회범위다. 아직서버조회·접속·실행하지않음.

## 다음 작업 시작 문장

“기존 서버가 기록과 일치하면 재사용하는 범위로 N1 재개를 승인할게. 새 서버 시작·종료·재시작은 하지 말고, 준비 통과 시 정상 주행1회만 수행해 줘. 실패하거나 서버가 없으면 추가 시도 없이 보고하고, 성공 후 Town02 열람을 유지해 줘. 코드 수정·설정 변경·설치·commit/push는 하지 마.”

# 지금 할 행동 — 시각 수정 검증 결과 확인

Python3.10 포함105개 통과. 실제N1 미실행. 다음은 기존서버 처리/재사용 조건 및 새 코드해시 기준으로 N1 재개 범위를 정하는 일이다. 현재 서버조회/접속/재실행 승인없음.

## 다음 작업 시작 문장

“수정 결과를 바탕으로 기존 서버 처리와 N1 재개 범위를 정리해 줘. 아직 서버 조작·CARLA 접속·N1 재시도는 하지 마.”

# 지금 할 행동 — 시각 처리2파일 수정안 확인

docs/M1_TIMESTAMP_FIX_PLAN.md의 정밀도 보존 비교와 T01~T12를 확인한다. 후속 구현은2파일 변경과 기존 WSL Python3.10의 CARLA 없는 단위시험으로 한정하고, N1/기존 서버 조작을 포함하지 않는다.

## 다음 작업 시작 문장

“시각 처리 수정안의2파일만 구현하고 기존 WSL Python3.10으로 CARLA 없는 회귀 시험을 진행해 줘. 서버 조작·CARLA 접속·N1 재시도·설치·설정 변경·commit/push는 하지 마.”

# 지금 할 행동 — N1 시각 형식 차단 결과 확인

서버PID22860이 마지막 확인에서 살아 있으며 새 서버 시작은 보류한다. Python3.10과 Windows7자리 소수초를 처리하는 최소 수정안·회귀 시험 검토가 다음 후보다. 현재 코드수정/재실행 승인 없음.

## 다음 작업 시작 문장

“서버 생성 시각 처리 오류의 최소 수정안과 Python3.10 회귀 시험안을 정리해 줘. CARLA 조작·코드 수정·N1 재시도는 하지 마.”

# 지금 할 행동 — 호출 방식 진단 결과 확인

현재 프로젝트의 Python subprocess 방식은 정상 실행됐다. 다음 승인 준비에서는 실패했던 wsl --exec basename 대신 검증된 방식으로 읽기 점검한다. 현재 N1 재시도 금지 유지, 별도 재개 요청 전에는 실행하지 않는다.

## 다음 작업 시작 문장

“확인된 호출 방식으로 기존 N1 준비를 재개해 줘. 기존 서버·포트 점유 시 멈추고, 준비 통과 시 서버 시작1회·정상 주행1회만 수행해 줘. 실패 시 추가 시도·코드 수정·설정 변경·설치·commit/push는 하지 마.”

# 지금 할 행동 — N1 연동 준비 차단 결과 확인

WSL 시작과 환경 확인은 통과했지만 직접 powershell.exe 실행이 실패해 중지했다. 다음 후보는 WSL에서 Windows 명령을 실행하는 경로/진입 방식의 읽기 전용 비교이며 N1 자동 재개는 하지 않는다.

## 다음 작업 시작 문장

“WSL→PowerShell 실행 경로 문제를 읽기 전용으로 진단해 줘. 기존 배포판에서 경로/호출 방식만 비교하고, CARLA 실행·설정 변경·설치·코드 수정·N1 재시도는 하지 마.”

# 지금 할 행동 — WSL 읽기 진단 결과 확인

같은 WSL 목록 조회가 샌드박스 밖에서 성공했다. 설치/설정 변경 근거 없음. 현재 N1 재시도 금지 유지. 재개를 원하면 기존 N1 범위와 허용된 도구 실행 권한을 명시한다.

## 다음 작업 시작 문장

“WSL 조회 권한 진단을 확인했어. 허용된 실행 권한으로 기존 N1 범위의 준비를 재개해 줘. 기존 서버/포트 점유 시 중지하고, 준비 통과 시 서버 시작1회·정상 주행1회만 수행해 줘. 실패 시 추가 시도·설정 변경·설치·코드 수정·commit/push는 하지 마.”

# 지금 할 행동 — N1 준비 차단 결과 확인

WSL 목록 조회 E_ACCESSDENIED로 중지했다. N1 주행은 미실행이며 기존 코드/환경을 변경하지 않았다. 다음 후보는 실행 도구 권한 제한과 WSL 자체 문제를 구분하는 읽기 전용 진단이다. 자동 재시도하지 않는다.

## 다음 작업 시작 문장

“WSL E_ACCESSDENIED의 원인을 읽기 전용으로 진단해 줘. 필요한 조회 권한 범위를 확인하되 WSL/CARLA 시작·설정 변경·설치·N1 재시도는 하지 마.”

# 지금 할 행동 — N1 실행 범위 확인

docs/M1_N1_APPROVAL_SCOPE.md의 시작 최대1회/주행 최대1회/기존 서버 무조작/실패 시 중지/Town02 열람 유지 범위를 확인한다. 실제 실행은 승인 후에만 진행한다.

## 다음 작업 시작 문장

“정리한 N1 범위대로 WSL과 새 Town02 서버 시작1회, 준비 통과 시 최종 정상 첫1회를 승인할게. 기존 서버/포트 점유가 있으면 건드리지 말고 멈춰 줘. 촬영·정리·복원·기록 후 Town02 열람 유지, 실패 시 추가 시도 없이 보고해 줘. 코드 수정·설치·설정 변경·추가 시험·재시작·commit/push는 하지 마.”

# 지금 할 행동 — Town02 준비 구현 결과 확인

docs/M1_TOWN02_PREFLIGHT_RESULT.md를 확인한다. 다음 실측 전에 기존 서버 처리, 전용 서버 시작/소유권/주소/지도/공간 확인과 최종 정상 첫1회 범위를 명시한다. 아직 실측 실행 승인 없음. 자동6회·지도 재로드·서버 재시작 없음.

## 다음 작업 시작 문장

“Town02 준비 구현 결과를 바탕으로 실제 서버 시작과 최종 정상 첫1회의 승인 범위를 정리해 줘. 아직 CARLA 실행이나 접속은 하지 마.”

# 지금 할 행동 — Town02 준비 구현 범위 확인

docs/M1_TOWN02_PREFLIGHT_PLAN.md의 신규5파일과 P01~P12 검증 범위를 확인한다. 다음 권장 단위는 CARLA 없는 준비 코드 구현/검증이며 실제 서버 실행 승인은 별개다.

## 다음 작업 시작 문장

“Town02 실행 전 준비안의 신규5파일과 CARLA 없는 검증만 구현해 줘. 기존 Controller·경로·평가 수치는 유지하고, CARLA 실행·접속·설치·commit/push는 하지 마.”

# 지금 할 행동 — Town02 전용 운영 계획 검토

docs/M1_TOWN02_OPERATION_PLAN.md의 전용 세션 시작/종료 계약과 남은 검증 범위를 확인한다. 다음 최소 작업은 CARLA 없는 실행 절차 준비: 기존 서버 처리 경계, Town02 시작 방법, 종료 목표, 수동 중단 전달 방법, 촬영/예산, 운영 스크립트 변경 필요 목록 구체화다. 실행이나 코드 수정 승인을 포함하지 않는다. 과거 C helper를 그대로 재실행하지 않는다.

## 다음 작업 시작 문장

“Town02 전용 운영 계획대로 실행 전 준비 범위를 구체화해 줘. 필요한 운영 스크립트 변경과 검증 항목을 먼저 보여주고, 아직 코드 수정이나 CARLA 실행은 하지 마.”

# 지금 학생이 할 행동 1개 — 다음 종료 방침과 D0 확인

[복원 분석·최소 진단안](docs/M1_MAP_RESTORE_ANALYSIS.md)을 확인한다. Town02 전용 세션 정책은 아직 제안이며 적용하지 않았다. 새 CARLA 시험보다 D0 기존 로그 보강을 먼저 권장한다.

## 다음 작업 시작 문장

“D0만 진행해 줘. C 종료 시각 주변의 기존 CARLA 로그·crash 자료·Windows 오류 기록을 제한된 범위에서 읽어 확인해 줘. CARLA 실행·접속·추가 시험·코드 수정·설치·commit/push는 하지 마.”

# 과거 행동 — C 결과와 지도 복원 실패 확인

[C 결과](docs/M1_C_2026-09-14_RESULT.md)를 확인한다. 주행·촬영은 PASS지만 원래 지도 복원 시 서버exit3으로 최초 세션은 FAIL, 재시작 후 상태 복구는 별도 RECOVERED다. 최종 반복 시험으로 넘어가지 않는다.

## 다음 작업 시작 문장

“C의 지도 복원 중 서버 종료를 기존 증거로 분석하고, 다음 세션 종료 방침과 필요한 최소 진단을 제안해 줘. 추가 CARLA 시험·코드 수정·설치·commit/push는 하지 마.”

# 과거 행동 — C 전 보강 결과 확인

[구현·회귀 시험 결과](docs/M1_PRE_C_FIX_RESULT.md)를 확인한다.63개 PASS는 CARLA 없는 시험이며 실제 주행 성적은 아니다. B/C는 아직 실행하지 않았다.

## 다음 작업 시작 문장

“보강 결과를 확인했어. B의 환경·공간·코드 기준과 지도/시점 복원 방침을 읽기 전용으로 확인해 줘. CARLA 실행·설정 변경·설치·commit/push는 하지 마.”

# 과거 행동 — C 전 최소 수정·회귀 시험안 확인

[구체안](docs/M1_PRE_C_FIX_PLAN.md)의 수정3파일·신규 시험2파일과 판정표를 확인한다. 이번에는 계획만 작성했다.

## 다음 작업 시작 문장

“C 전 최소 수정안과 회귀 테스트 구현을 진행해 줘. Controller·경로·합격 수치는 유지하고, CARLA 실행·설치·commit/push는 하지 마.”

# 과거 행동 — A 결과의 보완 항목 확인

[A 결과](docs/M1_RESUME_A_RESULT.md)의 C 전 항목을 확인한다.34개 단위 시험은 통과했으나 실행기 예외/종료 판정은 직접 시험되지 않았다. 코드 수정과 B/C 실행은 아직 보류한다.

## 다음 작업 시작 문장

“A 결과의 C 전 항목에 대해 최소 수정안과 회귀 테스트안을 구체화해 줘. 아직 코드 수정·CARLA 실행·설치·commit/push는 하지 마.”

# 과거 행동 — M1 재개 A 범위 확인

[재개 범위](docs/M1_RESUME_SCOPE.md)의 A(기존34개 단위 시험·runner/CLI 변경 검토·누락 검증 목록)를 확인한다. 코드 수정·CARLA 실행은 아직 보류한다.

## 다음 작업 시작 문장

“M1 재개 A 범위만 진행해 줘. 기존 단위 테스트를 실행하고 미검증 변경과 보완 필요 항목을 확인해 줘. 코드 수정·CARLA 실행·설치·commit/push는 하지 마.”

# 과거 행동 — 복원된 M1 개발 이력 확인

[M1 개발 이력 복원](docs/M1_DEVELOPMENT_RECONSTRUCTION_2026-09-14.md)을 읽고 수정 이유·실측·미확인 범위를 확인한다. 현재는 최소 본체 및 개발1회 PASS까지이며 최종 M1 완료가 아니다. 이력 검토 동안 코드 수정·추가 CARLA 시험·commit/push는 보류한다.

## 다음 작업 시작 문장

“복원된 M1 개발 이력을 확인했어. 미검증 코드와 최종 시험에서 남은 항목을 기준으로 재개 범위를 먼저 정리해 줘. 아직 코드 수정·CARLA 실행·commit/push는 하지 마.”

후속 재개 검토 대상: 현재34개 단위 시험 실행 여부, 마지막 runner/CLI 변경 확인, 고정 코드의 정상3회·편차2회·중단1회, 성공한 같은 run의 렌더링 증거, 최초 지도 복원 방침. 지금 수행하라는 승인이나 자동 후속 작업이 아니다. 아래는 과거 행동 기록이다.

# 과거 행동 — M1 구체화 계획 확인

docs/M1_MINIMUM_PLAN.md의 최소 구현 범위와 v1 합격 목표를 확인한다. 구현을 시작하면 먼저 실제 경로/차로 폭/신호 부재를 검증하고 설정을 고정한다. 현재 계획 요청만 수행했으며 새로운 구현/실행은 미착수다.

## 다음 작업 시작 문장

“M1 계획대로 기존 D1 환경에서 최소 구현과 검증을 시작해 줘. ROS2·ScenarioRunner 설치나 시스템 설정 변경은 하지 마.”

# 과거 행동 — 열린 CARLA 화면 확인

사용자 열람용 CARLA 창(PID10672, Town10HD_Opt)을 열어 두었다. 화면 확인 후 M1 최소 범위 구체화로 이어간다. 다음 실행 전에 기존 서버를 확인하고 중복 실행하지 않는다. 현재는 도시 렌더링 열람이며 직접 경로 추종 실행은 아니다.

# 다음 개발 행동 — M1 최소 범위 확인

원격제어로 월요일~수요일 데스크톱 사용이 가능해져 기존 D1 환경에서 M1 계획을 이어간다. 짧은 고정 경로·본체 Adapter·직접 Controller·단일 tick 폐루프·로그/평가·정리/복원·렌더링 증거를 최소 범위로 구체화한다. 기존1A/1B/1C를 재설치하거나 처음부터 반복하지 않는다. ROS2/SR는 이후 통합 단계다.

## 다음 작업 시작 문장

“기존 데스크톱 D1 환경을 기준으로 M1 최소 구현 범위와 합격 기준을 구체화해 줘.”

# 과거 행동 — 노트북에서 기존 프로젝트 열기

승인한16개 인계 파일을 ca5518f로 커밋·push 완료했다. 노트북에서 기존 프로젝트 폴더를 열고 아래 문장으로 재개한다. 기존 변경을 확인하기 전에 덮어쓰거나 재초기화하지 않는다. 최신 원격 main에는 게시 완료 기록 후속 커밋도 포함된다.

## 다음 작업 시작 문장

“노트북에서 이어갈게. 기존 폴더의 Git 상태와 미커밋 변경부터 확인하고 최신 origin/main을 안전하게 반영해 줘. AGENTS.md, PROJECT.md, STATUS.md, NEXT_ACTIONS.md와 인계 문서를 읽고 실제 Python으로 작은 테스트를 확인해 줘. 새 기능·설치·설정 변경은 하지 마.”

# 과거 행동 — 인계 변경 목록 확인

docs/GIT_HANDOFF_REVIEW.md의 포함/제외 파일과 검증 결과를 확인하고 커밋/push 승인 여부를 결정한다. 장비 선택은 완료:9/16까지 데스크톱 사용 불가, 노트북에서 이어갈 예정. 현재는 새 기능/설치 없이 인계 준비만 한다. 게시 승인 후에도 원격 조회 문제를 해결하고 원격 변경 유무를 확인한 뒤 진행한다. 강제 push하지 않는다.

## 다음 작업 시작 문장

“인계 변경 목록을 확인했어. 승인한 파일만 커밋하고 원격 상태를 확인한 뒤 push해 줘.”

노트북 재개 시: 필수 문서와 인계 문서를 먼저 읽고 실제 경로/Git/Python을 확인한다. 데스크톱의 완료 결과를 보존하고 기존 프로젝트를 재초기화하지 않는다. 노트북 설치/시뮬레이션은 별도 범위다.

# 과거 행동 — 작업 장비와 다음 작업 중심 결정

Notion 문서06 및 docs/HANDOFF_2026-09-13.md를 읽고, 데스크톱에서 M1 실제 주행을 이어갈지 최신 파일 인계 후 노트북 문서/Python 작업으로 옮길지 결정한다. 현재1C는 완료돼 중단 가능. 이동 전 미커밋1C/발표 방침·Git 제외 증거를 놓치지 않는다. 새 개발/설치는 아직 시작하지 않는다.

## 다음 작업 시작 문장

“장비 이동 판단 문서를 확인했어. 내가 선택한 작업 장비와 범위에 맞춰 다음 작업을 준비해 줘.”

# 과거 행동 — 1C 결과 확인

docs/D1_1C_RESULT.md에서 반복·센서·중단·재시작 결과와 초기 판정 실패를 확인한다. 1C는 완료됐으며 반복 설치하지 않는다. 다음은 M1 실제 경로 추종의 최소 구현 범위 검토다. ROS2/SR 설치 및 방화벽 변경은 이번 실행 범위에 포함하지 않았다.

## 다음 작업 시작 문장

“1C 결과를 확인했어. M1 실제 경로 추종의 최소 구현 범위와 검증 계획을 정리해 줘.”

아래는 과거 기록이다.

# 과거 행동 — 시각자료 확보 방침 검토

docs/PRESENTATION_EVIDENCE_PLAN.md의 우선순위와 단계별 확보 계획을 확인한다. 현재1C 논의·실행은 사용자 요청으로 보류한다. GUI/발표자료 즉시 제작은 요청 범위가 아니다. 개발 재개 시 기존 기능 단계의 검증과 함께 자료 확보 방침을 적용한다.

## 다음 작업 시작 문장
“발표용 시각자료 확보 방침을 확인했어. 앞으로 승인된 개발 단계에서 이 방침에 맞춰 화면·로그·수치를 함께 남겨 줘.”

# 지금 학생이 할 행동 1개 — GitHub 업로드 결과 확인

https://github.com/thk0631/Programming-Project 에서 README와 src/docs/tests 폴더를 확인한다. 로그인과 첫 코드 업로드는 완료됐으며 반복할 필요 없다. 자동 업로드는 설정하지 않았다. 다음 개발 단계는 기존1C 승인 전 범위 확인이다.

## 다음 작업 시작 문장
“GitHub 업로드 결과를 확인했어. 1C 최소 연결 시험의 실행 항목과 승인 범위를 정리해 줘. 아직 설치나 방화벽 변경은 하지 마.”

# 과거 기록 — GitHub 로그인 대기

열어 둔 Codex 브라우저에서 GitHub에 직접 로그인하고 완료를 알려준다. 비밀번호·토큰은 대화에 보내지 않는다. 비공개 Programming-Project 생성과 첫 커밋 업로드 승인은 이미 받았으므로 반복 승인을 요구하지 않는다. 로그인 후 계정 확인과 필요한 커밋 작성자 정보 확보, 저장소 생성·업로드·검증을 이어간다. 현재 GitHub 생성/커밋/push는 미실행이다.

## 다음 작업 시작 문장
“GitHub 로그인했어. 승인한 비공개 저장소 생성과 첫 업로드를 이어가 줘.”

# 지금 학생이 할 행동 1개 — 1C 승인 전 범위 확인

1B 설치·계정·최소 Python·스왑 검증 완료. 추가 재부팅/재설치 필요 없음. 다음은 Windows↔WSL CARLA 최소 연결 시험인1C의 실행 범위·Linux wheel·검증 기준·필요시 방화벽 변경 경계를 확인하는 일이다. 아직1C 승인은 없다.

## 다음 작업 시작 문장
“1B 결과를 바탕으로 1C 최소 연결 시험의 실행 항목과 승인 범위를 정리해 줘. 아직 설치나 방화벽 변경은 하지 마.”

아래는 이전 기록이다.

# 지금 학생이 할 행동 1개 — Windows 재부팅

열린 작업을 저장하고 Windows에서 “다시 시작”을 직접 실행한다. WSL 엔진 설치와 가상화 기능 적용이 완료됐으며 DISM exit3010으로 재부팅이 필요하다. 설치 스크립트는 다시 실행하지 않는다.

## 다음 작업 시작 문장
“재부팅했어. 기존 1B 승인 범위로 상태를 확인하고 Ubuntu22.04 D: 설치와 최소 Python 환경 준비를 이어가 줘. 1C·ROS2·ScenarioRunner·방화벽 변경은 아직 하지 마.”

재부팅 후에도 이번 1B 승인은 유효하다. 배포판 설치·사용자 생성·D: 스왑 실제 적용은 남아 있다. 사용자명은 추정하지 않으며 비밀번호는 로컬 입력만 한다. 상세 docs/D1_1B_RESULT.md. 아래는 이전 기록이다.

# 지금 학생이 할 행동 1개 — 1B 범위 승인 여부 결정

공간 기준 통과. docs/D1_1B_PREAPPROVAL.md의 1B 변경 항목에 대한 승인 여부를 결정한다. AGENTS.md의 WSL/시스템 변경 별도 승인 규칙 및 사용자의 기존 설치 금지 범위를 유지한다.

## 다음 작업 시작 문장
“1B 범위를 승인할게. WSL2와 Ubuntu22.04를 계획대로 D: 중심으로 설치하고, 필요한 가상화 기능과 D: 스왑4GB 설정을 적용해 줘. 재부팅은 내가 직접 할게. 1C 연결 시험과 ROS2·ScenarioRunner·방화벽 변경은 아직 하지 마.”

아래는 이전 기록이다.
# 지금 학생이 할 행동 1개 — C: 공간 대책 검토

1B는 공간 기준상 보류. C: 최소26 GiB 확보 계획을 먼저 검토한다. 자동 삭제/이동/설치 승인은 없다.

## 다음 작업 시작 문장
“C: 여유를 최소26 GiB로 확보할 수 있는 대상을 읽기 전용으로 확인해 줘. 삭제·이동·설정 변경은 하지 마.”

상세 docs/D1_1B_PREAPPROVAL.md. 1B 환경 설치와1C 경계 연결은 별도 범위다. 아래는 이전 기록이다.
# 지금 학생이 할 행동 1개 — Notion 상세 기록 확인

[Notion 프로그래밍프로젝트](https://app.notion.com/p/3ce5985bbc7d81969642dac929cfc928)의 상세 문서 04에서 1B 범위와 D2 전환 조건을 확인하기.

## 다음 작업 시작 문장
“Notion 기록을 확인했어. 1B 승인 전에 변경 항목과 공간 예산을 다시 확인해 줘. 아직 설치나 설정 변경은 하지 마.”

Notion 작성은 완료됐다. 1B 승인은 아직 없으며 1A 반복이나 재초기화가 다음 작업은 아니다. 아래는 이전 다음 행동 기록이다.

# 지금 학생이 할 행동 1개 — 1A 완료

[1A 실제 결과](docs/D1_1A_RESULT.md)를 확인하고, 체크리스트의1B(WSL2/Ubuntu22.04 설치·D:스왑·관리자 기능 변경·재부팅 필요) 진행 승인 여부를 결정하기.1A를 반복하거나 프로젝트를 재초기화하지 않는다.

## 다음 작업 시작 문장
“1A 결과를 확인했어.1B 범위를 검토하고 내가 승인한 범위에 맞춰 이어가 줘.”

현재1B 승인은 없음. 위 문장 자체는 설치 승인이 아니며 사용자가 실제 승인 범위를 명시해야 한다. 설치 시 최신 디스크·변경될 설정을 다시 확인하고 자동 재부팅하지 않는다. D1은 최종 확정하지 않으며 WSL 경계 연결 후 판단한다.

## 이전 다음 행동 기록 (1A 승인 요청은 완료됨)

# 지금 학생이 할 행동 1개 — D1 설치 전 체크리스트 작성 완료

[1차 체크리스트](docs/D1_PREFLIGHT_CHECKLIST.md)를 검토하고 1A 범위 착수 승인 여부를 결정하기. 이번 요청에는 설치 승인이 없다.

## 다음 작업 시작 문장
“체크리스트의 1A 범위만 승인할게. 공식 CARLA ZIP를 D:에 다운로드한 뒤 해제 크기와 공간 예산부터 확인하고, 기준을 통과하면 Windows 서버와 격리된 진단 환경으로 같은 PC 연결 시험까지 진행해 줘. WSL 설치·재부팅·시스템/방화벽 변경은 아직 하지 마.”

승인 시에도 ZIP 크기/용량 초과, 추가 시스템 런타임 필요 등은 기록 후 해당 변경 전에 중단한다. 이후1B/1C는 별도 범위. D1 최종 확정 아님, D2 전환 조건 유지.

## 이전 다음 행동 기록 (체크리스트 요청은 완료됨)

# 지금 학생이 할 행동 1개

D1_VALIDATION_PLAN.md를 바탕으로 1차 설치 승인 전 체크리스트 작성을 요청하기. 아직 설치를 승인할 필요는 없다.

## 다음 작업 시작 문장
“D1 검증 계획에 따라 Windows CARLA와 WSL2 Ubuntu22.04의 최소 연결 시험까지 필요한 1차 설치 목록, 공식 다운로드 크기, D:/C: 공간 예산, 변경·재부팅 범위를 확인해 줘. 아직 설치나 설정 변경은 하지 마.”

D1은 우선 후보이며 최종 확정 아님. ROS2/SR 설치는 최소 경계 연결 검증 이후로 계획한다. D2 전환은 재현 증거와 원인 분리를 거쳐 검토하며 OS/파티션 변경은 별도 승인이다.

## 이전 다음 행동 기록 (아래 장비 연결 요청은 완료됨)

# 지금 학생이 할 행동 1개
집 데스크톱의 Codex에서 이 프로젝트 폴더를 연결하고 아래 요청문으로 읽기 전용 환경 점검을 요청하기.
현재 세션이 집 데스크톱에 연결됐다고 확인한 것은 아니다. 기존 프로젝트를 새로 초기화하지 않는다.

## 다음 작업 시작 문장
“집 데스크톱에 프로젝트 폴더를 연결했어. 경로와 호스트를 확인하고 GPU·드라이버·RAM·실제 디스크 여유와 종류·기존 WSL/가상화 상태를 읽기 전용으로 점검해 줘. 호환성 보고서의 D1/D2 선택에 필요한 결과를 정리하고 설치나 설정 변경은 하지 마.”

## 그 다음 Codex 작업
직접 확인한 환경과 사용자 OS 선호를 바탕으로 D1 Windows CARLA서버+WSL2 Ubuntu22.04 또는 D2 Ubuntu 단일환경의 선택안을 좁힌다. 연결됐다는 증거 없이 현재 PC를 집 데스크톱으로 추측하지 않는다. 설치 계획은 검토 후 별도 승인.

## 현재 결론/미정
제공 사양은 개발용 합리적 후보이며 실제 성능은 미검증. CARLA0.9.16/Python3.10/Humble/SRv0.9.16/XML1.0 및 자체 ROS2 통신 계층은 제안 상태. 소유자/사용 기간 확인을 필수 과제로 추가하지 않음. 학교 장비 문의는 더 이상 다음 행동이 아님. 최종 인식·수업 평가/일정·AI규정 미정 유지.

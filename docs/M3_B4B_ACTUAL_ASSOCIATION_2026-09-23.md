# M3-B4B — actual single-lead Radar-camera association Shadow

**M3-B4B ACTUAL RADAR-CAMERA ASSOCIATION SHADOW PASS.** Actual run **1회**, 자동 재시도0. M2 COMPLETE/별도 curve1회PASS 유지. Production detector accuracy, lead identity 확정, gap/relative speed/FOLLOW는 검증하지 않았다.

## Checkpoint / 사전 범위

B4A checkpoint **`85c79796380bb689a85e595e5d1d99f2b9ae2ba9`**, message `Add minimal Radar-camera association foundation`, main 정상 push 후 local/remote 일치와 staged0 확인. 포함9개: 신규 association module/tests/report, 기존 detector adapter/runner, STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG의 B4A 부분만. 이전 B3B5 미커밋 기록은 index에서 분리했고 raw/unrelated는 제외했다. 기존 신규36/M3관련552/Windows·WSL950 PASS source SHA와 현재 source 일치. 이번 source/설정/테스트 변경 및 새 테스트 실행0.

이번 목적은 point→bbox membership의 실제 연결 확인이다. 사전 `plan.json`에 same-frame, 예외/계약위반 없음, 여러 frame에서 GT와 spatially 겹치는 candidate의 Radar evidence, pipeline/lifecycle 정상 조건을 기록했다. 비율 합격선·거리/속도 정확도 기준을 새로 만들지 않았다.

## 실제 세션과 조건

Run **`m3b4b-20260923-single-lead-01`**, runner 2026-09-23 **11:21:11.813~11:22:05.850 KST**. 전용 서버 PID16420, 11:19:21.914 시작. 기존 canonical launcher 인수 유지, Hidden 방식. Windows CARLA/client/port0 및 WSL project client0 확인. WSL system Python service2개는 프로젝트 client가 아니다. 최초 sandbox CIM 조회는 access denied로 미확인 처리했고, 읽기 권한 재조회에서 실제process0를 확인한 뒤 시작했다.

Fresh snapshot은 **Town10HD_Opt / async/null/rendered/actor0**. 기존 SessionObserver의 explicit Town02 load1회 후 별도 observer로 Town02 baseline 확인(11:21:11.800), 즉시 runner preflight → adapter sync0.05 → run → close → 별도 post async/null/rendered/actor0. snapshot id/frame/timestamp와 server identity/port owner는 audit/server 자료에 보존한다.

- CARLA0.9.16, Town02 road12/lane-1, ego135/lead139 모두 Lincoln MKZ2020.
- 초기 GT bumper gap **29.997273373m**, offset0, ego/lead 목표20km/h. 실제 lead 속도가 완전히 일정하다고 주장하지 않는다.
- N0/seed2042, ClearNoon, Front RGB1280×720/hFOV90/lens_k=0/lens_kcube=0, Radar h30°/v10°/range60m/1500points/s. 기존 mount 유지.
- Camera/Radar every-frame20Hz, detector stride2 nominal10Hz, 동일 RF-DETR Nano pinned weights/FP32/CUDA, actual static RGB warmup10회.
- Raw confidence0.05, association 입력 confidence0.10. bbox margin/projection 보정/추가NMS/threshold 변경0.
- 관측 frame19396~19556, **8.000000119s**. 처리 frame19398~19554 stride2. 이번 종료는 intentional window stop이며 route completion/FOLLOW 시험이 아니다.

## Association / GT 독립 평가

총 Front RGB/Radar 각각222packet,222same-frame pair, missing/rejected/out-of-order0. 처리 Camera **79**, association same-frame Radar **79/79**, MISSING_RADAR_FRAME **0**. Geometry exception/systemic invalid0. History64frame/최대256point, 오래된 Radar158개 정상 eviction. 실제 처리 frame 누락/최신Radar 대체0. Association record79개는 모두 SUCCESS.

GT는 association 기록 생성에 사용하지 않았다. 사후 evaluator가 confidence0.10 후보 중 **GT bbox와 IoU가 가장 큰 후보**를 선택하고, 기존 association membership을 조회했다. GT visibility는 동일 frame의 기하 frustum 기준이며 pixel occlusion 정답은 아니다. IoU는 두 bbox의 겹침 비율이다.

| 집계 | 값 |
|---|---:|
| association 입력 candidate 전체 |1,443|
| candidates/frame min / mean / P95 / max |4 / 18.265823 / 28 / 32|
| projected Radar points 전체 |3,880|
| projected points/frame min / mean / P95 / max |37 / 49.113924 / 56 / 58|
| bbox에 점이 있는 candidate 발생 수 |800|
| 해당 candidates/frame min / mean / P95 / max |2 / 10.126582 / 15.1 / 17|
| candidate ASSOCIATED / AMBIGUOUS / NO_RADAR_EVIDENCE |50 / 750 / 643|
| point UNIQUE / AMBIGUOUS / UNMATCHED |62 / 902 / 2,916|
| GT visible processed frames |79|
| best positive-IoU candidate가 있는 frames |79|
| 해당 candidate에 Radar evidence가 있는 frames |**79/79 (100%)**|
| IoU≥0.3 / ≥0.5 / ≥0.7 진단 frame 수 |78 / 73 / 64, 각각 전부 Radar evidence 있음|
| best IoU min / mean / P95 / max |0.071757 / 0.793500 / 0.929190 / 0.952672|
| best candidate point count/frame min / mean / P95 / max |5 / 10.430380 / 15.1 / 20|

Candidate 집계는 frame별 후보 발생 수로, 같은 물체의 중복 bbox를 포함한다. `ASSOCIATED`는 unique point가1개 이상, `AMBIGUOUS`는 overlap point만 있음, `NO_RADAR_EVIDENCE`는 내부point0이다. ASSOCIATED 후보에도 ambiguous point가 함께 있을 수 있다. Point 집계는 frame별 원 detection을 한 번씩 센 것으로 candidate 집계와 구분한다. MISSING_RADAR_FRAME은 frame 단위다.

GT best candidate의 내부점824개 중 **822 AMBIGUOUS / 2 UNIQUE**. Unique evidence는1frame, ambiguous evidence는79frame이다. **79/79를 unique lead association 성공률이라고 표현하지 않는다.** 겹침은 해소하지 않았으며 2D bbox containment만 확인했다. 19398~19554, simulation6.915589~14.715589s에 걸친 반복 관측이므로 한 frame 우연 사례는 아니다. IoU≥0.5의73frame에서도73/73 evidence가 있어 느슨한 positive-IoU1개에만 의존한 결론은 아니다. IoU 진단값은 새 합격 기준이 아니다.

## Lead-matched bbox 내부 point 분포 — 분석용

아래824점은 실제 lead에 반사된 점으로 확정한 것이 아니라 **GT best Camera bbox 안에 들어온 원 Radar detection**이다. Background/다른 surface 혼입 가능성을 유지한다.

| 측정 | min | mean | P95 | max |
|---|---:|---:|---:|---:|
| raw depth m |30.377018|36.323324|37.912661|59.763187|
| sensor-forward depth m |30.376994|36.319492|37.903207|59.735557|
| azimuth rad |-0.027637|-0.000911|0.018503|0.029304|
| altitude rad |-0.033701|-0.002001|0.011582|0.020366|
| raw radial velocity m/s |-6.043704|0.965652|5.787847|5.795035|

B2D는 세션첫Radar1개 STARTUP_NO_PREDECESSOR, 이후221개 STARTUP_ELIGIBLE. 위824점은 모두 eligible packet에 속한다. 이는 startup 제외 계약을 통과했다는 뜻이며 속도 정확도를 보장하지 않는다. `LeadVehicleObservation.relative_speed_mps`로 변환하거나 Behavior에 공급하지 않았다.

## 시각 증거

기존 고정5frame(19398/19438/19478/19518/19554)의 overlay에 Radar를 추가했다. 원 overlay/PNG는 수정하지 않았고 audit 하위 별도 저장이다. 같은 고정 frame19438은 raw BGRA도 있어 collection0.05 글자를 제외한 clean overlay와 확대본을 만들었다. 확대는 pixel 시각화이며 projection을 바꾸지 않았다.

- [대표 전체 overlay](../results/m3/m3b4b-20260923-single-lead-01-audit/association-overlays/representative-clean.png)
- [대표 확대 overlay](../results/m3/m3b4b-20260923-single-lead-01-audit/association-overlays/representative-detail.png)

Cyan=GT evaluation bbox, orange=confidence≥0.10 candidate, lime=UNIQUE point, magenta=AMBIGUOUS, gray=UNMATCHED. 대표이미지에서 lead 내부 magenta 점과 여러 중복 bbox를 직접 확인했다. 이 파일들은 로컬 evidence이며 Git에는 아직 넣지 않았다.

## Safety / evidence / lifecycle

INITIALIZING1 / READY191 / INVALID0 / GTfallback0 / stalereuse0 / collision0. 기존 sensor EgoState 제어를 유지하고 detector/association은 Shadow 전용이다. 관측후 throttle0/brake1 intentionalstop. 최종GTspeed **0.000336836m/s**, Sensor stop **1.000000015s**, GT stop **1.050000016s**.

Runtime **18/18 checks PASS**, runner exit0. Original top-level status `RUNTIME_PASS_PENDING_SERVER_EXIT`는 그대로 보존하고 별도 최종assessment에서 정상server종료를 합쳤다. Raw22BGRA **81,100,800bytes**, livecounter=ledger=inventory=actual/hash PASS. Front/detector drain FINISHED, worker/pending/inflight0. 새cleanup의 destroy action과 current enumeration 및 independent exact owned8개 absence 모두PASS. settings/weather/spectator복원PASS.

최종독립post Town02/async/null/rendered/vehicle0/walker0/sensor0. 정상WM_CLOSE 후 **11:22:58.913 KST serverexit0**, 이후Windowsprojectprocess0/port2000~2002listener0. 강제종료/재시작0. 종료 뒤 CARLA API 재접속0.

원run57files **99,373,968bytes** immutable manifest 보존. 새분석/overlay/server기록 포함108,355,088bytes(검사시점),200MiB미만. 전체3,880point를 rawpacket↔association 원tuple/frame 및 독립투영/bbox 재계산으로 확인했다(좌표 float비교 abs1e-9px; discrete exact). 원본57/57, 이전B3B4원본55/55, unrelated53/53 SHA불변. 실제실행 동안 checkpoint source와 검증sourcehash불변.

실행후 unsubscribe warning은 기존 중복stop 경로이며 drain/cleanup 오류0이었다. 보조오프라인hash검사에서 string에 read_bytes를 호출하는 TypeError1회가 발생했고, analysis helper만 Path로 정규화해 완료했다. `postprocessing-issue.json`에 원인/수정을 기록했다. Production/actual결과변경·재주행0.

## 최종 판단과 다음 작업 하나

**M3-B4B ACTUAL RADAR-CAMERA ASSOCIATION SHADOW PASS.** Same-frame 실제point가 lead와 맞는 bbox 내부에 전 관측구간 반복적으로 투영되고 pipeline/lifecycle이 정상인 최소목표를 달성했다. Production association accuracy/unique lead ownership 검증은 아니다.

**오프라인 gap 추정 후보 검토로는 진행 가능하나, 현재 point를 그대로 production gap이나 FOLLOW에 연결하면 안 된다.** 중복bbox로 lead-matched 내부점의 대부분이ambiguous이고 maxdepth약59.8m의 혼입 후보가 있다. 다음 행동은 **이번 저장된 point로 lead 거리 대표값 선택 및 혼입 처리의 최소 gap 추정 방식을 검토하는 것** 하나다. 이번에 clustering/gap/speed/lead selection/FOLLOW/새confidence기준은 구현하지 않았다. 추가actual0/Notion0, 실행결과는미commit/미push.

근거: `results/m3/m3b4b-20260923-single-lead-01/`, 별도 `...-audit/{summary.json,frame-metrics.csv,candidate-metrics.csv,lead-candidate-points.csv,integrity.json,run-original-manifest.json}`, `...-server/`.

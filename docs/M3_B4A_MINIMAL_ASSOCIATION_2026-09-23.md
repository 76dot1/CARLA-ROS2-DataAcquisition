# M3-B4A — minimal Radar-camera association offline foundation

**M3-B4A minimal Radar-camera association offline foundation PASS. Actual Radar-camera association Shadow = NOT_RUN.**

사용자가 축소한 범위만 구현했다. 실제 Radar point가 같은 frame의 차량 bbox 안에 있는지 확인할 기반이며, 물체 identity 확정·거리/gap·상대속도·FOLLOW 구현이 아니다. M2 COMPLETE 및 별도 Town04 mild curve 1회 PASS는 그대로 유지한다.

## 구현 및 다음 actual 연결

| 파일 | 역할 |
|---|---|
| `src/autonomy/m3_radar_camera.py` | 순수 Python geometry, bbox membership, bounded Radar history |
| `src/autonomy/adapters/m3_detector_adapter.py` | 기존 single consumer에서 Radar 보존/완료 detector 결과 소비, 종료 후 저장 |
| `scripts/run_m3_detector_shadow.py` | 선택형 `--association` 연결 및 결과 필드/기본 검사 |
| `tests/test_m3_radar_camera.py` | 신규 geometry/계약/history/adapter handoff 테스트 |

기존 runner에 `--association`을 지정하면 작동한다. 기본값은 꺼져 있어 B3B4 실행 의미를 바꾸지 않는다. 새로운 runner·worker·tick 주체·모델을 만들지 않았다. callback에서 계산하지 않고 이미 검증된 raw single consumer와 `bridge.lock` 안에서 호출한다.

흐름: accepted Radar + B2D 원 decision → bounded history → 완료 detector의 원 Camera frame 조회 → projection/bbox membership → 별도 Shadow log. 기존 detector drain 및 raw consumer close 후 마지막 결과를 한 번 더 처리한다.

다음 actual에서 저장할 자료:

- `radar-camera-association.jsonl`: Camera/Radar 원 frame/time/identity, 선택된 candidate index/bbox/confidence, 원 Radar tuple, Radar/Camera Cartesian, pixel, point별 판정, B2D validity, detector publication age.
- `radar-camera-summary.json`: config/extrinsics, generation, history bound/evictions, frame/point 판정 개수.
- top-level `result.json`: association summary 및 `association_same_frame`, `association_point_observed` 검사.

기존 주행/정지/drain/cleanup/restoration 기준은 그대로다. 선택형 association 검사만 추가하여 모든 처리 detector frame이 유효한 같은-frame Radar와 연결됐는지, bbox에 들어간 점이 실제 하나 이상 있는지 확인한다. `UNIQUE`와 `AMBIGUOUS` 개수는 분리한다. 둘 중 하나가 있어야 point observed이며, ambiguous만 있다고 object identity를 확인했다고 주장하지 않는다. 이것은 detector 정확도 합격 기준이 아니다. 새 live association·기존 보완 cleanup의 실제 동작은 다음 actual에서 확인해야 한다.

## Geometry와 입력 계약

Radar-local / ego-local / Camera-local은 모두 CARLA x-forward, y-right, z-up, m 단위다. 내부 Route의 y-left 좌표를 여기에 섞지 않는다.

```text
x = depth * cos(altitude) * cos(azimuth)
y = depth * cos(altitude) * sin(azimuth)
z = depth * sin(altitude)
camera_xyz = R_camera^T * (R_radar * radar_xyz + t_radar - t_camera)
f = width / (2 * tan(horizontal_fov / 2))
u = width/2 + f*y/x
v = height/2 - f*z/x
```

각도 입력은 rad, mount rotation은 pitch/yaw/roll deg다. 정적 mount와 기존 undistorted RGB (`lens_k=0`, `lens_kcube=0`)만 사용하고 GT 차량 pose는 쓰지 않는다. Camera x<=0은 BEHIND_CAMERA, 이미지 밖은 OUTSIDE_IMAGE다. bbox 경계는 포함하며 확장하지 않는다. 점을 포함하는 후보0개=UNMATCHED, 1개=UNIQUE, 2개 이상=AMBIGUOUS; 후자는 모든 후보 index를 보존하고 승자를 고르지 않는다.

근거: [CARLA 0.9.16 Radar.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Radar.cpp#L134-L173)는 sensor axes 기준 azimuth/elevation과 radial hit distance를 기록한다. [Rotation.h](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/geom/Rotation.h#L59-L115)의 회전 및 전치 역회전 관례를 사용했다. 새 좌표 보정이나 GT calibration을 하지 않았다.

- **Camera candidate confidence >=0.10은 association 입력에만 적용**한다. 원 detector collection0.05, 원 결과/candidate는 변경하지 않는다. production confidence calibration은 미완료다.
- frame은 exact match다. same-frame simulation timestamp 비교의 absolute tolerance는 **1e-9s**, relative0이다. 이는 재계산 roundoff만 허용하고, 다른 frame 또는 실제 sensor 시간차를 허용하는 tolerance가 아니다. 범용 Camera/Radar 시간 정렬 tolerance를 확정한 것이 아니다.
- Radar history는 **64-frame span**, frame당 최대256 detection이다. 20Hz에서 약3.2초의 보존 범위이며 기존 8초 관측/nominal detector10Hz를 위한 작은 유한 buffer다. 모든 latency를 보장하지 않는다. 만료/누락 시 `SAME_FRAME_RADAR_MISSING_OR_EVICTED`, latest Radar 대체 없음.
- detector 결과가 먼저 도착하면 Radar 도착을 기다리며, history 만료 또는 final drain 때 누락을 확정한다. 저장 결과는 기존 scheduler와 동일한128-frame 상한, 초과 시 명시적 오류다. 조용히 기록을 버리지 않는다.
- session/config/stamp가 맞는 **B2D 원 eligibility를 그대로 저장**한다. 첫 Radar의 geometry는 쓸 수 있지만 startup velocity는 eligible로 승격하지 않는다. raw radial velocity는 기록만 하고 gap/relative speed로 변환하지 않는다.

## 오프라인 검증

| 범위 | 결과 | 시간 | exit |
|---|---:|---:|---:|
| 신규 geometry/association/adapter handoff | 36/36 PASS | 0.043s | 0 |
| M3 전체: B3B4/B3B2/B3A/B2*/M3-A 포함 | 552/552 PASS | 0.584s | 0 |
| Windows 전체 | 950/950 PASS | 7.406s | 0 |
| WSL 전체 | 950/950 PASS | 41.845s | 0 |

기존914 + 신규36 =950. 기존 Python3.12 Windows 및 Python3.10 WSL 환경의 unittest이며 CARLA·모델 추론·실제 센서 실행이 아니다. 전체 suite에 기존 lifecycle/capture/주행 회귀가 포함된다.

검사: 좌표축 부호·단위·비동일 mount/회전 역변환, 같은 frame·timestamp·config·generation, bbox 경계/겹침/빈 packet, confidence 입력선택, detector 지연·Radar 늦은 도착·history eviction, startup eligibility 불변, 마지막 추론 drain 및 JSON 저장, GT 평가값 변경에 대한 독립성.

최초 core33개 PASS 후 추가한 GT 독립성 테스트1개가 실패했다. 두 fixture가 서로 다른 임시 session 이름을 생성해 정상 provenance까지 달라진 것이 원인이다. 동일 session/서로 다른 GT 값만 사용하도록 **테스트 fixture만 수정**했다. 신규36개와 M3회귀552개에 해당 실패가 각1회 기록됐으며 원 로그를 보존했다. 수정 후 위 모든 회귀 PASS. 이 실패를 actual CARLA 실패로 분류하지 않는다.

근거: `results/m3/m3b4a-minimal-association-20260923/`의 `before.json`, `new-tests*.log`, `m3-regression*.log`, `windows-full.log`, `wsl-full.log`, `validation.json`. 후자는 검증 source SHA와 로그 SHA를 포함한다.

## 보존·제외 및 다음 한 단계

B3B4 original overall FAIL / corrected cleanup PASS / infrastructure CORRECTED PASS / positive detection YES를 유지한다. **원본55/55 hash**, unrelated53/53 hash 불변. historical B3B4 replay나 추가 payload 복원은 하지 않았다. 이전 미커밋 B3B5 자료도 보존한다.

Localization/Controller/Route/Behavior/B2D 알고리즘·센서 config·주행 기준은 변경하지 않았다. clustering·bbox expansion·gap·상대속도·ambiguity 해결·cache 최적화·추가 calibration은 제외했다. commit/push/staging/Notion/CARLA/API/새 inference0.

**다음 작업 하나: 기존 fresh-session single-lead 조건에서 `--association`을 켠 actual Radar-camera Shadow 1회를 승인 후 수행한다.** 이번에는 실행하지 않았다. 다음 actual에서 point membership, history miss, 겹침 빈도를 관찰하고 결과에 앞서 복잡한 알고리즘을 추가하지 않는다.

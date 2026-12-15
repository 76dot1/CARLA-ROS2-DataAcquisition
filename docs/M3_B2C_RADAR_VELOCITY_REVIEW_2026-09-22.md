# M3-B2C — Radar startup velocity semantics review

**기존 evidence만으로 분석 완료. Startup transient가 가장 강한 가설이지만 원인 확정은 불가하다.**

B2B actual raw sensor bring-up PASS 유지. Actual Front RGB/Radar raw Shadow collection verified는 수신·저장·종료 검증이며 vehicle perception / association / gap / longitudinal relative speed / Behavior 완료가 아니다. M2 COMPLETE, Town04 mild curve 실제1회 PASS 유지.

## 1. 승인된 checkpoint와 이번 범위

`7babf32245993e134a3ca314052c2cbeadace02b` — **Record M3-B2B actual raw sensor bring-up**.

STATUS.md, NEXT_ACTIONS.md, docs/DEVELOPMENT_LOG.md, docs/M3_B2B_GEOMETRY_BRINGUP_2026-09-22.md만 commit/push. 원격 main 일치 확인. 코드/테스트/raw/unrelated는 포함하지 않았다.

분석 대상 `m3b2b-20260922-front-empty-geometry-03`: control426, RGB/Radar callbacks와 accepted 각457/457, same-frame pairs457/457, gap/duplicate/out-of-order/overflow0, detections19,606, geometry reject0, 정상 FINAL/evidence/cleanup/restoration PASS, server exit0. 기존 두 BLOCKED 원본 보존.

이번 CARLA 실행/API/actor 생성/WSL/새 테스트/필터/Perception/Notion 모두0. 분석 결과와 아래 후속 정책은 새 구현이 아니며 미commit/미push다. KST 분석 시각과 입력 해시는 별도 summary/manifest에 기록한다.

## 2. 원본 및 재현 가능한 파생 자료

원본 기준 폴더: `results/m3/m3b2b-20260922-front-empty-geometry-03/`.

- `front/packets.jsonl`: named raw Radar tuple 전체, stamp/frame/수집 시각.
- `front/shutdown.json`: phase별 tick, 정상 FINAL, callback/drain 결과.
- `front/config.json`: static mount/사양, armed_after_frame13460.
- `sensors/raw-sensors.jsonl`: static 구간을 포함한 GNSS/IMU 측정.
- `sensors/shadow.jsonl`: frame13491 이후 같은 frame의 GT/sensor/control.
- `run/control-cycles.jsonl`: 실제 제어 기록. static 구간에는 행이 없다.
- 원본 manifest: `results/m3/m3b2b-geometry-rerun-20260922-audit/run-manifest.json`, 42개 파일.

새 결과만 `results/m3/m3b2c-velocity-review-20260922/`에 분리했다.

| 파일 | 내용 |
|---|---|
| analyze.py | CARLA import/API 없이 원본을 읽는 표준 Python 분석; 기존 좌표변환 함수를 읽기 전용 재사용 |
| packet-velocity.csv | 457개 packet 전부의 count/min/mean/P5/P50/P95/max/max-absolute, phase/frame/time |
| startup-detections.csv | 첫 packet 40개 tuple, packet index(1-based)·detection index(0-based)·frame·time 전부 |
| static-gnss-position.csv | 정지 단계30개 GNSS 위치; Radar transform과 구별 |
| radial-sign-comparison.csv | 같은 frame GT와 raw velocity의 진단용 비교; Perception 출력 아님 |
| summary.json | 모든 집계/미기록 경계/분석시각 |
| preservation-before.json / final-integrity.json | 원본/source/unrelated 변경 여부 |

P5/P50/P95는 정렬 후 `p*(n-1)` 선형보간이다. 구간 통계는 detection 가중(모든 detection을 한 집합으로 합침)이며 packet 평균의 평균이 아니다. 100m/s는 이전 보고의 사후 요약 표지로만 재사용했고 합격기준/제거기준으로 도입하지 않았다. 첫 packet 최솟값2122.156과 나머지 최대절댓값6.127133 사이의 분리는 특정 cutoff 선택에 의존하지 않는다.

## 3. 첫 packet 및 전체 분포 (m/s)

| 구간 | packet / detection | min | mean | P5 | P50 | P95 | max / max-absolute |
|---|---:|---:|---:|---:|---:|---:|---:|
| 첫 packet | 1 / 40 | 2122.156006 | 2679.068463 | 2220.581812 | 2719.118164 | 3042.452527 | 3070.813721 / 3070.813721 |
| packet2–5 | 4 / 162 | -0.000903 | 0.000100 | -0.000358 | 0.000138 | 0.000552 | 0.000980 / 0.000980 |
| 첫20개 전체 | 20 / 783 | -0.000903 | 136.861759 | -0.000145 | 0 | 1909.940503 | 3070.813721 / 3070.813721 |
| packet2–20 | 19 / 743 | -0.000903 | 0.000025 | -0.000149 | 0 | 0.000287 | 0.000980 / 0.000980 |
| packet21–457 | 437 / 18,823 | -6.127133 | -3.727269 | -5.970120 | -4.976642 | 0 | 0.000487 / 6.127133 |
| packet2–457 전체 | 456 / 19,566 | -6.127133 | -3.585729 | -5.965099 | -4.959352 | 0 | 0.000980 / 6.127133 |

첫20개 집계 P95=1909.940503은 0 부근 값과 큰 값 사이 선형보간값이지 실제 해당 속도 detection이 아니다. 따라서 첫 packet을 분리해서 해석해야 한다. packet21이후에는 정지·가속·주행·감속·종점정지가 혼합되어 있으므로 일정 속도의 통계적 정상성이나 모든 향후 run의 안정성을 주장하지 않는다.

### 첫20 packet 상세

| # | frame | simulation time(s) | count | min | mean | P5 | P50 | P95 | max | max abs |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 13461 | 18.691299077123 | 40 | 2122.156005859 | 2679.068463135 | 2220.581811523 | 2719.118164062 | 3042.452526855 | 3070.813720703 | 3070.813720703 |
| 2 | 13462 | 18.741299077868 | 40 | -0.000902954 | 0.000104248 | -0.000665865 | 0.000181398 | 0.000798891 | 0.000979691 | 0.000979691 |
| 3 | 13463 | 18.791299078614 | 40 | -0.000490060 | 0.000107365 | -0.000360173 | 0.000149201 | 0.000494386 | 0.000682203 | 0.000682203 |
| 4 | 13464 | 18.841299079359 | 43 | -0.000478727 | 0.000118195 | -0.000317709 | 0.000155201 | 0.000460952 | 0.000552573 | 0.000552573 |
| 5 | 13465 | 18.891299080104 | 39 | -0.000344307 | 0.000069803 | -0.000290007 | 0.000119577 | 0.000294598 | 0.000393020 | 0.000393020 |
| 6 | 13466 | 18.941299080849 | 48 | -0.000262563 | 0.000050071 | -0.000205787 | 0.000058473 | 0.000244274 | 0.000287402 | 0.000287402 |
| 7 | 13467 | 18.991299081594 | 34 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 |
| 8 | 13468 | 19.041299082339 | 35 | -0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | -0.000000000 | 0.000000000 |
| 9 | 13469 | 19.091299083084 | 39 | -0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | -0.000000000 | 0.000000000 |
| 10 | 13470 | 19.141299083829 | 43 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 |
| 11 | 13471 | 19.191299084574 | 37 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 |
| 12 | 13472 | 19.241299085319 | 39 | -0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | -0.000000000 | 0.000000000 |
| 13 | 13473 | 19.291299086064 | 31 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 |
| 14 | 13474 | 19.341299086809 | 34 | -0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | -0.000000000 | 0.000000000 |
| 15 | 13475 | 19.391299087554 | 39 | -0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | -0.000000000 | 0.000000000 |
| 16 | 13476 | 19.441299088299 | 47 | -0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | -0.000000000 | 0.000000000 |
| 17 | 13477 | 19.491299089044 | 37 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 |
| 18 | 13478 | 19.541299089789 | 45 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 |
| 19 | 13479 | 19.591299090534 | 40 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 |
| 20 | 13480 | 19.641299091280 | 33 | -0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | 0.000000000 | -0.000000000 | 0.000000000 |

## 4. anomaly의 정확한 frame/time

- packet index1(1-based), ingress_sequence1, Radar actor140.
- **frame13461, simulation timestamp18.691299077123404s**, phase **FRONT_ARMED_STATIC**.
- detection indices0–39 전부 큰 양수이며 다른 frame의 수천 m/s 값은0개다.
- 최솟값 index33: depth49.57022476196289m, azimuth-0.21402250230312347rad, altitude-0.014383801259100437rad, velocity2122.156005859375m/s.
- 최댓값 index20: depth22.23178482055664m, azimuth0.25100433826446533rad, altitude-0.00469092046841979rad, velocity3070.813720703125m/s.
- 다음 frame13462/time18.74129907786846s; dt0.05000000074505806s.
- 40개 값 전체는 startup-detections.csv에 원래 정밀도로 기록했다. wall-clock 측정 시각으로 simulation timestamp를 바꿔 부르지 않는다.

## 5. CARLA 공식 소스 의미

Canonical [CARLA 0.9.16 Radar.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Radar.cpp):

| physical source line | 의미 |
|---|---|
| 62–66 BeginPlay | 현재 actor 위치를 PrevLocation에 저장 |
| 68–90 PostPhysTick | 자기 속도 계산 → ray detection → 전송 |
| 94–98 CalculateCurrentVelocity | (RadarLocation−PrevLocation)/DeltaTime, 이후 PrevLocation 갱신 |
| 180–190 CalculateRelativeVelocity | sensor에서 hit까지의 단위방향으로 (target velocity−sensor velocity)를 내적; 0.01을 곱해 cm/s→m/s |

즉 raw velocity는 **시선방향 상대속도(radial velocity)**다. 양수는 그 방향의 분리/멀어짐, 음수는 접근이다. 전방 정적물체에 ego가 전진하면 보통 음수다. 시작/부착 시점에 두 위치 표본의 기준이 불연속이면 위치 차분이 커질 수 있는 구조다. 우리 run의 PrevLocation·서버 내부 계산값은 미기록이므로 발생 원인을 직접 입증한 것은 아니다.

[RadarData.h](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/sensor/data/RadarData.h)는 velocity/azimuth/altitude/depth를 float 필드로 전달한다. 프로젝트 bridge는 바이너리 배열 순서를 수동 해석하지 않고 이름으로 읽는다.

지원 증거: [CARLA issue #4974](https://github.com/carla-simulator/carla/issues/4974)의 2022-07-11 보고에서 spawn/시뮬레이션 시작 부근의 큰 velocity가 언급됐다. 다른 버전·다른 사용자 관찰이며 우리0.9.16 원인의 증명이나 공식 보장은 아니다. 해당 댓글의 filtering 제안은 채택하지 않았다.

## 6. 프로젝트 raw conversion 경로

- `src/autonomy/m3_sensor_bridge.py:25–76`: measurement stamp 보존, point.depth/azimuth/altitude/velocity를 이름으로 읽고 RadarDetection에 그대로 대입. cm/m 변환·부호반전·차분·ego 속도 가산·clamp 없음.
- `src/autonomy/m3_shadow_ingress.py:267–273`: dataclass를 asdict로 기록한다.
- `src/autonomy/adapters/m3_front_adapter.py:68–90`: 소비 결과를 JSONL로 보존한다.
- `src/autonomy/m3_raw.py:100`: raw radial speed이며 longitudinal relative speed가 아니라고 명시한다.

따라서 현재 Python 변환에서 속도가 수천 배로 증폭되는 계산 경로는 없다. 저장된 named tuple 이전의 native Radar binary payload는 별도 보존되지 않아 그 앞단을 byte-for-byte 비교한 것은 아니다. 단순 부호/좌표축 해석 차이는 수천 m/s의 크기를 설명하지 못한다.

## 7. 측정 transform / ego 상태와의 비교

[SensorData API](https://carla.readthedocs.io/en/0.9.16/python_api/#carla.SensorData)의 transform은 측정 당시 센서 pose다. 그러나 현재 bridge는 이를 읽지 않도록 설계했고 raw packet에도 없다. config의 static mounting이나 session spectator/spawn은 measurement transform이 아니다.

| 값 | 확인 결과 |
|---|---|
| 첫/둘째 Radar measurement world position | **NOT_RECORDED** |
| BeginPlay PrevLocation / first PostPhysTick RadarLocation | **NOT_RECORDED** |
| 실제 Radar displacement/dt | **계산 불가**; ego/static mount로 대신 만들어내지 않음 |
| 첫 frame의 actual GT speed | **NOT_RECORDED** |
| 첫 frame의 provider EgoState | 아직 생성되지 않음; static에서 provider update를 수행하지 않음 |
| phase | frame13441–13460 FRONT_NOT_ARMED,13461–13490 FRONT_ARMED_STATIC,13491부터 FRONT_ARMED_DRIVING |
| 제어 상태 | m1_adapter.py103–104에서 brake1 후20tick; Front static30tick 동안 새 throttle 명령 없음 |
| 첫 GT log | frame13491/time20.191299099475145s, speed0m/s |
| 첫 READY | frame13492/time20.241299100220203s, sensor speed0m/s; 이때 throttle1 주행 명령 시작 |

**같은 시각의 GNSS 근거:** static30개 좌표의 x=136.50137329008368m/y=-105.44943237304688m가 모두 같다. 29개의 수평 차분속도 모두0m/s. 첫 z0.2129824459552765m → 다음 z0.2135542631149292m는 소규모 수직 settling이며 Radar pose는 아니다. 이 결과와 brake/static phase는 차량의 수평 정지를 지지한다. 다만 첫 frame GT speed를0으로 채워 넣거나 순간적인 모든 움직임을 배제하지 않는다.

부수 관측: 같은 raw IMU의 frame13462 accelerometer에 `[54629.23046875,42142.63671875,-75.15423583984375]`m/s²가 있다. 원본을 유지한다. 이는 sensor startup 관련 가설의 참고 정황일 뿐 Radar와 동일 원인이라고 확정하지 않으며 이번에 IMU 분석/수정 범위를 확장하지 않는다. 주행 시 provider는 GNSS 차분속도/compass를 사용하고 accel 적분을 사용하지 않는다.

## 8. 안정 구간 sign 검토

같은 frame의 GT가 있는427 packet /18,388 detections를 비교했다. GT speed>1m/s의 진단 부분집합372packet /14,789detection은 **14,789개 전부 음수**다. >1은 near-zero rounding을 분리하는 설명용 구간이며 새 합격기준이 아니다.

전체 ego GT speed>0 구간에서도 701개의 아주 작은 양수가 있으며 최대0.0004871165m/s다. 따라서 ‘ego 전진 시 모든 detection은 언제나 음수’라고 일반화하지 않는다.

정적물체·순수전진 가정하의 비교식 `-ego_gt_speed*cos(altitude)*cos(azimuth)`과 실제값의 절대 잔차는 전체 matching구간 mean0.0333208203/P950.1133856232/max0.2514505406m/s다. 이는 tick 속도와 위치차분의 차이·회전/mount 영향 등을 포함하는 참고값이며 정확도 gate가 아니다. hit actor ID/target velocity/Radar full transform이 없어 개별 detection의 static object identity는 확정할 수 없다. 빈 도로 조건과 부호 패턴은 source convention에 **일치하는 정황**이다.

GT는 이 사후 평가에만 사용했다. raw radial velocity를 `relative_speed_mps=target−ego`라는 종방향 값으로 직접 변환하거나 production에 전달하지 않았다.

## 9. 원인 가설의 증거 수준

| 가설 | 판정 | 근거와 한계 |
|---|---|---|
| 시작/attachment 위치 기준의 불연속에 따른 자기속도 과도현상 | 가장 강한 **SUPPORTED hypothesis / 원인 미확정** | 첫40개만 동시 anomaly, 바로 다음부터0부근, 정지GNSS/phase, 공식 위치차분 구조; 실제 PrevLocation/measurement pose 없음 |
| CARLA의 모든 run에 보장된 첫-frame 특성 | 미확정 | 이 run과 community 사례만으로 항상 발생한다고 할 수 없음 |
| 부호/좌표계 오해가 큰 크기의 원인 | 근거 없음 | 안정구간 부호가 공식 식과 일치; 부호전환만으로 크기 설명 불가 |
| Python raw conversion 계산 오류 | 현재 source에서 지지되지 않음 | named field의 그대로 복사; 확대·단위변환 없음. native payload 독립 비교는 미실시 |
| 실제 대상/ego가 수천 m/s로 운동 | 지지되지 않음 | 빈 도로·brake·GNSS 고정과 불일치; 첫 frame target별 GT는 없음 |

## 10. 후속 정책 비교 — 전부 제안, 미구현

| 후보 | 장점 | 위험/결정 필요 |
|---|---|---|
| A 아무 처리 없음 | raw 원본 충실 | 이미 확인한 startup 값을 valid speed 관측으로 넘기므로 downstream 기본안으로 비추천. raw 저장은 계속 그대로 유지 |
| B startup warm-up | 생성 직후 speed 사용을 보류 | N값/해제조건 미정. 첫 N개라는 사실만으로 안정 보장 불가. 센서 전체 폐기는 geometry 정보도 잃음 |
| C velocity만 startup-invalid | depth/angle/raw 보존, 속도 신뢰도만 분리 | component validity와 해제조건을 별도 계약으로 정의해야 함. **추천 후보**, 아직 구현/채택 확정 아님 |
| D 물리 velocity validation | 향후 재발도 감지 가능 | target/ego 가능한 속도 및 오류모델 근거 필요; abs(v)>X를 사후 임의로 정하면 안 됨 |

추천 방향은 **C**, 필요 시 B의 명시적 startup 상태와 조합한다. raw packet의 structural validity와 velocity-derived observation의 semantic validity를 구분하고 값은 보존한다. geometry PASS가 곧 target association/거리 정확도를 보장하는 것도 아니다. 첫1개 삭제·clip·median·clamp·고정N warm-up 모두 이번에는 적용하지 않았다.

## 11. 추가 actual run 필요 여부 / 다음 행동 하나

**이번 B2C 분석과 정책 설계 단계에는 추가 bring-up을 요구하지 않는다.** 원인 확정에 충분한 transform evidence는 없지만, startup velocity를 무조건 valid로 전달하지 말아야 할 근거는 이미 있다.

향후 실제 검증이 별도 승인될 때의 최소 logging 후보: 첫 startup window의 원 measurement transform(world xyz/rotation,frame/timestamp), sensor spawn/attach 시각·frame과 진단용 pose, 같은 frame의 GT ego velocity/applied control을 평가 sidecar에 분리한다. 진단 GT pose를 production WorldState 입력으로 넣지 않는다. 첫 measurement와 둘째 measurement 위치만으로는 첫 계산의 **BeginPlay PrevLocation**을 복원할 수 없으며 서버 내부 초기값을 직접 증명하려면 별도 instrumented evidence가 필요하다는 한계도 남긴다. 지금은 logging 구현이나 서버 계측/재실행을 요청하지 않는다.

**다음 작업 딱1개: Radar raw 보존과 velocity-derived observation의 startup validity를 분리하는 오프라인 계약을 설계·검토한다.** detector/association/필터 구현은 그 전까지 시작하지 않는다.

최종 상태: **M3-B2C Radar startup velocity semantics reviewed offline; startup transient suspected, root cause unconfirmed; no filtering or additional actual run.**

## 12. 종료 무결성 확인

원본 성공run42개, 과거BLOCKED각16개 해시 불변. 기존654 PASS 검증 source109개 및 이번 시작 시점 source/scripts/tests/config111개 불변(후자에는 기존untracked2개 포함). unrelated modified1+untracked52의53개 해시 불변. 파생CSV 행수457/40/30 및 detection 합계19,606 확인, JSON parse PASS. 이는 오프라인 자료 일관성 확인이며 새 unittest/Windows·WSL 회귀를 실행한 결과가 아니다.

main/remote main은 checkpoint7babf322… 일치, staged0. 현재 modified4(이번문서3+기존unrelated1), untracked53(이번보고서1+기존52). 분석용results는기존ignore정책하에로컬보존. 이번 B2C 문서와 분석 결과는 push하지 않았다.

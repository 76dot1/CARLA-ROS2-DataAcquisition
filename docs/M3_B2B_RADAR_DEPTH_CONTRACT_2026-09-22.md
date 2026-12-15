# M3-B2B-V — CARLA Radar geometry-aligned validation contract

**M3-B2B Radar depth validation contract corrected and offline verified.**

**Actual Front RGB/Radar raw collection remains NOT_VERIFIED.** 이번 CARLA 실행/API/actor 생성/actual rerun0. 두 historical BLOCKED 및 actual driving NOT_RUN 유지. M2 COMPLETE/별도 mild curve 실제1회 PASS 유지.

## 원래 가정과 실제 증거

기존 `radar_detection_error`는 `0 <= depth_m <= range_m`을 검사했다. 최초 B2B frame17892는 offending value 미기록 상태로 BLOCKED이며 후처리 TypeError도 남아 있다. 진단 재실행 `m3b2b-20260922-front-empty-diagnostic-02`는 static frame14316에서 같은 계약으로 BLOCKED됐다. 두 run의 제어주기0 및 원래 판정을 바꾸지 않는다.

진단 재실행 sensor140/index38/packet40의 실제 tuple:

| 값 | 기록 |
|---|---:|
| configured range | 60m |
| depth | 60.12261199951172m |
| azimuth | -0.11446261405944824rad |
| altitude | -0.0115045215934515rad |
| velocity | 0m/s |
| sensor-local forward projection | 59.72523525630811m |

이 값은 새 오프라인 regression fixture다. 과거 run 재평가 PASS 또는 실제 수집 완료를 의미하지 않는다. 첫 run의 미기록 값을 이번 tuple로 대체하지 않는다.

## 공식 source 확인

CARLA tag **0.9.16**을 기준으로 확인했다(아래는 GitHub의 1-based line).

- [Radar.cpp L111–139](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Radar.cpp#L111-L139): half FOV의 tangent와 Range로 횡/수직 반경을 계산하며, local endpoint는 `(Range, MaxRx*Radius*Cos, MaxRy*Radius*Sin)`이다. 센서 rotation을 적용해 world로 옮긴다.
- [Radar.cpp L155–174](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Radar.cpp#L155-L174): 센서 X/Y/Z축을 기준으로 azimuth/elevation을 구하고, OutHit.Distance를 cm→m 변환해 radial depth로 기록한다.
- [RadarData.h L25–33](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/sensor/data/RadarData.h#L25-L33): depth/angles/velocity는 float32 payload다.
- [공식 Radar 설명](https://carla.readthedocs.io/en/0.9.16/ref_sensors/#radar-sensor)은 range를 최대 측정/raycast 거리로 요약한다. [Python API](https://carla.readthedocs.io/en/0.9.16/python_api/#carla.RadarDetection)는 depth를 센서부터 detection까지의 거리, angles를 rad로 설명한다. 문서의 짧은 range 설명에서 구면 반경 상한을 추론하면 실제 endpoint 구현과 다르다.
- [manual_control.py L960–971](https://github.com/carla-simulator/carla/blob/0.9.16/PythonAPI/examples/manual_control.py#L960-L971)의 pitch=altitude/yaw=azimuth 회전 표시와도 전방 성분 `d*cos(h)*cos(a)`가 일치한다. 표시용0.25m offset은 validator에 사용하지 않는다.

센서 좌표계의 전방 거리이므로 Route tangent, ego yaw, GT transform은 필요하지 않다. 사선의 radial depth가60m보다 크다는 이유만으로 invalid인 것은 아니다.

## 채택한 계약

후보 A를 채택했다:

```text
c = cos(altitude_rad) * cos(azimuth_rad)
forward_depth = depth_m * c
0 <= forward_depth <= range_m + epsilon
epsilon = max(1e-6 m, (8 * 2^-23) * range_m)
```

c>0에서 tolerance 없는 A는 후보 B `depth <= range/c`와 동등하다. tolerance까지 정확히 맞추려면 B의 허용분은 `epsilon/c`여야 하며, 동일 epsilon을 그대로 더한 B와는 경계에서 다르다. A는 작은 cosine으로 나누지 않으므로 구현과 비교가 단순하다.

유한 depth/azimuth/altitude/velocity, depth>=0, 기존 azimuth[-π,π]/altitude[-π/2,π/2], identity 검사는 유지한다. 추가로 현재 RadarSpec의 FOV<180°와 양의 forward endpoint에 맞춰 **abs(azimuth), abs(altitude) < π/2**를 요구한다. 직각/후방 ray는 `NON_FORWARD_RAY`로 거부한다. 이 guard는 직각에서 cos가 작은 양수로 계산되어 임의의 큰 depth를 허용하는 문제를 피한다. 0 depth도 비전방 각도의 예외로 쓰지 않는다.

각도와 configured FOV consistency를 검토했지만 이번에는 정확한 elliptical footprint 검사를 추가하지 않았다. 실제 fan은 두 FOV로 만든 타원형 영역이며 단순 사각 angular bounds만으로 전체 fan membership을 보장하지 못한다. 이번 수정은 **기존 각도 domain + 필요한 전방 조건 + depth의 전방 상한**에 한정된다. 모든 FOV/방향의 센서 모델 검증이나 full cone membership 검증으로 주장하지 않는다. 현재 실제 사양H30°/V10°는 변경하지 않는다.

## Numerical tolerance

- absolute floor: **1e-6m**.
- relative factor: **8×2^-23 = 9.5367431640625e-7**.
- range60m에서 epsilon **0.000057220458984375m**, 약0.0572mm.

CARLA의 float32 depth/angle 저장과 cosine 투영의 여러 반올림 단계를 위한 작은 예산이다. Python float64 epsilon만 적용하면 원래 float32 payload의 반올림을 놓친다. 실제 관측0.122612m를 수용하려고 epsilon을 맞춘 것이 아니다. 기록 tuple은 epsilon 없이도 forward59.725235m로 통과한다. 현재 H30°/V10°의 ray endpoint를 독립 Cartesian 방식으로 생성하여 float32로 저장한96개 조합을 검증했다. 전방축1mm 초과는 계속 FAIL한다. 이 예산은 모든 FOV/세계좌표/Unreal 물리 오차의 보장 상한은 아니다.

## 최소 코드 변경 및 진단 보존

- `src/autonomy/m3_raw.py`: 공유 검사 함수의 depth 의미 수정, named tolerance와 비전방 guard 추가.
- `tests/test_m3_b2b_recovery.py`: 범위 실패 fixture를 사선 endpoint+1mm로 변경, depth endpoint/서명있는 velocity 검사는 유지. 옛 global angle 끝점을 valid로 기대하던 테스트를 전방 각도로 바꾸고, 원래28,561조합 테스트를 예상 geometry 차이 검증으로 변경.
- `tests/test_m3_radar_geometry.py`: 신규23개 테스트.

bridge와 collector는 원래 같은 `radar_detection_error`를 사용하므로 호출부/adapter/runner/finalization 변경 없음. offending field/value/index, packet-level 전체 거부, PARTIAL, primary/secondary 구분 및 cleanup 코드는 그대로다. production 변경은 위 m3_raw.py 하나뿐이다. Localization/Controller/Route/Behavior/센서config/queue/history/window는 변경하지 않았다.

## 조합 비교 결과

기존 predicate의 source 사본과 변경 전 테스트를 새 evidence 폴더에 보존했다. 원래 grid에는 유효한 사선 각도 샘플이 없어 별도 확장 grid를 추가했다. 비교기는 예측한 분류 밖의 차이를 assertion으로 거부한다.

| 분류 | 기존13^4 grid | 확장 grid |
|---|---:|---:|
| 전체 | 28,561 | 3,780 |
| still valid | 32 | 225 |
| still invalid | 28,081 | 2,880 |
| newly valid: geometric radial length | 0 | 330 |
| newly valid: rounding allowance only | 0 | 3 |
| newly invalid: non-forward ray | 448 | 342 |

rounding-only3개는 angle0/depth60.00001m의 velocity3종이다. newly invalid는 과거 domain이 허용했지만 양의 forward ray에 해당하지 않는 직각/후방 각도다. finite/type/음수/identity 등 다른 검사 완화는 없다. 이 숫자는 합성 조합 수이며 실제 detection 빈도나 정확도가 아니다.

## 오프라인 검증

| 실행 | 결과 | elapsed |
|---|---:|---:|
| 신규 Radar geometry | 23/23 PASS | 0.001s |
| recovery diagnostics/finalization | 33/33 PASS | 0.096s |
| B2B bring-up | 23/23 PASS | 0.050s |
| B2A ingress | 66/66 PASS | 0.047s |
| B1 collector | 61/61 PASS | 0.028s |
| M3-A | 50/50 PASS | 0.012s |
| final capture | 15/15 PASS | 0.302s |
| M2 coordinates/localization/shadow | 12/27/20 PASS | 각각0.001/0.005/0.183s |
| Windows Python3.12.14 전체 | **654/654 PASS** | 5.763s |
| WSL Ubuntu22.04.5/Python3.10.12 전체 | **654/654 PASS** | 39.347s |

모든 exit0, 이번 최초 실패0. 신규 tests에는 actual tuple의 validator/bridge/collector 통과, tuple/frame/time 보존, 같은 ray endpoint 초과·negative·NaN/Inf·invalid angle/type 거부, float32 경계, A/B 동등성, 전체 packet 거부와 offending diagnostics, sensor/config identity 보존을 포함한다. 관련 기존307개 PASS. 전체 suite는 기존631+신규23=654이며 Windows/WSL 수집·실행 수가 같다.

실행 명령: Windows는 source/tests PYTHONPATH에서 `python -m unittest <module> -v` 및 `python scripts/run_tests.py`; WSL은 기존 `/home/taeho/.venvs/carla-project/bin/python scripts/run_tests.py`. CARLA package 설치·서버·API 실행 없음.

## 역사·증거·다음 단계

증거 폴더: `results/m3/m3b2bv-offline-20260922/`. 기존/새 contract 조합 분류는 `contract-comparison.json`, 실행은 `new-tests-01.log`, 관련 module logs, `windows-tests.log`, `wsl-tests.log`; 최종 소스/보존 해시는 `verification.json`에 기록한다.

최초 B2B 원본16개, diagnostic rerun 원본16개의 manifest hash 불변. 과거 depth<=range 계약과 두 BLOCKED/제어0/첫 offending 미기록/두 번째 offending tuple/최초 TypeError/PARTIAL 기록을 수정하지 않았다. 이번 fixture PASS는 과거 run PASS가 아니다.

**동일 B2B actual bring-up 1회를 별도 승인 후 진행할 수 있는 오프라인 준비 상태다.** 새 depth 계약의 actual end-to-end 수집/Camera view/정상 FINAL은 아직 미검증이며 다른 packet 또는 lifecycle 문제가 나타날 수 있다. 다음 행동은 이 변경을 검토하여 동일조건 actual bring-up1회 승인 여부를 결정하는 것 하나다. 이번 commit/push/staging/Notion/actual rerun0.

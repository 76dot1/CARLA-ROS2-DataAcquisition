# 그림·그래프·영상 계획 — 아직 제작하지 않음

[INFERENCE] 목적은 설명할 자료를 정하는 것이다. 아래 “새로 필요”는 다음 단계 제안이며 이번에 슬라이드 디자인·영상 촬영·CARLA 실행을 하지 않는다. 도식은 **설계/구현/실제 검증** 상태를 각각 표시한다. 기존 [발표 근거 계획](../../PRESENTATION_EVIDENCE_PLAN.md)의 같은-run 화면·수치 연결 원칙을 따른다.

| 자료 | 발표 목적·전달 문장 | 기존 source/존재 | 새로 필요한 것·주의 |
|---|---|---|---|
| 1 전체 architecture | “판단과 제어, 평가를 분리했다.” | 05 입출력 표·07 실제 코드 | 현재 코드 기준 도식; GT 화살표를 정상 판단과 분리 |
| 2 목표 scenario | “직선 lead 조합과 도시 ego-only는 다른 검증이다.” | 각 scenario config·08 | 두 줄 시나리오 schematic. 미실행 곡선 lead를 actual 그림에 넣지 않음 |
| 3 Town02 route | “한 번 좌회전으로 A에서 B로 연결된다.” | urban candidate/reference의213점·road/lane/junction | 정적 경로 그림은 새로 제작 필요; 센서 관측 영상으로 표시하지 않음 |
| 4 sensor placement | “RGB는 의미, Radar는 거리, GNSS/IMU는 자기 상태.” | front_specs와 mount | 방향·FOV90/30·내부좌표를 표시. 연구160°/좌측센서를 Urban live에 섞지 않음 |
| 5 data/time flow | “현재 받아도 오래된 측정은 새 관측이 아니다.” | Stamp·scheduler·cache·05 | simulation time과 monotonic time 두 축; source 보존 |
| 6 lead association 예 | “같은 camera bbox와 같은-frame Radar점이 연결된다.” | RED512 raw events의 RGB/Radar·진단 자료, 기존 detector 결과 | 저장 원본과 기존 bbox/point만 사용해 source 일치 확인 후 파생 overlay 제작. 새 추론 금지 |
| 7 signal ROI 예 | “색은 RGB에서, 관련 위치는 지도에서 얻는다.” | RED512 roi/ 및 event BGRA, signal actual 보고 | 해당 원 frame/time의 원본+ROI 짝을 확인해야 함. Urban 해당 B frame 이미지가 항상 남아 있다는 가정 금지 |
| 8 Urban 실제 순서 | “A 정지·재출발→회전→B 정지의 제한된 연결이다.” | control 기록·assessment·소수 저장 RGB | 완전한 구간 영상 보유 미확인. 현재는 근거 timeline 도식; 미보유 장면을 합성 actual로 대체 금지 |
| 9 FAIL→fix→actual | “관측 준비와 제어 활성화를 분리했다.” | boundary 보고, U2 control5190–5193 | 전후 경계 도식 1장.13918 RGB 없는 점 표시 |
|10 일정 | “남은 기간에는 범위와 설명·재현을 정리한다.” | Orientation5/9/15주차,04 | 완료/freeze/제안 색 구분; 추가actual 자동 약속 금지 |
|11 성과 matrix | “구현·offline·actual을 별도 열로 본다.” | 02 행렬 | 본편6행으로 압축, 세부는 부록 |
|12 남은 조건 | “성과와 열린 문제를 함께 기록한다.” | overshoot/UNKNOWN/PAUSED/NOT_RUN | 한계 4개 정도로 압축; 긴 새 milestone 만들지 않음 |

## 지금 존재를 확인한 M1 발표자료

폴더 [docs/evidence/m1-final-2026-09-15](../../evidence/m1-final-2026-09-15/):

- [carla-N1-driving.png](../../evidence/m1-final-2026-09-15/carla-N1-driving.png), [carla-minus05-recovery.png](../../evidence/m1-final-2026-09-15/carla-minus05-recovery.png): 기존 실제 캡처. **M1 GT 주행** 표기 필수.
- [normal-speed.svg](../../evidence/m1-final-2026-09-15/normal-speed.svg), [normal-lateral.svg](../../evidence/m1-final-2026-09-15/normal-lateral.svg), [offset-recovery.svg](../../evidence/m1-final-2026-09-15/offset-recovery.svg): 기존 보고서의 속도·횡오차·회복 그래프.
- [ctrlc-flow.svg](../../evidence/m1-final-2026-09-15/ctrlc-flow.svg), [index.html](../../evidence/m1-final-2026-09-15/index.html): 중단 실패·보완 흐름과 기존 모음.

이번 단계는 파일 존재와 해당 보고서 대응을 확인했다. 최종 삽입 전 축·단위·run label·해상도·잘림의 시각 검수가 필요하다. 오래된 M1 그림을 센서 M2나 Urban 실제 화면으로 이름 바꾸지 않는다.

## 최신 RGB 자산의 정확한 한계

[ACTUAL] Urban 로컬 `results/m3/m3urban-20261002-ego-only-02/first-image/00004476.bgra`는1280×720, source4476/time8.048104416579008s의 첫 이미지다. `samples/00004505.bgra`, `samples/00004985.bgra` 등 일부 표본과 front 수집 원본이 있다. **첫 이미지가 B 정지 장면은 아니다.** 전체90° 회전·B정지 영상이 이미 만들어졌다고 말하지 않는다.

[ACTUAL] RED512 로컬 `results/m3/m3combined-20260930-red-moving-lead-512-01/first-image/first-preview.png` 및 events12656/12791/12916/13112/13153/13236/13257 BGRA·ROI 자료를 근거 후보로 확보했다. 이는 **RED512 run 자료**이며 Urban의 신호B로 전용할 수 없다. 원본 BGRA는 일반 발표 앱에서 바로 표시되지 않으므로 추후 승인된 자료 제작에서 복사본을 PNG로 변환하고 frame/time을 붙여야 한다.

[INFERENCE] 계획 발표에서는 기존 M1 화면1장+현재 코드 도식+Urban 수치 timeline으로도 설명 가능하다. 중간 발표의 영상 산출물은 실제 보유 확인과 별도 제작 범위를 결정한다. 예쁜 시연을 위해 이번에 새 actual을 시작하지 않는다.

## 모든 시각자료의 하단 표기 규칙

`[ACTUAL/OFFLINE/CODE/INFERENCE] / run 또는 source / frame·time(해당 시) / 단위 / 제한 범위`.

GT box·GT gap은 평가 overlay라고 표시한다. sensor-derived bbox와 색을 다르게 한다. 도식의 화살표는 코드 연결, 영상은 실제 관측, 그래프는 해당 run 수치다. 하나의 실제 장면 위에 다른 run의 수치를 올리지 않는다. 모델 RGB에 그림을 넣었다고 설명하지 않으며 제작하는 overlay는 관찰용 파생물이다.

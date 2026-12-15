# M1 발표 증거 — 2026-09-15

정상3/3·초기 편차2/2·실제 Ctrl+C보완후1/1 PASS. Town02 약90m 거의 직선 경로 한정. [최종 보고](../../M1_FINAL_VALIDATION_2026-09-15.md), [전체 표와 HTML](index.html), [정밀 수치/원본 해시](summary.json).

## 원본 기반 그래프

정상3회 및 ±편차 각1회의 samples.jsonl 전체를 사용했다. 임의 구간 제거·수치 선택·평활화 없음. 가로축은 simulation elapsed time(s), 속도 그래프 세로축 m/s, 횡오차 세로축 m이다. 정상 속도 그래프의 목표선은 각 샘플 target_speed_mps이며 종점 감속도 포함한다. 순항 MAE 집계는 기존 평가 함수의 구간을 그대로 쓴다.

![정상3회 목표/실제속도](normal-speed.svg)

![±0.5m 횡오차, 전체 및 시작5초 확대](offset-recovery.svg)

![정상3회 횡오차](normal-lateral.svg)

![실제 Ctrl+C 실패에서 보완 및 PASS까지](ctrlc-flow.svg)

## 같은 실행의 실제 CARLA 캡처

![N1 주행](carla-N1-driving.png)

N1 final-20260915-N1 / frame3033 / 경과5.00s / 속도5.772024m/s. 원본 run/frames/00003033.png. 약5초 주행 장면이라는 기준으로 선별했다.

![음의 편차 복귀 중](carla-minus05-recovery.png)

-0.5m manual-20260915-offset-minus05-01 / frame2145450 / 경과1.70s / 속도4.976253m/s / 횡오차-0.256117m. 원본 run/frames/02145450.png. ±0.25m 진입 직전 장면이며 이 한 화면으로 복귀 성능을 판정하지 않는다. 수치와 시간 그래프가 판정 근거다.

두 파일은 원본 복사이며 화면 조작·합성·주행 재실행 없음. 원본 이름/시각/SHA256은 summary.json에 있다. 전체 촬영 이미지와 원본 JSONL은 results/m1/<run_id>/run/에 로컬 보존한다. GitHub에 대량 이미지/raw를 포함하지 않는다.

## 재계산 및 코드 출처

summary.json은 실행별 전체 정밀도, 파일 크기/해시, 평가 결과, 복원 결과, 원본 목록을 보존한다. 기존 정상3회 및 N2 준비FAIL의 작은 JSON은 ../m1-normal-2026-09-15/에 이미 있다. 이 폴더의8개 *-run.json/*-session.json은 ±편차와 Ctrl+C01/02 원본 사본이다. 저장소 줄바꿈 정규화 때문에 Git 체크아웃 바이트 해시는 로컬 원본 해시와 다를 수 있으며 JSON 내용으로도 비교한다.

정상/편차5회는 촬영 중단 보완 전, Ctrl+C02는 보완 후 코드다. source/config 해시 차이를 summary.json에 명시했다. 현재 Controller/PID/Route/평가/config는 유지됐다. 이 자료는 다른 PC에서 CARLA 설치 자체를 재현해 주는 패키지가 아니며, 원본 로그의 독립 재계산에는 로컬 로그 전달이 필요하다.

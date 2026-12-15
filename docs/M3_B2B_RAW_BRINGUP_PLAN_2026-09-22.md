# M3-B2B 첫 actual Front RGB/Radar raw Shadow — 실행 전 계약

2026-09-22, 결과 확인 전 고정. 실제 실행은 **m3b2b-20260922-front-empty-01 한 번**만 허용한다. FAIL/BLOCKED 후 수정·재실행하지 않는다. B2A code f538f21b1ef496fcfacb0e99dd9a675e1c6b0d76 / docs 1dfd2d2450abe8f9628e49c39357b19db72729a9 checkpoint 후 별도 미commit 작업이다.

## 목적과 불변 범위

Town02 기존 약90m Route/20kmh/offset0/N0/seed2042/GNSS+IMU/20Hz 동기/every-frame, 주변차량·보행자0/관련신호없음. 기존 M2ControlAdapter와 drive/Localization/Controller/Route/Entry Gate/정지1초/safety를 재사용한다. Front RGB/Radar는 raw 기록 전용이며 command/Behavior에 전달하지 않는다. detector/association/GT evaluator/lane-change는 없음. 기존 chase 영상은 비활성화하고 Front 선택 raw와 static PNG derivative로 evidence를 대체한다.

## 조건부 mount/config 확정

기존 vehicle.lincoln.mkz_2020 생성 후 **정적 local bounding-box 8 corners**에서 max-x/roof를 읽는다. RGB(1.5,0,2.0),rotation0/0/0,1280×720,FOV90,sensor_tick0,lens_k0/lens_kcube0. Radar(max-x+0.10,0,0.8),rotation0/0/0,FOV30×10,range60m,1500pps,sensor_tick0. 지원 속성·생성 후 actual attributes를 비교하고 전부 기록한다. roof≥2.0 또는 front-x 범위 이상, unsupported/mismatched attribute이면 주행 전 BLOCKED. simulator GNSS/IMU N0가 환경센서 무오차라는 뜻은 아니다.

30 static ticks 동안 brake 유지/GNSS·IMU callback도 소비한다. provider/control은 아직 시작하지 않는다. 정지 RGB 원본의 파생 PNG를 실제로 열어 hood/roof 가림·도로/수평선·전방교통 영역을 검사하고 mount-review.json에 근거를 기록한다. 불량/180초 검토 timeout이면 출발하지 않는다. 같은 실행에서 mount/spec을 바꾸지 않는다.

## 고정 수집/운영 예산

F=Front listen 직전 snapshot frame. 미armed prepare20tick은 FRONT_NOT_ARMED로 기록한다. static30tick은 FRONT_ARMED_STATIC, 이후는 FRONT_ARMED_DRIVING이다.

- 원 RGB 저장 window: F+10..11 정지2장, F+60..79 주행20장. 총22장,81,100,800bytes(77.34375MiB). 결과에 따라 window를 옮기지 않는다.
- 실제 metadata/Radar named raw는 모든 accepted packet에 기록. Camera 원본은 window 밖에 저장하지 않는다.
- 원본은 BGRA8, 정지 preview PNG는 파생물. RGB live completed-write counter/ledger/inventory/file SHA256/count/bytes를 final drain 이후 독립 비교한다.
- ingress32packet/96MiB(raw payload credit); B1 각16frame; writer pending4images/14.0625MiB. 전체 Python/native RSS 상한이라는 뜻은 아니다.
- Radar packet 상한256detections, callback 진단 queue512, metadata24MiB 상한. 운영 보호값이며 sensor 성능/정확도 기준이 아니다.
- publication wait2s, quiescence5s, late window0.5s, consumer join10s. 실제 지연 성능 허용치를 확정한 것이 아니다.
- raw+metadata+PNG+GNSS/IMU/control/GT/결과를 포함한 실행 evidence **200MiB 이하**. 충분한 예산 여유가 있지만 최종 실제 합계도 검사한다.
- 기존 drive wall deadline300s/simulation2400cycles 유지. static 정지 단계는 별도 기록한다.

## 고정 PASS 조건

1. Front RGB/Radar actor 생성,requested/actual config 보존,static Camera view PASS.
2. 두 sensor 실제 raw 수신>0,원 source/frame/timestamp 보존,malformed/GT 오염/정상 중복처리0.
3. callback accounting,packet accounting,ingress bounded/no failure/no silent drop. B1 summary 저장.
4. 선택22장 누락0,writer acknowledgment=live ledger=inventory=실제raw 파일 count/bytes/hash,종료경계 이후 raw0,총예산PASS.
5. 기존 sensor-only control/route completion/Entry Gate/GT·sensor 각각1초정지/충돌0. Front backlog가 control을 막으면 infrastructure FAIL.
6. bounded stop/seal/quiescent/drain/finish,JSON 저장·재parse,cleanup/독립settings·weather·view복원PASS,actor0.
7. 전용server 정상종료exit0/port release 확인 전에는 최종 PASS를 선언하지 않는다.

same-frame pair 비율은 진단이며 hard threshold가 아니다. 원 simulation time와 monotonic arrival을 서로 빼서 카메라 latency라고 부르지 않는다. frame lag,arrival order,pair 공급률,queue wait를 구분한다. startup/tail 미수신은 전체 armed frame registry와 B1 gap을 함께 제시한다.

## 세션/종료 순서

process/port0→canonical fresh server 최대1회→독립 snapshot→필요시 명시Town02 load1회→독립async/null/rendered/actor0→즉시preflight→M2 prepare→Front listen/static mount 확인→주행1회.

sensor termination frame 고정→최대0.5초 late admission(추가tick없음)→Front stop→seal→active callback0→worker ingress drain→B1 finish→writer drain/audit→Front 및 기존 actor destroy→기존M2 settings/weather/view복원→독립post snapshot→전용server종료. 새 world settings repair/restart/2번째 실행은 하지 않는다. partial prepare/worker failure도 정리·partial JSON 보존을 시도하며 성공으로 위장하지 않는다.

실제 run 전 신규/관련/Windows/WSL 오프라인 PASS와 현재 source hash를 보존한다. B2B 코드/결과는 사용자 검토 전 commit/push하지 않고 Notion도 수정하지 않는다. 성공 해석은 **Actual RGB/Radar raw collection verified**까지이며 Perception verified가 아니다.

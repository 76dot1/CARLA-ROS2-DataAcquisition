# 결정 이력 (기존 기록을 삭제하지 않고 누적)

## 2026-09-22 — M3-B3B0 detector 후보 추천 / 설치 미실행

완성 가능성·라이선스·의존성·디버깅을 비교하여 Primary RF-DETR Nano(rfdetr1.10.1 검토 기준), Fallback torchvision SSDLite320 MobileNetV3 Large COCO_V1을 추천한다. RF Nano의 code/weights Apache-2.0과 SSDLite의 code BSD/weights별 조건 미확인을 구분한다. YOLO26n도 비교했으나 AGPL/Enterprise 배포 판단 부담을 반영했다. 추천은 실제 CARLA 적합성 검증이나 설치 실행 승인이 아니다.

첫 역할은 RGB→원영상2D bbox만이며 car 필수, truck/bus/motorcycle desired다. Raw1280×720과 native384 inference를 분리하고 원좌표·frame/time을 유지한다. WSL Python3.10 별도 환경/PyTorch 기본 추론을 우선 제안한다. Camera20Hz와 detector20/10Hz 후보, raw수집threshold와 production confidence를 분리하며 canonical 값은 calibration/holdout 후 결정한다. Custom training/association/Behavior는 포함하지 않는다.

[공식 출처·라이선스·환경·측정계획](M3_B3B0_DETECTOR_SELECTION_2026-09-22.md). 모델/weights 설치·다운로드·inference·새 테스트·CARLA·Notion0. 설계 문서는 미commit/미push이며 Actual vehicle detector inference=NOT_IMPLEMENTED/NOT_RUN이다.

## 2026-09-13 M1 계획 v1

사용자 구체화 요청에 따라 본체 고정 경로 추종+종점 정지+로그/평가+렌더링 증거로 최소 범위를 정의했다. 기존 decide에는 종점 접근 감속이 없고 본체 adapter는 미구현이므로 두 경계를 명시. 제안 수치는 M1_MINIMUM_PLAN.md에 고정 전 목표로 기록, 실측 성공이나 수업 합격 기준으로 표시하지 않는다. 명목3회 외 좌우 편차2회/중단1회로 검증을 구분한다. M1 코드·설치 착수 없음.

## 2026-09-12 1C 통과 후 D1 우선 유지

실제 WSL→Windows 제어와 RGB 스트림 반복·중단 정리·서버 재시작 연결 통과. 이번 최소 부하에서 D2 전환 근거를 발견하지 못했다. D1 최종 확정은 보류하고 ROS2/SR 및 본체 폐루프 검증을 구분한다. 설정 복원은 문자열 출력이 아닌 실제 속성 비교로 판정한다. 관찰용 RGB 이미지/로그는 발표 증거로 보존하되 M1 완성·센서 인식으로 표현하지 않는다. 상세 D1_1C_RESULT.md.

## 2026-09-06 D001: 연결 폴더를 루트로 유지

결정: 현재 Codex 폴더에서 M0를 수행. 이유: 로컬 빈 폴더로 읽기/쓰기와 터미널 접근 확인. 대안: carla-autonomy 하위 폴더 생성은 불필요하여 하지 않음. 조건: 향후 기존 파일/타 작업 변경은 매번 재확인.

## 2026-09-06 D002: 표준라이브러리와 src 구조

결정: dataclass, unittest, JSON으로 시작. 번들 Python3.12.14 사용, 별도 설치 없음. 핵심 코드는 >=3.10 문법. 이유: CARLA/GPU 없는 M0 검증. 대안: pytest/패키지 설치는 현재 불필요. config.py를 추가해 CLI와 테스트가 같은 설정 검증 로직을 공유. 조건: CARLA Python 조합이 정해지면 지원 문법/실행기를 다시 검토하고 기록.

## 2026-09-06 D003: 실제 실행을 보류하는 명시적 골격

결정: map/route/spawn 및 시나리오 위치를 null, adapter 동작은 NotImplementedError. 기본 설정 검사는 미설정 시 종료2. 이유: 검증되지 않은 위치/서버 연결을 성공으로 보고하지 않음. 대안: 임의 Town/좌표나 mock 연결 성공은 제외. 조건: M1 실제 지도와 경로 검증 후 채움. draft JSON은 OpenSCENARIO 성과가 아님.

## 2026-09-06 D004: 제약 결합 및 내부 좌표

결정: 같은 경로 앞 차량/신호/기본 속도 상한의 최솟값, 모든 이유 보존. 오른손 m/m/s/s/rad, 출처와 입력 시간 유지. 이유: if/elif 우선순위가 다른 정지 조건을 가리지 않게 함. 대안: 완전 planner/controller는 M0 범위 초과. 조건: 상수와 제동 상한은 mock 제안이며 M1 이후 실제 동역학/제어 검증 필요.

## 2026-09-06 D005: 버전 선정과 수업 의무 미확정

결정: 학교 환경 확인 전 전체 호환 조합 선정/설치 보류, ROS2와 OpenSCENARIO 통합 계획 유지. 이유: PDF 예제와 필수사항 구분, 현재 GPU 메모리 불확실, 버전 문서 차이. 대안: 독립 최신 버전 설치/Autoware 임의 제외는 채택하지 않음. 조건: 교수님 필수 요구 및 학교 이미지 확인 후 변경 기록.

## 2026-09-12: 발표용 시각자료를 개발 기록에 통합

사용자 요청으로 docs/PRESENTATION_EVIDENCE_PLAN.md를 기록 방침으로 채택. 현재는 환경/진행/시스템 경계/1A 문제 해결 근거를 정리하고, 후속 승인된 M1/M3/M4 실제 시험에서 렌더링 장면·같은 실행의 로그·정량 결과를 확보한다. 설계/구현/단위 검증/실제 검증을 구분한다. 별도 GUI 선행 개발은 제외하고 사후 그래프·영상 대응을 우선한다. M0~M5 목표와 입력/제어 구조는 바꾸지 않는다. 1C 논의·실행은 현재 보류. 도식·영상 제작 및 시험 실행 자체는 이번에 수행하지 않았다.

## 2026-09-06 D006: Git 소유권 경고의 국소 처리

결정: 사용자 연결 루트에만 git -c safe.directory=<root> 명령 옵션 사용. 이유: 호스트 소유자와 로컬 샌드박스 실행 계정이 달라 새 저장소도 소유권 경고 발생. 대안: 전역 safe.directory/작성자 변경은 하지 않음. 조건: 번들 Git 경로가 변하면 재발견. commit/remote/push는 현재 수행하지 않음.

## 2026-09-10 D007: 기본 방향 A 선택 및 D005 준비 관점 갱신

결정: 기본 추진 방향 A: CARLA + Python 직접 구현 + ROS2 + OpenSCENARIO. 목표와 스택 방향을 선택한 것이며 호환 버전·OS·설치 방식이나 실제 통합 성공을 확정한 것은 아니다.
목표: CARLA 환경에서 경로 추종·신호 대응·전방 차량 대응을 위한 판단·제어 로직을 직접 구현하고, ROS2와 OpenSCENARIO를 연동하여 반복 가능한 시나리오에서 직접 구현한 로직의 성능과 개선 효과를 정량적으로 평가한다.
이유: 사용자가 직접 구현·개선 평가 목표를 명시하고 문서 반영을 승인했다. 조교도 A 같은 구성이 괜찮다는 의견이다. 기술적 호환성/최종 결과물 완성 승인은 아니다.
대안: B(CARLA+ROS2+Autoware+OpenSCENARIO)는 미채택 대안으로 보존. 직접 기여 목표에 따른 선택이며 B 성능/구축 비용을 실증 비교하지 않았다. Autoware 도입 가치는 기능·통합 이점 대비 구축/통합 난이도·기간·직접 기여·분석 가능성·수업 적합성으로 재검토한다.
변경: 필수 도구 확인을 주요 차단 조건으로 두던 D005 관점을 갱신한다. 프로젝트 목표와 직접 구현 범위 확인 → 사용할 소프트웨어 스택 결정 → 각 프로그램의 호환 버전 조사 → OS/실행 환경 결정 → 필요한 설치 승인 → M1 실제 실행.
보존: M0 결과, F1~F5와 운영/제외 범위, M0~M5 구조. M2~M4 세부 조건은 후속 결과에 따라 별도 근거 기록 후 수정 가능.
미해결: CARLA 서버/클라이언트/Python 조합, ROS2 연결 방식, ScenarioRunner/OpenSCENARIO 지원 조합, OS/설치 방식, 실행 장비, 최종 센서 인식 및 Ground Truth 사용 범위, 실제 제출 날짜·평가 세부 사항·AI 사용/공개 규정은 미정이다. 초기 Ground Truth는 긍정 답변, Humble은 권장 후보. 설치 승인은 별도다. D001~D006은 과거 결정으로 보존한다.

## 2026-09-10T18:31:11.177759+09:00 설치 없는 호환성 조사

결정: A 목표와 M0~M5를 유지하고 0.9.16/Python3.10/Humble/SRv0.9.16/XML1.0을 우선 검증 후보로 기록한다. 이유: 명시된 CARLA/SR 대응 및 Python/ROS 지원 조건의 교집합. 대안: native ROS2 연결, 이전0.9.15, 별도 bridge는 각 제약과 함께 조사 문서에 보존. 미해결: 장비, ROS2 연결, 전체 의존성, 실제 통합. 버전/OS 최종 채택 결정 아님.

## 2026-09-10T19:20:54.365739+09:00 집 데스크톱 검토

결정: 학교 장비만 기다리지 않고 집 데스크톱을 실행 장비 후보로 검토. 이유: 사용자 제공 사양과 제한된 프로젝트 범위. 선택 제안: Windows 유지 시 D1 분리안, OS 경계 감소 우선 시 D2 Ubuntu 단일환경. 버전/OS 최종 채택 아님. A1 통신계층 우선 제안 유지. 미해결: 실측 환경, 사용자 OS 선호, 전체 의존성 및 실행 검증. 소유자/사용기간 문의를 새로운 차단 사항으로 추가하지 않음. 설치 승인은 별도.


## 2026-09-10: D1 우선 선호와 조건부 D2 전환
사용자 요청에 따라 Windows CARLA + WSL2 Ubuntu22.04(Python3.10/Humble/SRv0.9.16)를 우선 검증 후보로 계획. D1 최종 확정/설치 승인은 아님. docs/D1_VALIDATION_PLAN.md에 D: 중심 배치, 최소 연결→제어/스트림→반복→M1→ROS2/SR 검증 순서를 기록. Windows 내부 대조 시험과 WSL 경계 실패의 재현 근거로 중대한 호환성 문제를 판별해 D2 검토. 첫 실패/용량 부족/공통 의존성 문제만으로 전환하지 않음. D2 실제 부팅/디스크/드라이버 변경은 별도 승인. 점수 향상은 보장하지 않으며 직접 구현·통합·평가 증거 확보를 우선한다.


## 2026-09-10: D1 1차 설치 범위 구체화
계획 결정: 최소 연결 진단까지로 범위를 제한하고 공식 파일 총7.889 GiB(추가 패키지 별도)를 확인. 최신 디스크 C:27.28/D:161.45 GiB에 맞춰 1차 D:90/C:6 GiB 예산과 D:스왑4GB를 제안. Windows 진단은 확인된 기존3.12.14에 격리환경 사용, WSL 본체3.10 유지. 미확정 해제 크기는 승인된 다운로드 후 압축 목록으로 확인하고 예산을 넘으면 해제 전 중단. 모든 값은 계획이며 설치/설정 승인 아님. D1은 최종 확정하지 않고 D2 전환 근거 요구 유지.


## 2026-09-10: 승인된1A 실행 완료
사용자1A만 승인. Windows CARLA0.9.16과 기존3.12.14 기반 격리 client로 실제 연결 진단 PASS. M1본체/WSL호환성은 미검증. 초기 삭제 확인 실패는 get_actor 대신 최신 snapshot/현재 actor 목록을 함께 확인하도록 변경한 뒤 해결했고 원본 실패 보존. 지도 인자 결과를 믿지 않고 실제 map을 확인하여 API로Town02 로드. D1우선 후보 및D2전환 조건 유지.1B설치/시스템변경은 미승인.

## 2026-09-14 M1 종료 판정과 증거 유효성 보강

C 전 최소 수정 승인에 따라 주행 평가는 잠정 결과로 두고, 최종 충돌 회수·정리 결과·파일 저장을 거쳐 성공 여부를 확정한다. 실패는 이후 정상 단계로 덮어쓰지 않는다. 과거 충돌 진단은 구조/이벤트/환경을 확인해 연결 준비 조건으로 사용하되 현재 코드에 대한 검증으로 부르지 않는다. 정상/계획 중단/사용자 중단을 구분한다. Controller·경로·합격 수치는 보존한다. 상세 M1_PRE_C_FIX_RESULT.md.63개 대역/단위 시험 PASS, 실제 CARLA 후속 검증 미실행.


## 2026-09-14 Town02 준비 코드 책임 분리

승인된 준비안 구현: 서버 시작/감독은 Windows PS, 한 번의 전경 주행과 증거 판정은 세션wrapper, CARLA 전후 읽기는 신규adapter에 한정. 기존 runner/Controller/경로/평가 불변. 종료 기본은 정리된 Town02 열람 유지이며 지도 복귀·자동 재시작 기능을 넣지 않음. 수동 중단 원본 INTERRUPTED와 별도 시험 판정을 분리한다. 오프라인 검증만 완료, 실제 운영 적용/엔진 crash 해결은 미검증.

## 2026-09-14 전용 세션의 Town02 API 준비

사용자 승인: 시작 인수만으로 지도를 보장하지 않고 주행 전 adapter에서 실제맵을 확인한다. Town02가 아니면 기존 actor 부재 확인 후 load_world('Town02') 최대1회, 새 world 지도 확인 후 settings/weather/spectator 기준을 저장한다. 실패하면 N1 차단, 이미 Town02면 재로드 없음. 종료 시 다른 지도 복귀 없음. 서버시작/Controller/Route/runner/평가 기준은 유지. 이는 과거 crash 해결을 주장하지 않으며 실제 지도 준비와 N1은 별도 실행 검증이 필요하다.
## 2026-09-14 직접 복구 경로와 최종 N1 구분

승인된 이번 복구는 WSL Python → 기존 Town02 API 준비 adapter → 현재 runner → 저장 결과/복원 확인으로 한정한다. PowerShell preflight/NEW-REUSE 변수/Windows 실행ID 등 관리 계층을 복구 진입점에 넣지 않는다. 서버가 없어 기존 고정 시작 스크립트를 그대로1회 사용했다. 기존 주행/평가/신뢰성 보강은 유지하며 과거 코드로 되돌리지 않는다. 실제20km/h/capture=false1회 PASS는 직접 경로 복구 증거이며 최종 N1이나 반복 안정성 완료로 계산하지 않는다. 상세 M1_DIRECT_RECOVERY_2026-09-14.md.

## 2026-09-15 촬영 완료 기록과 중단 전달 순서

PNG 저장과 inventory 일괄 반환 사이의 Ctrl+C로 완료 파일이 미등록될 수 있으므로 한 이미지의 저장·완전성 확인·runner 소유 목록 등록을 끝낸 뒤 중단을 전달한다. 미완료/손상/누락/중복 검사를 완화하지 않는다. evidence 검사와 사후 복원 조회를 분리하되 어느 실패도 최종 PASS로 덮어쓰지 않는다. SIGINT 보류는 한 이미지 처리에 한정되며 강제 종료·물리적 안전을 보장하지 않는다. 신규19·전체85 오프라인 PASS, 실제 새 코드 미검증. 상세 M1_CTRLC_CAPTURE_FIX_2026-09-15.md.


## 2026-09-15 — M1 완료 범위와 코드별 검증 경계

약90m 거의 직선·20km/h·정상3회·±0.5m각1회·Ctrl+C보완후1회를 정의 범위 완료로 확정한다. 곡선/신호/앞차/ROS2/OpenSCENARIO로 일반화하지 않는다. 이전 Ctrl+CFAIL을 남기고 보완 전 성능시험과 보완 후 중단검증을 구분한다. Controller/Route/평가 및 합격 기준 변경 없이 기존 증거를 마감한다. 대표 캡처2장은 발표 근거로 선별하고 전체 PNG/raw는 로컬 보존한다. 상세 M1_FINAL_VALIDATION_2026-09-15.md.

## 2026-09-16 — M1 보존 및 Sensor-first로 M2 이후 방향 전환

### 배경과 확인된 사실

M1 완료 후 정해진 경로의 GT 제어를 넘어서 차량이 직접 인지·판단하는 범위를 구체화할 필요가 생겼고, 9/15 야간에 Level 3-like/ODD/Scenario 구조를 논의했다. 9/16 조교 면담을 거쳐 기본 인지·판단·제어 완성을 먼저 두는 방향으로 재조정했다.

M0와 M1은 완료 상태로 유지한다. M1은 **Ground Truth 기반** Town02 약90m 거의 직선·20km/h·정상3/3·±0.5m2/2·보완 후 Ctrl+C1/1 검증이다. 센서 기반 인지 검증으로 소급 재정의하지 않는다. 기존 실패·known-good 기준점과 성능 코드/합격 수치는 보존한다.

### 조교 면담 의견 — 우리 결정과 구분

수정 전사문과 요약에서 센서 기반 인지·판단·제어의 우선 완성, 범위 제한, GT의 평가 활용, 선택 근거·반복 실험·실패 분석에 대한 의견을 확인했다. 조교의 개인 조언을 수업 공식 요구나 인증 기준으로 취급하지 않는다. 반복 10회 등의 언급은 예시이며 확정된 필수 횟수가 아니다.

### 사용자 승인에 따른 우리 설계 결정

- 2026-09-16부터 M2 센서 입력/최소 인지·측위 → M3 센서 기반 신호·전방 차량 판단 → M4 ROS2 후 OpenSCENARIO/ScenarioRunner → M5 평가·재현성 마감 순서로 계획을 전환한다.
- 기존 Adapter/WorldState/Behavior/MotionTarget/Controller를 유지하고 Perception/Localization을 추가한다. 새 센서 주행의 동적 GT는 평가·검증 경로로 분리한다.
- Route와 Scenario를 구분한다. 미래 사건 정보가 Behavior 입력으로 유입되지 않도록 한다.
- Level 3-like ODD/Takeover/Fallback은 삭제하지 않고 **Stretch Goal**로 이동한다.
- Autoware는 핵심 로드맵에서 제외한다. 과거 검토는 보존하며 최종 선택 비교 아이디어로만 남긴다.
- 다음 작업은 **M2 센서 입력 계약 및 최소 검증 기준 확정**이다. 이번 결정이 센서 설치·코드 구현 착수를 뜻하지 않는다.

### 아직 미정인 후보

구체 센서 조합·도입 순서, GNSS+IMU → RGB → LiDAR, LiDAR 채택, 인지/측위 알고리즘, 정적 지도/초기화 허용 경계, 반복 횟수, 지표 임계값은 미정이다. ODD Hard Constraint + Weighted Risk Score 구조는 후보로 유지하고 가중치·임계값·전환 시간은 확정하지 않는다.

### 이력과 적용 범위

9/15까지의 로드맵은 당시 계획으로 보존한다. 이 항목은 새 결정의 추가이며 과거 결정의 원문을 고쳐 쓰지 않는다. 현재 문서 앞부분의 최신 설명과 과거 본문을 날짜로 구분한다. 코드·테스트·설정·기존 결과 파일 변경 없이 로컬 문서만 갱신하며 CARLA/WSL/테스트/설치/commit/push/Notion 수정은 수행하지 않는다.

근거: [수정 전사문](https://app.notion.com/p/3dd5985bbc7d8194be8bc0482df342d7), [면담 요약](https://app.notion.com/p/3dd5985bbc7d81dd9c10edb607d5b2d0), [면담 후 방향 정리](https://app.notion.com/p/3dd5985bbc7d8117a86eec1e96537dab). 상세 결정/후보 구분과 단계별 기준은 [9/16 로드맵](ROADMAP_SENSOR_FIRST_2026-09-16.md), [M2 계약 초안](M2_SENSOR_CONTRACT_PLAN.md)을 따른다.

## 2026-09-16 후속 — M2 GNSS+IMU 범위와 Gate 분리 확정

사용자 결정으로 M2는 Sensor-based Ego-State / Localization Closed-loop Validation이다. GNSS+IMU 센서값으로 EgoState를 만들고 기존 Route/Controller를 활용한다. RGB/LiDAR 실제 환경 인지·신호/앞차/차선·Behavior 관측 연결은 M3다. M2는 가짜 LeadVehicle/TrafficSignal을 만들지 않는 fixed cruise test harness 경로로 설계하며, M1 경로는 보존한다.

정적 Route/map/georeference·spawn 설정·장착/차량 제원은 허용하지만 spawn 위치/yaw를 estimator 정답으로 주입하지 않는다. 동적 GT는 평가/로그로 분리한다. 별도 GT 감독 개입은 ABORTED/SUPERVISOR_INTERVENTION이며 성공이 아니다. Contract Gate는 지금 채택하고, Performance Gate 수치는 첫 Shadow 분석 후 최종 폐루프 시험 전에 freeze한다.

이번 구현은 M2-A 순수 Python 센서 계약/좌표/초기화/차분/유효성/GT 분리까지다. 공식0.9.16 정적 좌표 프로파일을 명시하며 설치 지도와의 일치는 미검증이다. 수평/yaw-only 장착·동일 frame/time 쌍·명시적 timing 정책의 제한을 기록한다. 신규39/전체196 오프라인 PASS는 실제 센서/폐루프 완료가 아니다. [구현과 검증](M2_A_OFFLINE_2026-09-16.md).

## 2026-09-16 M2-B — GT 제어와 센서 Shadow 평가 분리

사용자 승인으로 M2-A만 독립 commit/push(`9e6b800`)하고 M2-B 실제 수집/Shadow까지 수행한다. 이번 GT 제어는 기존 M1 경로이며 센서계약·위치추정 검증을 위해 유지하는 명시적 시험조건이다. M2-C에서 GT 판단입력을 없애겠다는 기존 정보경계를 변경하지 않는다.

선택적 adapter_factory로 원래 M1 기본경로를 보존하고, Shadow adapter는 기존 GT read_ego/read_observations/apply_control을 그대로 상속한다. 센서실패는 별도 기록하고 GT제어 입력 대체·종료판정에 사용하지 않는다. 센서값 기반 Behavior 연결/가짜환경관측은 추가하지 않았다.

GNSS/IMU는 명시적 무잡음, 기준점장착, 초기 sensor_tick=.05에서 누락을 실제관측한 뒤 매frame0.0으로 전환했다. 월드dt=.05, 순수수집용TimingPolicy(.1,.1), callback대기2s는 이번 운영값일 뿐 성능합격값이 아니다. 누락FAIL은 보존하며 실제서버의 timer내부원인은 미확정으로 둔다.

Town02 실제 좌표 교차검증, 정지 재검증, GT제어 Shadow1회가 완료됐다. 2D/3D속도는 비교만 했고 baseline자동채택/필터추가/Performance Gate 확정은 없다. M2-C 전에 노이즈·속도정의·과도응답max·age/초기화/valid공급률과 독립시험자료를 결정한다. [M2-B 상세](M2_B_SHADOW_2026-09-16.md). M2전체완료·실차성능을 주장하지 않는다.

## 2026-09-16~17 M2-B2 — Robustness Shadow와 Entry/Completion 분리

사용자가 승인한 B2 범위에서 M2-B만14파일 `0d1e94d` checkpoint/정상FFpush. 기존unrelated 변경 제외. B2 자체는 미커밋으로 유지한다.

N0는 무잡음 통합 조건, N1/N2는 공식0.9.16 속성에 근거한 synthetic profile로 정의했다. 실제GNSS 정확도를 뜻하지 않으며 compass는 accel/gyro noise 영향이 없는 것으로 공식구현을 확인했다. every-frame 센서/20Hz/동일frame-time쌍/2쌍초기화, 잘못된입력 첫tick에 정상 EgoState 금지와 baseline 재초기화를 운영계약으로 정했다. M2-C에서는 첫invalid 제동요청+ABORT, GT fallback/자동재개 없음으로 계획하되 실제 구현·검증은 아직 없다.

Calibration seed42와 holdout1042 분리, 기존N0재사용+새7실행. 00:03:02 KST에 `config/m2_entry_gates_v1.json`을 freeze하고 00:04:10 이후 holdout을 각1회 평가했다. Entry(제한적 최초시도 조건)와 Completion(실제센서 폐루프 반복/편차/중단)은 별도다. Holdout 후 기준을 변경하지 않는다. Completion의 숫자/반복수는 이번 프로젝트의 제한 검증 설계이며 과목 공식기준 또는 신뢰도보장은 아니다.

2D속도 추천은 calibration의 altitude noise 비교에서 도출했다. N0/N1 holdout에서 고정2D 기준PASS, N2 위치/속도FAIL. 운영영역 N0/N1 제한은 수집 전 선언했고 N2FAIL을 숨기지 않는다. 현재provider는3D 불변이므로 **CONDITIONAL**: 2D 선택구현/회귀+M2-C 중단진입점 검토 후에만 최초센서제어를 승인받는다. N2는 현차분방식으로NO-GO. 종점 민감도/무잡음compass의 한계로 센서 폐루프 성공을 선행 주장하지 않는다. [근거와 고정기준](M2_B2_ROBUSTNESS_2026-09-17.md).

## 2026-09-17 M2-C0 — 제한된 2D baseline과 최초 invalid ABORT

사용자 승인으로 M2-B2 16파일만 `67cf6a7` checkpoint 및 정상FFpush를 완료했다. 이후 C0는 별도 미커밋으로 유지한다. 실제 provider를 수평2D 차분으로 전환하되 z 위치·원시센서 시각·유효성 계약과 기존3D 실험 기록은 보존한다. 이는 평탄한 현재 M2 범위의 선택이며 모든 환경에서2D 우월성을 주장하지 않는다.

첫 센서 폐루프의 준비 정책은 INITIALIZING 출발금지, 현재 센서 READY만 정상 제어 후보에 제공, 첫 invalid를 같은 cycle에 INVALID→ABORT로 기록하고 trial 끝까지 고정하는 것이다. 초기화 중 명백한 invalid도 보수적으로 중단한다. 이전 EgoState cache/최신frame 재표기/GT fallback/자동복귀는 없다. 새 trial은 새 provider/Gate/Controller로 시작한다.

제동 후보는 기존 M1 emergency/stop과 동일한 throttle0/brake1/steer0이다. 이번에는 명령 생성만 검증했고 실제 적용하지 않는다. 기존 Route/Controller로 후보를 계산하는 순수 dry-run 모듈은 adapter/actuator를 받지 않으며 가짜 주변관측도 만들지 않는다.

기존B2 Entry/Completion 숫자와 frozen파일은 유지한다. 새 Entry 검사기는 저장된 독립성능 근거를 확인하고 그 통과 여부만 arming에 사용한다. 첫 운영범위는 N0로 제한하고 N1은 N0 반복 검증 후 별도 승인, N2는 제외한다. B2의 후속N1 계획은 과거 설계로 보존한다. 실제 센서폐루프/물리제동/heading잡음/곡선 검증은 여전히 NOT_RUN. [C0 상세](M2_C0_READINESS_2026-09-17.md).


## 2026-09-17 C1 최초 N0 접합 및 실패 후 중지

사용자 승인에 따라 C0 센서 후보 명령을 실제 actuator에 연결하되 GT는 독립평가/실패감독만 사용. DERIVED는 sensor-derived 상태이며 원본 SENSOR와 구분해 기록한다. 실제1회 이후 중지. 종료·로그 hint누락/예산초과/사후결과저장누락의 첫 FAIL을 보존하며 Controller/Route/Gate 변경이나 budget완화로 숨기지 않는다. 센서 종료·로그 hint공유, GT평가 독립hint, 사후 중단 결과저장 보완은 수정 후보/미구현이다. 물리 종점정지가 관측됐어도 정상 종료·저장 실패를 FIRST_RUN_PASS 또는 M2완료로 기록하지 않는다.

### 2026-09-17 검증 의미 구분 — 수치 재계산과 정지 duration

확인 사실: 기존 M1/C1 종료·평가는20개 정지샘플을 사용했다. 20Hz의20샘플 timestamp span은0.95s이며 연속1초와 다르다. retry01 실제 raw span도0.950000014s다. 과거 기록은 소급 수정하지 않는다.

이번 적용: 후처리 numeric comparison은 명시적 물리량 tolerance를 쓰고 이산 필드는 exact 유지한다. 지표 abs1e-15/rel1e-14, 지도 좌표 차분의 재계산 progress만 abs1e-13m. 성능 threshold나 원시값은 바꾸지 않는다.

후보/권고: 이후 M2-C의 정지 성공은 timestamp 차이≥1.0s로 하고 sample count는 진단으로 둔다. StopDuration은 오프라인 구현/검증됐지만 실제 C1 종료·GT 평가 연결은 아직 적용하지 않았으며 후속 검토 대상이다. 센서 종료와 GT 평가 상태는 분리한다. 자세한 근거·테스트는 M2_C1_VALIDATION_SEMANTICS_2026-09-17.md에 기록했다.


### 2026-09-17 승인 결정 — M2-C elapsed-time stop criterion

앞 절의 후보가 이번 사용자 승인으로 확정됐다. 이후 M2-C 성공 판정은 sensor-derived timestamp에서 stop threshold 이하 및 기존 종점 조건이 연속1초 유지되는 기준이다. GT는 별도 timer로 평가만 한다. sample count는 진단이며 기존 M1/M2 결과를 소급 재판정해 덮어쓰지 않는다. retry01의0.95초는 새 기준 FAIL로 별도 기록한다.

표현 오차는 timestamp/duration/required의 ULP 합(최대1ps)만 허용한다. 임계값·물리 성능 허용범위 변경이 아니다. 연결 구현 및 Windows/WSL322개 오프라인 PASS, 실제 새 retry NOT_RUN. 상세 M2_C1_STOP_DURATION_INTEGRATION_2026-09-17.md.


### 2026-09-17 승인 결정 — cycle capture와 final evidence 집계 분리

기존 capture_bytes는 마지막cycle시점합계로보존하고소급rename/rewrite하지않는다. final drain후 final_capture_bytes/file_count와commit별장부를기록하고inventory및실제PNG합과대조한다. 최종budget200MiB는final값으로판정하며기존cycle조기차단도유지한다.

R3의기존최종livecounter는미기록이므로불변PNGpayload로재구성한장부를별도reaudit에만남긴다. 원본runtime PASS/최초audit FAIL/수정semantics reaudit PASS를분리하며새코드실제실행으로위장하지않는다. 사용자가승인한조건을충족한오프라인재감사에따라C5 3-seed PASS를인정한다. 성능threshold·주행알고리즘은변경하지않는다. 상세 M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md.


## 2026-09-21 — M2 마지막 실제 검증 범위 제한 (사용자 결정)

C5 checkpoint 이후 추가 검증을 늘리지 않고 C6 단일 availability loss→INVALID/ABORT를 마지막 실제 시험으로 채택했다. 새 live final capture counter도 이 실행에서 함께 검증한다. 별도 M2 Ctrl+C는 NOT_RUN/optional(M1 실제Ctrl+C, M2 정상복원 반복, C6 비정상종료lifecycle을 근거로 제외). N1±0.5m는optional,곡선은현재제한M2범위밖. 이전 필수/후보 분류 문서는 당시 제안으로 보존한다.

시험전 기준은 docs/M2_C6_SENSOR_LOSS_PLAN_2026-09-21.md, 실제결과는 docs/M2_C6_SENSOR_LOSS_2026-09-21.md. C6 PASS 자체로 M2 전체완료를 자동선언하지 않는다. 다음은 사용자와 완료여부 검토다.


## 2026-09-21 — M2 공식 완료 확정 (사용자 승인)

C6 actual sensor availability loss→INVALID/ABORT/물리정지/lifecycle와 live final capture accounting PASS를 마지막 실제근거로 사용자정의 M2 완료범위를 닫는다. M2 — Sensor-based Ego-State / Localization closed-loop validation COMPLETE. Entry Gate만으로완료한것이아니라 A/B/B2/C의누적검증과사용자범위확정에근거한다.

N1±0.5m,별도M2 Ctrl+C,curve route,N2 actual closed-loop,multiple dropout types는 out of M2 completion requirement / optional·future extension. 과거NOT_RUN/후보표는지우지않는다. 현재한계는Town02거의직선/합성noise/대표packet loss1종이며현실GNSS·heading잡음·모든fault·실차·Level3를주장하지않는다. 다음은M3최소Perception/Behavior범위설계,구현미착수. docs/M2_COMPLETE_2026-09-21.md 참조.

## 2026-09-21 — 정적 route-map 검사 의미 변경 (사용자 승인 범위)

canonical road/lane/s가 있는 경로는 같은 주소의 get_waypoint_xodr 중심선과 저장위치/heading을 비교한다. 기존0.15m 위치허용치를 늘리지 않는다. nearest get_waypoint의 동일차선 along-track sampling 차이는 진단에남기며 canonical 위치오류와분리한다. identity/폭/비junction/방향/s/order도검사한다. 모든점에s가없는legacy만기존nearest거리검사를유지;partial/invalidmetadata는fallback없이거부한다.

이는 정적 준비검사만의 변경이며 Route projection/Controller/Localization/기존M2주행기준변경이아니다. 별도Town04N0 단일곡선시범PASS를M2완료조건의소급변경또는모든곡선일반화로해석하지않는다. 근거/사전기준: docs/CURVE_CANONICAL_PREFLIGHT_2026-09-21.md;결과: docs/CURVE_SMOKE_RETRY_2026-09-21.md.

## 2026-09-21 — M3 최종 목표와 RGB + Multi-Radar 설계 채택

근거는 사용자가 구체화한 후속 통합 목표다. 조교 면담의 직접 요구사항으로 소급하지 않는다. M0/M1/M2 완료 및 별도 Town04 mild curve 실제1회 PASS와 과거 실패 기록은 유지한다.

Core는 신호·앞차 대응 외에 Route를 수행하기 위한 인접 1개 차선 이동, 이후 좌/우회전·moderate traffic·종점 정지를 포함한다. 추월·한 번에 여러 차선 이동·공격적 간격 승인은 제외한다. 단일 차선 roundabout 양보/진입/지정 출구는 Strong Goal(필수 아님), 높은 밀도와 복잡한 동시 gap 상호작용은 Stretch다. 기존 Level 3-like Stretch와 Autoware 핵심범위 제외도 유지한다.

기존 GNSS+IMU에 Front RGB + Front/Left/Right/Rear Radar를 추가하는 **기본 센서 방향만 채택**했다. RGB 의미 식별, Radar 거리/시선 방향 상대속도, 정적 Route/Map과 sensor EgoState의 차선 관련성으로 역할을 나눈다. Side RGB/LiDAR는 필요를 보여주는 Shadow 근거 후 재검토한다. GT는 평가·중단 전용 감독으로 분리하며 동적 객체 정답을 Behavior에 전달하지 않는다.

M3-A~G는 계약 → 전방 Shadow → 신호 → 앞차 → 측후방 Shadow → 차선변경 → 결합 검증이다. 이후 회전 기능 검증을 거쳐 M4 ROS2/OpenSCENARIO와 M5 기능별 반복/통합 Route로 연결한다. 상태 enum, maneuver 경로 생성·이동 중 보호정책, 모델/학습, 센서 사양, association/지연, gap/TTC, 밀도/반복수/roundabout은 아직 미정이다. 구현·실험 완료가 아닌 설계 결정이며 [상세 계획](M3_SCOPE_MULTI_RADAR_2026-09-21.md)에 기록한다.

## 2026-09-21 — M3-A 최소 계약 구현 결정

기존 자료형·판단 규칙 변경 대신 별도 LaneRelativeWorldState(WorldState 하위 타입)와 assemble_world를 추가한다. current lead를 재사용하고 좌/우 front/rear/side를 분리한다. 유효 부재는 coverage와 원 SENSOR 근거가 필요하며 required invalid는 WorldState 없이 예외를 반환한다. UNKNOWN 신호는 GREEN이 아니다. gap은 비음수 차선축 차체 clearance, target−ego 상대속도 및 간격 감소 positive closing helper를 고정한다. 실제 Radar geometry 변환은 미구현이다.

원 MeasurementOrigin을 재사용하고 DERIVED도 SENSOR 근거 및 독립 source 요구사항을 검증한다. 대표 stamp는 최신 원 측정이며 모든 기여 측정의 age/skew를 검사한다. 시간 정책은 명시적 인자로 받고 실측 수치를 고정하지 않는다. 선택적 측면 미제공은 None이지 빈 차선이 아니며, 조립기는 수신 이력 관리나 실제 lane-change 판단을 하지 않는다. 생산자가 거짓 source로 표시하는 GT까지 인증하는 구조는 아니므로 후속 실제 데이터 흐름 감사가 필요하다. [구현/검증 범위](M3_A_OFFLINE_2026-09-21.md).

## 2026-09-22 — M3-B1 raw collection 경계와 bounded history

M2 current-frame 측위 provider는 유지하고 Front RGB/Radar collector를 별도 순수 Python 모듈로 둔다. 원 simulation Stamp와 client arrival-monotonic을 섞지 않으며 raw same-frame pair는 아직 time-valid perception 관측이 아니다. Configurable frame-window/history와 bounded recent diagnostics만 보존하고, 두 stream 중 한쪽에서 퇴거된 frame은 재연결하지 않는다. missing gaps는 잠정/늦은 복구/미해결로 구분한다. 영상 payload/reference collection과 disk persistence는 분리한다. 이 운영 경계는 센서 실측 성능 Gate를 확정한 것이 아니다. 상세 의미·단위검증·미검증은 [B1 결과](M3_B1_SHADOW_COLLECTOR_OFFLINE_2026-09-22.md)에 남긴다.

## 2026-09-22 — M3-B2A callback admission / drain 오프라인 경계

B1 history와 별도 count/known-raw-byte ingress credit을 두고 변환 중 callback·queued·consumer 처리 중 packet까지 포함한다. 단일 consumer만 B1을 변경하고 callback에서는 encoding/IO/GT를 하지 않는다. measurement Stamp는 고정하며 tick publication 이전 callback은 consumer에서 bounded wait한다. 실제 time tolerance를 고정하지 않는다.

종료 final frame/time을 마지막 published clock에 고정한 뒤 bounded late admission→stop marker→seal→in-flight quiescence→ingress drain→collector finish→writer drain 순서를 강제한다. after-final/after-seal을 구분하고 queue-empty만으로 finish하지 않는다. overflow/변환/B1/writer failure는 숨기지 않고 latch/전파한다. selected unpaired RGB도 writer에 전달하며 RGB raw count/byte budget과 receipt 검증은 실제 PNG/filesystem audit와 구분한다. 실제 stop RPC/partial-start cleanup·전체 disk budget은 후속 adapter 책임이다.

[검증 및 미검증 범위](M3_B2A_SENSOR_INGRESS_DRAIN_OFFLINE_2026-09-22.md): 신규66/관련255/Windows·WSL575 PASS. Actual Front RGB/Radar CARLA collection NOT_RUN, actor/detector/association 미구현. fixture cap/time을 actual 성능기준으로 채택하지 않는다.

## 2026-09-22 — B2B-R Radar 거부 증거 / failure-only partial 종료

최초 actual frame17892 거부 원본에 offending value가 없어 원인을 확정하지 않는다. CARLA0.9.16 Radar.cpp의 trace endpoint/OutHit.Distance 구현은 depth≤configured range 가정에 의문을 제기하지만, 이번에는 판정 규칙을 완화하지 않는다. invalid detection 하나도 packet 전체 failure로 유지하고 first-failure field/value/index/frame/time을 strict JSON으로 보존한다.

정상 final과 실패 partial은 별개다. worker join/센서 seal/quiescence 후 미소비 payload를 명시적 discarded_on_failure로 기록하고, collector accepted/pair와 이미 저장된 evidence만 보존한다. 정상 finish 또는 writer 성공을 만들어내지 않는다. primary failure와 후속 오류, sensor finalization/actor cleanup/world restoration/external server lifecycle을 구분한다. [오프라인33/전체631 PASS 및 실제 미검증](M3_B2B_RECOVERY_2026-09-22.md). 실제 재실행은 별도 승인 후 동일조건1회만 검토한다.

## 2026-09-22 — M3-B3A: 모델 독립 2D 후보 계약

기존 B1 FrontRgbPacket과 source/frame/time/identity 계약을 그대로 사용한다. Packed BGRA bytes는 불변이며 별도 RGB/BGR 버퍼로 변환한다. reference 해결은 명시적 loader 책임으로 두고 자동 파일접근/모델별 resize·letterbox는 추가하지 않는다.

BBox는 원영상 픽셀의 반열림 [x1,x2)×[y1,y2), finite/positive area/in-bounds를 요구한다. out-of-frame은 이번에는 reject하며 implicit clipping하지 않는다. malformed detection이 하나라도 있으면 전체batch FAILURE로 후보를 보류한다. 정상 class/confidence 제외로 candidates0인 SUCCESS와 구분한다.

class mapping/confidence/channel order/byte·count cap은 명시적 config이며 production class set/threshold는 미확정이다. test threshold0.5를 실제 성능기준으로 채택하지 않는다. Camera stamp는 원측정이고 monotonic inference start/end는 별도 clock이다. GT/source mismatch는 거부하지만 출처 위장 인증은 범위 밖이다. 실제 detector/거리·속도/association/WorldState·Behavior 연결 없음. [신규55/관련369/Windows·WSL748 PASS](M3_B3A_VEHICLE_DETECTION_INTERFACE_OFFLINE_2026-09-22.md).

## 2026-09-22 — M3-B2D: raw validity와 startup-derived eligibility 분리

사용자가 승인한 no-predecessor 정책을 별도 오프라인 wrapper로 구현한다. 기존 B1 collector의 raw acceptance/geometry와 finite radial field 검사는 유지하며, 같은 session_reference/sensor_id/config_reference의 accepted 측정 중 더 작은 frame/time이 있어야 STARTUP_ELIGIBLE이다. 없으면 STARTUP_NO_PREDECESSOR로 속도 파생 관측 생성을 보류한다. raw packet 삭제·clamp·임의 N회 warm-up·속도 크기 임계값은 추가하지 않는다.

도착순서가 아닌 선행 측정의 존재를 검사한다. 늦은 predecessor가 와도 과거 결정을 소급 해제하지 않고, 늦은 RGB pairing에도 원래 Radar 판정을 전달한다. 상태는 instance 소유이며 재생성/world reload에는 새 instance가 필요하다. Gap은 별도 문제로 두고 새로운 연속성 조건을 만들지 않는다.

M3-A 타입은 확장하지 않는다. Geometry만 유효하고 velocity가 보류된 상황에서는 정상 derived observation 생성을 보류하고 raw geometry를 보존한다. 기존 invalid_reason 경계가 absence 위장을 거부한다. startup 통과는 종방향 상대속도 정확도 검증이 아니다. Live 연결/association/변환/Behavior는 이번 범위 밖이다. [신규39/관련330/Windows·WSL693 PASS 및 한계](M3_B2D_RADAR_STARTUP_VALIDITY_2026-09-22.md).

## 2026-09-22 — M3-B2B-V: Radar radial depth / forward range 의미 정정

두 actual BLOCKED는 보존한다. CARLA0.9.16 Radar.cpp의 sensor-local endpoint X=Range와 OutHit.Distance radial depth를 근거로 기존 depth<=range를 forward=depth*cos(altitude)*cos(azimuth) 상한 검사로 교체한다. 나눗셈 없는 후보A 채택, epsilon=max(1e-6m,8*2^-23*range),60m에서0.000057220458984375m. 기존 finite/type/음수/identity/domain 검사 유지, FOV<180°의 전방 ray 성립 조건 abs(azimuth),abs(altitude)<pi/2 추가. configured elliptical FOV membership 전체 검사는 범위 밖으로 남긴다.

기록 tuple depth60.12261199951172m의 forward59.72523525630811m는 epsilon 없이도 유효하다. 기존 actual 결과를 PASS로 바꾸지 않고 새 contract는 이후 실행에 적용한다. 신규23/관련307/Windows·WSL전체각654 PASS. actual raw collection NOT_VERIFIED, actual/API0, commit/push0. [계약 상세와 source](M3_B2B_RADAR_DEPTH_CONTRACT_2026-09-22.md).

## 2026-09-23 기록 — 09-22 M3-B3B1 isolated RF-DETR offline benchmark

RF-DETR Nano candidate만 별도 WSL inference venv에 설치했다(rfdetr1.10.1,torch2.10.0+cu128,vision0.25.0+cu128). 기존 project/system 환경 변경 없음. 공식Nano1개366,287,238bytes/MD5/SHA256 검증, inference 중 추가 network/model download 차단. 설치 provenance와 라이선스 범위는 [B3B1 보고서](M3_B3B1_RFDETR_NANO_BENCHMARK_2026-09-22.md)에 보존한다.

B3A로 전달할 bbox는 wrapper가 이미 원영상1280×720으로 복원하므로 재scale/clipping/NMS하지 않는다. 실제network384×384/CUDA FP32 eval. sparse COCO car3/motorcycle4/bus6/truck8만 명시적 VEHICLE mapping, source SENSOR 원stamp 유지/결과DERIVED. collection0.05는 수집 전 고정한 값이며 production threshold가 아니다.

22개 empty-road에서253차량후보와 배경오탐을 관찰했다. 설치/추론/interface PASS를 accuracy PASS로 표현하지 않는다. warmup 후 steady44회 mean24.200/P95 50.042/max58.044ms; every-frame20Hz live 보장 안 함. 다음에는10Hz+latest-frame 정책을 검토하되 아직 구현/확정하지 않는다. Positive Shadow 이전 production 채택/threshold확정/association/Behavior 진행 없음. Fallback은 미설치, Primary candidate유지.

## 2026-09-23 — M3-B3B2 detector scheduling / latest-frame offline policy

Camera sensor_tick=0/20Hz raw 수집은 유지하고, detector는 armed measurement frame을 기준으로 stride2 nominal10Hz eligibility를 사용한다. Callback 횟수나 global 홀짝에 의존하지 않는다. 단일 inference worker + pending1개 latest-frame mailbox, 교체된 frame은 SUPERSEDED_BY_NEWER, 미실행/성공후보0/후보존재/실행실패를 구분한다. Confidence는 B3A CandidatePolicy 인자로 유지하고 production threshold는 미확정이다.

원 Camera frame/time과 monotonic enqueue/start/end를 분리한다. Warm-up 결과는 Shadow 통계에서 제외한다. 종료는 신규수락 중지→pending취소→active 제한시간 대기→seal이며, timeout은 FAILED/DRAIN_TIMEOUT 및 미완료frame으로 남기고 late result로 성공 판정을 바꾸지 않는다. Python thread 강제종료를 보장하지 않는다. 결과/event/duration history는 각각 명시적 용량으로 제한한다.

B1 collector는 pairing 후 RGB/Radar payload를 제거한다. 따라서 현재 history만으로 늦게 끝난 Camera F의 Radar F 조회를 보장하지 못한다. 향후 association은 같은 session/config/frame F의 bounded retention과 B2D eligibility를 사용해야 하며 최신 Radar로 대체하지 않는다. 이번에는 retention/association을 새로 구현하지 않았다.

첫 actual Shadow 환경은 기존 project venv를 바꾸지 않는 perception venv runner+worker(A안)를 추천한다. 별도 process IPC(B안)는 실패 격리가 낫지만 복사/프로토콜/종료 관리가 추가된다. 아직 환경 연결/설치/actual 실행은 승인·수행하지 않았다. 신규41/관련446/Windows·WSL각811 PASS, actual single-lead Shadow NOT_RUN. [상세 정책](M3_B3B2_DETECTOR_SCHEDULER_OFFLINE_2026-09-23.md).

## 2026-09-23 — M3-B3B3 unified runner / single-lead Shadow 설계

승인된 A안은 격리 perception venv의 단일process runner+단일 inference worker다. 같은 repository ROOT/src를 사용하고 pip editable 설치나 project venv 복제는 하지 않는다. 실제 import 조사에서 perception의 project/torch/torchvision/rfdetr/CUDA는PASS, carla만ModuleNotFoundError. 추가계획은 carla0.9.16 CPython3.10 Linux wheel 하나이며 설치0. Unified import preflight는 아직BLOCKED다.

기존 sensor ego 제어와 detector Shadow를 분리한다. Raw consumer의 accepted RGB handoff, 단일 scheduler clock owner, exact scenario lead ID allowlist/소유cleanup, static 실제RGB warm-up10회, same-frame GT2D projection, bounded result/event writer가 최소 후속 연결이다. Radar는raw만, association/Behavior/GT fallback 금지. Near-plane/화면clip/가림UNKNOWN을 구분하며 collection0.05와 production confidence/IoU 기준미정을 유지한다.

저장된Town02 road12 길이176.700315812m/ego s45~135와 실제Lincoln bbox를 확인했다. Bumper gap30m의 lead는s79.892381668에서20km/h로 시작하면 약17.425428146초 뒤 road끝에 도달한다. 전체90m ego주행동안 단순lead경로가 유지된다고 가정하지 않는다. 첫 positive detector 관측은 기존90mgeometry의8초moving window 후 시험종료safe stop을 추천하며90m완주PASS로 표현하지 않는다. 이범위 및 load60/warm30/drain5초·storage/overlay상한은 사용자 검토와 offline 구현 전 고정대상이다. Actual scene은NOT_RUN.

First Shadow PASS는 unified환경/동시CUDA/scheduler/registeredlead의 실제검출·동일frameGT비교자료/정상저장·안전정지·cleanup이며 detector production accuracy승인이 아니다. A안 native worker강제종료 불가와8GB concurrent VRAM은 여전히 위험이다. [설계/근거/미결정](M3_B3B3_SINGLE_LEAD_SHADOW_RUNNER_PREFLIGHT_2026-09-23.md).


## 2026-09-23 B3B4 실제 8초 Shadow 계약과 실패 판정 보존

사용자 승인에 따라 관측시간은 session전체가 아니라 warmup10+ARMED후8.0 simulationseconds로 확정했다. Sensor/Controller unchanged, detector/Radar는Shadow only. Exact ownedlead ID만허용,평가GT는same-frame projection에한정. Confidence0.05/positive nonzeroIoU는수집·관찰용이며productionaccuracy합격수치가아니다. 고정대표frame5개,200MiB,실제1회,모델/devicefallback·retry금지. 상세기준은 [B3B4보고서](M3_B3B4_SINGLE_LEAD_SHADOW_2026-09-23.md).

실행결과positive79frames를확보했지만lead잔존검사의API의미문제로cleanup.ok=false가나와전체FAIL유지. Independentactor0/설정복원과모순되는필드가있어도원본PASS로바꾸지않는다. 향후CARLA actor-description cache와live snapshot의구분을offline보완검토하되이번에는수정·재주행하지않는다. Scheduler inherited offline scope label도실제run증거와구분해기록했다. M2공식완료에는영향없음.


## 2026-09-23 B3B4 cleanup 의미 보완 / immutable offline re-audit

기존 destroy 이후 get_actor(None) 검사를 actor-description cache와 생존의 혼동으로 분리했다. 새 cleanup은 owned IDs/destroy 결과, current world enumeration, 독립 SessionObserver enumeration을 보존하며 예상 밖 actor도 FAIL이다. action 실패/absence 성공은 각각 기록하고 observer 누락은 UNVERIFIED. 실제 제어·Localization·Controller·Route·sensor/threshold 변경 없음.

신규30/M3관련483/lifecycle134/Windows·WSL각881 PASS(exit0), immutable 원본55/55 유지하며 corrected re-audit25/25 PASS. 원본 overall FAIL/lead_absent=false와 원본보고서를 그대로 보존하고 corrected infrastructure PASS를 별도로 기록했다. lead139/child140 destroy bool은 직접 기록 부재이므로 실행 source SHA와 빈 오류목록의 추론이라고 명시한다. 독립 post actor0는 직접 관측근거다. 새 live cleanup actualNOT_RUN, 이번 CARLA/API/재주행/commit/push/Notion0. 후보4795개/positive79/79는 정확도검증이 아니다. [상세보고](M3_B3B4_CLEANUP_REAUDIT_2026-09-23.md).


## 2026-09-23 B3B4 corrected verdict 승인 및 checkpoint

사용자가 original overall FAIL / corrected cleanup PASS / infrastructure CORRECTED PASS / positive YES / new live verifier NOT_RUN / production accuracy NOT_VERIFIED의 분리를 승인했다. 코드·테스트11개는 3b72885323d6d558e08b4e09e7d0f566c648479a로 commit/push. 문서6개를 별도 checkpoint하며 raw55/weights/venv/unrelated53개는 제외한다. 실제 diff가 새 runner/adapter와 cleanup 모듈에 연결돼 두 code commit을 인위적으로 나누지 않았다. 기존881 Windows/WSL PASS sourcehash일치, source변경/재시험 없이 checkpoint. 후속 B3B5는 기존 JSONL만 재사용하는 offline calibration이며 실제주행/새 inference/production threshold 적용을 승인한 것이 아니다. 원본 보고서는 변경하지 않았다.

## 2026-09-23 M3-B4A minimal Radar-camera association

사용자 축소 범위에 따라 same-frame matching, polar→local Cartesian, static Radar→Camera projection, bbox membership, overlap AMBIGUOUS, bounded Radar64frame(최대256 point/frame), B2D 원 startup eligibility 보존만 구현했다. Association 입력 threshold0.10은 적용하되 detector raw0.05는 유지한다. 기존 single consumer에서 처리하고 기존 runner --association으로 선택 연결, 종료 drain 뒤 마지막 결과/별도JSONL/summary/top-level 검사까지 준비했다. GT는 평가에만 있고 association/제어로 전달하지 않는다.

신규36/M3관련552/Windows·WSL전체각950 PASS(exit0). 초기33 PASS 후 추가GT독립성 fixture에서 서로 다른 임시session 이름을 비교해1 FAIL; fixture session을 동일하게 수정했다. 실패로그보존, production 수정으로 기대값을 맞추지 않았다. B3B4 원본55/unrelated53 SHA불변. 신규 module/test 2개와 기존 adapter/runner 최소연결 외 algorithm/config 변경없음. Historical replay복원·clustering·bbox expansion·gap·relative speed·새calibration 없음.

Actual Radar-camera association Shadow=NOT_RUN. CARLA/API/새inference/staging/commit/push/Notion0. 다음하나: 결과검토 후 fresh-session single-lead actual association Shadow1회. [상세](M3_B4A_MINIMAL_ASSOCIATION_2026-09-23.md).

## 2026-09-23 M3-B4B actual association Shadow 1회

B4A9개선별checkpoint85c79796380bb689a85e595e5d1d99f2b9ae2ba9 push; B3B5미커밋/관련없는파일보존. 전용PID16420 fresh→Town02명시load1회→8초single-lead --association1회. Run m3b4b-20260923-single-lead-01. Thresholdassociation0.10/raw0.05·기존모델/센서/제어/30m조건불변.

Processed79/same-frame79/missing0, GTbestpositiveIoU79 중 Radar evidence79(100%); IoU≥0.5 diagnostic73/73. 내부824점 중822ambiguous/2unique이므로uniqueidentity/productiongap검증아님. Rawdepthmean36.323/P95 37.913/max59.763m. Candidate ASSOCIATED50/AMBIGUOUS750/NO_RADAR_EVIDENCE643. Point전체3880, unique62/ambiguous902/unmatched2916. GT는사후평가전용.

Runtime18/18/exit0, INITIALIZING1/READY191/INVALID0/GTfallback0/collision0, Sensor/GTstop1.000000015/1.050000016s, cleanup/restore/independentactor0/newliveownedIDverificationPASS/serverexit0. 원run57/기존B3B4원55/unrelated53hash불변. 보조audit Path/string TypeError1회만helper에서수정/기록; production수정·actual재시도0. M3-B4B ACTUAL RADAR-CAMERA ASSOCIATION SHADOW PASS. 결과미commit/미push/Notion0. 다음하나:저장point로최소gap대표값·혼입처리검토. [상세](M3_B4B_ACTUAL_ASSOCIATION_2026-09-23.md).


## 2026-09-23 — M3-B4C GT 누락과 estimator 선택 보류

Initial gap29.997m를79frame truth로 취급하지 않는다. GT-best Camera candidate는 평가용이며 production lead selection이 아니다. UNIQUE-only1/79로 기본안에 부적합. 822 ambiguous점은 겹침 flag를 보존하고 선택bbox 분석에 포함. Far-tail 확인만으로 min/P10 우위를 확정하지 않는다. 네 후보를 명시 선택 가능하게 두고 temporary 추천은 INSUFFICIENT_EVIDENCE. 다음 actual에는 same-frame GT bumper gap 평가 기록이 필요하다. [보고서](M3_B4C_GAP_CALIBRATION_2026-09-23.md).


## 2026-09-23 — M3-B4D actual gap Shadow FAIL / harness guard

B4C2852c7bcheckpoint push 후 same-frame GT 기록/lead15 mode 최소 추가。Actual1회4.6s에서새ego>6m/s감독ABORT(6.028864m/s, gap30.255255m). B4B정상max6.109467m/s이력을사전에반영하지못한harness조건오류; Controller/association성능실패아님. RuntimeFAIL/ABORTED원본보존, 재시도0. Partial45/45GT/association, minMAE0.019951m;30m이상만있어temporaryINSUFFICIENT_EVIDENCE. Cleanup/restoration/postactor0/serverexit0PASS, stop1s미검증. 관련102/WindowsWSL976PASS;fixture인자순서2error테스트수정로그보존. 원B4D55/B4B57/B3B4 55/unrelated53hash불변. 결과미commit/Notion0. 다음하나:6m/s감독조건검토. [보고서](M3_B4D_ACTUAL_GAP_2026-09-23.md).


## 2026-09-23 — B4D corrected actual gap Shadow PASS

6m/s신규상한은기존B4Bmax6.109467/M2N0max6.122784와충돌한harness제약이므로predicate제거/새숫자교체0. Adapter/runnerpreflight/test3파일만수정,관련102/WindowsWSL976PASS. Correctedgap-02actual1회8.000000119s/79Camera=Radar=GT,collisionINVALIDfallback0,stopdraincleanuprestorationactor0/serverexit0PASS. Originalgap-01FAIL62hash보존. Minimum−0.772536moutlier/maxjump1.201775로채택보류;P10MAE0.027550/RMSE0.033880/P950.064769/max0.114139m로temporaryShadow추천. Production/holdout아님,GT-bestbbox평가용. Gap26.182~33.373m,point1029전부ambiguous/startupeligible. 다음하나:저장radialvelocity의부호/투영검토. Actual추가0/relative-speed구현0/FOLLOW0/commitpush0/Notion0. [상세](M3_B4D_CORRECTED_GAP_2026-09-23.md).


## 2026-09-23 — M3-B4E relative-speed offline validation

**M3-B4E minimal relative-speed interpretation offline validation PASS.** 저장 B4D corrected 79 frame만 분석. Temporary gap=P10 유지; temporary relative-speed=eligible bbox raw radial velocity median. Scalar proxy MAE0.033187/RMSE0.052929/P950.104485/max0.207110m/s, 부호79/79. 실제 순간 GT velocity vector 미저장: scalar proxy와 position-derived interval reference를 분리했으며 production=NOT_VERIFIED/actual relative-speed Shadow=NOT_RUN. 신규11/관련243 PASS(exit0), CARLA/inference/Notion0. B4D checkpoint17e3307 main push 완료, B4E미commit. 원본FAIL55/correctedPASS57 hash불변. Median은한run의GT-bestbbox평가용임시안이며정확한순간종방향GT검증은다음actual에서필요. [보고서](M3_B4E_RELATIVE_SPEED_2026-09-23.md).


## 2026-09-23 — M3-B4F actual gap + relative-speed Shadow

**M3-B4F ACTUAL GAP + RELATIVE-SPEED SHADOW PASS.** Actual1회/8.000000119s/79 Camera=Radar=exact GT. P10 gap MAE0.027558/RMSE0.033897/P950.064769/max0.114139m; median relative-speed MAE0.033151/RMSE0.052912/P950.104473/max0.207109m/s, 부호79/79. Same-frame ego/lead GT velocity 벡터 평가 전용 기록. Collision/INVALID/GTfallback0, Sensor/GTstop1.000000015/1.050000016s, drain/cleanup/restoration/postactor0/serverexit0 PASS. 신규9/관련252/WindowsWSL996 PASS. B4Echeckpoint2a58354 push완료; B4F미commit. Production추정기NOT_VERIFIED/FOLLOW NOT_RUN, M2 COMPLETE유지. 전용PID24712 fresh→Town02명시load1회→19/19runtimePASS→independentasync/null/rendered/actor0→정상WM_CLOSEexit0. Source136hash/원FAIL55/corrected57/unrelated보존. 다음하나:GT-free LeadVehicleObservation 최소연결. [보고서](M3_B4F_ACTUAL_GAP_RELATIVE_SPEED_2026-09-23.md).

## 2026-09-23 — B4G sensor-only 선택과 GT 평가 분리 / actual FAIL 보존

GT 없는 typed selector로VehicleCandidate+same-frameRadar+sensorEgoState+정적Route/lane만 사용한다. Positive P10 nearest,1e-6m수치tie시confidence/support/index;geometry ambiguity유지/velocityeligible median. 정적map폭4m,기존Route.project재사용. Shadow age3.2s는64framehistory범위이며FOLLOW제어허용치가아니다. Validabsence와failure분리, GT evaluator는선택저장후읽고feedback없음. Actual79/79overlap만으로PASS하지않는다:frame7289의혼합지지/낮은IoU후보가3.832208m과소gap을생성했으므로성능FAIL/FOLLOW보류. 원runtime인프라PASS와최종성능판정분리, 자동수정·재주행없음. [근거](M3_B4G_SENSOR_ONLY_LEAD_2026-09-23.md).

## 2026-09-23 — B4G NMS 단독 미채택

Frame-local confidence-NMS(0.3/0.5/0.7)→기존nearestP10만시험했다. 실패후보는정상bbox와IoU0.047401,어떤후보와도max0.080552라강한중복이아니다. 따라서NMS가전반bbox정렬을개선해도frame7289거리이상치를제거하지못함. Threshold추가하향/새ad-hoc조건/GTfallback/추정기변경없이correctedselector선정과actual재시도준비를보류한다. NMSutility는offline분석에만있고runtime에는연결하지않음. [비교](M3_B4G_DUPLICATE_REPLAY_2026-09-23.md).

## 2026-09-23 — B4G lane filter 단독 미채택

Duplicate suppression=rejected as fix. Point-level corridor도nearhit가±2m안(offset−0.763361m)이어서해결하지못함. Far-tail제거만으로P10순위가달라져7289오차악화,7153에단일점후보선택새outlier. Lane폭축소/height/pixel/support-count/temporal조건을추가하지않고point-level lane relevance insufficient로기록. Estimator와productionselector는그대로유지. 다음후보는minimumRadar support/coherence gate하나이며이번에는구현하지않음. [근거](M3_B4G_POINT_LANE_REPLAY_2026-09-23.md).

## 2026-09-23 — B4G temporary Shadow support≥6 추천

Pointcount2~6만평가했다. ≥6이79/79retention과7289largefalse-near제거를함께충족하며평균/P95가B4F에근접. 다만max0.210600m는B4F0.114139m와동등하지않고same-run calibration이다. 더먼거리/가림의leadloss미검증이므로production기준아님. Gate는GT입력없으며기존bboxsupport를그대로세고P10/eligiblemedian불변. Duplicate suppression/lane filter/coherence동시적용0. Runtime연결/actual은다음승인후. [상세](M3_B4G_MIN_SUPPORT_2026-09-23.md).


## 2026-09-23 — B4G support6 corrected actual Shadow

**M3-B4G CORRECTED SENSOR-ONLY LEAD OBSERVATION SHADOW PASS.** Support6만runtime추가,actual1회8초/valid79/absence0/invalid0. GapMAE0.027588/RMSE0.036261/P950.071404/max0.139268m,relativeMAE0.033143m/s,maxgapjump0.530523m. 355candidate reject/GT overlap79;collision0/cleanup복원actor0/serverexit0. 관련651PASS,original63hash보존. Temporary support6 actual1회/production NOT_VERIFIED/FOLLOW NOT_RUN. Local checkpoint0068794;push자동승인차단/새변경미commit. [보고서](M3_B4G_CORRECTED_SENSOR_ONLY_LEAD_2026-09-23.md).

## 2026-09-23 — M3-D first sensor FOLLOW actual1회

**M3-D FIRST SENSOR-BASED FOLLOW CLOSED-LOOP PASS.** Actual1회8초,CRUISE120→FOLLOW37cycles(frame6152/elapsed6.15s),validlead79/79,controlvalid157+startupwait3,stale/invalid/collision0. 기존Behavior/Controller불변,target5.5556→4.9144m/s,egoFOLLOW시작5.1608→마지막4.4198m/s. 정지포함minGTgap10.209499m,stop/drain/cleanup복원actor0/serverexit0. 신규9/전체1058PASS,원B4G두run126hash불변. B4Gcheckpoint e2cbbd7 push완료;M3-D미commit. FOLLOW37주기/undershoot관측으로production/장기안정성미검증. [보고서](M3_D_FIRST_FOLLOW_2026-09-23.md).

Freshness0.25s=기존B4Gage0.10+detector0.10+control0.05. 초기gap12m로기존FOLLOW진입11.333m를통과하도록구성하고12mShadow-onlyGTguard는FOLLOW에서제외;기존collision/route감독유지. 신호는scenario-disabled이며sensor인식으로위장하지않음. Generic sensor-lead-summary의고정FOLLOW NOT_RUN문구는metadata불일치로원본보존/최종보고명시.

## 2026-09-23 — M3-D sustained FOLLOW 범위 고정 및 완료 해석

사용자 승인으로 first FOLLOW checkpoint55aa525를 선별 push했다. 추가 actual은 초기gap10m/window10s의 1회만 수행했고 기존 headway1.5s/stop3m/decel2m/s²/freshness0.25s 및 모든 추정·제어 알고리즘은 유지했다. 연속5초는 production 기준이 아닌 통합 관찰 목표이며 timestamp first-to-last로 판정했다. 실제 연속5.400000080s PASS로 M3 FOLLOW 1차 통합 완료 처리 가능, production 성능은 NOT_VERIFIED다. 여러seed/반복성은 M5로 유보한다. 다음 후보는 센서 기반 앞차 정지 대응이며 이번에는 실행하지 않는다. [상세](M3_D_SUSTAINED_FOLLOW_2026-09-23.md).

## 2026-09-23 — M3-D2 stopped-lead actual1회 FAIL

Sustained checkpoint11파일 a079634a8a9b248522e2c05473a9ab8d825137fb push완료. D2는기존Behavior/Controller·freshness0.25/P10/median/support6불변,lead7초cruise후1m/s²감속·window18초·initial10m로사전고정했다. 신규5포함관련18/M3 669/Windows1067 PASS(exit0) 후fresh PID22468로actual정확히1회.

Window+10.650s/frame3231에서age0.250000003725s(frame3226)의strictfreshness위반으로INVALID→ABORT. Lead완전정지이전이어서정상stopped-lead응답PASS가아니다. Target감소/ego감속은확인;ABORT후brake1·finalspeed0·hold1s·collision0·minGTgap6.285480m·drain/cleanup/settings-weather-spectator복원·actor0·serverexit0. Runtime no_invalid는Localization에한정되며leadcontrolINVALID1별도기록. Frame3228후속결과는drain에존재하나제어반영지연원인은미확정;3.725ns 경계차이만을유일원인으로단정하지않는다.

원본FAIL/ABORTED60파일과manifest보존,기존FOLLOW두run/B4Gcorrected189hash불변. 실제실패후수정·튜닝·재시도0. D2미commit/미push/Notion0. 다음하나:저장된관측전달/소비timing과freshness경계진단. [상세](M3_D2_STOPPED_LEAD_2026-09-23.md).


## 2026-09-23 — D2 freshness boundary minimal offline diagnosis

**D2 freshness boundary offline correction verified.** Frame3226→3231은5ticks이고age0.250000003725s는5×float32(0.05)다. 기존inclusive0.25s 경계의수치구현문제를국소수정했다. 단RGB3227 arrival186.8ms/ingress지연 및3228추론58.7ms도실측되어순수FLOAT_BOUNDARY로단정하지않는다. Timestamp기준/약3.725ns표현오차만허용,0.30s완화없음. 신규포함관련19/M3 674PASS,원60hash불변. OriginalD2FAIL/ABORTED·stopped-leadNOT_VERIFIED·sustainedFOLLOW PASS유지. CARLA/commit/push/Notion0. [진단](M3_D2_FRESHNESS_DIAGNOSIS_2026-09-23.md).

## 2026-09-23 — corrected D2 actual1회와 meaningful stale

**M3-D2 CORRECTED SENSOR-BASED STOPPED-LEAD RESPONSE FAIL / runtime ABORTED.** Corrected actual1회 `m3d2-20260923-stopped-lead-02`. Frame1633/source1628 age0.250000003725s는허용됐고,1634의6ticks/0.300000004470s는정상INVALID→ABORT. RGB1630 arrival287.333ms,다음결과는abort보다5.846ms늦어실제pipeline지연이다. FOLLOW123/CRUISE87,정상lead/ego정지NOT_REACHED;ABORT후stop hold1s/collision0/GTfallback0/cleanup복원actor0/serverexit0. Original60hash보존. Freshness checkpointbf15cfd push완료,관련94/Windows1073PASS. 추가완화·재시도없음. SustainedFOLLOW PASS유지,stopped-leadNOT_VERIFIED/M2 COMPLETE. [보고서](M3_D2_CORRECTED_STOPPED_LEAD_2026-09-23.md).

5tick표현오차구제는실제작동,6tick거부도유지됐다. 정상FOLLOW정지와ABORT정지를분리한다. 지연의정확한root actor는미확정이며0.30s확대의근거로사용하지않는다. Timing보강/actual결과는미commit,Notion수정없음.

## 2026-09-23 — D2 client-side completed-result handoff

**D2 critical-path ordering fix offline verified; actual revalidation NOT_RUN.** 1628 결과는 다음 tick1630 시작28.082ms 전에 이미 완성됐지만 기존 runner는 tick/수집 후에만 관측을 조립했다. 316.517ms는 생성→assembly 시작 구간이며 단일 lock/IO 원인은 미확정이다. FOLLOW cycle 입구에 완료 결과 poll을 추가하고 기존 제어 전 poll도 유지했다. timestamp/source/freshness0.25s 불변. 신규2/관련96/M3 677PASS. run01 FAIL(float경계+delay)/run02 FAIL(6tick실제지연)/sustainedFOLLOW PASS 유지. Checkpoint faab0df push 완료, 새 순서 수정은 미commit. [진단](M3_D2_CRITICAL_PATH_2026-09-23.md).

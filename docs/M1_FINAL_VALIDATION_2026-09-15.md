# M1 정의 범위 검증 완료 — 2026-09-15

**정상조건 3/3 PASS · 초기 편차 2/2 PASS · 실제 Ctrl+C 검증 1/1 PASS.** 전체 자율주행 프로젝트 완료가 아니다. 마지막 Ctrl+C는 사용자가 PowerShell에서 수동 실행했다. 이번 마감 작업은 기존 JSON/JSONL/PNG 검토·재계산·문서화이며 추가 CARLA 접속/주행, 기능 수정, 테스트 재실행은 하지 않았다.

## 범위와 사전 기준

Windows CARLA 0.9.16 ↔ WSL2 Ubuntu22.04/Python3.10, Town02의 약90.0086m 거의 직선 경로, 주변 교통 없음, Ground Truth(시뮬레이터 정답 상태) 입력, 목표20km/h, capture=true. 직접 Python 진입점 → CARLA API → 현재 지도 확인 → 필요할 때 Town02 load 최대1회 → 새 지도 확인 → 기준 상태 저장 → runner → 평가/저장 → 자기 차량·센서 cleanup(정리) → 설정·날씨·시점 복원 → Town02 유지.

- cruise speed MAE(순항 속도 절대오차 평균) ≤0.50m/s.
- lateral RMSE(횡오차 제곱평균제곱근) ≤0.50m, endpoint error(종점 거리) ≤1m.
- 최종속도 ≤0.2m/s를1초 유지, 충돌0, JSON/로그/촬영 저장·cleanup·복원 성공.
- ±0.5m: 시작 후5초 안에 |횡오차|≤0.25m 진입, 이후 최소1초 연속 유지, 완주. **프로젝트 내부 개발 기준이며 수업 공식 기준이 아니다.**
- Ctrl+C: 정상 완주로 오판하지 않고 INTERRUPTED, 부분 증거 일치, 제동 호출 오류 없음, cleanup·사후 복원 PASS. 중단 주행에 정상 완주 성능 기준을 적용하지 않는다.

## 실제 결과

| 실행 | Outer | 속도 MAE(m/s) | 횡 RMSE(m) | 종점(m) | 최종속도(m/s) | PNG | 충돌 |
|---|---|---:|---:|---:|---:|---:|---:|
| N1 | PASS | 0.101526 | 0.001095 | 0.249440 | 0 | 225 | 0 |
| N2 재시도 | PASS | 0.208881 | 0.001131 | 0.247490 | 0 | 227 | 0 |
| N3 | PASS | 0.151641 | 0.001147 | 0.248806 | 0 | 226 | 0 |
| +0.5m | PASS | 0.145143 | 0.129355 | 0.248387 | 0 | 226 | 0 |
| -0.5m | PASS | 0.103314 | 0.129112 | 0.247551 | 0.000155 | 225 | 0 |
| Ctrl+C 01 | FAIL | 해당 없음 | 해당 없음 | 해당 없음 | 해당 없음 | 90 | 0 |
| Ctrl+C 02 | PASS | 해당 없음 | 해당 없음 | 해당 없음 | 해당 없음 | 80 | 0 |

정상/편차5회 모두 완주·1초 정지·결과저장·촬영·정리·설정/날씨/시점 복원 PASS. 정상3회만 반복성3/3의 분모로 쓴다. 실제 중단 시험은 **2번 시도하여 이전1번 FAIL을 보존하고, 보완 후 요구 검증1/1 PASS**다. 모든 실제 실행을 합하면 위7회이며 N2 준비 실패(주행0)와 승인 서비스 차단 NOT_RUN을 성능 시험 횟수에 합치지 않는다. 수치는 반올림 표기이고 전체 정밀도는 [summary.json](evidence/m1-final-2026-09-15/summary.json)에 보존했다.

| 표의 이름 | 실제 실행 ID |
|---|---|
| N1 | final-20260915-N1 |
| N2 | final-20260915-N2-retry1 |
| N3 | final-20260915-N3 |
| +0.5m | final-20260915-offset-plus05 |
| -0.5m | manual-20260915-offset-minus05-01 |
| Ctrl+C 01 / 02 | manual-20260915-ctrlc-01 / manual-20260915-ctrlc-02 |

## 양방향 복귀 원본 재계산

각 run/samples.jsonl의 elapsed_s 순서와 cross_track_m을 읽었다. 최초 |cross_track_m|≤0.25인 샘플부터 조건이 끊기기 전까지의 마지막 시각에서 최초 시각을 빼 연속 유지 시간을 구했다. 완주5회의 평가는 기존 autonomy.evaluation.evaluate를 변경 없이 원본 로그에 적용하여 저장된 결과와 일치함을 확인했다(부동소수 반올림 오차 허용1e-12, 합격 수치 변경 없음).

| 항목 | +0.5m | -0.5m |
|---|---:|---:|
| 첫 기록 시각(s) | 0.05 | 0.05 |
| 실제 첫 횡오차(m) | +0.500000113 | -0.500000113 |
| ±0.25m 최초 관측(s) | 1.750000026 | 1.750000026 |
| 진입 시 횡오차(m) | +0.246915477 | -0.243382494 |
| 연속 유지(s) | 19.350000288 | 19.300000288 |
| 마지막 샘플(s) | 21.100000314 | 21.050000314 |
| 완주까지 유지 | PASS | PASS |
| 5초 이후 최대 절대 횡오차(m) | 0.004125458 | 0.005567116 |

20Hz 샘플 기준 관측이며 샘플 사이의 연속 상태까지 측정했다고 주장하지 않는다. 양쪽 모두 사전 내부 기준 PASS다. -0.5m 원본421행으로 로컬 `results/m1/manual-20260915-offset-minus05-01/lateral-error-timeline.csv`를 새로 생성했다. +0.5m와 동일한 elapsed_s/frame/simulation_seconds/lateral_error_m/within_025m/speed_mps/target_speed_mps 형식이며 기존 결과는 덮어쓰지 않았다.

## Ctrl+C 문제 → 수정 → 실제 재검증

1. `ctrlc-01`: run=INTERRUPTED, interrupt_check=PASS, 부분 로그161개와 정상 PNG90장. 핵심 중단·제동호출·자기 actor 삭제·runner 내부 복원은 PASS였지만 inventory(저장 목록)는89개였다. 정상 `02326678.png` 한 장이 목록에서 누락되어 `Capture inventory missing, duplicated or inconsistent`로 outer FAIL. outer 사후 상태 조회는 증거 오류 뒤 중단되어 NOT_RUN이었다.
2. 원인과 보완: PNG 파일 저장과 목록 등록 사이의 interrupt(중단 신호)를 한 이미지 처리 구간 끝까지 지연한다. 완료 파일을 검증하고 runner 소유 목록에 등록한 뒤 중단을 전달한다. 직접 예외에도 완료 PNG만 등록한다. 손상·누락·중복 검사는 유지한다. evidence FAIL이어도 사후 상태를 가능한 범위에서 조회하고 restoration 결과를 독립 보존하되 outer FAIL은 유지한다.
3. 이전 승인 작업의 신규19/19 및 전체 관련85/85 오프라인 PASS(WSL Python3.10.12, exit0)를 [보완 기록](M1_CTRLC_CAPTURE_FIX_2026-09-15.md)에서 확인했다. 이번 마감에서 다시 실행하지 않았다.
4. `ctrlc-02`: outer PASS / run INTERRUPTED / kind manual-interrupt / interrupt_check PASS / errors[]. 부분 로그141개, 정상 PNG80개와 목록80개 일치, evidence PASS, cleanup ok=true, restoration PASS/ok=true, 충돌0. 제동 호출의 기록된 오류는 없으나 중단 직후 실제 완전 정지를 별도 측정한 것은 아니다.
5. 마지막 사후 관측(18:25:34 KST): Town02, synchronous_mode=false, fixed_delta_seconds=null, no_rendering_mode=false, 자기 차량·센서 없음, 설정·날씨·시점 복원 PASS. 현재 서버를 다시 조회한 결과가 아니라 저장된 마지막 관측이다.

사용자가 ctrlc-01 중 Ctrl+V로 명령 문자열을 붙여넣은 후 Ctrl+C를 한 번 눌렀다는 사실은 사용자 보고로 보존한다. 별도 실행/파일 손상/실패 원인이라는 증거는 없다. 이전 FAIL 파일은 삭제·수정하지 않았고 작은 원본 JSON 사본도 이번 증거에 포함했다.

## 코드 기준과 검증의 경계

이전 known-good c9ca5d5 → 정상3/3 백업 c237fd0 → 이번 M1 마감 후보 순서다. **N1/N2/N3/±0.5m는 촬영 중단 보완 전 동일 코드, Ctrl+C02는 보완 후 코드**다. 모든 시험을 최종 코드로 다시 실행했다고 쓰지 않는다. source/config의 SHA256(파일 내용 식별값)은 summary.json과 각 원본 run JSON에 있다. 현재 코드가 Ctrl+C02 실행 기록의 source/config 해시와 일치함을 확인했다.

현재 변경은 capture_evidence.py, adapter의 파일/목록 중단 처리, runner의 촬영 목록 전달2곳, 직접 진입점의 evidence/restoration 분리, 관련 테스트다. Controller/PID·Route·Behavior·평가·config·경로·합격 수치는 기존 실제 PASS 상태를 유지했다. 촬영 보완 후 정상·편차 회귀는 오프라인85개로 확인했으며, 해당5개 실제 주행을 보완 후 재반복한 것은 아니다.

첫 N2 준비는 sync=true/fixed_delta=0.05 때문에 주행 없이 차단됐다. N1 종료 false/null → 첫 N2 준비 true/0.05를 만든 실행 주체는 미확정이다. PID23936 종료는 사용자 작업 관리자 종료이며 crash가 아니다. 이후 새 서버의 정상 초기 상태에서 N2 PASS한 사실과 미확정 원인을 구분한다. -0.5m 승인 서비스 `Selected model is at capacity` 차단도 NOT_RUN으로 보존하며 프로젝트 성능 실패가 아니다.

## 발표 자료와 보존

- [발표용 묶음](evidence/m1-final-2026-09-15/index.html): 실제 로그 기반 표·그래프·대표 캡처.
- [자료 설명 및 출처](evidence/m1-final-2026-09-15/README.md): 모든 원본 로그를 사용한 전체 시간 그래프, 두 대표 PNG의 run/frame/시각/해시.
- [정상 속도](evidence/m1-final-2026-09-15/normal-speed.svg), [정상 횡오차](evidence/m1-final-2026-09-15/normal-lateral.svg), [양방향 복귀](evidence/m1-final-2026-09-15/offset-recovery.svg), [Ctrl+C 이력](evidence/m1-final-2026-09-15/ctrlc-flow.svg).
- 작은 원본 결과 JSON, 해시·재계산 요약, 대표 PNG2장만 Git에 선별한다. 전체 PNG·JSONL·영상·환경별 임시 서버 기록·설치물·venv는 로컬 보존하며 Git에 넣지 않는다. 원본 없는 다른 PC에서 기존 그래프를 재계산하려면 원본 로그의 별도 전달이 필요하다. 저장소만으로 제공되는 증거는 결과 JSON·그래프·대표화면·해시다.

## 남은 범위와 다음 행동

M1 정의 범위만 완료. 곡선, 신호 대응, 앞차 대응, 센서 인식, ROS2 실통합, OpenSCENARIO/ScenarioRunner 실실행은 미검증이다. 빈 도로의 한 경로·소수 반복 결과로 일반 주행 안전성을 주장하지 않는다.

내일 첫 행동은 이 문서와 그래프를 조교님께 보여 주고 M1 범위·다음 통합 우선순위를 확인하는 것이다. 기능 확장/추가 설치는 이번 작업에 포함하지 않는다.

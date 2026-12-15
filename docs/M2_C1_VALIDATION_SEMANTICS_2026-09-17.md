# M2-C1 validation semantics — 오프라인 완료

**M2-C1 retry physical run preserved; validation semantics corrected offline; repeated validation NOT_RUN**

## 범위와 적용 상태

수치 재계산 비교를 보완하고 elapsed-time 정지 판정을 순수 Python 후보로 구현했다. 실제 M2-C 실행 경로의 20샘플 종료를 이번에 자동 전환하지 않았다. 사용자가 요청한 전환 제안과 검토 범위에 맞춰, 다음 실제 실행 전에 후보 채택 및 연결을 별도로 확정한다. Controller, Localization, Route, M1 평가/runner, C0, 현재 C1 drive/entrypoint의 실행 동작은 불변이다. CARLA 접속/실제 재주행/commit/push/Notion 수정은 모두 0이다.

- 신규 `src/autonomy/validation_semantics.py`: 명시적 수치 허용오차 비교, `StopDuration` 후보.
- 신규 `scripts/analyze_m2_c1_semantics.py`: 기존 retry 전용 읽기 후처리, legacy trace replay, 역사적 assessment 대조.
- 신규 `tests/test_validation_semantics.py`: 20개 오프라인 검증.
- 과거 실제 결과/판정/보고서는 수정하지 않고 이번 문서와 별도 결과 디렉터리에 후속 사실을 기록한다.

## 1. 수치 차이의 재현과 원인

동일 raw 파일 SHA256을 확인한 뒤, 같은 함수로 재계산했다.

| 환경/계산 방식 | 원래 WSL 저장값과 차이 |
|---|---|
| Windows Python 3.12.14의 기본 합산 | 6개 float 항목, 최대 2.7755575615628914e-16 |
| 같은 Windows에서 합산만 순차 누적으로 대체한 진단 | 차이 0 |
| WSL Ubuntu 22.04.5 / Python 3.10.12 기본 합산 | 차이 0 |
| 같은 WSL의 순차 누적 진단 | 차이 0 |

따라서 이번 6개 차이는 로그 값 변경이 아니라 이 데이터의 합산 경로에 따른 부동소수점 반올림으로 재현된다. 진단 중 합산 함수 대체는 메모리 내 오프라인 실험이며 production 함수는 수정하지 않았다. 증거는 `results/m2/m2c1-semantics-20260917-01/summation-diagnosis-{windows,wsl}.json`이다.

## 2. 비교 계약

지표의 명시된 float 필드에만 `math.isclose(abs_tol=1e-15, rel_tol=1e-14)`를 적용한다. 이는 관측 최대 차이 2.78e-16에 작은 수치 여유를 주며, 기존 성능 합격 기준이나 값 자체를 바꾸지 않는다. 0 부근은 abs_tol, 다른 크기에서는 rel_tol이 적용된다. 허용 필드 목록 밖 float는 exact이다.

재계산한 projection progress는 별도의 `abs_tol=1e-13 m, rel_tol=1e-14`를 사용한다. 첫 Windows 분석에서 진행률에 exact equality를 남겨 FAIL했으며, 130개 값의 최대 차이 4.2633e-14m를 진단했다. 약 100m 규모의 지도 좌표를 빼서 작은 진행률을 계산하므로 결과 자체의 ULP만으로는 반올림 크기를 설명하기 어렵다. 이 크기의 float 좌표에서 ULP는 대략 1e-14m 수준이다. 관측 차이는 수 ULP 수준이며, 1e-13m는 이를 포함하는 작은 절대 여유다. 1e-8m 차이는 여전히 FAIL한다. WSL replay의 진행률 차이는 0이다. 일반 지표의 abs_tol은 넓히지 않았다. 첫 실패 출력은 `windows-analysis/`에, 보완 후 출력은 `windows-analysis-final/`에 보존했다.

exact 유지: 배열 길이/순서, dict key, int/bool 타입, frame/종료 frame, 원래 기록 timestamp, 상태, failure kind, 판정 bool, 기록된 control-cycles와 shadow의 제어 명령 전체. tuple/list는 JSON 배열 의미로만 정규화하고 순서/값을 버리지 않는다. NaN/inf는 거부한다. 기존 control 재계산 replay의 1e-12 명령 차이 한도는 변경하지 않았으며, 기록 간 exact 비교와 별도로 구분한다.

## 3. 정지 기준의 계보와 제안

기존 `runner.py`는 정지 샘플 수를 누적해 20개에서 종료한다. `evaluation.py`는 마지막 20개가 정지 조건을 만족하는지 검사한다. C1 `m2_closed_loop.py`도 sensor stop predicate를 20개 누적했다. 즉 기존 구현은 **sample-count criterion**이었다. 그 시점의 M1/M2 PASS와 보고서 문구는 그대로 보존하고, 새 해석을 소급 적용해 당시 결과를 바꾸지 않는다.

20Hz에서 20개 샘플의 첫 시각과 마지막 시각 사이는 **19 intervals × 0.05s = 0.95s**다. 주기 수에 dt를 곱한 명목 1초와 관측 timestamp 차이는 다르다.

**새 M2-C 이후 추천 기준:** 센서 측에서 기존 속도/종점/remaining 조건을 모두 만족하기 시작한 timestamp를 저장하고, 정상 frame/time 계약을 유지하는 후속 샘플에서 `current_timestamp - first_stop_timestamp >= 1.0`일 때 종료한다. sample count는 진단용이다. 정지 조건 이탈 시 타이머를 reset한다. frame 누락은 연속성을 끊으며 duplicate/backward/nonfinite 시각·frame은 거부한다. GT 평가 타이머는 별도로 둬야 하며 센서 종료 타이머로 GT를 입력하지 않는다.

`StopDuration` 후보는 위 경계에 numeric tolerance를 적용하지 않는다. `nextafter(1.0, 0)`은 FAIL, 1.0 이상은 PASS한다. 균일 20Hz에서는 보통 최소 21개 샘플이 필요하다. 불규칙 timestamp도 개수가 아니라 실제 차이로 계산한다. 샘플 사이의 미관측 물리 상태까지 증명한다고 표현하지 않는다. 실제 센서 readiness/frame/timing 계약을 함께 유지하는 것이 전제다.

**현재는 후보 구현·테스트만 완료했다.** 기존 live drive의 종료 조건 전환, M2 전용 GT elapsed 평가 연결 및 저장 필드 연결은 다음 검토 사항이며 아직 적용하지 않았다. M1의 공용 평가를 바꾸어 과거 시험을 재정의하지 않는다.

## 4. retry01 원본 분석

센서와 GT 양쪽 모두 마지막 정지 구간은 다음과 같다.

| 항목 | 결과 |
|---|---:|
| 첫 stop timestamp | 24.61673241108656 s |
| 마지막 stop timestamp | 25.566732425242662 s |
| 관측 duration | 0.9500000141561031 s |
| 연속 샘플 | 20 |
| sample-count 20 | PASS |
| elapsed-time 1.0s | 미충족 |
| 종료 frame / cycle | 35133 / 426 |
| 최종 sensor progress / segment | 89.7604896632628 m / 44 |

raw sensor 최대 frame도 35133이다. 기존 retry 로그에 이어지는 센서·제어·GT 정지 샘플이 없으므로 추가 duration을 만들거나 cleanup 이후 시각을 정지 측정으로 간주하지 않는다. 최초 다른 실행의 후속 로그를 합치지 않는다.

## 5. 재검증 결과

- 신규 테스트: 최종 20/20 PASS. 기계 정밀도 차이/실질적 차이/exact 필드/NaN/inf/20개=0.95s/1.0s 경계/속도 이탈/reset/frame 누락/불규칙 시각 검증.
- Windows Python 3.12.14: 수집 310 / 실행 310 / PASS 310, 5.840s, exit0.
- WSL Ubuntu 22.04.5 / Python 3.10.12: 수집 310 / 실행 310 / PASS 310, 25.831s, exit0.
- Windows/WSL 후처리와 legacy raw trace replay 모두 PASS. 기록된 control 내용 exact, frame sequence exact, 종료 frame exact, progress 허용오차 이내. WSL progress 재계산은 exact.
- runtime `FIRST_RUN_PASS`, historical assessment `FAIL / POSTRUN_VERIFICATION_INCOMPLETE`는 서로 다른 범위라는 사실 및 공통 지표/cleanup/restoration 일치 확인. 두 JSON의 기존 status/failure kind를 수정하지 않았다.
- 분석 PASS는 재분석 절차의 성공이다. 실제 retry를 `연속 1초 PASS`로 올리는 뜻이 아니다.

## 6. 보존과 다음 검토

최초 보호 manifest 472개 및 retry 원본/분석/보고서까지 합친 720개 파일 SHA256을 보존한다. 현재 실제 실행 코드는 unchanged. 과거 사후 exact 비교 FAIL과 첫 이번 Windows progress 비교 FAIL도 남긴다.

새 기준을 live C1 종료와 별도 GT 평가에 연결할지 검토한 뒤 실제 시험 승인을 결정해야 한다. 연결 시 실제 종료는 이전보다 최소 한 주기 늦어질 수 있으며, timestamp 표현 오차로 한 주기를 더 관측하는 보수적 종료도 가능하다. 이 추가 구간의 촬영·cleanup·복원은 아직 실제로 검증하지 않았다. 반복성/잡음/편차/fault 검증도 NOT_RUN이다.

**다음 1개:** elapsed-time 후보를 M2-C의 센서 종료 및 독립 GT 평가에 연결하는 최소 변경 범위를 검토한다. 실제 재주행은 아직 하지 않는다.

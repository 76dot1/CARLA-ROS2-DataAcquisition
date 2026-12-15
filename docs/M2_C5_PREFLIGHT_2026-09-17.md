# C4 checkpoint 및 C5 실행 전 준비 — 2026-09-17

C4 첫 N1 실제 주행 PASS(seed 2042)는 당시 결과로 보존한다. C4 보조 audit FAIL도 수정하지 않았다.

## Audit 범위 수정

과거 보호목록은 raw 증거와 live source/config가 섞여 있었다. 승인된 m2_readiness.py의 N0/N1 허용목록 변경을 raw 손상처럼 판정한 것이 직접 원인이다. 기존 digest를 바꾸지 않고 2,120개 증거와 7개 개발 파일을 분리했다. 증거 변경 0; 개발 파일의 과거 차이는 Git diff로 보고하며, 테스트 후 실행 코드 해시는 별도로 동결한다. 소스 변경 검사를 없애지 않는다.

새 scripts/evidence_scope.py는 unknown 경로도 보호하고, raw 누락/변경 또는 실행 후 코드 변경이면 실패한다. scripts/assess_m2_n1.py는 C4 사후 판정을 그대로 재사용하며 이 분리를 적용한다. C4 원본 audit는 덮어쓰지 않는다.

## Seed 전달 준비

기존 진입점/adapter/metrics에 있던 seed 2042 고정을 기본값 2042인 명시적 인자로 전달한다. CLI --seed → condition/noise_spec → GNSS/IMU attributes → 평가 metadata로 이어진다. seed 외 noise amplitude, estimator, Controller, Route, elapsed stop, READY/ABORT 및 고정 Gate는 변경하지 않는다. 전체 주행 함수와 주요 알고리즘의 AST/본문 불변을 확인했다.

R1=C4 seed2042, R2=3042, R3=4042를 실행 전에 확정한다. R2 실패 시 R3는 NOT_RUN. 실제 R2/R3 결과는 이 checkpoint에 포함하지 않는다. 현재 준비 시점 R2/R3 NOT_RUN.

## 오프라인 회귀

- audit 및 profile/seed: 13/13 PASS
- Windows Python 3.12.14: 339/339 PASS, 5.170초, exit0
- WSL Ubuntu22.04.5 Python3.10.12: 339/339 PASS, 28.876초, exit0
- C4 canonical B2 N1 definition 및 frozen Gate 불변
- 모든 원본 digest 보존, 새로운 보호 구분만 생성

C4 상세 보고/경량 summary/239파일 manifest를 보존한다. PNG/raw 로그는 Git에 넣지 않는다. 다른 기존 modified/untracked는 제외한다.

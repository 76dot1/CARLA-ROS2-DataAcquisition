# 초기 +0.5m 횡편차 복구 — 실제1회 PASS

실행 ID `final-20260915-offset-plus05`, 2026-09-15 17:24:38.086315~17:25:16.752137 KST, exit0. 현재 main/HEAD `c237fd07972c2dfad8164032725b3691cfd1d0b3`의 정상3/3 PASS 코드·설정·합격 기준을 유지했다. 이번 실제 주행1회, 재시도0, 추가 -0.5m 시험0, commit/push0.

## 조건과 준비

Town02, 기존 약90m 거의 직선 경로, 목표20km/h, 초기 횡편차+0.5m, capture=true. 실행 전 API 읽기에서 Town02/비동기/고정시간간격null/렌더링/차량·센서부재 확인 후 기존 서버를 재사용했다. 서버 시작/지도로드0. 기존 진입점 `--kind offset --offset 0.5 --capture true`를 사용했으며 Controller/Route/runner/평가/파라미터 수정은 없다. 코드·config는 N1~N3와 동일하고 사용 코드/테스트 해시 및 run/result.json의 src/config 해시도 동일하다.

## 편차 복구 내부 기준

**이 기준은 수업 공식 기준이 아닌 우리 프로젝트 내부 개발 검증 기준이다.** 시작5초이내 |lateral error|≤0.25m 진입, 최소1초유지, 이후 경로완주를 요구한다.

| 항목 | 실측 | 판정 |
|---|---:|---|
| 요청 초기 편차 | +0.5m | 적용 |
| 최초 주행 샘플(t=0.05s) 횡편차 | +0.500000112675467m | 시작 편차 확인 |
| ≤0.25m 최초 관측 시각 | 1.750000026077032s | PASS ≤5s |
| 해당 시점 횡편차 | +0.24691547733223787m | 영역 진입 |
| 연속 유지 종료 시각 | 21.1000003144145s | 완주까지 유지 |
| 연속 유지 관측 기간 | 19.35000028833747s | PASS ≥1s |
| 5초 이후 최대 절대 횡편차 | 0.004125458462553378m | 복귀 후 편차 |
| 최종 횡편차 | +0.0003807580163251422m | 완주 |

시각은 주행 루프 시작 기준 시뮬레이션 elapsed_s다. 준비/3초 관찰 대기는 제외한다. 20Hz(0.05초 간격)의 관측값이므로 1.75초는 표본에서 처음 확인한 시각이며 두 표본 사이의 정확한 연속시간 진입 시각을 주장하지 않는다. 평가 함수는 수정하지 않았고, 추가 기록에서는 원본 시각 차이로19.35초 유지를 확인했다. 실제 차량 안전이나 관측 간 모든 순간의 오차를 보장하는 검증은 아니다.

| 시뮬레이션 경과시간(s) | 횡편차(m) |
|---:|---:|
| 0.05 | +0.500000 |
| 1.00 | +0.446226 |
| 1.75 | +0.246915 |
| 2.00 | +0.188296 |
| 3.00 | +0.042641 |
| 4.00 | +0.000785 |
| 5.00 | -0.002650 |
| 10.00 | -0.000350 |
| 15.00 | -0.000311 |
| 21.00 | +0.000381 |

전체422샘플은 원본JSONL 및 아래 CSV에 보존한다. 표는 시간별 설명용이며 전체 평가에는 모든 표본을 사용했다.

## 기존 정상 주행 기준 동시 검증

| 항목 | 결과 | 판정 |
|---|---:|---|
| cruise speed MAE | 0.14514310511102238m/s | PASS ≤0.50 |
| lateral RMSE | 0.12935524464351458m | PASS ≤0.50 |
| endpoint error | 0.2483868629910594m | PASS ≤1 |
| 최종속도/종점 정지 | 0m/s, 마지막20샘플 정지조건 충족 | PASS ≤0.2,1초 |
| 충돌 이벤트 | 0 | PASS |
| 촬영 이미지 | 226장/107958817bytes | PASS,200MiB이하 |
| 주행로그와 frame/시각 일치 이미지 | 211장 | PASS |
| 주행/순항 샘플 | 422/216 | PASS |
| JSON/로그 저장 | 성공 | PASS |
| 차량·센서 cleanup | actor141/142/143 삭제·부재 확인 | PASS |
| settings/weather/spectator 복원 | 모두 성공, 시점 위치·각도 오차0 | PASS |
| 종료 후 지도/설정 | Town02/false/null/rendered | PASS |

사후 원본 표본으로 MAE/RMSE 재계산값이 저장값과 부동소수점 정밀도 내 일치함을 확인했다. 마지막 성공 단계 restoration, errors 없음. 종료 후 별도API 관측에서 vehicle/walker/sensor 부재 확인. 기존 서버와 Town02를 유지하고 추가 시험하지 않는다.

## 재현 및 증거

```powershell
wsl.exe -d Ubuntu-22.04 -u taeho --cd '/mnt/c/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex' --exec /home/taeho/.venvs/carla-project/bin/python -B -X utf8 scripts/run_m1_direct_recovery.py --host 172.29.80.1 --output results/m1/final-20260915-offset-plus05 --kind offset --offset 0.5 --capture true
```

- `results/m1/final-20260915-offset-plus05-initial.json`: 실행 전 읽기 관측.
- `results/m1/final-20260915-offset-plus05/recovery-result.json`: 전체 실행 판정.
- 같은 폴더 `before.json`, `started.json`, `run/result.json`, `run/samples.jsonl`, `run/frames/*.png`.
- `lateral-recovery-summary.json`: 최초 진입/연속 유지/이후 오차/시간별 값, 원본 samples SHA256.
- `lateral-error-timeline.csv`: 전체422샘플의 시간/frame/횡오차/영역진입/속도.
- 대표 렌더링 확인: `run/frames/01601900.png`, frame1601900, simulation_seconds3850.07222205773. 진입 직전1.70초 부근의 같은 실행 화면이다.

정상 반복3/3 PASS 보존, 편차1/2 PASS(+0.5m만), 실제Ctrl+C0/1. -0.5m/중단/최종그래프·발표증거마감은 남으며 곡선 경로 미검증, M1 전체 완료 아님. 다음 후보는 -0.5m 초기 횡편차1회이나 이번에는 실행하지 않는다.

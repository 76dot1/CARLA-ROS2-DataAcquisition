# -0.5m 편차 시험 — 실행 권한 검토 차단, 주행 NOT_RUN

2026-09-15. 사용자 승인 범위는 정상3/3 및 +0.5m PASS 코드/설정/합격기준을 유지하고 -0.5m/20km/h/동일경로/capture=true 실제1회다. 이번에는 주행에 도달하지 못했다.

## 마지막 성공 단계

AGENTS/PROJECT/STATUS/NEXT_ACTIONS 및 실제 Git 상태를 확인했다. branch main, HEAD c237fd07972c2dfad8164032725b3691cfd1d0b3. 정상3/3 manifest의 사용 코드/테스트 해시 및 +0.5m run/result.json의 소스/설정 해시는 현재 파일과 모두 동일했다. 새 결과 경로 및 초기관측 파일이 없는 것을 확인했다. 기존 문서 미커밋 변경과 과거 untracked 자료는 보존했다.

## 실패 단계와 직접 오류

현재 서버의 Town02/비동기/고정시간간격null/렌더링/잔존차량센서부재를 확인할 기존 WSL Python 읽기 명령을 요청했으나 exec_command의 CreateProcess 이전 자동 승인 검토에서 거부됐다.

```text
Automatic approval review failed:
Error running remote compact task:
Selected model is at capacity. Please try a different model.
```

도구 결과는 Rejected이며 셸 명령의 종료 코드가 아니다. 실행 권한 검토 서비스의 모델 용량 오류로서 CARLA API timeout, 서버 설정 불일치, Controller 성능 실패와 구분한다. 현재 서버 실제 상태는 조회되지 않았고 동기 모드 등이 정상이라고 추정하지 않는다. 우회 실행/재시도 없이 중지했다.

## +0.5m와 비교

| 항목 | +0.5m 기존 결과 | -0.5m 이번 요청 |
|---|---:|---|
| 시작 횡편차 | +0.500000112675467m | 미측정 |
| ±0.25m 최초 관측 | 1.750000026077032s | 미측정 |
| 이후 연속 유지 | 19.35000028833747s | 미측정 |
| 완주 | PASS | NOT_RUN |
| speed MAE | 0.14514310511102238m/s | 미측정 |
| lateral RMSE | 0.12935524464351458m | 미측정 |
| endpoint error | 0.2483868629910594m | 미측정 |
| 최종 속도 | 0m/s | 미측정 |
| collision | 0건 | 미측정 |
| 촬영 이미지 | 226장 | 미생성 |

- -0.5m 주행0, CARLA 접속0, CSV/실측JSON/이미지 미생성. 이 문서는 실행 차단 증거다.
- 정상3/3 PASS, 편차1/2(+0.5m만), 실제Ctrl+C0/1 유지. 성능 FAIL로 계산하지 않는다.
- 코드/설정/평가/합격기준 수정0, 재시도0, 서버조작0, commit/push0.
- 다음 후보는 승인 검토 서비스 복구 후 동일 범위의 -0.5m 시험 재개다. 이번에는 추가 실행하지 않는다.

## 후속 재개 승인 후 동일 서비스 차단

사용자가 직전 차단을 프로젝트 실패로 분류하지 않고 같은 조건으로 재개하도록 승인했다. 코드/설정/테스트 해시 동일 및 새출력경로 부재를 다시 확인한 뒤 WSL 읽기 명령을1회 요청했다. 자동 승인 검토가 동일한 Selected model is at capacity 오류로 CreateProcess 이전에 거부했다. 후속 요청에서도 WSL명령실행0/CARLA접속0/주행0이다. 첫 차단 기록을 보존하고 프로젝트 성능 FAIL로 누적하지 않는다. 이번 후속 요청 안에서 추가 시도/우회/설정·코드 수정/commit/push 없이 중지했다. 정상3/3 PASS·편차1/2 PASS·-0.5m NOT_RUN·Ctrl+C0/1 유지.

## 세 번째 승인 요청 — 서버 읽기 PASS 후 주행 명령 승인 차단

2026-09-15 17:38:06.172928 KST에 기존 서버의 읽기 API 명령은 실제 실행되어 exit0/PASS했다. Town02, synchronous_mode=false, fixed_delta_seconds=null, no_rendering_mode=false, vehicle/walker/sensor 모두 부재였다. 관측 원본은 results/m1/final-20260915-offset-minus05-initial.json에 저장됐다.

이어 기존 직접 진입점(--kind offset --offset -0.5 --capture true) 주행 명령을1회 요청했으나 자동 승인 검토가 Selected model is at capacity 오류로 CreateProcess 이전에 거부했다. 이 주행 명령의 WSL 실행/runner/차량센서생성/주행은0이다. 앞선 두 승인 요청은 읽기 명령도 실행되지 않았지만, 이번 요청은 읽기 CARLA 조회1회가 수행됐다는 차이를 구분한다.

마지막 성공 단계=서버 읽기 준비 조건 PASS. 차단 단계=주행 명령 실행 전 자동 승인 검토. 실제주행 -0.5m NOT_RUN, 성능측정값/CSV/주행결과JSON/이미지미생성. 추가시도/우회/서버조작/코드설정수정/commit/push없음. 이번을 세 번째 실제시험이나 프로젝트FAIL로 누적하지 않는다. 정상3/3·편차1/2·Ctrl+C0/1 유지. 향후재개시이번초기관측은과거시점으로보존하고새현재관측을별도이름에저장해야한다.

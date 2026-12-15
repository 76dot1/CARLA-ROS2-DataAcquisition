# N2 새 서버 재시도 — 정상 주행 1회 PASS

실행 ID `final-20260915-N2-retry1`, 2026-09-15 16:20:06.023840~16:20:47.847449 KST. 세션/주행 PASS, 종료 코드0, 마지막 성공 단계 restoration, errors 없음. 기존 실패 `final-20260915-N2`는 덮어쓰지 않았다. 이번 승인에서 새 서버 시작1회, 정상 주행1회, 성공 후 추가 시도0.

## 종료 원인 정정과 별도 미확정 항목

사용자는 PID23936의 16:06:28 종료가 Windows 작업 관리자를 통한 본인의 직접 종료라고 확인했다. 따라서 자발적 crash/원인 미확정 장애로 추적하지 않는다. `M1_N2_SETTINGS_DIAGNOSIS_2026-09-15.md` 상단에도 사용자 확인을 정정 기록으로 추가했다. N1 종료 후 false/null → 이전 N2 준비 true/0.05 변화의 주체/원인은 여전히 미확정이며 이번 성공으로 소급 해결됐다고 주장하지 않는다.

## 고정 코드와 최초 상태 확인

N1 당시 production32파일 및 직접 진입점 테스트 SHA256이 실행 전후 동일하다. N1/N2 run/result.json의 config와 코드/설정 hashes도 동일하다. Controller/Route/runner/평가/합격 기준/진입점/서버 시작 스크립트 수정0. main known-good c9ca5d5911b29b2323f18b3c79f614fb42ef0069 유지, commit/push0.

기존 고정 시작 스크립트가 기존 프로세스/포트 점유 및 공간 조건을 확인한 뒤 PID7764를1회 시작했다. 생성 시각 2026-09-15T07:19:16.4985939Z. 새로운 PowerShell 관리 계층은 만들지 않았다.

지도 로드/runner 전에 기존 SessionObserver.snapshot()의 기본 읽기 모드로 최초 상태를 저장하고 synchronous_mode=false 및 no_rendering_mode=false를 확인했다. 이후 기존 직접 진입점이 Town02를1회 로드하고 새 world의 기준 상태를 저장·검증한 뒤 주행했다. 비동기 상태를 강제로 적용하는 코드는 추가하지 않았다.

| 관측 단계 | 시간 KST | 실제 지도 | synchronous_mode | fixed_delta_seconds | no_rendering_mode |
|---|---|---|---|---|---|
| 새 서버 최초, 지도 로드 전 | 16:19:47.890164 | Town10HD_Opt | false | null | false |
| Town02 준비 후, 주행 전 | 16:20:09.120467 | Town02 | false | null | false |
| 주행 중 기존 adapter 설정 | run/result.json environment.settings | Town02 | true | 0.05 | false |
| cleanup 후 별도 관측 | 16:20:47.846037 | Town02 | false | null | false |

주행 중 true/0.05는 기존 20Hz 폐루프 실행의 의도된 설정이다. 종료 후 원래 false/null로 복원됐으며 지도 Town02와 서버를 유지한다.

## N1/N2 결과 비교

두 주행 모두 기존 약90m 거의 직선 경로, 목표20km/h, 초기 편차0m, capture=true. 판정은 기존 절대 합격 기준으로 수행했으며 N1보다 오차가 커졌다는 이유로 실패시키지 않았다.

| 항목 | N1 | N2 retry1 | N2 판정 |
|---|---:|---:|---|
| 순항 속도 MAE (m/s) | 0.10152602990836657 | 0.20888095843919868 | PASS ≤0.50 |
| 횡오차 RMSE (m) | 0.0010950958758172919 | 0.0011308887633574897 | PASS ≤0.50 |
| 종점 오차 (m) | 0.24943991342758715 | 0.24749022318909206 | PASS ≤1 |
| 최종 속도 (m/s) | 0 | 0 | PASS |
| 종점 정지 유지 | 20샘플/1초 충족 | 20샘플/1초 충족 | PASS |
| 충돌 이벤트 | 0 | 0 | PASS |
| 주행/순항 샘플 | 420/216 | 425/221 | PASS |
| 저장 PNG | 225 | 227 | PASS |
| 이미지 bytes | 107181859 | 108152964 | PASS ≤200MiB |
| 로그 frame/시각과 일치한 주행 이미지 | 210 | 212 | PASS |
| 자기 차량·센서 cleanup | PASS | PASS | actor135/136/137 삭제·부재 확인 |
| settings/weather/spectator 복원 | PASS | PASS | 시점 위치 오차0.000030517578125m, 각도0도 |
| 결과 JSON/샘플 로그 저장 | PASS | PASS | 반환값/저장값 일치 |

원본 samples.jsonl에서 N2 MAE/RMSE를 재계산하여 저장값과 일치함을 확인했다. 마지막20샘플의 속도·잔여거리·종점거리 정지 조건도 충족했다. 이는 저장 데이터 검토이며 추가 주행/회귀 테스트가 아니다. 대표 frame8586 이미지(시뮬레이션시각15.63713600859046)를 열어 실제 렌더링을 확인했다.

## 재현 명령과 증거

```powershell
& 'C:/Users/thk0631/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe' -NoProfile -NonInteractive -File scripts/start_m1_town02.ps1 -Mode Start -InstallRoot 'D:/CARLA/0.9.16' -OutputDirectory 'results/m1/final-20260915-N2-retry1-server'
```

그 뒤 기존 WSL Python에서 SessionObserver.snapshot('172.29.80.1')을 prepare_town02 기본값 false로 호출해 아래 initial.json에 저장했다. 이 최초 읽기가 정상인 것을 확인한 다음에만 아래 명령을1회 실행했다.

```powershell
wsl.exe -d Ubuntu-22.04 -u taeho --cd '/mnt/c/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex' --exec /home/taeho/.venvs/carla-project/bin/python -B -X utf8 scripts/run_m1_direct_recovery.py --host 172.29.80.1 --output results/m1/final-20260915-N2-retry1 --kind normal --offset 0 --capture true
```

- `results/m1/final-20260915-N2-retry1-initial.json`: 지도 로드 전 최초 상태와 읽기 이벤트.
- `results/m1/final-20260915-N2-retry1-server/server-started.json`: 고정 시작 인수와 PID.
- `results/m1/final-20260915-N2-retry1/recovery-result.json`: 세션 전체 판정/준비 이벤트/복원 후 상태.
- 같은 폴더 `before.json`, `started.json`, `run/result.json`, `run/samples.jsonl`, `run/frames/*.png`.
- 대표 화면 `run/frames/00008586.png`.

최종 정상 주행2/3 PASS. 이전 N2 준비 실패와 이번 새 서버 성공을 함께 보존한다. 동일 서버에서의 연속 재사용 성공을 이번 결과로 주장하지 않는다. N3/±0.5m/실제Ctrl+C는 NOT_RUN, 곡선 경로 미검증, M1 전체 완료 아님. 이번에는 N2 승인 범위만 수행하고 종료한다.

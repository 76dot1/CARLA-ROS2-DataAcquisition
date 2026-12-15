# M1 직접 실행 경로 복구 — 실제 1회 PASS

2026-09-14 22:51:53~22:52:22 KST. 최종 N1이 아닌 `DIRECT_PATH_RECOVERY_NOT_N1` 시험이다.

## 변경 범위와 이유

- 신규 `scripts/run_m1_direct_recovery.py`: 명시된 host/새 output만 받아 기존 SessionObserver의 Town02 준비, 현재 runner.run(), 저장 결과 일치와 평가/충돌/cleanup 확인, 전후 상태 비교를 연결한다. 기존 디렉터리는 거부하며 실패 시 재시도하지 않는다.
- 신규 `tests/test_m1_direct_recovery.py`: 성공1회, 지도 준비 실패/불일치 시 주행 차단, 결과 없음/정리 실패/복원 불일치/최종 저장 실패 시 FAIL, 기존 결과 보호를 검사한다.
- 기존 Controller, Route, 평가 및 합격 수치, runner, adapter, 서버 시작 코드는 수정하지 않았다. Town02 명시적 준비와 cleanup·결과 저장 실패 판정도 유지했다.
- 새 경로에 PowerShell preflight, NEW/REUSE 변수, Windows 실행ID, 동적 진단, 반복 Git/해시 검사를 넣지 않았다. 현재 runner 내부의 기존 실행 메타데이터 기록은 유지했다.

## 실행 명령과 결과

아래 명령은 Windows 프로젝트 루트에서 실행했다. WSL 작업 경로를 고정했다.

```powershell
wsl.exe -d Ubuntu-22.04 -u taeho --cd '/mnt/c/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex' --exec /home/taeho/.venvs/carla-project/bin/python -B -X utf8 -c "import sys,unittest; sys.path[:0]=['src','tests']; suite=unittest.defaultTestLoader.loadTestsFromNames(['test_m1_direct_recovery','test_m1_session.Town02PreparationTests']); result=unittest.TextTestRunner(verbosity=2).run(suite); sys.exit(not result.wasSuccessful())"
```

17 tests, 1.672s, OK, exit0. 실제 CARLA를 호출하지 않는 단위/대역 시험이며 관련 최소 범위만 실행했다. 이미 Town02일 때 reload0, Town10일 때 load1, load 실패 차단, 새 지도 확인 후 settings/weather/spectator 기준 저장 순서를 포함한다.

CARLA 프로세스 및 2000~2002 포트 점유를 한 번 읽어 확인한 결과 모두 없었다. 기존 고정 스크립트로 서버를 한 번 시작했다(새 관리 코드 없음).

```powershell
& 'C:/Users/thk0631/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe' -NoProfile -NonInteractive -File scripts/start_m1_town02.ps1 -Mode Start -InstallRoot 'D:/CARLA/0.9.16' -OutputDirectory 'results/m1/direct-recovery-20260914-01-server'
```

서버PID19024. 감독 프로세스는 서버 종료 대기 상태이며 정상 종료 코드를 주장하지 않는다. 시작 기록은 별도 서버 디렉터리의 server-started.json에 있다.

```powershell
wsl.exe -d Ubuntu-22.04 -u taeho --cd '/mnt/c/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex' --exec /home/taeho/.venvs/carla-project/bin/python -B -X utf8 scripts/run_m1_direct_recovery.py --host 172.29.80.1 --output results/m1/direct-recovery-20260914-01
```

복구 진입점 실행 정확히1회, 정상 주행1회, exit0, PASS. 추가 시험/재시도/즉석 수정 없음.

## 실제 호출 순서와 증거

1. 22:51:53 CARLA API 연결 및 client/server0.9.16 확인.
2. 초기 실제 지도 `Carla/Maps/Town10HD_Opt` 확인. 기존 차량/보행자/센서 부재 확인.
3. `client.load_world('Town02')` 1회 성공(약2.897초).
4. 22:51:56 반환 world 지도 `Carla/Maps/Town02` 재확인.
5. 그 뒤 settings/weather/spectator 기준 저장(before.json).
6. 현재 runner.run(config, output/run, host, 20/3.6, 0, None, False) 호출. 기존 거의 직선 경로, dt0.05s, 초기속도0, capture=false.
7. 차량135/센서136 생성, 실제 주행420샘플, 순항216샘플, 종점 정지.
8. 평가·충돌 회수·자기 actor 정리·기존 runner의 복원 및 결과 저장 성공. 저장 JSON과 반환 결과 일치 확인.
9. 읽기 전용 사후 snapshot에서 Town02/actor부재/설정·날씨·시점 일치 확인. 마지막 성공 단계 restoration, errors=[].

## 어제 성공 결과와 비교

| 지표 | dev-20kph-02 | 이번 직접 복구 |
|---|---:|---:|
| 순항 속도 MAE(m/s) | 0.1471748315 | 0.1489513520 |
| 종점 거리 오차(m) | 0.2496415378 | 0.2494585287 |
| 최종 속도(m/s) | 0 | 0 |
| 샘플 수 | 421 | 420 |
| 순항 샘플 수 | 216 | 216 |
| 충돌 이벤트 수 | 0 | 0 |
| capture | false | false |

MAE는 약0.001777m/s 증가, 종점 오차는 약0.000183m 감소했다. 한 번의 비교이므로 성능 개선/통계적 동일성으로 해석하지 않는다. 이번 횡방향 RMSE는0.0011084912m, 최고속도6.0805188429m/s, 평가 항목 전부 true다.

## 저장·정리·복원 및 한계

collision_listening=true, collision_query_ok=true, collisions=[], 기존 collision_sensor_proof PASS 확인. 이는 이번 정상 주행에서 충돌이 기록되지 않았다는 뜻이며 이번에 충돌 유발 시험을 수행한 것은 아니다.

cleanup.ok=true, actors_absent=true, settings_restored/weather_restored/view_restored/map_unchanged=true. 시점 위치/각도 오차0. 사후 독립 snapshot 비교도 모두 통과. 다른 지도 복귀/서버 종료/재시작 없음. 마지막 확인 시 Town02 열람 유지.

실제 검증: Town10→Town02 단일 API 준비와 새 기준 저장, 동일 경로20km/h 주행/정지, 결과 저장/정리/복원. 이미 Town02일 때 reload 없음 및 실패 분기는 이번에는 오프라인 검증이다. 반복 안정성, 최종 N1, 곡선 경로, ROS2/ScenarioRunner 검증은 이번 범위가 아니다. capture=false이므로 이번 실행의 발표용 이미지/영상은 생성하지 않았다. 렌더링 창은 켜져 있었으며 수치/로그는 보존했다.

## 원본 파일

- `results/m1/direct-recovery-20260914-01/recovery-result.json`: 전체 단계·지도 전환 이벤트·전후 상태·판정.
- `results/m1/direct-recovery-20260914-01/before.json`, `started.json`: 주행 전 기준과 시작 기록.
- `results/m1/direct-recovery-20260914-01/run/result.json`, `manifest.json`, `samples.jsonl`: 현재 runner의 평가/메타데이터/시계열.
- `results/m1/direct-recovery-20260914-01-server/server-started.json`: 고정 시작 인수와 PID.
- `results/m1/dev-20kph-02/result.json`: 비교 기준 원본.

발표 사례: 시작 인수만으로 실제 Town02가 보장되지 않음 → API에서 실제 지도 확인 및 최대1회 명시적 로드 → 새 지도 확인 후 기준 저장 → 기존 주행 코드로 실제 PASS. 이번 성공은 과거 Windows 실행 관리 오류 전체를 수정했다는 뜻은 아니며, 복구 시험은 그 계층을 우회했다. 설치/시스템 설정 변경/commit/push 없음.

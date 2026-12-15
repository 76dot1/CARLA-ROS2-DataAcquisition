# 실행이 필요할 때 참고할 안내

기준: **2026-09-21 / M2 완료**. 지금 팀원의 첫 과제는 [브리핑 읽기](00_START_HERE.md)다. 이 문서는 실행을 시작하라는 지시가 아니며 이번 온보딩 작업에서는 테스트·WSL·CARLA를 실행하지 않았다.

## 현재 실행 전 알아야 할 것

- 실제 검증 환경은 Windows CARLA 0.9.16 + WSL Ubuntu 22.04.5 / Python 3.10.12였다. 다른 PC에서 동일 동작을 확인한 것은 아니다.
- M2 최종 C6 코드의 Windows/WSL 369/369 PASS 기록이 있다. 이후 curve preflight 개선의 398/398 및 실제곡선1회 PASS는 [별도 checkpoint](CURVE_CHECKPOINT_2026-09-21.md)로 구분한다. 새 실행에서는 선택한 commit의 수집·실행 수와 종료 코드를 확인해야 한다.
- 현재 [M2 진입점](../scripts/run_m2_closed_loop.py)은 N0/N1 profile과 seed를 선택할 수 있다. 아래 C3 당시의 ‘N0 전용’ 설명은 **과거 상태**다. 현재 인자·지원 조합은 source를 먼저 읽고 판단한다.
- 실제 실행은 fresh-session-per-run 정책과 승인된 시험 범위, 새 run ID/output, 독립 전후 상태 확인·cleanup·복원·전용 서버 종료를 함께 관리한다.
- [고정 Entry Gate](../config/m2_entry_gates_v1.json)의 profile별 holdout 근거와 collision diagnostic 등 로컬 증거가 필요하다. Git clone만으로 이 raw 자료가 제공되지 않으며 없는 증거를 우회·합성해 실행하면 안 된다.
- 오프라인 suite 진입점은 [run_tests.py](../scripts/run_tests.py)다. 구체 Python·WSL·host 경로는 실행 환경을 확인한 후 사용한다. 아래 과거 명령의 계정·경로를 팀원에게 요구하지 않는다.

현재 필요한 작업은 [현재 상태](03_CURRENT_STATUS.md)를 기준으로 정한다. M2는 완료됐고 N1 첫 실행을 다시 할 단계가 아니다. 아래 명령은 기록용이며 기존 output을 그대로 재사용하지 않는다.

<details>
<summary>C3 당시 실행 안내 원문 — 현재 명령으로 그대로 실행하지 말 것</summary>

# 실행 전에 읽을 안내

이 문서는 현재 저장소의 실제 진입점을 설명한다. **팀원 첫 단계는 문서 읽기와 오프라인 테스트다.** 이번 문서 정리에서는 CARLA·WSL·테스트를 실행하거나 설치하지 않았다.

## 확인된 환경

| 역할 | 사용해 검증한 환경 |
|---|---|
| CARLA 서버 | Windows, CARLA0.9.16, Town02 |
| 실제 Python client | WSL Ubuntu22.04.5 / Python3.10.12,기존 carla-project venv |
| Windows 오프라인 회귀 | Python3.12.14 |
| 오프라인 suite | 표준 unittest, 현재 C3 코드326개 PASS(Windows/WSL) |

다른 PC에서 같은 성능·호환성을 확인한 것은 아니다. 전용 GUI나 ROS2/ScenarioRunner 설치는 현재 최소 실행에 포함하지 않는다. `pyproject.toml`의 M0 설명은 초기 메타데이터이며 현재 실제 검증 상태는 [CURRENT_STATUS](03_CURRENT_STATUS.md)를 따른다.

## 테스트만 실행하기

저장소 루트에서 실행한다. [scripts/run_tests.py](../scripts/run_tests.py)가 `tests/test_*.py`를 모아 CARLA 없는 오프라인 suite를 수행한다. 서버 시작·접속 명령이 아니다.

기존 데스크톱 Windows PowerShell에서 사용하는 실행기:

```powershell
& 'C:/Users/thk0631/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe' -B -X utf8 scripts/run_tests.py
$LASTEXITCODE
```

기존 데스크톱 WSL 환경에서 같은 suite를 실행하는 호출:

```powershell
wsl.exe -d Ubuntu-22.04 -u taeho --cd '/mnt/c/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex' --exec /home/taeho/.venvs/carla-project/bin/python -B -X utf8 scripts/run_tests.py
$LASTEXITCODE
```

이 경로와 Linux 사용자는 **현재 데스크톱의 값**이며 새 팀원에게 같은 경로나 계정을 요구하는 것이 아니다. 다른 PC는 실제 설치된 Python과 clone 위치를 먼저 확인한 뒤 동일 진입점을 사용한다. Codex 번들 경로는 업데이트로 바뀔 수 있다. `-B`는 bytecode 쓰기 방지, `-X utf8`은 출력 인코딩 설정이다.

수집 수·실행 수·실패 수·종료 코드를 함께 본다. 현재 기준은 `Ran 326 tests` / `OK` / exit0이다. 일부만 실행하거나 테스트가 하나도 없는 것을 전체 PASS로 기록하지 않는다. 새 코드에서 수가 달라지면 추가/누락 이유를 확인한다. 오프라인 PASS는 실제 주행 PASS가 아니다.

## 실제 주행 전 확인해야 하는 것

1. 승인된 시험 범위와 고정 코드/설정/합격 기준을 확인한다. 다른 실행자와 서버를 동시에 제어하지 않는다.
2. 실제 서버/클라이언트 버전0.9.16,현재 map과 actor,비동기·렌더링 기준 상태,디스크 여유를 확인한다. 예상 밖 actor나 상태를 강제로 지우고 시작하지 않는다.
3. 현재 WSL→Windows host/port를 확인한다. 마지막 C3의 host는 `172.29.80.1:2000`이었지만 재부팅 후에도 같다고 가정하지 않는다.
4. 이전 결과와 다른 새 run ID/output을 사용한다. 기존 결과 디렉터리를 재사용하거나 삭제하지 않는다.
5. 아래 로컬 사전 증거가 정상 보존되어 있어야 한다. 새 Git clone만으로 실제 주행이 바로 가능하다고 주장하지 않는다.

현재 [M2 진입점](../scripts/run_m2_closed_loop.py)은 `results/m2/m2b2-holdout-N0-analysis/metrics.json`의 고정 Entry Gate 근거와 `results/m1/collision-diagnostic.json`을 읽는다. 이 파일과 대용량 원본은 Git에서 제외되어 있다. 없으면 검사를 우회하거나 가짜 JSON을 만들지 말고, 관리 중인 실제 근거의 전달·무결성 확인 방식을 먼저 합의한다. 세부 계약은 [m2_entry.py](../src/autonomy/m2_entry.py)와 [runner.py](../src/autonomy/runner.py)를 참고한다.

## 실제로 사용했던 N0 명령 — 기록용

아래는 성공한 C3 +0.5m의 **과거 실행 명령**이다. 이미 존재하는 결과 경로이므로 그대로 재실행하지 않는다. 새 주행은 승인과 준비 확인 후 새 output으로만 수행한다.

```powershell
wsl.exe -d Ubuntu-22.04 -u taeho --cd '/mnt/c/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex' --exec /home/taeho/.venvs/carla-project/bin/python -B -X utf8 scripts/run_m2_closed_loop.py --host 172.29.80.1 --output results/m2/m2c3-20260917-N0-offset-plus05 --offset 0.5
```

CLI는 `--host`, `--output`, `--offset`(0,+0.5,−0.5; 기본0)을 받는다. 현재 N0·20km/h·capture=true는 내부 고정 조건이며 별도 `--noise N1`, `--capture`, `--speed` 인자를 만들거나 있다고 가정하면 안 된다. −0.5m는 `--offset -0.5`로 실제 검증했다.

현재 runtime의 성공 enum은 `FIRST_RUN_PASS`이며 exit0이다. 이것만으로 C3 복구 평가 전체가 끝나는 것은 아니다. raw Sensor/GT 로그로 편차 진입·유지·완주를 독립 평가하고 lifecycle 결과까지 확인해야 한다. C3의 별도 평가와 CSV 경로는 [보고서](M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md)에 있다. 해당 분석 보조 파일도 로컬 audit에 있으며 신규 clone에 자동 제공되지 않는다.

## 왜 실제 실행은 별도 관리하는가

오프라인 테스트와 달리 실제 실행은 서버의 시간 진행을 소유하고 차량·센서를 생성하며 world settings·날씨·시점을 변경하고 PNG/로그를 쓴다. 실패·중단 시 cleanup과 복원,부분 증거 저장이 필요하다. 서버를 강제로 닫으면 후처리 전에 기록이 끊길 수 있다. 실행 중 오류가 생기면 원본을 보존하고 자동 재시도하지 않는다.

결과는 새 output 아래 `result.json`, `run/result.json`, `run/samples.jsonl`, `run/control-cycles.jsonl`, `run/frames/`, `sensors/`에 남는다. 기준 위반·중단·미실행을 서로 구분한다.

**다음 기술 검증은 N1 synthetic noise/offset0 센서 폐루프1회이며 아직 NOT_RUN이다.** 현재 CLI는 N0 전용이므로 최소 연결 변경 범위와 회귀·진입 조건을 먼저 확인할 예정이다. 이 문서는 N1 구현이나 실행 완료를 뜻하지 않는다.

</details>

# N2 서버 설정 차이 진단 — 원인 미확정, 재시도 미실행

## 후속 정정 — 사용자 직접 종료 확인

사용자가 이번 후속 요청에서 PID23936의 16:06:28 종료는 Windows 작업 관리자를 통한 본인의 직접 종료라고 명시했다. 따라서 이 종료를 자발적 crash 또는 원인 미확정 서버 장애로 추적하지 않는다. 아래 본문 중 종료 주체/원인 미확정이라는 표현은 당시 정보 기준이며 이 사용자 확인으로 정정한다. 기존 서버 종료 JSON은 관측 원본이므로 수정하지 않는다. N1 종료 false/null → N2 준비 true/0.05의 설정 변화는 이보다 앞선 별개의 미확정 항목으로 유지한다.

2026-09-15. 승인: 기존 증거/코드/현재 서버 읽기 확인, 원인이 명확한 경우에만 최소 수정·오프라인 회귀·N2 1회 재시도. 이번에는 원인 미확정 및 현재 서버 조회 timeout으로 수정·재시도 조건이 충족되지 않았다.

## 관측 사실

| 시점 | 근거 | synchronous_mode | fixed_delta_seconds | no_rendering_mode |
|---|---|---|---|---|
| N1 시작 | N1 run/result.json environment.original_settings | false | null | false |
| N1 주행 | N1 run/result.json environment.settings | true | 0.05 | false |
| N1 cleanup | N1 run/result.json cleanup | 원본과 동일 검사 true | 원본과 동일 검사에 포함 | 원본과 동일 검사에 포함 |
| N1 종료 후 별도 API 관측 14:48:09.606111 | N1 recovery-result.json after.settings | false | null | false |
| N2 준비 15:27:54.993996 | N2 recovery-result.json before.settings | true | 0.05 | false |
| 현재 조회 16:12 이후 | API server_version 호출 timeout | 미확인 | 미확인 | 미확인 |

N1 cleanup 자체는 설정 전체의 실측 사본 대신 원본 대비 일치 여부를 저장한다. 다만 주행 함수가 반환된 뒤 별도 SessionObserver의 API 관측이 저장한 실제 settings 전체가 존재하므로 false 복원은 단순 기대값이 아니다. N1 후 Town02/actor부재/settings/weather/spectator 복원 PASS 기록은 그대로 보존한다.

N2는 처음부터 Town02여서 load_world 호출0, runner 호출0, 차량/센서 생성0. snapshot은 settings를 읽은 뒤 validate_snapshot의 비동기 조건에서 차단됐다. 이번 N2 준비 코드가 true를 적용한 경로는 없다.

N1 후 시점은 x=108.27999877929688, y=307.8599853515625, z=4.309999942779541이지만 N2 관측은 위치/각도가 모두0이었다. 이것도 두 관측 사이 상태 차이의 증거이며 변경 주체를 식별하는 증거는 아니다.

## 설정 변경 가능 위치 전수 검색

프로젝트 Python/PowerShell을 검색했고, 기본 Git 무시 경로뿐 아니라 tmp/보존 결과 내 스크립트도 별도로 포함했다. 아래 코드는 변경 가능 경로이지 해당 시간에 실제 실행됐다는 증거가 아니다.

| 파일/함수 | 변경 동작 | N1/N2와 관계 |
|---|---|---|
| src/autonomy/adapters/m1_adapter.py CarlaAdapter.prepare(), 61~67행 | synchronous=true, dt=config['dt'], no_rendering=false, substep 설정 후 apply_settings | runner 및 충돌 진단이 사용하는 주행 준비. N1에서 실행, N2에서는 도달하지 않음 |
| 같은 파일 CarlaAdapter.close(), 252행 | 보관한 _original_settings를 apply_settings | N1 원본은 false/null, 복원 후 읽기 확인까지 PASS |
| scripts/carla_connection_probe.py 43~48행/125행 | true/0.05 적용, finally 원본 복원 | 과거 Windows 연결 검사. 해당 시간 실행 증거 미확인 |
| scripts/carla_wsl_probe.py 46~51행/146행 | true/0.05 적용, finally 원본 복원 | 과거 WSL 연결 검사. 해당 시간 실행 증거 미확인 |
| tmp/m1_c_session_20260914.py 93행 및 results/m1/c-20260914-10kph-01의 사본 | 과거 세션 원본 settings 복원 | 직접 N1/N2 진입점에서 호출하지 않음 |
| tmp/m1_c_recover_20260914.py 30행 및 같은 results 내 사본 | 저장 JSON의 설정을 setattr로 복사한 뒤 apply_settings | 과거 C 복구용, 직접 N1/N2 진입점에서 호출하지 않음 |
| src/autonomy/adapters/m1_session_adapter.py SessionObserver.snapshot() | get_settings 읽기, 다른 지도일 때만 load_world 최대1회 | apply_settings 없음. N2는 지도로드도 없음 |
| tests/test_m1_session.py 247행/465행 | SimpleNamespace 테스트 대역의 false 설정 | 실제 CARLA 설정 변경 아님 |
| src/autonomy/config.py fixed_delta_seconds | 설정값 유효성 검사 | 서버 적용 아님 |

현재 runner 종료 경로는 brake/events → adapter.close() → 결과 저장 → 반환이다. 직접 진입점은 반환 후 결과/이미지 확인 → 읽기 전용 snapshot/복원 비교 → JSON 저장 → 종료한다. 이 구간에 true를 다시 적용하는 코드가 없다. production32파일은 N1 기준 해시와 모두 같으며 이번 코드 수정은 없다.

## 현재 서버 확인 결과

- Windows CARLA/Python/WSL 관련 프로세스 읽기 조회에서 CARLA 프로세스는 없었다. 표시된 WSL 명령은 이번 진단 호출이었다. 이 확인만으로 과거 다른 클라이언트가 없었다고 증명하지 않는다.
- 기존 `results/m1/final-20260915-server/server-observation.json`: PID23936, `State=EXIT_OBSERVED`, `ObservedAt=2026-09-15T16:06:28.2318043+09:00`, `ExitCode=1`. 이는 종료 관측 시각이며 정확한 종료 요청 주체/원인은 미확정.
- 현재 world settings 읽기는 기존 SessionObserver.snapshot(host) 기본 읽기 모드로1회 요청했다. server_version 단계에서 `RuntimeError: time-out of 30000ms while waiting for the simulator, make sure the simulator is ready and connected to 172.29.80.1:2000`, 종료 코드1. world/settings 단계에 도달하지 못했다.
- 따라서 현재 settings가 true 또는 false라고 보고하지 않는다. 서버 시작/재접속/재시작 없이 중지했다.
- 설치 경로 Saved/Logs는 존재하지 않았고, 시작 기록이 가리킨 사용자 AppData 로그 폴더에도 이번에 읽을 CarlaUE4.log가 없었다. 서버 로그에서 apply_settings 요청 주체를 확인하지 못했다.

## 확정과 추정의 구분

확정: N1 후 실제 false/null, N2 전 실제 true/0.05, N2는 이를 바꾸기 전에 차단됨. N1 cleanup 및 이후 읽기 검사 모두 성공. 현재 서버는 종료 기록/프로세스 부재와 API timeout이 확인됨.

미확정: 14:48~15:27 사이 어떤 프로세스·클라이언트·서버 동작이 설정과 시점을 변경했는지. 다른 실행 또는 서버 내부 상태 변화는 가능성일 뿐 근거 없이 원인으로 선택하지 않는다. 현재 파일 수정 시각이나 true/0.05 값이 일치한다는 이유만으로 특정 스크립트를 실행 주체로 지목하지 않는다. 16:06 종료 관측만으로 더 이른 설정 변경을 설명하지 않는다.

비동기·렌더링 기준 상태를 강제로 적용하는 수정은 지금 하지 않았다. actor가 비어 있다는 사실만으로 다른 클라이언트/세션의 부재가 보장되지 않고, 현재는 서버에 접속할 수도 없다. 원인 미확정 상태에서 검사 완화나 자동 정규화는 사용자 조건을 충족하지 못한다.

## 최종 상태

- 코드·설정 수정0, 회귀 테스트0(수정 없음), N2 재시도0, 서버 시작/종료/재시작0, commit/push0.
- 새로 수행한 것은 읽기 진단1회 및 기존 코드/증거 조사와 문서 기록이다. 정상 반복 검증1/3 PASS 유지, M1 완료 아님.
- 다음 후보: N1~N2 사이 다른 CARLA 실행/지도 조작 여부와 서버 종료 경위를 확인하여 단독 사용 상태를 확정한다. 아직 자동 복구나 재실행은 하지 않는다.

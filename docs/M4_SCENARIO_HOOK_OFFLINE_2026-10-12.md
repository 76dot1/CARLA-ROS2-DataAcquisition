# M4 ScenarioRunner 격리환경·Ego 연결 준비 — 2026-10-12

**격리 환경과 공식 제어기 hook(호출 연결부)의 오프라인 검증 PASS. 차량 명령은 계산·기록만 하며 적용하지 않는다. 실제 ScenarioRunner 런타임 파서·센서·추론·주행은 NOT_RUN. 실제 주행 가능한 통합 진입점은 아직 NOT_READY다.**

## 1. 환경 준비 결과

- 공식 소스 `results/dependencies/scenario_runner-v0.9.16/`, 태그 `v0.9.16`, 커밋 `94ff3b8af752bad2b9d464ad5105868906aa34c0` 유지. 원본 수정 없음.
- 새 환경 **WSL Ubuntu22.04.5 / Python3.10.12 / `/home/taeho/.venvs/m4-scenario-runner-0916`**. 기존 인터프리터로 생성했으며 시스템 Python 신규 설치 없음.
- 공식 requirements의 Python3용 항목 + CARLA0.9.16 + packaging을 새 환경에만 설치했다. py-trees0.8.3, numpy1.24.4, xmlschema1.0.18, opencv-python4.7.0.72 등을 포함한 25개 패키지와 venv 초기 pip/setuptools가 있다. 새 venv의 pip만22.0.2→24.3.1로 변경했다. 최초 `--dry-run` 미지원 오류와 수정 기록을 보존했다.
- venv 파일 크기 합계 **577,157,888 bytes**(심볼릭 링크 제외, 다운로드량과 다름). 큰 ML 모델/Torch/CUDA 설치 없음. 패키지 전체 버전·선정 requirements·모의 설치·설치 로그는 아래 근거 폴더에 있다.
- Linux CARLA wheel은 **CPython3.10 / manylinux_2_31_x86_64**이다. Windows wheel을 복사하지 않았다. CARLA의 Python `agents` 소스는 기존 `/mnt/d/CARLA/0.9.16/PythonAPI/carla`를 읽기 전용 PYTHONPATH로 참조했다.
- `carla`, `numpy`, `cv2`, `xmlschema`, 공식 `ActorControl`, `OpenScenarioConfiguration`, `scenario_runner` import 및 `pip check` PASS. Client 생성 없이 import만 확인했다.
- Windows `D:/CARLA/client-check`, WSL ROS2 `/opt/ros/humble`, 기존 `/home/taeho/.venvs/m3-perception-rfdetr`에는 설치하지 않았다. apt/전역 pip/쉘 시작 파일/레지스트리 변경 없음.

기존 M3 인지 환경은 numpy2.2.6이고 SR 요구는1.24.4다. **기존 환경 강등이나 ML 의존성 통합을 하지 않았다.** 같은 프로세스에서 두 스택이 반드시 불가능하다고 확정한 것은 아니며, 이번에는 호환성 탐색을 확대하지 않고 격리를 선택했다. 최소 분리안은 기존 M3 Python에서 RF-DETR worker를 실행하고, SR 쪽은 기존 `DetectorBackend.detect(PreparedImage) → DetectionBatch` 계약만 사용하는 것이다. 요청에는 session/sensor ID/frame/simulation timestamp/원본 RGB와 메타데이터, 응답에는 같은 origin/모델 metadata/검출 결과를 보존한다. 한 요청씩 처리하고 wall-time timeout·원본 시각 검사·worker 종료 확인이 필요하다. **이 프로세스 간 전달 및 실제 추론은 아직 구현·검증되지 않았다.** 이번 Backend는 주입 경계까지이며 모델 성공을 주장하지 않는다.

공식 근거: [고정 requirements](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/requirements.txt), [CARLA0.9.16 배포 파일](https://pypi.org/project/carla/0.9.16/).

## 2. 선택한 공식 제어기 경로

기존 한 개 `.xosc`의 Ego `AssignControllerAction/Controller/Properties`에 `module=autonomy.adapters.scenario_controller`, `session_id=$projectSession`, `actuation_enabled=false`를 지정했다. 기본 session은 `UNREGISTERED`라 무단 단독 실행은 실패한다. 활성 Override는 모두 금지한다.

호출 순서:

1. `openscenario_parser.py:get_controller`(514행) → module/args 읽기.
2. `atomic_behaviors.py:ChangeActorControl` → 공식 `ActorControl`이 module을 import하여 `ScenarioController` 생성.
3. `ChangeActorControl.update` → Blackboard의 해당 Actor 제어기로 등록.
4. `BasicScenario`의 `UpdateAllActorControls` → `ActorControl.run_step` → 프로젝트 `ScenarioController.run_step`.
5. `ScenarioManager._tick_scenario`는 현재 snapshot의 GameTime/DataProvider를 갱신한 후 tree를 실행하고, 마지막에 다음 `world.tick()`을 수행한다. 프로젝트는 현재 frame 센서를 기다려 처리하며 자체 tick을 호출하지 않는다.
6. `BasicScenario.terminate` → 각 ActorControl.reset → 프로젝트 소유 센서·로그 정리.

공식 `external_control.py`의 `run_step`은 빈 함수이므로 그것만 지정하면 코어가 실행되지 않는다. 이번에는 **같은 공식 custom Python controller 경로**에 프로젝트 모듈을 연결했다. `--agent --openscenario` 병용이나 SR 원본 패치는 없다. [공식 ActorControl](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/srunner/scenariomanager/actorcontrols/actor_control.py), [공식 ScenarioManager](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/srunner/scenariomanager/scenario_manager.py).

## 3. 구현과 소유권

|파일/함수|구현 범위|
|---|---|
|`src/autonomy/adapters/scenario_controller.py:ScenarioController`|공식 BasicControl 확장. 명시적 session/비활성 actuation만 허용. Blackboard 제어기 소유 확인. Ego에 대한 OSC 속도/경로 override 거부. 명령 적용 없음.|
|`adapters/scenario_session.py:ScenarioSession, ProposalLoop`|Town02·World ID·actor ID/생존/role/차종·sync .05초 확인, 한 세션/한 제어기만 연결. snapshot→센서 lease→기존 ReadinessGate→기존 bridge. READY 전 full-brake **proposal**, 오류 고정·기록·정리.|
|`adapters/scenario_sensors.py:BorrowedSensorLease, FrontPipeline`|SR Ego 참조 후 GNSS/IMU/전방RGB/Radar만 소유·부착하는 코드. 기존 ControlTap/SensorEgoProvider, front_specs, packet/startup/RGB-Radar 결합/select_lead 재사용. 실제 생성은 미실행.|
|`adapters/scenario_bridge.py`|실제 SensorEgoProvider의 이전/현재 GNSS/IMU **4개 origin**에 맞게 검증 수정. 기존 SensorFollowControl→Behavior→Baseline Controller 유지.|
|`src/autonomy/scenario_evaluation.py`|제어 입력과 분리된 StopSample/StationaryLeadEvaluation. 접근·정지·차체·명령 적용·정리 증거를 모두 요구. 실제 GT 수집기 연결은 미완료.|
|기존 `.xosc`/JSON, `scripts/check_m4_scenario.py`|같은 시나리오의 hook/세션/실행 차단 및 평가 제안값 추가. 기존 배치·경로·속도·18초 창 유지.|
|`tests/test_scenario_hook.py`, `test_scenario_bridge.py`, `scripts/check_m4_scenario_hook.py`|합성 센서 콜백부터 코어까지, 오류/소유권/평가 검사 및 격리 환경의 공식 hook 검사.|

센서 장착: 기존 N0 GNSS/IMU와 front_specs(RGB1280×720/FOV90°, Radar30×10°/range60m/1500points/s)를 재사용한다. RGB mount(1.5,0,2)m, Radar mount는 실제 차체 전방 끝+.1m, 높이.8m다. 프레임마다 GNSS/IMU와 RGB/Radar 원본 frame/time 일치 확인. 센서·producer에 동적 GT 위치/속도/lead Actor ID를 넣지 않는다. RGB 추론은 첫 READY와 이후 stride2, 결과 재사용 시 기존 원본 시각과 .25초 freshness를 유지한다. 실제 처리시간·프레임 수신·가림/검출은 미검증이다.

서버=기존 Launcher, World/차량/tick=SR, 센서=project lease, 코어=센서 자료만, GT=독립 평가/안전감독이다. project에서 Ego/lead를 spawn/destroy하지 않는다. 센서 부분 생성 실패·callback stop 실패·기록 오류에도 소유 센서 정리를 시도하고 실패를 기록한다. `commands.jsonl`의 모든 명령은 `applied:false`다. 센서 manifest, GNSS/IMU raw, Radar raw, RGB stamp/hash/크기, 검출·결합 결과를 기록한다. **RGB 원본 pixel 파일 저장은 현재 연결부에 없으므로 실제 재현용 보존 방식은 실행 전에 연결해야 한다.**

## 4. 정지 선행차 평가

기존 실제 평가에서 재사용: 센서/GT속도 각각≤.2m/s 연속≥1s, 충돌0, 양의 범퍼 간격, 차체 lane margin≥0, |CTE|≤1m, GT 경로 진행범위[-.5,route_length+1]m. Lead도 독립 GT로≤.2m/s인지 확인한다. 기존 주행 중 안전 경계(gap>0)와 최종 안전 여유(아래 제안)는 구분한다.

새 제안은 **최소 접근1m, 최종 GT 범퍼 간격≥3m**이다. 3m는 Behavior의 standstill target을 참고했으나 과거 독립 GT 합격 기준이 아니다. JSON `new_thresholds_approved=false`, 평가기 `criteria_approved=False`가 기본이다. 실제 시험 전에 확인해야 한다. 이번 구현에서 승인된 값으로 승격하지 않았다.

평가창은 센서 READY와 유효한 실제 lead FOLLOW 확보 후 시작하며, 초기 대기 기록은 별도로 보존한다. 센서/GT 모두 실제 이동하고 진행·간격 감소가 입증되어야 한다. 미출발, 시간 종료, 마지막 강제제동, 명령 미적용, 초기 정지1초는 PASS가 아니다. GT 평가자료/충돌수/명령 적용확인/센서정리/SR 차량정리/World 복원/Runner·서버 종료/포트해제가 모두 필요하다. **평가기의 합성 PASS는 입력 계약 검사이며 실제 주행 결과가 아니다.**

## 5. 핵심 검증과 수정 이력

근거 폴더: `results/analysis/2026-10-12-m4-scenario-hook/`.

|검사|결과와 한계|
|---|---|
|새 venv import/pip check|PASS/exit0; `environment-imports.json`, 설치/모의설치 로그. 서버 호환성 실증 아님.|
|Windows 핵심 unittest|**50 PASS, FAIL/ERROR/SKIP0, exit0**. 신규 hook/evaluation11 + bridge11 + 기존 FOLLOW8/M1 9/Behavior11. `tests-final.log`.|
|공식 XMLSchema1.0.18+공식 OSC1.0 XSD|PASS. 수정된 동일 `.xosc` 전체 스키마 검증.|
|공식 get_controller 단편·ActorControl·ChangeActorControl·UpdateAllActorControls|PASS/exit0. 실제 공식 Python 코드가 프로젝트 hook을 import/호출. World/Actor/센서/검출기는 **명시적 대역**. 초기대기/INITIALIZING/READY 3명령 기록, 소유센서4개 정리, borrowed Ego 생존.|
|공식 전체 OpenScenarioConfiguration/ScenarioRunner|**NOT_RUN**. Client/World를 요구하므로 생성자를 실행하지 않음. 단편 parser PASS를 전체 runtime parser PASS로 바꾸지 않음.|
|실제 센서 부착/모델추론/명령적용/성공 정지|**NOT_RUN**. Client/RPC/tick/차량 apply_control 호출0.|

이전 bridge의 2개 origin 가정은 실제 SensorEgoProvider READY의 4개 origin과 달랐다. 이번에 실제 provider+콜백 대역을 연결해 확인하고 검증 계약을 수정했다. 이전 39 PASS는 당시 합성 입력에 대한 결과로 보존하며 실제 센서 연결 PASS로 소급 해석하지 않는다. Controller/FOLLOW/Behavior/localization 자체는 수정하지 않았다. 추가 검토에서 stop 실패 시 destroy를 건너뛸 수 있던 새 cleanup 코드와 기록 예외 시 cleanup 누락 가능성을 수정하고 오류 검사를 추가했다. 초기19 PASS 기록도 보존했다.

재현(프로젝트 루트):

```text
# Windows, 실행 프로세스 PYTHONPATH=src;tests, tempfile.tempdir는 근거 폴더/tmp
D:/CARLA/client-check/Scripts/python.exe -X utf8 -B -m unittest -v test_scenario_hook test_scenario_bridge test_m3_follow.FollowTests test_m1 test_behavior
# WSL 새 venv, CARLA Client를 금지한 공식 hook 대역 검사
wsl -d Ubuntu-22.04 -- /home/taeho/.venvs/m4-scenario-runner-0916/bin/python -B scripts/check_m4_scenario_hook.py
```

최종 공식 hook 재검사는 `official-final/official-hook.json`과 `official-hook-commands.jsonl`에 분리 보존했다. `before.json`/`preservation.json`에서 HEAD와 작업 전 파일 해시를 대조한다. V1 원문, 이전 보고서와 actual 원본, 기존 M3/M4 미커밋 작업은 유지한다. commit/push/Notion 변경 없음.

## 6. 다음 한 번의 실제 시험 — 현재 주행 승인 요청 단계 아님

남은 실제 실행 경계는 다음과 같다. 새 시나리오나 또 다른 제어 정책을 추가할 이유는 없다.

1. 기존 앱별 WER 덤프 준비안의 별도 변경 승인·서버 보호 검사 유지·새 관찰 준비. 충돌 유발 원인 UNKNOWN, 정상 자식으로 미확인된 PID 임의 허용 금지.
2. 같은 SR 프로세스의 소유 supervisor가 World 준비 후 `ScenarioSession`을 등록하고, 같은 고유 session을 OSC parameter로 전달해야 한다. 현재 CLI를 그대로 실행하면 UNREGISTERED로 차단된다. 기존 M3 runner 동시 실행 금지. `--sync --frameRate 20`, 단일 tick 및 기존 NO_CATCH_UP wall pacing/timeout을 실제 경계에 연결해야 한다.
3. 기존 M3 ML worker의 최소 전달·warmup/timeout/종료와 RGB 원본 보존을 연결한다. 모델 파일/hash/기존 detector 정책 유지. 새 numpy 환경에 ML 패키지를 무리하게 합치지 않는다.
4. 초기 full brake, 센서 READY, frame/time/물리차량·지도·배치·ClearNoon 검증. 공식 runtime parser 및 실제 센서 수신을 확인한 뒤에만 주행 진입을 검토한다. 준비만 성공해도 주행 PASS가 아니다.
5. **별도 승인된 코드 경계에서만** 기존 독립 안전감독→명령검사→한 곳의 apply_control을 활성화할 수 있다. 현재는 구현된 호출 자체가 없다. 독립 GT 평가 수집기와 위 StopSample 연결, 접근/최종간격 제안 확정, 원래 World/weather/spectator 복원 및 소유서버 정상종료 감사를 연결한다. SR 기본 cleanup만으로 완전 복원을 가정하지 않는다.

위 조건이 충족된 다음 새 사용자 승인·관찰 준비로 **동일 Town02 한 세션: Ego정지→센서READY→정지lead 방향 접근/FOLLOW→정상제어 정지≥1초→18초 창 종료·정리**를 제안한다. 실제 예산은 다음 승인에서 확정한다. 준비 실패는 즉시 중단, 자동 재실행 없음. 접근/정지 미달은 미완료, 센서·안전 위반은 원인별FAIL, 인프라/자료 무효는 유효한 성능평가와 구분한다.

이번 결과는 환경 및 hook 준비의 진전이다. **M4 전체 완료, 즉시 주행 가능, CARLA–ROS2 통합 PASS를 의미하지 않는다.** 기존 DDS5사례PASS, M3 환경B/Radar 검출 미평가/CLEAR·EXECUTE NOT_READY, 속도제어PAUSED·Baseline기본·C1~C3 FAIL·C4 actual미검증·overshootOPEN, 최종A/B·35km/h·IN_ODD90% 목표는 유지한다. 추가 설치·구현·실제 실행 없이 이 결과에서 종료한다.

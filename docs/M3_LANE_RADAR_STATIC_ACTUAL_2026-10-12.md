## 2026-10-12 실제 시도 결과 — 준비 중 차단 / Radar 관측 NOT_RUN

**BLOCKED_PRECHECK — 실행 인프라 실패.** 이번 사용자 답변 “이번 정지 관측시험을 관찰할 준비가 됐습니다”를 새 session.json에 기록한 뒤 서버를1회 시작했다. 기존 준비 관찰 도중 추가 관련 프로세스를 감지해 차단했고, 이어 서버 비정상 종료를 확인했다. Runner/우리 Client·RPC/Actor 생성/주행/차선변경/재시작0. 센서 성능 FAIL이나 관측 PASS로 판정하지 않는다.

- Run ID `m3lane-20261012-radar-static-01`, 서버PID12884. 시작2026-10-12 16:49:58.676 KST, 종료관찰16:51:45.655 KST(약107초). 종료코드 **−1073740791 / 0xC0000409**, supervisor exit1, preparation/observer exit1.
- 마지막 관찰16:51:41.600 KST, 시작후102.924초: `UNEXPECTED_RELATED_PROCESS`. 동일 이름의 추가PID12804/부모PID12884가 나타났고 실행파일 경로는null이었다. 이 프로세스의 역할은 미확정이다.
- 같은 원본 OS 관찰에 로컬이 아닌 주소와의2000번포트 Established TCP 연결1건이 있다. 정확한 endpoint는 `preparation-invocation/preparation/raw-observation-5.json`에 보존했다. 이번 작업은 Client/RPC를 아직 호출하지 않았다. 외부 연결과 추가 프로세스·종료의 인과관계, 공격/엔진오류 여부는 **미확정**이다. 근거 없이 어느 쪽으로도 단정하지 않는다.
- `stdout.log`는 시작 설정까지만 있고 `stderr.log`는0bytes, 요청한 별도Unreal.log는 생성되지 않았다. 관찰된Crash 파일들은과거파일이며 이번새CrashContext는확인되지않았다. 종료코드만으로 구체적인근본원인을확정하지않는다.
- 16:53:09.509 KST 사후 OS조회: CARLA관련프로세스0/포트0. 서버·추가프로세스·supervisor PID도 더 이상존재하지않았다. 잔류해제는확인했으나 **정상서버종료PASS는아니다**. Actor미생성으로Actorcleanup/World설정복원은NOT_EXERCISED다. 우리코드의WM_CLOSE/강제종료호출0.
- 240초준비 gate 이전차단이라 Town06전환/RPC precheck/화면Show/정지Runner는미실행이다. 설치된서버는기존Launcher의Town02시작요청까지만진행했고 실제지도는RPC미확인이다.

| 장면 | 실제 센서 수집 | 반사체/RISK/UNKNOWN 판정 |
|---|---|---|
| A 표적 없음 | NOT_RUN | NOT_EVALUATED |
| B 목표차선 전방 s80 | NOT_RUN | NOT_EVALUATED |
| C 목표차선 측면 s60 | NOT_RUN | NOT_EVALUATED |
| D 목표차선 후방 s40 | NOT_RUN | NOT_EVALUATED |

Radar생성0, callback0, 수신률·누락률은분모가없어N/A이며0%로표현하지않는다. 이번에는NOT_DETECTED가아니라시험자체NOT_RUN이다. Ego미생성이므로정지속도/위치유지·충돌0PASS도판정하지않는다. 명목시야·실제검출한계에새로운관측근거가없다. 실제차선변경차단및CLEAR불허를유지한다.

실제시도중동결226개실행소스/설정변경0. 이전오프라인29PASS와과거PI해시검사1FAIL은각각유지한다. V1원문·기존actual·미커밋보존,HEAD변경없음,commit/push/Notion/튜닝없음.

**다음 방향 하나:** 이번 저장OS/시작·종료근거로 추가프로세스·비로컬연결·비정상종료를좁게진단하고, 다음시험전에로컬접속범위와서버안정성을확인하는계획을정한다. 이번작업에서방화벽/네트워크/렌더러설정변경이나추가서버실행은하지않았다. 새정지시험은별도승인후진행한다. 이후후방접근속도/TTC·자유공간근거·가림/전체이동시야검증이남으며현재차선변경은허용하지않는다.

최종근거: `results/m3/m3lane-20261012-radar-static-01-checks/final-assessment.json`, `os-after-abnormal-exit.json`, `preparation-invocation/`, `runner`미호출을보여주는예산/영수증구조, 별도`-server/server-observation.json` 및stdout/stderr. 아래준비기록은그당시상태로보존한다.

---

# 환경 B — 실제 Radar 정지 관측시험 준비 (2026-10-12)

## 현재 판정

**PREPARED / WAITING_FOR_CURRENT_USER_READY. 실제 세션 NOT_RUN.** 이번 사용자 요청은 새 정지 관측 세션1회를 승인했으나, 승인문5절은 이번 화면 관찰 준비 확인 이후에만 실제 서버를 시작하도록 요구한다. 준비 질문에 대한 이번 답변은 아직 확인되지 않았다. 과거 답변을 재사용하지 않았다. 서버·Client·RPC·주행·차선변경 호출0, 실제 수신/검출/정리/서버 종료 판정 모두 NOT_RUN이다.

## 실행 구조와 고정 계획

- `scripts/run_m3_lane_radar_static.py`: 기존 정지 Adapter를 사용해 한 세션/한 Ego/동일2 Radar로 A_EMPTY→B_FRONT(s80)→C_SIDE(s60)→D_REAR(s40)를 실행하는 얇은 진입점. 장면마다 준비20+관측60frame, 총320frame=16 simulation seconds, 기본 prepare20tick 별도. 600표본 상한 유지. 장면 사이 표적을 제거한 뒤 다음 표적 하나만 생성한다.
- `src/autonomy/adapters/lane_radar_static_trial.py`: Town06 비어 있는 지도 준비, 소유 표적의 생성/제거 및 독립 GT 평가만 추가. 실제CARLA 객체는 이 Adapter 안에 둔다. target ID/GT 위치는 위험 producer 입력에 넣지 않는다. MKZ 차체 기준 옆 간격 약1.663m를 사전검사하고, 실제 차량 자세의 right/forward 벡터로 +3.5m 오른쪽임을 확인한다. 표적 주소는 get_waypoint_xodr(40,-4,s); 차선변경 보간 경로로 표적을 배치하지 않는다.
- `lane_change_sensor_adapter.py`: GNSS/IMU 초기화 중에도 원본 Radar stamp/측정을 보존하도록 수집·로깅 연결만 보완. raw packet→기존 producer→차단 판단/기존 full brake 그대로다. 센서 배치·문턱값/기존 신호·Urban·Controller는 변경하지 않았다.
- 기존 `m3_pi_session.py`, `invoke_m3_pi_session.ps1`: 별도 `AUTHORIZED_LANE_RADAR_STATIC`/`lane_radar_static` 선택만 추가. 기존 Launcher/240초 준비관찰/창표시/실행 watchdog/소유 서버 WM_CLOSE 및 포트해제 로직 재사용. 새 scope에서는 서버·Runner 예산을 각각1로 제한한다. PI scope와 후보정책/기준은 그대로다.
- Ego road40/section0/lane−3/s60, full brake1/throttle0. target도 full brake. 자동조종/TrafficManager/모델 없음. 45m 상공 spectator는 발표·사용자 관찰 전용이며 제어 입력이 아니다. 전체 화면 녹화는 준비하지 않았다.
- 감시 기준: Ego GT 평면속도≤.05m/s, 시작 대비 XY변위≤.05m, 센서속도는 기존≤.2m/s, 충돌0, 예상 밖 차량/보행자0, throttle0/brake1. 실제 측정값을 그대로 기록한다. 이것은 실험 정지 허용오차이며 완전한 수학적 무변위 보증이 아니다. 장면 관측 구간의 표적 평면속도>.05m/s면 중단한다.
- 실제 센서 장착 readback은 요청 위치와.02m/yaw.1° 이내, 기존 attribute/차체 gate 유지. 실패하면 중단하고 실제 원인을 남기며 센서 위치를 바꿔 재실행하지 않는다.

## 판정과 자료

`scenes.jsonl`에 모든320행(준비구간 포함)을 저장하고, 각 장면60관측행의 요약을 result.json에 기록한다. 센서별 current frame/time 수신·누락·반사체 수, packet VALID/INVALID/STALE/UNKNOWN, 지역별RISK/UNKNOWN, 센서속도/GT속도·변위를 구분한다. 최초 초기화1행은 원본과 초기화상태를 보존하며 정식 관측구간에서 준비되지 않은 Ego가 있으면 자료 유효성을 통과시키지 않는다.

A는 정상자료와 모든 구역UNKNOWN을 확인한다. B/C/D는 기대 구역의 TARGET_RETURN/RISK와 독립GT 차체 박스±.2m 대응 반사점이 있는지 평가한다. 이 박스 대응은 사후 위치 정합 진단이며 차량 identity 인식이나 자유공간 증명이 아니다. 정상자료인데 대응 반사점이 없으면 NOT_DETECTED, 자료/안전이 불충분하면 NOT_CONFIRMED다. 한 점 관측을 높은 검출률 또는 모든 조건 보장으로 해석하지 않고 실제 프레임별 개수/비율을 보고한다. CLEAR와 실제 차선변경 허용은 계속 NOT_READY다.

## 오프라인 검사와 남은 문제

- 초기47개: **46 PASS / 1 FAIL / ERROR0 / SKIP0 / exit1**. 새 정지 검사5, 기존센서12, 기존차선변경12, 기존세션18.
- 실패1은 `test_settings_only_intended_difference_and_original_sources`의 10/11 과거 고정 source hash 비교다. 당시 이후 C2~C4 개발로 현재 Controller/평가기/직선모듈/Runner 4파일이 다르다. **이번 시작 전 해시와 현재4파일 해시는 모두 동일**함을 별도 확인했다. 이 검사는 수정·삭제·SKIP하거나 성공으로 덮어쓰지 않았다. 초기로그 및 실패를 보존한다. 원인 근거: `historical-hash-failure-unchanged.json` 및 원검사의 참조 before.json.
- 준비구간 raw 보존, 정지/장면/실패 정리 연결의 최종 관련29개 **29 PASS / FAIL0 ERROR0 SKIP0 / exit0**, CARLA/torch/rfdetr/rclpy import0. 앞의 세션17PASS는 같은 세션 변경에 대한 결과이며 중복 합산해 새 테스트 수로 표시하지 않는다.
- 새scope의 실제 PowerShell -File 진입과 하위프로세스 호출은 OS/서버를 대역으로 교체해 검사했다. 준비답변False 차단, 단일실행 예산, 오류 시 full brake/close/실패기록, 기존결과 경로 재사용 금지 확인.
- 제한환경의 읽기전용 PlanOnly 포트 조회가 접근거부를 출력했으므로 해당 CanStart 출력은 유효한 확인으로 쓰지 않았다. 권한범위를 넓힌 **읽기전용 PlanOnly**에서 재확인: 기존CARLA프로세스0/포트0, 설치경로존재, C여유약32.93GB/D195.07GB, Blockers없음, exit0. 서버 시작은 아니며 실제 시작 직전 기존도구가 다시 검사한다.

검사 근거 `results/analysis/2026-10-12-lane-radar-static-prep/initial.log/json`, `focused-final.log/json`.

```powershell
& 'D:/CARLA/client-check/Scripts/python.exe' -X utf8 -B results/analysis/2026-10-12-lane-radar-static-prep/run_tests.py NEW_NAME test_lane_radar_static_trial test_lane_change_sensors test_lane_change
```

## 실제 실행 대기 자료

예정 Run ID `m3lane-20261012-radar-static-01`. `results/m3/m3lane-20261012-radar-static-01-checks/`에 226개 실행소스/설정 hash manifest와 `session-prepared-not-ready.json`을 저장했다. UserReady=false, 시작 예산 소비0, raw/server 디렉터리 미생성. 이 파일은 실제 준비 확인의 증거가 아니며 true로 자동 승격하지 않는다.

이번 준비 답변을 받은 후 별도 session JSON에 원문답변을 기록하고 동일manifest 확인→기존 Prepare→Town06 precheck→Show→Run1회→Close로 진행한다. 기존 Launcher는 Town02로 시작하고 비어 있음을 확인한 뒤 Town06을1회 로드한다. World 복원 기준은 시험 직전 Town06의 설정·날씨·뷰이며 최초 Town02로 지도를 되돌렸다고 주장하지 않는다. 서버 종료 및 포트 해제까지 확인한 후 별도 최종 결합판정을 남긴다. 실패가 있어도 같은세션이나 추가세션을 반복해PASS로 만들지 않는다.

## 보존 및 다음 단계

V1 원문, 과거actual/C1~C3 FAIL/C4미검증, Baseline·속도제어PAUSED·overshootOPEN 유지. HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce. commit/push/Notion0. 기존 미커밋 다차선 작업 보존. 이번 새 정지 시험만 준비했다.

**다음 행동:** 이번 화면 관찰 준비 답변 대기. 실제 완료 뒤 본 문서에 결과를 누적하고 V2상단을 새결과로 추가한다. 아직 앞/옆/뒤 실제검출·수신률·cleanup PASS는 없다. 세 구역 실제 위험 관측을 확보하더라도 후방접근의 속도/TTC, 자유공간 근거, 가림/이동 중 전체시야가 남으므로 실제 차선변경을 허용하지 않는다.

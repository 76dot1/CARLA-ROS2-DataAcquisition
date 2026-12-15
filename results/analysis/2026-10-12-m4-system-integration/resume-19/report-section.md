## 2026-10-13 — M4 재개19: 실제 readback 64/64 PASS / 선행차 관측 상실로 정상 FOLLOW NOT_PASSED

**부분 검증이다. 정상 명령의 다음 SR frame readback과 FOLLOW_ACTIVE 시작·안전중단 종료 연결은 실제 확인했다. 3.20 simulation초에 선행차 유효 관측이 사라져 정상 접근·정지는 완료하지 못했다. 18초 만료 경계와 정상 완료 경계는 이번 actual에서 미도달/미검증이다.** 전체 NOT_PASSED이며 실패를 준비 인프라 장애나 시간창 만료로 분류하지 않는다.

새 Run `m4sr-20261013-town02-follow-19` / 승인 `m4-resume19`. 새 지시문 해시와 이번 관찰 준비 답변을 `resume-19/request-scope.json`에 기록했다. Apply1/Restore1 각각 exit0, 서버1/PID21872/exit0, FOLLOW 시도1, 추가 실행·자동재시도0. Runtime·상위·사후 평가 exit1은 기능 실패 전달이며 서버 충돌이 아니다.

### 사전검사와 수정 범위

- `scenario_runtime.py`: `validate_approval`에서 이번 FOLLOW/Run/정확한 조건·1회 예산·warmup0을 고정. `same_world_session`으로 기존 M4Town02 Client 차단, World A~C 기록, 초기 생성제동, batch 기록, 저장 RGB 워밍업 생략을 새 정상 FOLLOW 승인에 연결했다. `runner_type`의 기존 ActorPreparation·센서·actuation·종료 콜백을 재사용했다.
- `invoke_m4_scenario_session.ps1`: 새 승인·프로필·수치조건 검증, 독립 `resume-19/execution-budget`, 서버1회 소비 후 재시작 차단. 새 `run-once.ps1`은 사전 PASS와 소스해시를 확인하고 정식 UAC Apply/Restore 및 독립 readback을 기존 방식으로 수행했다.
- 신규4+관련8=12 Python PASS/exit0. PowerShell 새 dispatch/INI 생성/구문 PASS, 잘못된 선택8개 거부·소비된 서버예산 차단. 공식0.9.16 schema/조건parser 및 Act/Event/Story 트리에서 세 hold 조건 PASS. 기존84개 전체회귀·모델 워밍업은 반복하지 않았다.
- Controller/Behavior/센서/안전/ActorPreparation/마찰정리/종료시계 구현과 공식 SR·원본 XOSC는 변경하지 않았다. 설치·튜닝·commit/push·Notion0. 소스 변경 diff 및 실행 소스 manifest 보존.

### 실제 결과

| 항목 | 실제 근거와 판정 |
|---|---|
| 정상 명령·readback | **64/64 PASS**, 양의 throttle64. 유효 lead가 있는 CRUISE40 + FOLLOW24. 요청114156~114219 → 확인114157~114220, 모든 확인은 다음 명령 전. throttle 최대 수치차2.715e-8, steer6.701e-12, brake0으로 기존1e-7 허용범위 내; flags 일치. 불일치 중단 actual은 NOT_EXERCISED |
| 준비 단계 | ActorPreparation frame114128/268.768692s → 114154/270.068692s, 1.30s 내 안정 연속1s PASS. 첫 센서 READY·유효 lead·FOLLOW_ACTIVE frame114156/270.168692s |
| 종료 시계 | frame114220/273.368692s 안전중단 요청, FOLLOW 경과3.200000048s. frame114221/273.418692s 마지막 throttle0/brake1 readback 후 프로젝트 종료 콜백. 초기 SR B=268.518692s. 18초 만료까지 진행하지 않았음 |
| XOSC 종료 | 실행별 사본의 hold 조건3개, 공식 runtime parser PASS. 이번 종료는 `FOLLOW_TERMINATION_STOP_SR`이며 레거시 조기종료 관측없음. 실제 18초 이후 유지 성능을 검증한 것은 아님 |
| 초기·이동·최고속도 | 초기 GTgap9.997271m. 마지막 정상 전진4.954606m, 마지막 제동 확인 시 관측 전진5.024568m. FOLLOW 구간 GT최고8.736363km/h/센서8.704471km/h(frame114181), 당시 throttle0.298115/brake0. 요청10km/h 초과 관측없음 |
| 최종 정지 | 마지막 정상 GTgap5.039833m; 제동 확인 시 최종/최소 관측gap4.966257m, GTspeed0.019453m/s. 허용2.5~4.5m 밖, 정상 연속정지0s, 제동 후 센서속도 유지 미측정. **정상정지 FAIL**. GTgap2m 미만·충돌0, 독립 GT veto0이나 센서 유효성 안전중단1 |
| 센서/추론 | GNSS/IMU/RGB/Radar 각67 callbacks, localization duplicate/out_of_order/missing/error0. 실제추론33회 성공; 첫/최대1.521784s, 마지막0.079336s, 저장warmup0. timeout·STALE·INVALID 관측없음. 마지막은 유효한 '대상 없음'이므로 정상 가속 차단 |
| 소유권·정리 | worker426 EOF→exit0/kill0, 프로젝트센서·충돌센서 및 SR차량 제거. 등록 friction116 destroy1/true 후 최종 부재. 초기111→최종111 ID/type 집합 동일, 신규잔존0·초기누락0 |
| World/서버/Windows | A~E 모두 Town02/World`7627392895731390231`. 제공 Client load/reload 시도·전달0/복원load0. settings/weather 일치, view오차0, 서버 종료 전 RPC 확인 PASS. 서버exit0/강제종료false/프로세스·포트0, 해당 오류이벤트·새앱덤프0. 두 방화벽 규칙 Active/Persistent와 WER 독립 원복 PASS |

### 중단 원인: 확인과 미확정 구분

frame114218의 최고 차량 confidence0.582010, 선택된 선행차 gap5.106494m(센서값), 114219에서는 같은 원본 관측 age0.05s를 재사용했다. frame114220의 RF-DETR 응답은 SUCCESS/신선한 동일 frame이며 최대 차량 confidence0.071740였다. 기존 RGB/Radar 연결 threshold0.1을 넘는 후보0, Radar raw70점, 선택 결과 `exists=false`, `coverage_valid=true`, `invalid_reason=null`이다. 정상 앞차 제어 준비 조건이 사라져 `ScenarioActuation.step`의 `READINESS_LOST_AFTER_START` → 즉시제동 → 다음 SR tick readback → NOT_PASSED 종료로 이어졌다. GNSS/IMU 유효성 오류나 추론 timeout으로 단정하지 않는다. 왜 confidence가 급락했는지는 **OPEN**이다.

초기 파생 집계가 `NORMAL_SENSOR_FOLLOW` 이름만 세어24개를 출력한 것을 발견해 유효 lead 상태의 `NORMAL_SENSOR_CRUISE`40개를 포함한64개로 바로잡았다. 첫 파생 집계도 보존했으며 **최종 근거는 `actual-assessment-final.json`**이다. 원본 명령·결과·평가기준 변경0.

### 보존과 다음 하나

원본: `results/m4/m4sr-20261013-town02-follow-19/`, `-checks/`, `-server/`. 파생 판정·194개 실제 근거 파일 SHA256·수정 전 파일·새 승인·사전검사·UAC/원복 영수증은 `results/analysis/2026-10-12-m4-system-integration/resume-19/`. 같은 실행의 손실 없는 RGB 원본은 `sensors/rgb/`에 저장했다. 별도 영상 촬영 성공을 주장하지 않는다.

다음 하나는 **저장 frame114218→114220의 RGB 검출 신뢰도 급락·Radar 연결·선행차 소실 처리의 오프라인 원인 분석**이다. 새 실행·모델 추론·임계값 완화·자동 재개는 수행하지 않는다. 이번 정상 명령 readback PASS와 정상 FOLLOW NOT_PASSED를 분리한다. 재개16 제한 actualPASS/17BLOCKED/18오프라인PASS와 과거 실패, 재개12RGBtimeout·재개06/08Unreal 근본원인OPEN, M4전체/ROS2–CARLA 통합 미완료 유지. V1·과거V2·기존 미커밋·실험원본 보존.

---


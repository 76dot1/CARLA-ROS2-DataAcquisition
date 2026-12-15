# M3 Urban B pre-observation boundary — 2026-10-02

## 판정: A — OFFLINE FIX VERIFIED

`m3urban-20261002-ego-only-01`은 FAIL 그대로다. 이번 판정은 관측 준비와 제어 relevance(현재 제어에 적용할 관련성)를 분리한 코드/안전경계의 오프라인 검증이다. corrected actual, 실제 B pre-observation의 가시성/안정성 PASS는 아니다. CARLA server/Client RPC/actual/모델추론/튜닝/commit/push/Notion0, staged0.

## 원인과 수정 전 재현

실제 사용한 adapter/control 원본을 results/m3/urban-b-boundary-20261002/*-before.py에 보존했고 actual source-manifest SHA256과 둘 다 일치한다. 그 코드로 새 regression을 먼저 실행했다. 실제 front_s와 simulation timestamp를 사용하되, 센서 출력은 명시적인 합성 YELLOW로 제공했다. 원래 drain_observer의 source-pose activation gate가 이를 폐기하여 N+1 control은 실제와 같은 MISSING_OR_STALE_RELEVANT_SIGNAL/ABORT/brake1이었다. `before.log` exit1은 이 의도된 수정 전 실패다. GT 색/pose로 분류하거나 원본 control을 소급 수정하지 않았다.

|경계|source/control time|front_s|원본|수정 후 합성 관측 regression|
|---|---|---:|---|---|
|13918|43.497667696327s|83.137833134|B source를 activation 전에 폐기, TURN|B YELLOW source13918을 target461/actor44 cache에 저장; 제어 relevant=None, signal cap=None|
|13919|43.547667697072s|83.278364749|B relevant, sample 없음, ABORT|source13918, age0.050000000745s 소비; abort=None, YELLOW 신호 제약 계산|

B activation=83.139991892m는 변경하지 않았다. N+1 image가 없는 조건에서 기존 N sample을 사용하는 것이며 one-tick grace나 timestamp 갱신이 아니다.

**STOP_SIGNAL 명칭 주의:** 활성화 위치에서 신호 cap은 약8.715111m/s이고 request는5.555556m/s이므로 기존 Behavior는 CRUISE를 선택하며 signal_stop_limit 이유를 기록한다. 실제 곡선 profile이면 curvature도 제한한다. 사용자가 제시한 ‘즉시 STOP_SIGNAL’ 문구를 만족시키려고 수식을 바꾸지 않았다. 별도 동일정책 가까운 위치에서 신호가 최저 cap이 되면 STOP_SIGNAL인 것을 검사했다.

## 최소 구현

- `src/autonomy/adapters/m3_urban_ego.py`: active_index는 기존 runner가 RouteSignals retirement index로 갱신한다. index0이면A, retire후index1이면B 하나만 분석한다. source의 activate_s gate만 제거. 활성화 이전에도 다음 target의 ROI/classification을 수행하고 cache에 보관한다. 메타/pose 부재도 signal_sample(None pose)로 명시적 invalid를 기록한다. ROI out-of-view/UNKNOWN을 이전A/이전유효값으로 대체하지 않는다.
- `src/autonomy/m3_urban_ego.py`: 공용 SignalSample을 바꾸지 않고 도시 전용 UrbanSignalSample에 static target identity, session actor ID, cache insertion monotonic을 추가. control은 이 타입·static/actor ID·ROI·pose/source 일치 검사를 거친 관측만 RouteSignals에 전달한다. activation 전에는 RouteSignals가 non-relevant를 반환하므로 B 색이 Behavior/cap/GREEN count에 영향을 주지 않는다.
- cache 로그에는 source frame/time, pose stamp, RGB color/valid/error, produced monotonic, insertion monotonic을 저장. control row에는 observation_target/control_relevant_target, cache identity/actor, produced/insertion/consume monotonic을 추가. simulation time과 monotonic은 섞지 않는다. callback/추가RPC/tick/sleep 없음. signal-frames/control JSONL의 기존 writer를 사용한다.
- 공용 RouteSignals/HSV/freshness inclusive0.25s/Behavior/Controller/runner/control_sensor_step/route/corridor/profile/설정은 actual manifest hash와 동일. 기존 early-cycle+pre-control drain 순서도 그대로다.

## 검사

Windows 실제 client Python에서 `PYTHONPATH=src;tests`, `python -B -m unittest test_m3_urban_boundary test_m3_urban_ego test_m3_urban -v`: 총29개 중 **28 PASS / 설치 지도검사1 SKIP / exit0**. `tests-final.log` 보존. 전체 suite/설치지도 validator 재검증은 필요 없어 생략.

신규5 test method 내부 subcase: N/N+1 real drain/control, activation 전 색별 control효과0, A-only/missing/static/actor/GT-source/pose mismatch/stale/future/ROI invalid reject, inclusive .25 fresh, UNKNOWN 안전정지, distinct GREEN1/동일frame재소비/새GREEN2, pose missing invalid JSON 기록. 기존 A GREEN2→retire→B count초기화, 실제 runner startup/normal/상속apply_control/JSONL/정상·실패 cleanup도 PASS. 합성 센서 출력을 사용한 것은 실제 색 인지 성능 검증이 아니다.

초기 검사 선택 glob이 연구 모듈까지 포함해69개를 로딩했고 Windows numpy 부재로 lateral/surface import2오류가 있었다. 설치·연구 수정 없이 대상3모듈로 좁혔다. 초기에는 즉시STOP_SIGNAL이라는 잘못된 test기대와 B fixture가 A identity를 쓰는 문제도 검출되어 실제 계약에 맞게 fixture/기대를 고쳤다. 이 로그는 initial-after.log에 보존하며 최종PASS와 합치지 않는다. 테스트중 runtime 신호 정책 튜닝은 없었다.

## 실제 saved timeline replay — 한 번, 픽셀 재분류와 분리

`results/m3/urban-b-boundary-20261002/replay.py` → `saved-timeline.json`. result/assessment FAIL, tick746개, source/config 근거를 읽었다. 실제 sensor-derived ego pose로13914–13919를 시간순으로 control에 넣고, 당시 존재가 입증되지 않은 B sample은 넣지 않았다. 13914–13918 TURN/nonrelevant,13919 missing/ABORT 재현. A retirement13737 및 전후 구조도 기록. 13919 뒤 control은0개다.

RGB 원본은 가장 늦은 것이13703이다. A retire13737 이후, 특히13918/13919의 원 RGB가 없다. 따라서 **실제13918 B ROI/classification 재생은 NOT_RUN**이다. 13919 저장YELLOW를13918의 입력으로 넣지 않았다. 13919 B YELLOW/valid/ROI[522,334,530,363]가 signal-frames에 있지만 control 미소비이고, 완료/삽입시각은 원본에 없어 NOT_RECORDED다. 새 telemetry는 미래실행용이며 과거시각을 만들어 채우지 않았다. 합성 regression의 source13918 YELLOW는 테스트 조건이지 actual 색의 주장도 아니다.

원본 control/signal/ticks/result/pose JSONL의 전후 SHA256 유지. saved-timeline에 해시 기록. 실제 source image가 없는 상황에서 자동 관측의 안정성까지 검증했다고 하지 않는다.

## 남은 조건과 다음 한 행동

OFFLINE FIX VERIFIED 후 사용자 검토 대기. 실제 B 가시성/UNKNOWN 분포/processing age 및 연결된 전체90°/두 번째신호 종료는 후속 승인 actual에서만 확인 가능하다. 현재 실행권한은 없다.

직선 GT최고22.040094km/h overshoot는 **별도 OPEN ISSUE**. 요청20km/h 상한 준수 PASS가 아니며 이번에는 gain/throttle/lookahead/braking/속도profile 변경0. 기존75.286°/collision0/bodymargin+0.443895m는 그대로,90°완주 미검증. 수정된 seam 때문에 과거FAIL을 PASS로 바꾸지 않는다.

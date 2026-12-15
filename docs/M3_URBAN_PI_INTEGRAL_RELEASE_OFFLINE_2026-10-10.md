# M3 Urban 후보 1 — 양의 적분 잔량 해제 오프라인 검증

## 결론과 검증 경계

**A — OFFLINE CANDIDATE VERIFIED.** 명시적 후보 옵션, 저장 명령 Baseline 재현, 관련 회귀검증을 통과했다. 목표속도 이상에서 양의 적분 잔량 때문에 가속 명령이 남던 요인은 명령 수준에서 제거됐다. **실제 overshoot 개선·Candidate Endpoint actual은 NOT_VERIFIED**다. 실제 1회 파일럿을 검토할 근거는 있으나 기본 정책은 Baseline이며 후보를 자동 채택하지 않는다.

허용된 작업은 후보 1의 오프라인 구현·검증뿐이다. CARLA 서버 시작/클라이언트 생성/연결/tick/신규 주행, 모델 추론, 설치, gain 튜닝, 다른 제어 알고리즘, commit/push/Notion 모두 수행하지 않았다. 설치된 CARLA의 `Map`은 기존 로컬 지도 테스트에서만 사용했고 `Client` 생성을 차단했다. 과거 actual 승인을 재사용하지 않았다.

10/2 제한 B-stop PASS, 10/3 DEMO, 10/10 **수정 전 Baseline Endpoint 단일 actual PASS**, 과거 FAIL을 보존한다. 실제 최고속도 22.040094km/h와 overshoot OPEN, curve lead RESEARCH/PAUSED, M3 전체/M4/M5 미완료를 유지한다.

## 1. 변경 코드·설정과 이유

|파일|함수/변경|영향 범위|
|---|---|---|
|`src/autonomy/controller.py`|`validate_integral_policy`, `Controller.__init__`, `Controller.step`|기본 `baseline`; 명시적 `release_positive_on_target`에서만 조건부 해제|
|`scripts/run_m3_urban_ego.py`|`execute`|설정 검증→Controller 옵션 전달; result와 매 control row에 정책명, 별도 controller-policy.json 기록|
|`config/m3_urban_ego_endpoint_pi_release.json`|신규 전용 설정|기존 Endpoint 설정에 `controller_integral_policy` 한 키만 추가|
|`tests/test_controller_integral_release.py`|신규 27개 테스트|순수 정책 12개 + 기존 runner 계약을 후보 설정으로 확인하는 15개|

기존 `m3_urban_ego_only.json`, `m3_urban_ego_endpoint.json`은 원바이트 그대로다. 기본 설정의 scenario.json은 기존 입력 그대로 저장하고, 생략된 정책은 controller-policy.json/result/control row에서 `baseline`으로 명확히 기록한다. 잘못된 옵션은 외부 snapshot 전에 FAIL이다. 기존 output 폴더를 재사용하지 않는 규칙도 유지된다.

기존 처리 순서는 입력/정지 검증 → 기하학적 조향 → 속도 오차 → 목표속도 감소 시 양의 적분 제거 → 적분 후보 → PI 출력 → 포화 여부에 따른 적분 저장이었다. 새 조건은 **기존 목표감소 처리 뒤, 적분 후보와 현재 주기 출력 계산 앞**에만 들어간다.

```python
# 이전: previous_target 갱신 다음 바로 candidate 계산
# 이후: 다음 조건만 선택적으로 삽입
if self.integral_policy == RELEASE_POSITIVE_INTEGRAL_POLICY and error <= 0 and self.integral > 0:
    self.integral = 0.
candidate = max(-2., min(2., self.integral + error * dt))
effort = .55 * error + .18 * candidate
if -1 < effort < 1:
    self.integral = candidate
```

현재 오차가 음수라면 해제 후 이번 주기의 음의 적분은 기존 수식대로 계산한다. 따라서 최종 적분은 항상 0으로 고정되는 것이 아니다. 음의 저장 적분은 목표가 감소해도 기존 `min(0, integral)` 처리에 따라 남는다. gain 0.55/0.18, 범위 ±2, 포화 저장 조건, 조향·출력 범위·정지 우선순위·previous_target의 기존 정지 분기 동작을 변경하지 않았다. 무한 누적이나 기존 anti-windup(출력 포화 시 적분 저장 억제)의 부재를 전제하지 않는다.

GNSS/IMU, WorldState, ROI/HSV, source/frame/time/freshness, A/B 관련성, distinct fresh GREEN2, MotionTarget, 곡률·신호·Endpoint 속도 제한, 차체 경계와 cleanup 코드는 그대로다. GT는 분석·평가에만 읽었으며 Controller에는 저장된 센서 EgoState를 공급했다.

## 2. Baseline 재현과 회귀 결과

수정 후 기본 Controller로 세 실행 전체를 먼저 재생했다. 초기 적분0/previous_target=None, dt0.05, STARTUP 우회와 정지·목표감소 분기를 유지했다. **3,341개 steer/throttle/brake의 차이가 정확히 0이고 stamp도 모두 같다.** 허용오차로 작은 차이를 숨기지 않았다. 이 검사 결과를 파일에 저장하고 통과한 뒤에만 후보 비교를 진행했다.

|실행|control 전체 행|Controller 호출 비교|불일치|
|---|---:|---:|---:|
|10/2 ego-only-02|825|821|0|
|10/3 ego-only-video-01|837|833|0|
|10/10 endpoint-01|1691|1687|0|
|합계|3353|3341|0|

12개 STARTUP 행은 원 runner가 Controller를 호출하지 않은 명시적 우회이며 별도 기록했다. ABORT 실제 표본은 이 세 성공/시연 로그에는 없다. ABORT·예외 경로는 합성 테스트로 검증했다.

최종 관련 28개 테스트 모듈: **465 PASS / 0 FAIL / 0 ERROR / 0 SKIP, Python 종료 코드 0**. 신규 27개와 기존 438개다. 프로젝트 전체 모든 테스트를 실행했다는 뜻은 아니다. 모듈·테스트별 결과는 [최종 검사 기록](../results/analysis/2026-10-10-pi-integral-release-offline/test-run-02/result.json)에 있다.

- M1 경로/기하학적 조향/제어·runner·세션·예외·설정 계약.
- M2 GNSS/IMU 측위·READY·센서 폐루프 연결·센서 손실·연속 정지시간. 이는 합성 입력을 이용한 연결 검사이지 신규 actual이 아니다.
- M3 직선 lead/freshness/handoff/WorldState, 신호 RED/GREEN, Combined/RED/runner, Urban 곡률/A·B/경계/B-stop/Endpoint.
- Endpoint 기본 및 후보 옵션 각각에서 B RED 조기 종료 구분, GREEN2, UNKNOWN/누락/stale/future/identity, 위치·속도·연속 hold, GT 평가의 명령 비개입, 차체·명령 실패·cleanup·복원·중단·기존 결과 보호.
- 단위 A–H: 목표 미달, 정확히 도달, 초과, 음/0 적분, 목표 급감, 정지 후 GREEN/목표 재상승, 경계 진동, 범위·유한값·동시 가속/제동 금지. 기존 테스트 기대값/허용오차는 수정하지 않았다.

첫 검사 기록도 남겼다: 462개 메서드 실행/461 PASS/1 SKIP, assertion FAIL0, **setUpClass ERROR1**, exit1. 검증 도구가 모든 carla import를 차단해 기존 Combined 로컬 Map 클래스의 3개 메서드가 진입하지 못했다. 제품 회귀나 임시폴더 오류가 아니다. 기존 테스트를 제외하지 않고 로컬 지도 API만 허용, `carla.Client` 생성 시 즉시 오류를 내도록 제한한 새 프로세스에서 같은 28개 모듈 전체를 다시 실행했다. Urban 설치 지도 검사도 명시적으로 활성화해 최종465개 전부 통과했다. Client 생성 시도0, ROS2/torch/rfdetr 로딩0. `Session save failed: disk full` 콘솔 문구는 기존 `test_m1_session`의 의도된 저장 실패 주입이며 실제 디스크 부족 오류가 아니다.

TEMP/TMP/TMPDIR와 tempfile.tempdir는 각 검사 프로세스의 새 프로젝트 내부 경로만 사용했다. 시스템 권한·전역 환경·OneDrive 설정은 바꾸지 않았다.

## 3. 같은 저장 입력의 후보 명령 비교

두 Controller가 같은 과거 센서속도·목표·좌표·시각을 입력받는다. 후보 출력이 다음 입력의 속도를 바꾸지 않는다. **이것은 명령 비교이며 새 차량 동역학/폐루프 성능 실험이 아니다.** 그래프의 속도곡선도 모두 원본 Baseline 궤적이다. PI 내부값은 직접 actual 로그가 아니라 코드 재구성값이다.

세 실행 각각에서 87개 명령이 달라졌다(합계261/3341). 초기 직선80개와 첫 신호 감속7개다. 각 실행의 초기 패턴이 같으므로 이를 독립적인 세 번의 후보 주행 성공으로 해석하지 않는다.

|각 실행에서 확인한 값|Baseline|Candidate|
|---|---:|---:|
|센서속도≥target인데 양의 throttle인 표본|36|0|
|최초 센서 목표 도달 전 명령|기준|완전 동일|
|초기 직선 가속↔제동 직접 전환|0|5|
|초기 직선 1초 창의 최대 직접 전환|0|2|
|초기 직선 brake 표본|0|36|
|목표 미달인데 후보 brake인 표본|—|0|
|초기 직선 목표 미달 중 throttle 감소|—|44/135 표본|
|전체 목표 미달 중 throttle 감소|—|50 표본|
|목표 미달 throttle 최대 감소|—|0.36 (정규화 명령)|

초기 직선은 첫 throttle 이후 경로0–40.1m, 최종target20km/h인171표본이다. 직접 전환은 연속 두 행에서 throttle>0↔brake>0로 바뀐 경우다. 중립0은 전환으로 추가 집계하지 않는다. 초과 교정 제동과 불필요 제동을 구분했으며, 정상 비정지 상태에서 **센서·GT가 모두 target−0.5km/h 이하인데 brake>0인 표본은0**이다. 저장된 궤적 밖에서 제동이 불필요해질지는 미검증이다.

|실행|양의 적분 해제 frame|원본 최고속도 frame|
|---|---|---|
|10/2|4601, 4635, 4669|4673|
|10/3|29783, 29817, 29851|29855|
|10/10|58942, 58976, 59010|59014|

각 원본 최고속도 frame의 같은 입력(target20, sensor22.019349353, GT22.040094010km/h)에서:

|계산값|Baseline|Candidate|
|---|---:|---:|
|오차(m/s)|−0.560930376|−0.560930376|
|P 기여|−0.308511707|−0.308511707|
|출력에 사용한 적분 상태|+1.901378152|−0.098621848|
|I 기여|+0.342248067|−0.017751933|
|포화 전 출력|+0.033736361|−0.326263639|
|throttle / brake|0.033736361 / 0|0 / 0.326263639|

최고 frame 자체에서 매번 해제한 것이 아니다. 10/10의 세 번째 해제는59010이며,59014까지 음의 오차를 기존 방식으로 적분한 값이−0.098621848이다. P는 같고 I의 이력이 달라진다.

![동일한 과거 속도 입력에서의 PI 상태와 명령 비교](../results/analysis/2026-10-10-pi-integral-release-offline/figures-v2/frozen_input_comparison.png)

[벡터 PDF](../results/analysis/2026-10-10-pi-integral-release-offline/figures-v2/frozen_input_comparison.pdf), [전체 비교 JSON](../results/analysis/2026-10-10-pi-integral-release-offline/comparison.json), 실행별 commands.csv/JSON을 같은 폴더에 저장했다. 첫 그래프 축이 일부 저장속도를 포함하지 못해 범위 검사에서 중단(exit1)됐고, 입력 데이터는 그대로 두고 축만0–24로 바꾼 v2가 통과했다. 최종 렌더링과 모든 표본의 축 범위 포함을 확인했다. 초안 코드와 실패 기록도 보존한다.

## 4. 개선과 남은 부작용

**CONFIRMED:** 유효한 비정지 입력에서 error≤0이면 후보의 양의 적분/양의 throttle이 남지 않는다. 최초 목표 도달 전 가속 명령, 동일 입력의 조향/stamp/명령 계약은 보존됐다. 모든 후보 출력은 유한값, 범위 내, throttle/brake 동시 양수0이었다.

10/10 재생에서 곡률이 지배한176표본, Endpoint128표본, SAFETY_STOP24표본의 명령 차이0. 정지 요구에서 비정지 요구로 바뀐15회도 두 명령이 같았다(정상 신호 재출발뿐 아니라 UNKNOWN 안전정지 해제도 포함). 신호 재출발의 실제 지연/차량 거동은 확인한 것이 아니다.

**확인된 부수 변화:** 양의 보상을 지운 뒤 목표 미달일 때도 throttle이 최대0.36 줄어든다. 음의 적분을 유지하는 기존 정책 때문에 최초 신호 감속59022–59028의7표본에 차이가 남았다.59022의 brake 차이0.037539392, 나머지6표본의 throttle 감소 최대0.037539392다.59029부터 남은 실행의 명령은 일치했다. 이 차이를 없애려고 음의 적분 처리나 gain을 추가 수정하지 않았다.

**진동 위험:** 실제 저장 입력 재생은 초기 전환5회/1초 최대2회다. 합성 속도를 target±0.01m/s로20회 교대 입력하면 후보 명령도19회 교대한다(최대 명령 약0.00559). 이는 불연속 정책의 민감도를 드러내는 시험이며 실제 차량에서 같은 진동이 발생했다고 단정할 수 없다. 히스테리시스/필터를 추가하지 않았다.

**NOT_VERIFIED:** 새로운 최고속도·초과 지속시간·정착시간·실제 가속 저하·승차감·신호/좌회전/Endpoint의 후보 실제 성공. 최초 GT가20을 넘을 때 센서는19.129945km/h라 후보도 기존 throttle0.458833을 출력한다. 센서가 목표를 인식하기 전 초과를 이 조건 하나로 막는다고 주장할 수 없다.

A 판정은 사용자 정의의 ‘정책·명령 비교·관련 회귀 통과 및 actual 후보 근거’에 한정한다. 저장 입력에서 목표 미달 제동0, 최초 가속 동일, 안전 계약 유지, 원인 명령 제거가 확인되어 제한된 actual 1회를 제안한다. 실제 가속 저하와 전환 증가가 과한지는 다음 파일럿의 고정 기준으로 판단해야 한다.

## 5. 다음 실제 1회 계획 — 아직 미승인·미실행

이전 분석 보고서의 Baseline+Candidate 2회 제안 대신 **이번 요청에 맞춰 Candidate 1회만** 제안한다. 비교 기준은 보존된10/10 Baseline이며 새로운 동시 조건의 대조 실행은 없다. 자연 신호 위상 등 차이와 인과 추정 한계를 함께 보고한다.

1. 실행 전 HEAD/미커밋 상태/소스·정책·설정 해시, 기존 프로세스·포트2000–2002/다른 tick 주체 없음, 저장 공간, Town02 로컬 지도·종점 차체 조건을 다시 확인한다. 다른 작업 변경이 있으면 실행하지 않고 원인을 확인한다. 후보 설정은 Baseline 대비 정책 한 키만 다르다.
2. 새 전용 서버1개, runner1회, Town02/lincoln.mkz_2020/고정dt0.05/요청20km/h/기존N0·seed·spawn·route·renderer·센서/ego-only를 유지한다. 모델/lead/연구센서 OFF, 자연 신호와 기존 안전정책을 유지한다. 같은 코어의 단일 tick만 사용한다.
3. 새 폴더 예: `results/m3/m3urban-20261010-endpoint-pi-release-01/`와 형제 `-checks/`, `-server/`. 실행일이 바뀌면 날짜 부분만 바꾸며 기존 폴더가 있으면 덮어쓰지 않는다. 실행 명령의 핵심은 `run_m3_urban_ego.py <새 출력 폴더> --config config/m3_urban_ego_endpoint_pi_release.json`이다. 현재 이 명령은 실행하지 않았다.
4. 기존 준비/정리 절차와 서버 수명 감독을 사용한다. control 최대2400tick=120초(시뮬레이션 시간), 기존 증거 예산을 유지한다. runner 벽시계 제한300초, 정리/서버 종료 여유60초를 제안한다. timeout/오류/안전중단이면 실제 원인으로 실패를 기록하고 자동 재실행·튜닝하지 않는다.
5. A RED 정지→GREEN2 재출발→약90도 좌회전→B RED 대기→GREEN2/B 통과→Endpoint 정상 연속정지→명령·정리·복원·서버 exit0/포트 해제까지 기록한다. 원 result는 보존하고 서버 영수증을 결합한 별도 판정으로 actual PASS를 결정한다. 화면 표시와 같은 실행의 로그를 확보하되 영상 미저장을 녹화 완료로 표현하지 않는다.

### 실행 전에 고정할 파일럿 기준 제안

이 수치는 최종 프로젝트의 공식 ODD 성능 목표 변경이 아니다. **실행 후 완화하지 않는다.** 안전/종점 PASS와 속도 후보 채택 PASS를 별도 판정한다.

|항목|고정 정의/제안 기준|
|---|---|
|비교 구간|첫 양의 throttle부터 경로0–40.1m, 정상 최종target20km/h 초기 직선. 신호 개입으로 동일 구간이 확보되지 않으면 NOT_COMPARABLE이며 비교 PASS 금지|
|GT 최대 초과|위 구간 최고≤21.0km/h, 최대20초과≤1.0km/h. 전체 주행의 최고값과 낮은 최종target별 초과도 별도 보고|
|센서 최고|같은 구간≤21.0km/h를 추가 제안. 기존 Baseline22.019349353과 구분|
|초과 유지시간|GT>20 각 표본부터 다음tick까지 유지하는 ZOH 합≤1.0s(Baseline1.850000028s). 마지막 표본 뒤 임의 시간 추가 금지. 센서 초과시간/관측 첫~마지막 span도 별도 보고|
|속도 추종|같은 구간에서 최초 GT≥20부터 끝까지 MAE≤1.396892km/h, RMSE≤1.514676km/h. 양쪽 지표를 소수6자리로 반올림해 비교. GT20 미도달이면 가속 기준 FAIL, tracking 빈 결과 PASS 금지|
|가속 응답|최초 양의 throttle→GT≥20 ≤5.0s(Baseline4.500000067s). 명령n→상태n+1 기준 차분 가속도 최대/평균과 반응 시각도 보고하되 미식별 동역학의 인과 단정 금지|
|정착시간|처음 ±0.5km/h 띠에 진입해 연속≥1초 유지한 시각/유지길이 보고. 기존 보고서의 후속 목표이므로 채택 필수조건으로 새로 승격하지 않음. 충분한 구간이 있어도 미정착이면 NOT_SETTLED, 구간 부족이면 NOT_EXERCISED|
|불필요 제동|같은 정상 직선에서 센서·GT가 모두 target−0.5km/h 이하일 때 brake>0인 표본/연속 에피소드0|
|명령 진동|연속 행의 throttle>0↔brake>0 직접 전환. 센서≥target 연속 에피소드의 진입·이탈 경계 합≤2회, 임의 [t,t+1s) 창 전환<4회. 전체 개수도 보고. 범위를 벗어나면 후보 채택 FAIL|
|A/B 신호|각 RED 정상정지에서 센서·GT 각각≤0.2m/s 연속≥1s, 서로 다른 fresh GREEN2 확인 후 진행, 적색위반0. 자연 RED가 없으면 해당 항목 NOT_EXERCISED로 전체 시나리오 PASS 금지|
|좌회전/차체|승인 경로 완주와 기존 guard 전부 통과, 측정 yaw 변화 보고, 최소차체여유≥0.40m를 파일럿 기준으로 유지. production 도로 경계 완화 없음|
|Endpoint|A/B통과, 정상 ENDPOINT/제동, 센서·GT 각각 종점 평면거리≤0.5m 및 경로잔여 절댓값≤0.5m, 각각속도≤0.2m/s가 누락 없이≥1s(0.05s 간격이면≥21표본), 명령 적용·반환·cycle 완료 일치|
|안전/종료|collision/적색위반/control INVALID/ABORT0; UNKNOWN·stale·누락 안전정책 유지. 발생 원인/횟수 별도 기록. cleanup/설정 복원 정상, runner/server exit0, 포트 해제. 오류/timeout/정리 실패는 FAIL|

속도 기준만 좋아지고 안전·신호·종점이 악화하면 채택하지 않는다. 정착시간 등 진단 항목을 채택 필수조건과 섞지 않는다. 비교 불가/미실행은 PASS로 합치지 않는다. 단일 actual로 성공률·일반화·35km/h 달성을 주장하지 않는다.

## 6. 실행 명령·증거와 보존

작업 폴더: `results/analysis/2026-10-10-pi-integral-release-offline/`. 명령은 프로젝트 루트 기준이다.

```text
D:/CARLA/client-check/Scripts/python.exe -B .../snapshot.py             exit 0
D:/CARLA/client-check/Scripts/python.exe -B .../replay.py               exit 0
D:/CARLA/client-check/Scripts/python.exe -B .../test_offline.py         exit 1 (지도 import 차단)
D:/CARLA/client-check/Scripts/python.exe -B .../test_offline_02.py      exit 0 (465/465)
bundled Python -B .../plot_comparison.py                              최초 exit 1, 축 수정 후 exit 0
```

`.../`는 위 작업 폴더다. bundled Python은 이미 설치된 `C:/Users/thk0631/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`다. 결과 생성은 기존 경로를 덮어쓰지 않는 방식이므로 재검사는 새 감사 폴더를 사용한다.

시작 HEAD **8f9914a86d1f831563b457260b7f434609dbcb03**, modified10/untracked94/staged0/lock0. 실제 GitHub main은 **NOT_VERIFIED**. 시작890파일의 SHA256과 Git 상태를 [before.json](../results/analysis/2026-10-10-pi-integral-release-offline/before.json)에, Controller/기존 수정 runner/상태문서 원바이트는 originals/에 저장했다. 변경은 기존 기능2파일, 새 설정/테스트/보고서, 상태·인계·개발일지·결정 문서 누적으로 제한한다. 기존 모든 테스트와 성공 설정, FAIL 포함 실제 원본, 이전 overshoot 분석 산출물을 보존했다.

종료 시 [preservation-after.json](../results/analysis/2026-10-10-pi-integral-release-offline/preservation-after.json)에서 시작 파일 대비 변경·누락·문서 원문 보존·최종 Git 상태를 확인한다. 시작890파일 중 기능2+문서6=8개만 의도한 변경이며 그 외882개는 동일해야 한다. PROJECT/STATUS/NEXT_ACTIONS/HANDOFF는 최신 기록을 앞에 추가하고 DEVELOPMENT_LOG/DECISIONS는 뒤에 누적한다. 과거 기록의 당시 승인 대기/미구현 문구는 삭제하지 않는다.

**다음 행동 하나:** 위 기준을 고정한 Candidate Endpoint 실제1회(준비·실행·분석·정상종료 포함)를 승인할지 검토한다. 승인 전에는 추가 실제 실행이나 다음 개선 후보를 진행하지 않는다.

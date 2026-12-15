# M3 Candidate 3 — 집중 분석·최소 구현·오프라인 검증

2026-10-12. **`near_target_approach_rise` 구현 완료, 핵심82검사 PASS, 실제 성능 NOT_RUN/NOT_VERIFIED.** 기본 Controller는 Baseline이다. Candidate 1/2의 과거 실제 성능 FAIL과 기능 PASS를 보존했다. 이번 CARLA 서버·Client·RPC·주행·추론·설치·commit/push는 실행하지 않았다.

## 1. 분석 대상과 결론

실제 자료는 새 `m3pi-20261011-candidate2-baseline-01` / `m3pi-20261011-candidate2-candidate-01`의 control/result 및 [공식 comparison](../results/m3/m3pi-20261011-candidate2-pair-01-checks/comparison.json)이다. 과거 Candidate 1은 명령 보존 검사에만 사용했다. 차량 동역학 모델·추가 데이터 수집·계수 탐색 없음.

초기 억제가 출력에 유의미한 차이를 만드는 근거가 있어 활성화 구간 제한을 하나 구현했다. 그러나 **실제 도달 지연2.65초 중 몇 초가 조기 억제 때문인지는 고정 입력 재계산으로 식별할 수 없다.** 초기 유입 억제와 목표 근처 잔량 감소·재가속 문제가 함께 있다. C3는 전자에 대한 작은 변경이며 후자를 해결했다고 주장하지 않는다.

## 2. 목표 도달 이전: 14.11km/h에서 켜진 이유

최종 MotionTarget은20km/h=5.555556m/s로 유지됐다. 최초 억제1.150000017초/frame60651의 센서14.110841km/h, GT14.592600km/h, 오차e=1.635877m/s, 실제 간격h=0.050000000745초다.

```text
센서 순간 상승률 = 7.250973m/s², GT 동시 차분 = 7.148520m/s²
필터 상승률 a = 7.096559m/s²
Tp*a = 0.2*7.096559 = 1.419312m/s
w2 = clip((0.5 + 1.419312 - 1.635877)/0.5) * clip(1.419312/0.5)
   = 0.566869
```

따라서 δ=.5m/s는 C2의 고정 활성화 경계가 아니었다. 상승률 항이 접근 범위를 확장해 아직목표보다5.89km/h 낮은 시점에도 억제를 켰다.

| 상대초 | 센서/GT km/h | 센서/GT 순간 상승률 m/s² | 필터 상승률 | w2 |
|---|---:|---:|---:|---:|
| 1.05 | 11.4060 / 11.9478 | 7.7209 / 7.9935 | 6.4907 | 0 |
| 1.10 | 12.8057 / 13.3059 | 7.7759 / 7.5447 | 6.9964 | 0 |
| 1.15 | 14.1108 / 14.5926 | 7.2510 / 7.1485 | 7.0966 | .56687 |
| 1.20 | 15.3512 / 15.8097 | 6.8909 / 6.7618 | 7.0156 | 1 |

앞뒤 여러 관측에서 GT도 높은 상승률을 보이므로, 초기 활성화를 단발성 센서 차분 잡음만으로 설명할 근거는 없다. 센서와 GT의 위상차·측정오차를 완전히 배제한 것은 아니며, GT 차분은 사후 진단에만 사용했다.

첫 억제 cycle에서 원래 양의 유입h*e=.081794에 대해 w2로 약.046366을 막고, trial=.035427에서.001295를 감소시켜 I=.034132를 사용했다. 기존 저장I는0이었으므로 **최초 영향은 잔량 제거보다 새 유입 억제**다. P=.899733, I기여=.006144, throttle=.905876/brake0. 같은 입력의 억제 없는 계산은throttle=.914456이다.

| C2 실제 입력 누적 진단, 적분 단위m | 최초5초 | 최초GT도달7.15초 이전 |
|---|---:|---:|
| 억제한 양의 유입 Σh*w*max(e,0) | .308173 | .356091 |
| 양의 trial 감소 총합 | .378197 | .838279 |
| 위 감소 중 기존 저장 잔량에 해당하는 부분 | .374985 | .833842 |
| e≥.5의 먼 구간에서 유입 억제 | .238994 | .238996 |
| 같은 먼 구간에서 잔량/trial 감소 | .012904 | .012912 |

감소 중 기존 잔량 부분은 감소율×min(max(I_before,0),max(I_trial,0))로 분리했다. 이 합계는 반복 유입·감소량이지 최종 I차이·차량 속도·소실에너지나 지연시간이 아니다. 포화 상한의 영향은 별도 local trial 비교로 확인했다.

고정 C2 센서·목표·timestamp 입력에서 항 하나씩만 제거해 명령 차이를 계산했다. 아래 값은 **Σ(재계산 throttle−brake − C2 throttle+brake)*h**, 단위는 정규화 명령×초다. 각 분기는 자체 적분 상태로 누적하며 차이들은 서로 더할 수 없다.

| 명령 재계산 진단 | 최초5초 | GT도달 전 |
|---|---:|---:|
| 억제 전체 없음(Baseline 계산) − C2 | +.232758 | +.429681 |
| 먼 구간(e≥.5) 억제만 제거 − C2 | +.152517 | +.210757 |
| 잔량 감소만 제거 − C2 | +.051295 | +.235039 |
| 양의 유입 억제만 제거 − C2 | +.134431 | +.205137 |
| 최종 C3 연속 근접 가중치 − C2 | +.207903 | +.370023 |

먼 구간 제거는 첫5초 명령 차이의65.53%, 도달 전49.05%를 회복했다. 실제 가속도/도달시간의 인과 비율이 아니다. Baseline 실제 입력에서도 먼 구간 제거의 첫5초 명령차이는+.145001로 같은 방향이었다. 초기영향은 무시할 수준은 아니지만 목표근처 감소도 중요하다.

## 3. 목표 근처·도달 이후: 남은 문제

C2 내부I는 실제 `integral_trace`이며 현재 Controller 재현과 동일하다. Baseline 내부I 및 제거 진단/C3는 저장 입력의 재구성이다.

| 상대초 / 사건 | I 전→사용 | P / I기여 | 실제 throttle / brake |
|---|---:|---:|---:|
| 4.65 / 첫5초 GT최고19.6751 | 1.470593→1.375750 | .082152 / .247635 | .329787 / 0 |
| 7.15 / 첫GT20도달 | 1.724955→1.613707 | .011991 / .290467 | .302458 / 0 |
| 7.20 / 첫센서20도달 | 1.613707→1.498421 | −.131854 / .269716 | .137862 / 0 |
| 7.45 / 제동→가속 | 1.156129→1.139198 | −.186236 / .205056 | .018820 / 0 |
| 11.20 / 다음GT20회복 | 1.733872→1.618930 | −.036685 / .291407 | .254723 / 0 |
| 11.35 / 시간창GT최고21.7367 | 1.384601→1.273328 | −.258410 / .229199 | 0 / .029211 |
| 11.50 / 제동→가속 | 1.170497→1.154406 | −.177004 / .207793 | .030789 / 0 |

공간창 최고는7.35초21.654870km/h. 유의미한 직접 가속↔제동은7.30/7.45/11.35/11.50초 네번이다. GT는7.65초 목표아래로 내려간 뒤11.20초 회복해3.55초 미달이었다. I는그동안 약1.105에서1.734까지 다시 쌓였다가 상승 시 감소했다. 11.70초 다시목표아래로 내려간 뒤15초창 끝까지 회복하지 못했다. 억제가 풀려도 기존 잔량·P항과 차량 응답이 함께 작용하며, 제동전환 수만으로 속도진동 전체를 설명할 수 없다.

도달후 MAE 기여를GT목표 이상/미달로 나눴다. 단위km/h, 두기여 합이원래 MAE다. MSE(제곱오차)도 같은구간으로 [분석 JSON](../results/analysis/2026-10-12-pi-candidate3-offline/analysis-c3.json)에 저장했다.

| 평가창/관측 | 이상구간 MAE기여 B→C2 | 미달구간 MAE기여 B→C2 |
|---|---:|---:|
| 거리/GT | .553266→.343303 | .899908→1.287639 |
| 거리/센서 | .557112→.332044 | .878865→1.271111 |
| 시간/GT | .451169→.142394 | 1.003747→1.336547 |
| 시간/센서 | .448596→.138047 | .991159→1.328223 |

초과오차 감소보다 미달오차 증가가 커서8개 추종지표가 악화됐다. 도달이늦어 추종평가 구간 길이도 다르며, 고정후기10~15초도 악화됐다는 [actual 보고서](M3_PI_CANDIDATE2_ACTUAL_2026-10-11.md)를 함께 본다.

## 4. Candidate 3 한 개의 최소 변경

구현 전에 [policy-decision.json](../results/analysis/2026-10-12-pi-candidate3-offline/policy-decision.json)에 이름·식·계수·근거를 고정했다.

```text
정책: near_target_approach_rise
e = 최종 목표속도 - 센서속도
q = clip(1 - e/delta, 0, 1)
g = q*q*(3 - 2*q)
w3 = g * w2
```

C2의 필터·양의유입억제·지수적 잔량감소식에서 가중치만w3로 바꿨다. δ=.5m/s, Tp=.2s, τa=.1s, τI=.75s 모두유지, 새튜닝계수/내부상태없음. 기존δ를근접범위로도사용해20목표에서18.2이하g=0,19.1에서g=.5,20이상g=1이다. 양끝에서기울기도0인 smoothstep으로 활성화경계의 불연속을 피했다. 센서가비상승하면기존필터의상승부분이0으로감쇠하며w3도풀린다. 하강직후필터잔상까지즉시없앤다고보장하지않는다.

목표통과즉시I=0은없고, 기존포화저장/안전정지/무효/목표변경초기화계약을 유지했다. C1·C2 분기를덮어쓰지않으며기본은Baseline. GT는새계산에없다.

고정 C2 입력에서C3최초활성화는1.40초/센서18.34717km/h/w3=.018962, Baseline입력에서는1.40초/18.45484km/h/w3=.054456이었다. **이 시각·속도는 과거궤적이며 C3 실제 주행 예측이 아니다.** 같은 C2입력의7.20초에C3throttle은.181305로C2의.137862보다크다. 초기회복과동시에최고속도초과가악화될위험도있음을직접보여주는명령진단이다.

| 파일·함수 | 변경 |
|---|---|
| `src/autonomy/controller.py`: validate_integral_policy/parameters, Controller._approach_integral/step | C3 opt-in, 근접가중치·진단2필드; 기존보호를두연속정책에공유 |
| `src/autonomy/m3_pi_straight.py`: validate_plan/compare_plans | schema2의C3선택허용;공통실험조건불변 |
| `src/autonomy/m3_pi_metrics.py`: evaluate_rows | 후보식별목록에C3만추가,산술·판정불변 |
| `scripts/m3_pi_session.py`, `scripts/invoke_m3_pi_session.ps1` | Policy=candidate3허용,같은새Baseline게이트필수 |
| `config/m3_pi_straight_candidate3.json` | C2와정책이름만다른별도설정 |
| `tests/test_controller_near_target_integral.py` | 8개신규검사,그중수치보호7계약은기존assertion재사용 |

직선Runner의기존파라미터전달·Controller.step·trace기록은이미일반화돼있어서 `scripts/run_m3_pi_straight.py` 변경없음. Behavior·신호·경로·안전감독·Kp/Ki·출력범위·freshness·종료조건불변.

## 5. 핵심 오프라인 검증

- **82 PASS / FAIL0 / ERROR0 / SKIP0 / exit0**: 신규8+관련74. 활성화경계/연속감소/회복/잡음/dt/목표변경/GT거부, C2·C1회귀, 실제Runner생성→step→writer→평가기, 센서/명령적용/cleanup오류, 비교조건과안전경계를검사했다. 합성19.8km/h는성능FAIL이어야한다는assertion도통과했다.
- 우선요구한새Baseline549+C2563=**1,112개** 실제명령·stamp·I·trace를수정전사본과현재코드로정확재현했다. C1실제570개도정확재현해총**1,682개**다. 세원본metric과최신pair comparison도완전동일,C1/C2과거FAIL유지.
- 최초82검사:81PASS/1FAIL/ERROR0/exit1. 신규session테스트가기존Prepare/Show대역에없는Python Run파일을호출했다. 생산코드문제가아니며, 명시적인외부프로세스대역을추가하고실제run_once도주입실행함수로검사했다. 최초로그·신규테스트원본보존,기존테스트·판정기준수정없음.
- 금지runtime import 차단하에carla/torch/rclpy/rfdetr import0. 테스트대역의PowerShell프로세스는실제서버/Client가아니다. 전체프로젝트회귀나실제지도검사를수행한것으로확대하지않는다.

프로젝트루트기준 실제명령(모두오프라인):

```text
D:/CARLA/client-check/Scripts/python.exe -B -X utf8 results/analysis/2026-10-12-pi-candidate3-offline/run_tests.py core-02 test_controller_near_target_integral test_controller_approach_integral test_controller_integral_release test_m3_pi_straight test_m3_pi_metrics test_m3_pi_boundaries
D:/CARLA/client-check/Scripts/python.exe -B -X utf8 results/analysis/2026-10-12-pi-candidate3-offline/analyze.py analysis-c3.json
```

둘다exit0. 기존출력덮어쓰기를거부하므로재검사에는새출력이름을사용한다. TEMP/TMP는프로세스내프로젝트격리경로만변경했다. 근거는 `results/analysis/2026-10-12-pi-candidate3-offline/`의core-01/02.log/json,analysis-before/after/c3.json,evaluation-preserved.json,preservation-after.json이다.

## 6. 다음 실제 시험 계획 — 아직 실행 승인 아님

새승인후 **fresh Baseline1회 → 자료·기능·안전·종점·서버종료게이트통과시fresh Candidate3 1회**. 두실행동일소스/기준/환경을동결하고별도새Run ID·빈경로·독립초기상태를쓴다. 기존session `Policy=baseline` / `candidate3`, 기존Prepare→precheck→Show→Run→Close→assess,관찰준비·소유권·포트·정리검사를유지한다.

실행계획인자: `scripts/run_m3_pi_straight.py --config config/m3_pi_straight_candidate3.json --output results/m3/<NEW_C3_RUN_ID> --actual-authorized --host 127.0.0.1 --port 2000 --connect-timeout 30`, Python은`D:/CARLA/client-check/Scripts/python.exe`. 직접실행하지않았고정상운영에서는기존session생명주기안에서호출한다.

20km/h·Town02같은직선·dt.05·첫throttle원점40.1m/15초및후기10~15초,GT/센서최고≤21·GT초과≤1초·GT도달≤5초·추종8개비악화·불필요제동/진동/경계통과·기능/안전/종점/정리기준모두유지. 성능실패를이유로자동튜닝·재시도하지않는다. 실제최고속도·도달시간·오차·진동은NOT_VERIFIED.

**이 최소변경 뒤에도같은문제가이어지면적분정책변형을반복하지말고,PI이득·출력변환·차량동역학응답을함께고려하는제어기개선으로전환할필요가있다.** 35km/h는최종목표이며이번검증범위는20km/h오프라인뿐이다.25→30→35확장은20기준충족후각속도별최고속도·도달시간·정지거리·안전기준과승인을먼저확정한다.

V2가활성인계이며V1원문은그대로다. 기존미커밋작업/실제원본·FAIL기록보존,Git HEAD8f9914a86d1f831563b457260b7f434609dbcb03유지,원격main NOT_VERIFIED. 이번변경과현재상태는V2·STATUS·NEXT_ACTIONS·개발일지·결정기록에누적한다.

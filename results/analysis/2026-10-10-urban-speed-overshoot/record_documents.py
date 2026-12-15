from pathlib import Path
import hashlib,json
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
before=json.loads((HERE/'before.json').read_text('utf-8'))
assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in before['files'].items())
report='docs/M3_URBAN_SPEED_OVERSHOOT_ANALYSIS_2026-10-10.md'
summary='''저장된10/2 공식·10/3 DEMO·10/10 Endpoint 원본에서 최고속도를 각각 다시 계산했다. 세 실행 모두 sensor22.019349353/GT22.040094010km/h이며 peak frame4673/29855/59014, simulation time17.898104563/16.847237658/53.603907123s다. 첫throttle 이후8.150000121s, 경로s38.003513427m가 같고 초기482행의 위치·속도·명령 패턴도 일치한다. 서로 다른 원본 해시와 이후 신호 대응 차이를 확인했으므로 보고서 숫자 재사용이 아니다. 동일 N0/초기조건에 따른 초기 동작 일치이며 전체 주행의 통계적 재현성 주장은 하지 않는다.

peak 최종target은20km/h였다. 당시 재구성 P−0.308511707보다 I기여+0.342248067이 커서 throttle+0.033736361/brake0이었다. 양의 적분 잔량으로 목표초과 중에도 가속명령이 남는 현상은 CONFIRMED. 적분범위±2/포화 시 저장 억제가 있으므로 무한windup이나 anti-windup 부재는 원인으로 확정하지 않는다. 차량 동역학과 GNSS50ms 구간 차분속도의 영향은 SUPPORTED_HYPOTHESIS이며 기여량·특정 수정 효과는 미검증이다. 센서 frame/time 정합과 원측정 재생을 확인했고 GT를 제어 입력으로 대체하지 않았다.

초기CRUISE의 GT>20은3구간/37표본, 최대초과2.040094010km/h(10.200470%), 평균초과1.157058847km/h. 관측span 합1.700000025s / 다음tick까지 표본을 유지하는 ZOH 근사1.850000028s를 구별한다. 재구성 명령3341개 불일치0, 원측정 재생 READY속도3440개 차이0, frame/time 검사 통과. PI 내부값은 직접로그가 아닌 재구성이다. 그래프5개/CSV/입력67파일SHA256/검사 로그를 새 `results/analysis/2026-10-10-urban-speed-overshoot/`에 보존했다.

이번은 **분석 완료 / 개선 미구현 / overshoot OPEN**. Endpoint ego-only 단일actual PASS,10/2 제한PASS,10/3DEMO,원본FAIL을 그대로 유지한다. B UNKNOWN19/SAFETY_STOP24는 별도 관측 문제이며 신호 정책을 수정하지 않았다. M0/M1/M2 정의범위 완료, M3전체/M4/M5 미완료, curve lead RESEARCH/PAUSED,35km/h 미달성 목표를 유지한다. CARLA server/client/tick·actual·추론·설치·production/gain/설정 변경·commit/push·Notion 모두0.
'''
entry=f'''## 2026-10-10 — 20km/h overshoot 저장 로그 분석 완료 / 개선 미승인

{summary}
1순위 제안은 Controller.step에서 유효한 비정지 입력의 e≤0일 때 양의 적분 잔량을 해제하는 정책 하나의 **오프라인 구현·검증**이다. gain/센서/신호/속도제약을 유지하며 정속 undershoot·불필요한 제동·신호/회전/Endpoint 회귀를 확인해야 한다. 실제 효과는 아직 증명하지 않았다. [근거·그래프·후보·승인 전 비교 기준]({report}). 아래는 당시 상태와 권한을 보존한 과거 기록이다.

---

'''
next_entry=f'''## 2026-10-10 — 다음 한 가지: 양의 적분 잔량 해제 정책의 오프라인 구현 승인 여부

저장 로그 분석은 완료했다. peak target20에서 I항이 음의P항을 상쇄해 양의throttle을 만든 사실을 명령재구성으로 확인했다. 무한windup/잘못된22km/h target 문제는 아니다. [분석 보고서]({report})에 원본 비교·A/B/C 그래프·원인 등급과 위험을 기록했다.

지금 사용자 행동1개: **후보1의 오프라인 구현 범위를 검토하고 승인 여부를 결정한다.** 대상은 `Controller.step()`의 양의적분 해제 조건 하나, 전용단위시험과 기존Urban/Endpoint/M1/M2 회귀, 저장입력의 명령차이 분석이다. 제안조건은 유효한 비정지 입력에서 e=target−sensor≤0이면 양의저장적분을0으로 해제한 후 기존식을 계산한다. gain·음의적분·포화/stop/invalid·조향·신호·센서·경로는 유지한다. 효과가 입증된 것으로 표현하지 않는다.

보고서의 최고≤21km/h/초과ZOH≤1s/도달≤5s 및 기존안전계약은 검토용 파일럿 제안이며 확정 목표 변경이 아니다. 실제 비교는 별도 승인 후 Baseline1+Candidate1 쌍을 제안했을 뿐 이번에 실행하지 않는다. Endpoint 단일PASS/overshootOPEN/UNKNOWN19/curve leadPAUSED 유지.

다음 작업 시작 문장: “Overshoot 분석의 후보1에 한해 양의 적분 잔량 해제 정책의 오프라인 구현·검증을 승인한다. gain·센서·신호·경로는 유지하고 기존 회귀와 명령 차이를 확인해 줘. CARLA 실제 실행·추가 튜닝·commit/push는 하지 마.”

아래는 과거 요청과 당시 권한이며 새 실행 승인으로 재사용하지 않는다.

---

'''
handoff='# 2026-10-10 최신 인계 — Overshoot 원인 분석 완료 / 다음 승인 대기\n\n'+summary+f'''
기준HEAD8f9914a86d1f831563b457260b7f434609dbcb03, 시작 modified10/untracked93/staged0/lock0, 실제GitHub main NOT_VERIFIED. 이번 시작585파일 해시(기존3실행과FAIL raw 포함)를 기록했다. 원본`results/m3/`는읽기전용,분석은별도폴더다. PI초기0/previous_target=None/기존dt/STARTUP우회·정지·target감소리셋을 재생했고 신호·GT를 대체입력으로 넣지 않았다. 최초 INITIALIZING None처리 분석오류와 그래프조향축 초안은 보존하고 분석/표시만 바로잡았다.

다음은 후보1의양의적분잔량해제(e≤0) **오프라인 구현 승인 여부** 하나다. 구현·actual을 이미 승인받았다고 해석하지 않는다. 원인 등급, 부작용, 수치기준 제안과 정확한 승인요청은 [상세 보고서]({report})에 있다. source/config/test/scripts 변경0을 최종 preservation-after.json에서 확인한다. 과거 NOT_RUN/미승인 문구는 당시 기록이다.

---

'''
log='\n\n## 2026-10-10 — Overshoot 저장 로그 분석 완료\n\n'+summary+'''
순수 Python 분석은 기존Controller/SensorEgoProvider와 저장입력을 사용했고 simulator/model import를 차단했다. analyze.py 첫실행은 warmup INITIALIZING의 ego=None 자료형 처리오류 exit1; 실제 측정이 없는 초기상태를 구별한 뒤 재구성3341명령/3440READY속도 검사 exit0. 원본/첫실패로그 보존. supplement.py exit0, 그래프는 기존bundled ReportLab/pypdfium2로 생성. 최초B 조향축 범위 문제를 시각검토에서 찾아 figures-v2로 고쳤으며 전체 데이터 축포함 검사/5개 최종 그림 확인. 설치0.

1순위는e≤0에서양의적분잔량해제의오프라인구현검토,2순위는접근구간throttle제한보류. 개선효과·정확한구동계지연·특정gain의정답은미검증이다. 속도초과감소와기존신호/곡률/Endpoint비악화를함께검증하는파일럿기준을제안했으며구현/actual은사용자다음승인대기. 상세 [M3_URBAN_SPEED_OVERSHOOT_ANALYSIS_2026-10-10.md](M3_URBAN_SPEED_OVERSHOOT_ANALYSIS_2026-10-10.md).
'''
decision='''

## 2026-10-10 — Overshoot 진단의 증거 수준과 다음 후보

현재20km/h 요청의최대GT22.040094010km/h는올바른20target의추종오차다. 저장입력/동일코드로3341명령을재구성해양의적분잔량이음의P를넘어throttle을남긴사실을CONFIRMED로분류한다. bounded PI의적분제한/포화저장억제는존재하므로무한windup이라고단정하지않는다. 차량동역학·50ms구간차분속도영향은지지되지만기여량과수정효과는미검증이다.

첫가속기준의세원본최대값/패턴일치를확인했지만전체실행의통계적독립반복재현성으로확대하지않는다. 같은50ms표본의관측span과ZOH초과시간근사를구별한다. 낮은signal/curve/endpoint target추종과정상20cruise초과는분리한다.

다음권장후보1은Controller.step의유효비정지e≤0에서양의적분잔량해제정책하나이며아직미구현/미승인. gain·추정기·신호·경로를유지하고undershoot/명령전환위험과기존안전계약을검증한다. 보고서의수치기준은파일럿제안이지최종성능목표변경이아니다. 실제비교/추가튜닝은별도승인,EndpointPASS·과거FAIL·BUNKNOWN19·M3미완료유지.
'''
changes={'PROJECT.md':('prepend',entry),'STATUS.md':('prepend',entry),'NEXT_ACTIONS.md':('prepend',next_entry),'CHATGPT_HANDOFF.md':('prepend',handoff),'docs/DEVELOPMENT_LOG.md':('append',log),'docs/DECISIONS.md':('append',decision)}
receipts=[]
for name,(op,extra) in changes.items():
    p=ROOT/name;old=p.read_bytes();assert old==(HERE/'documents-before'/name).read_bytes()
    added=extra.replace('\n','\r\n').encode('utf-8');p.write_bytes(added+old if op=='prepend' else old+added)
    assert old in p.read_bytes();receipts.append(dict(path=name,operation=op,original_bytes_preserved=True))
with (HERE/'documentation-edits.json').open('x',encoding='utf-8') as f:json.dump(receipts,f,indent=2)
print('Six documents accumulated; original bytes preserved')

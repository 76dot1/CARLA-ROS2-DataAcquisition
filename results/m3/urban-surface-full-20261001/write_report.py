import json,hashlib
from pathlib import Path
p=Path('results/m3/urban-surface-full-20261001');rows=json.loads((p/'source-summary.json').read_text())
table=['|장면 / 유효근거 방향|후보(대상확정 아님)|raw→채택(후면/측면)|새 gap m|참조 대비 오차 m|기존 archive gap m / 상태|','|---|---|---|---|---|---|']
for setup,frame in [('straight',6017),('straight',6037),('entry',6927),('entry',6947),('middle',7855),('middle',7875),('difficult',8790),('difficult',8810),('exit',9704),('exit',9724)]:
 r=next((r for r in rows if r['setup']==setup and r['frame']==frame and r['candidates']),None)
 if r:
  c=r['candidates'][0];old=c['old'];prev=f"{old['gap_m']:.6f}" if old and old['gap_m'] is not None else 'AMBIGUOUS'
  table.append(f"|{setup}{frame}/{r['direction']}|{[c['candidate'] for c in r['candidates']]}|{c['raw']}→{c['used']} ({c['rear']}/{c['side']})|{c['gap']:.6f}|{c['error']:+.6f}|{prev}|")
 else:
  reason='근접 미설명점 + 측면만 식별' if setup=='entry' else '측면만 식별 / 폭·route 가정 충돌'
  table.append(f'|{setup}{frame}/출력 없음|—|—|None|통계 미포함·누락 명시|{reason}|')
table='\n'.join(table)
body='''# 도시주행 원 Radar 가시 표면 측정 — 2026-10-01

**A — 표면 모델은 현재 저장 개발자료에서 임시 거리 관측으로 유용한 개선.** 제어검증 아님. 공식 유효구간0/확정선택0 유지, 모든 observation `control_valid=False`, velocity=None/UNOBSERVABLE. 원본·기존32자세 archive·mask점수·FAIL은 불변이다. 잘못된 가까운 값을 보수적이라 안전하다고 부르지 않는다.

## 무엇을 구현·실행했는가

`src/autonomy/m3_urban_surface.py`: raw polar reconstruction → same-frame sensor ego/extrinsic 변환 → route corridor/branch 검사 → 제한된 robust 가시 후면/측면 fitting → 조건부 rear 관측. 저장32자세를 읽거나 선택하지 않는다. `scripts/replay_m3_urban_surface.py`로 대표 straight6037/front 및 middle7855/left 전체15후보를 먼저 처리했다. 두 source 모두 지지된 rear 모델이 있어 sensor-only gate PASS 후 나머지18영상 한 번 확장, 대표2 결과는 재사용. 전체 정상20영상/10동일frame 장면/5정지배치/188후보, startup10영상 제외. 모델 inference/새pose grid/segmentation/actual0.

모든 적격 VEHICLE/confidence≥.10 candidate 집합이 저장 전체 detector 집합과 일치하는지 assert. 기존 raw.05/support6 유지. 후보마다 원point ID/원polar값/world XYZ/sensor origin/source frame/time/camera·Radar identity 보존. 같은source 동일point 집합은 fitting만cache 재사용, bbox identity로 합치지 않는다. front/left support 합산0. GT actor와 bbox는 관측JSON 저장 후 별도 평가에서만 사용. GT-best 입력0. 기존mask는 이번 계산 입력에 사용하지 않음.

## CARLA 의미·변환 근거

WSL 설치 metadata: carla0.9.16/numpy2.2.6/scipy1.15.3. 수집 initial.json의client/server0.9.16과 대응. Client/RPC 없이 확인했다.
[공식 0.9.16 Radar.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Radar.cpp): L29–30 complex collision query, L134–147 sensor origin→FOV endpoint single line trace, L154–173 sensor axes 기준 azimuth/elevation 및 OutHit.Distance(m) 기록. depth는 전방X가 아닌 방사거리다. 실제 측정은 해당 collision channel의 trace hit이지 RGB mesh의 특정 후면점이라는 보장은 없다. 소스 분석만으로 hit actor label을 데이터에 추가하지 않았다.

기존 polar_to_local(depth*cos(e)*cos(a), depth*cos(e)*sin(a), depth*sin(e)), radar_to_camera의 mount 회전/이동, world_point의 CARLA y-right→project y-left 변환 재사용. 센서origin도 해당mount와sensor ego로 계산. 실제ego pitch/roll/동적sensor6DoF가 저장되지 않은 yaw-only 근사다. rawZ는보존하지만 fitting은XY평면. 서로다른 높이의 범퍼/바퀴/경사mesh를 exact 평면이라고 주장하지 않는다.

## 고정한 한 모델

공통 heading θ, rear plane u·p=a, 센서쪽 side plane v·p=b의 두 직교 선분(L자). 후면은 sensor u<a일 때만, 측면은 sensor가 그 면 바깥쪽에 있을 때만 허용한다. 반대쪽 면을 잔차감소용으로 고르지 않는다. 최대폭2.2/길이5.5는 선분을 제한하는 domain이며 측정치 아님. 전체길이4–5.5 가정 중 길이는 관측하지 못하고 최대범위만 사용; 앞면 부재 때문에 최소길이/전체차체 적합성을 증명하지 않는다.

bounded SciPy least_squares/soft_l1, f_scale=.15m(기존 미보정 평면오차를 진단잔차척도로 재사용). route tangent 평균±10° bound, angle −8/0/+8°에서 forward10/50percentile 두 seed, 최대6시도. **각 angle의 두 번째 depth seed는 첫해 heading을 warm-start**한다(독립6전역탐색아님). 시도당max_nfev120, 최대300점. nfev상한은 SciPy 함수평가카운터이며 내부 finite-difference 비용/벽시계 보장은 아니다. surface 둘 중 가까운 거리의 robust loss, inlier≤.15, 기존 총support≥6. 면별 ≥6 신설하지 않음. 면별2점 이상/평면내span≥.30(2×오차척도)일 때 방향지지로 분류; 보정된 observability/신뢰도 아님.

각 point ray와 가시면의 첫 교차를 확인, 모델 면 뒤로 .15m 넘게 숨겨지는 점을 지지로 쓰지 않음. 평면ray근사다. 미채택점과residual/ray mismatch/원ID는 UNEXPLAINED_RETAINED. route외/branch/endpoint는 별도 원ID 이유. 채택집합보다 .15m 이상가까운 미설명점이 있으면 그 모델 gap을 보류. 먼큰점군이 작은가까운점을 지우지 않는다. 최적화 성공+support+면span+가시성+조건부route rear 교차가 필요. local 해들 gap폭>.30은 AMBIGUOUS; 그 이하는 임시대표일 뿐 전역 유일해/구간아님. 종료실패시 해당해를 관측성공으로 쓰지 않으며 나머지local해가있어도 미완료해는 보존.

## rear-center의 추가 가정과 의미

rear plane은 측정에서 맞췄으나 rear center는 **그 평면과 명목route 중심선의 교차**로 산출한다. 후면중심이 실제route에 정확히 놓였다고 측정한 것이 아니다. 기존 ‘차체중심 이탈≤.25m’와 곡선에서 동일한 가정이 아니며 offset/heading/길이 상관의 오차전파는 아직 하지 않았다. 결과 reason=ROUTE_CENTER_ASSUMPTION_NOT_VERIFIED. 폭은 side가식별되면 이 nominal center에서 side까지×2의조건부값,0..2.2밖이면 conflict; 실측폭이라고 부르지 않음.

rear gap = 이 모델rear-center를 원Route의동일arc progress로 투영한 값 − sensor ego front progress. 반사표면 위치/경로범퍼간격/두차체 최단거리는 다르다. 측면만있으면 rear gap=None. 속도0 대체없음. 모든후보 대안·최적화jacobian rank/singular values·종료상태·면별IDs·잔차를저장. 공통face fit은동일actor반사증명아님.

## 실제 결과

TABLE

각 source에서 복수bbox의같은값은 같은point 집합의재사용이며 동일물체 확정이나독립시험추가가 아니다. source결과는모든후보관측목록으로 반환했고 live target selector를만들지않았다. 20영상중8영상에서수치,12영상미출력(반대방향10 + entry6927/difficult8810). 10장면중8출력/2미출력,5독립정지배치이며개발자료다.

188후보:12임시수치/176NO_ESTIMATE(171원support/corridor뒤<6 + 5모델실패). 17후보가fitting단계에진입,그중5미출력=29.4%; bbox중복제거후12point집합중4미출력. 72local시도중6 nfev종료미완료. 실패시도상태:지원면미식별10,폭/route충돌4,후면support<6 12,가까운미설명2,미완료6,관측조건통과38. 이를72독립성능시험으로합산하지않음.

출력8장면의bias=MAE **+.0474965m**, maxabs/max과대 **+.0712842m**, 최소오차+.0192506m,과소출력0. **2미출력은오차통계에서값없이명시**. 새/기존 둘다수치가있는6장면에서 MAE2.438946→.048240m. 범위/방법이다른자료전체에일반화하지않음. 모두조금과대인사실을숨기거나안전측으로포장하지않음. 기존참조는stored yaw/position+bbox rear center이며mesh/pitch/roll정확6DoF아님; cm오차가그대로센서절대정확도라는뜻아님.

### 핵심 실패·근거

- straight6037: raw45→35, rear34/side1(측면span미달로REAR_ONLY),7.344204 vs7.300002(+.044201). 기존3.896052/−3.403951오류는보존. local range7.344204–7.391083은찾은해범위일뿐.
- middle7855: raw66→49, rear28/side21,7.437947 vs7.382165(+.055782). 실제후측면L분포의근거. local 해범위7.437947–7.592853. 제외점17개와 이유/원ID유지.
- entry6927 c0: rear처럼맞는2해가 pointIDs30,102,130,133의더가까운미설명점때문에gap보류. 다른4해는SIDE_ONLY. 임의끝을rear로삼지않음.
- difficult8790 c0: rear3/side23으로20.019236(+.019251), rear면6점조건을신설하지않았다. 다만3점/폭가정의약한근거라는한계. 부분후보8/41은surface support1–5로미출력. 영상모델의임시값을답으로끌어오지않음.
- difficult8810 c0/11: rear를두면모델에맞춘해는width-route가정충돌,다른해는측면뿐. 단일archive20.202730을이번결과로재사용하지않음. 여기서‘센서정보만부족’이라고단정하지않고nominal center/box approximation의실패가능성도남김.
- 작은가까운합성점군+먼rear선20점 검사에서가까운점삭제하지않고gap보류. 실제자료에서는출력된후보의큰false-near/먼배경gap은GT사후비교에서안보였지만무출력후보가실제장애물이아님을증명하지않음. 대상identity확정0.

## 비용·검사·제약

raw polar→world→candidate fitting→출력조립 합 **.765346s/20영상**. fitting대상unique후보 .029606/.048658/.137221s(min/median/max), source .000033/.019627/.137657s. JSON저장core+확장합.551946s, 파생point plot2개.068148s. 원파일parsing/GT별도평가/요약은계산시간밖이며 PNG/JSON도분리. 6local시도·동일pointcache조건의오프라인시간이지카메라/detector포함인지전체latency/freshness보장아님.

WSL 신규13검사PASS(exit0,.850s):독립직선rear/L,측면rear미식별,작은근접점보존,퇴화/source/GT거부,원polar·y부호·wrongframe/sensor,branch,optimizer중단/jacobian진단,실제JSON,front90/Radar30/1500기본불변. tests-final.log. 기존전체suite/모델/posegrid/mask재평가0.

서버/actual/추론/센서변경/tracking/live/설치/commit/push/Notion0. 기존생산selector/Behavior/Controller수정0. 原결과/성공설정/unrelated보존, staged0. 이전split-static-02 정상exit0미충족도유지.

## 산출물·후속

코드 m3_urban_surface.py, replay_m3_urban_surface.py, summarize_m3_urban_surface.py, render_m3_urban_surface.py, tests/test_m3_urban_surface.py. results/m3/urban-surface-core-20261001/{plan,observations,gate,evaluation,cost}.json, full디렉터리동명+summary/source-summary/TABLE.md/tests-final.log/environment.json. 原BGRA/Radar는split-static-02에유지. 파생straight6037-surface.png/middle7855-surface.png는sensor 점과fitted선뿐/GTplot아님. middle도식직접확인,수동수정입력0.

후속판단: 제한된A이며live 준비아님. 다음필요정보하나는 **시간연속 관측에서 같은 rear/side가 유지되는지**이다. 이것으로 entry6927의근접잔여점이같은차체인지/별도대상인지,측면만남을때기존rear관측을이어갈근거가있는지평가해야한다. 현재정지두시각은tracking검증아님. 이번에tracking/속도/수집을구현·실행하지않았다. nominal rear-center 가정의오차도향후그자료로검증해야한다. 다음actual/기능자동시작없음.

운영메모:Windows 요약표쓰기/출력에서cp949 UnicodeEncodeError2회; UTF-8파일저장/ASCII상태출력으로해결. fitting은재실행하지않았고기존JSON의내용일치를확인해재사용했다. 마지막요약exit0. source검증guard와설명comment는replay후추가되었으나fitting수식/계수는불변. 저장source의derived와sensor ID일치를별도확인,최종13검사PASS. receipt는최종소스해시이며replay당시전체파일동일성인증이아님.
'''.replace('TABLE',table)
Path('docs/M3_URBAN_SURFACE_2026-10-01.md').write_text(body,encoding='utf-8')
head='''# 최신 결과 — 2026-10-01 원 Radar 가시표면 prototype: 제한된 A

저장32자세 lookup 없이 raw polar→기존sensor좌표변환→visible rear/side bounded soft_l1 fitting→조건부rear gap 구현. 대표straight6037/front+middle7855/left 전체후보에서성립하여나머지18영상한번확장.20영상/10장면/5배치/188후보,actual/추론/설치/센서변경/tracking/live/commit/push/Notion0. 공식유효구간0·확정선택0/control_valid=False유지. velocity=None.

TABLE

8/10장면 임시수치,2미출력(entry6927/difficult8810).12후보수치/176없음(171지원<6+5모델미식별).8장면bias/MAE+.0474965m,max과대/abs+.0712842m,min+.0192506,과소0.未출력2개는이통계제외를명시.기존/새둘다수치인6장면MAE2.438946→.048240m.중복bbox독립증거아님/GT-best선택0.기존archive/FAIL/공식0결과는보존.

핵심가정:rear plane은원점에서보이는면을측정하되rear-center는그면과명목route중심선교차. 이는rear센터실측/기존차체중심±.25와동등하지않음;곡선offset오차미전파.폭2.2/길이5.5는최대선분domain이지측정치아님.면별2점+span.30m의진단식별/총support6,미보정.15m잔차,headingroute±10°.3angle×2depthseed(두번째heading warm-start),max_nfev120/시도,300점상한.72고유local시도중6미완료,전역성없음.가시성은flattened ray first intersection,actual3Dmesh/pitch/roll미확인.같은면fit이같은actor임을증명하지않음.

실패:entry6927 rear해는가까운미설명IDs30/102/130/133때문에보류,나머지는side만. difficult8810 rear해는side-route폭가정충돌,나머지는side만. difficult8790c8/41은surface지원1–5로미출력,전체c0만rear3/side23조건부값.잘못된near값을‘보수적안전’이라부르지않음.原候補/제외ID/잔차/경쟁해/jacobian모두저장.

비용raw→관측 .765346s/20영상;fit후보 min/median/max .029606/.048658/.137221s,JSON합.551946s/PNG2개.068148s별도.파일parsing/evaluator제외.실시간freshness보장아님.신규WSL13검사PASS(.850s,exit0);front90/Radar30/1500·생산기본불변. staged0,원본/unrelated유지.요약cp9492오류는UTF-8수정으로해결/수식fitting재실행0. CARLA설치metadata0.9.16와공식Radar.cpp확인;Client/RPC0.

자료: docs/M3_URBAN_SURFACE_2026-10-01.md, src/autonomy/m3_urban_surface.py, scripts/replay_m3_urban_surface.py. results/m3/urban-surface-core-20261001 및 urban-surface-full-20261001/{observations,evaluation,summary,source-summary}.json/TABLE.md/tests-final.log. 原split-static-02센서자료그대로. middle7855-surface.png·straight6037-surface.png는GT없는파생도식,앞의것직접확인.

다음필요정보하나:시간연속의같은rear/side 대응.근접잔여점의대상관계와side만보일때rear유지근거를검증할수있어야함.현재정지자료결과로tracking/live FOLLOW를승인하지않음.이번작업은완료했고후속수집/구현은시작하지않고대기.과거server exit0미충족/두신호binding세션제한도그대로.

---

'''.replace('TABLE',table)
f=Path('CHATGPT_HANDOFF.md');f.write_text(head+f.read_text(encoding='utf-8'),encoding='utf-8')
for name in ('STATUS.md','NEXT_ACTIONS.md'):
 f=Path(name);prefix='## 2026-10-01 — 원 Radar 표면 측정 제한된 A\n\n새raw→surface fitting:10장면중8조건부gap,2미출력;MAE .047497m/max .071284m(출력8개). rear-center route가정·평면/mesh·identity미검증으로 control_valid=False/공식valid0·선택0 유지. WSL신규13PASS. 다음정보는시간연속rear/side대응;자동후속실행없음. docs/M3_URBAN_SURFACE_2026-10-01.md. actual/추론/commit/push0.\n\n';f.write_text(prefix+f.read_text(encoding='utf-8'),encoding='utf-8')
for name in ('docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md'):
 with Path(name).open('a',encoding='utf-8') as f:f.write('\n\n## 2026-10-01 — raw Radar 가시후면/측면 fitting\n\n저장archive재선택아닌 bounded6시도 soft_l1 표면모델,반대면금지/ray가시성/근접잔여점보존.대표2source성립후고정20영상평가:8/10장면임시rear-gap,출력8개MAE .047497m,max .071284m.2미출력·6local시도중단보존.13신규검사PASS.공식valid0/선택0·control_valid=False.명목route rear-center가정/실제3Dmesh미확인.제한된A,다음정보는시간연속rear/side대응,이번추가실행없음. raw/기존archive/unrelated보존,actual/모델/commit/push0.세부 M3_URBAN_SURFACE_2026-10-01.md.\n')
files=['src/autonomy/m3_urban_surface.py','scripts/replay_m3_urban_surface.py','scripts/summarize_m3_urban_surface.py','scripts/render_m3_urban_surface.py','tests/test_m3_urban_surface.py']
(p/'final-source-receipt.json').write_text(json.dumps({f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in files},indent=2),encoding='utf-8')
print('report/handoff updated')

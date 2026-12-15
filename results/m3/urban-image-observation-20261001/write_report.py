import json,statistics,hashlib
from pathlib import Path
p=Path('results/m3/urban-image-observation-20261001');r=json.loads((p/'source-evaluation.json').read_text());e=json.loads((p/'evaluation.json').read_text());s=json.loads((p/'summary.json').read_text())
rows=['|배치/source/방향|자동 대표 후보|영상OFF → ON 임시gap(m)|GT rear-gap 참조(m)|ON 오차(m)|경쟁/미결정|','|---|---|---|---|---|---|']
for x in r:
 if x['image_on']['status']=='NO_ESTIMATE':continue
 a,b=x['image_off'],x['image_on'];f=lambda v:'미결정' if v is None else f'{v:.6f}'
 comp='; '.join(f"{c['id']}={c['gap_m']:.3f}/Δscore{c['delta']:.4f}" for c in b['competitors'])
 rows.append(f"|{x['setup']}/{x['frame']}/{x['direction']}|{b['hypothesis_id']}|{f(a.get('gap_m'))} → {f(b.get('gap_m'))}|{f(x['evaluation_only']['reference_m'])}|{f(x['evaluation_only']['error_m'])}|{comp}|")
table='\n'.join(rows)
body='''# 도시주행 영상 결합 임시 관측 — 2026-10-01

**결론 B: 가설 순위에는 도움이 되지만 간격 추정은 여전히 불충분.** 품질표에 머물지 않고 저장 자세 평가·후보별/영상별 임시 관측·오차 평가까지 구현했다. 공식 유효구간0·sensor-only 확정선택0 유지. 모든 출력 control_valid=False. velocity=None/UNOBSERVABLE, REAR_NOT_IDENTIFIED. 기존 point 외곽/수치범위·원본은 변경하지 않았다.

## 입력·계산 범위

정상20영상 / 10동일-frame 장면 / 5배치 / 적격188bbox. startup10영상 제외. 대표4장 먼저, 같은 규칙으로 나머지16장 1회. 개발자료이지 독립 holdout 아님. GT-best 사전선택 없음. 저장 detector·Radar point ID·sensor identity/frame/time·sensor ego pose·기존 자동mask만 재사용. 원본 RGB나 detector를 새로 생성하지 않았다.

중요한 archive 한계: 과거 실행가능35,740 자세의 모든 파라미터는 저장되지 않았고 점군별 최소/최대 gap witness만 남았다. 이를 모두 모아 후보 내부 중복 제거 후 17후보의32자세를 평가했다(후보 간 같은 기하 중복 존재). 미평가 **저장** 자세0, 후보당128상한 미도달. 미저장 feasible 자세·연속 영역·다른 support 부분집합은 미해결이다. 두 극단 중 점수가 좋다는 것이 최적 자세 발견이 아니다. difficult8810의 단일 저장 자세도 미해결이며 폭0 정확거리로 해석하지 않는다.

물리길이4–5.5m,폭≤2.2m,중심이탈≤.25m,heading±10°,점/pose평면오차.15m(미보정) 그대로. 같은 상자에 점이 들어감은 실제 같은 actor 반사임을 입증하지 않는다. 폭은 witness가 허용하는 최소와2.2, 높이1.2/2.2, 도로면−.15/+.15의 기존8조합. yaw-only camera/pose, 실제 mesh·pitch/roll·가림 미확인. 높이·폭 연속 전부를 검사하지 않았다.

## 고정 규칙과 품질의 실제 사용

기존 watershed/ROI/donor와 기본mask를 유지하고 seed만 (±2,0),(0,±2) 네 번 변경. 기본mask는 기존 PNG 재사용. donor별 cache로 중복추출/증거합산하지 않음. 136 donor×추가4=544추출. 빈mask/붕괴/누출의심, 영역비율, ROI근접테두리 접촉, 원영상/ROI잘림, seed IoU를 기록한다. image weight = min(seed IoU) × (1−최대 ROI접촉비) × 잘림시.5; 어느 seed가 빈/붕괴/누출이면0. 이는 임의의 분석용 영향도이며 확률/오차율이 아니다. 43/136은 image 평가보류. 저장자세가 있는17후보에서는 min IoU .994746, 순위대표변화0/17. 안정성은 정확성이 아니다.

Radar score = 평균 rectangle 바깥잔차/.15. 영상 loss = (mask 미포함비 + 각 관측행 좌/우 바깥경계 차이의 중앙값/ donor폭)/2. 경계차이는1로제한. 지붕/내부 빈공간/가려져 mask에 없는 픽셀을 벌점주지 않는다. 큰 box는 containment만 좋아져도 관측 좌우경계 정합에서 불리해진다. mesh와 box가 다르므로 이 벌점은 soft diagnostic이며 hard rejection 아님. 부분가림/잘못된 mask 경계도 오차를 만든다.

각 자세의 최종점수 = Radar score + image weight × 5seed·8 nuisance 조합 평균 loss. 최선 nuisance만 고르지 않고 범위도 보존. GT를 읽기 전에 정한 무차원 .05 동률범위 유지. 같은 score 규칙에서 영상항만0으로 한 OFF와 비교. 동률 서로다른 gap은 AMBIGUOUS, 한 archive값은 TEMPORARY_ARCHIVE_ESTIMATE. 후보 간 donor vote/support 합산0, 같은 gap이어도 대상 identity 확정 아님. 저장 witness 없는 가까운 후보도 unresolved_candidates_without_witness에 남는다. source 관측은 archive 설명용 대표이며 live nearest-selector 교체가 아니다.

## 실제 임시 출력

후보 단위 OFF: 출력15/미결정2/없음171 → ON: 출력14/미결정3/없음171. 영상 단위 OFF9/1/10 → ON7/3/10. 10장면 중7장면에서 한 방향 임시 수치,3장면은 미결정; 반대방향10영상은 저장 witness 없음. 이를 독립20장면으로 합산하지 않는다. 대상 확정은0.

TABLE

나머지 반대방향10개는 NO_ESTIMATE. 각 경쟁 gap/점수/원 bbox/point IDs는 observations.json과 source-observations.json에 보존했다. source-observations.json 저장 후 source-evaluation.json으로 GT평가를 분리했다. 평가참조는 실제 저장 yaw/position 기반 rear-center 경로 progress − ego front progress다. 명목gap/최단차체거리와 다르며 pitch/roll/mesh 오차는 미평가다.

## 도움과 실패

- difficult8790 c8: 15.414944와20.277861m 점수 .890764/.255637, margin .635127. c41: .809178/.274720, margin .534458. c41은 영상OFF의15.414944(오차−4.585041)에서20.277861(+.277875)로 개선. c8은 미결정에서 임시수치로 전환. 같은 donor이므로 독립 증거2개 아님.
- difficult8790 전체source는 c0의18.688554/20.241891 점수 .179240/.178223 차이 .001016으로 **여전히 AMBIGUOUS**. 부분bbox 성공을 전체대상 확정으로 승격하지 않았다.
- entry6927은9.559763/11.700679 점수차 .022877; entry6947은9.128904/11.700679 차이 .043001. 영상으로 수치출력에서 미결정으로 바뀌었다. 출력가능수의 악화이며, 틀린 확신을 줄이는 효과일 수도 있지만 GT로 정책을 바꾸지 않았다.
- middle7855는4.847536(오차−2.534630)을 선택; 경쟁7.612204보다 score .055878 낮음. seed 안정성에도 부정확하다. 직선6037/진출9724도 약−3.40395m. 잔차가 작은 포함상자와 정확한 rear를 같은 것으로 볼 수 없음을 보여준다.
- 같은 후보에서 양쪽 수치가 있는13개(중복bbox 포함): MAE2.274871→1.943551m. 서로다른 출력집합의 MAE2.243910(15개)→1.824574(14개)는 retention 차이가 있어 직접 성능개선율로 사용하지 않는다. 최대 절대오차4.585041→3.403951m. ON최대 과대추정+.277875m(c8/c41); 이것이 일반 상한은 아님. 기록된 matched 수치에서 증가한 절대오차 사례는 없지만 미결정2개 증가, 큰 과소추정과 미저장 대안은 남음.
- nuisance 범위가 겹치는 사례가 많다. middle7855 영상loss .220220–.327728 대 .125813–.233405; 평균통합 결과를 확실성으로 해석하지 않는다. c8의近/遠 .710924–.770130 대 .067385–.209832는 이 끝값들에서는 구별된다.

사람은 이번에 middle7855 자동대표 overlay를 직접 확인했다. 투영 상자가 차량보다 오른쪽·도로 아래까지 확장되는 것을 볼 수 있지만 이것으로 자동점수나 선택을 수정하지 않았다. 이전 대표4 원본 시각평가와 자동mask는 별개다. 전체20개에 수동정답mask/후면점을 만들지 않았다.

## 비용·검사·구현

추가seed계산+기본mask읽기6.379043s, 저장자세 투영/점수/후보조립1.685433s, PNG/overlay/영상별JSON12.663583s(20영상합). source 관측조립.000339s 별도. 최종 aggregate JSON·사후평가/요약 I/O는 이 저장시간에 포함되지 않음. 기본mask 추출은 이전 작업 비용으로 이번 수치 제외, 기존 pose 생성 .103–1.283s/unique 후보도 별도 의존비용. 이 수치가 원RGB부터 실시간 관측 latency가 아니다. 새60회 benchmark 없음.

변경: m3_image_region.extract의 선택적 seed_offset(default0 동일), 신규 m3_image_observation, replay_m3_image_observation, summarize_m3_image_observation, test_m3_image_observation. 기존 live/Behavior/Controller·support6·confidence·freshness 불변.
WSL 기존환경: 신규7+기존region6=13 PASS, donor/민감도2추가 후 신규9 PASS. 고유검사15개이며 반복합산22개라 하지 않는다. 최종9개 tests.log 저장. 빈mask·동률·큰box편향·미탐색단일pose·중복donor투표방지·가까운후보보존·GT없는JSON/exclusive writer·seed불안정 영향도 검증. 실제20영상 JSON writer 완료. 기본seed 관련 기존6검사 PASS. 서버/모델/새설치0.

## 자료와 다음 결정

결과: results/m3/urban-image-observation-20261001/{plan,observations,source-observations,evaluation,source-evaluation,summary}.json, TABLE.md, tests.log. 원본: 기존 urban-image-probe(-full)-20261001/*-original.png / split-static-02의BGRA. 이번 *-seed0..4.png는 자동mask; *-representative.png는 진단투영이지 실제silhouette/정답이 아니다.

B: 영상은 극단 오설명 일부를 구분하지만 stable mask+box포함잔차만으로 rear 추정 충분하지 않음. **다음 필요한 정보 하나는 영상에서 차량 후면/방향을 대응시키는 관측**이다. 현재 윤곽만으로 뒤가 어디인지 알 수 없고 포함box가 빈공간으로 움직일 여지가 남는다. 같은 정지사진 threshold/point-grid 반복조정은 제안하지 않는다. 해당 후속 구현·수집은 이번에 하지 않음.

공식 유효구간0/확정선택0, 160°후보미검증, 기존 PASS/FAIL 모두 유지. 두 신호static binding은 확보자료이며 actor33/44는 해당session전용, live binding/신호인지PASS 아님. split-static-02 exit0미충족 유지. actual/모델추론/센서변경/live/commit/push/Notion0, staged0. 원본·unrelated 보존.
'''.replace('TABLE',table)
Path('docs/M3_URBAN_IMAGE_OBSERVATION_2026-10-01.md').write_text(body,encoding='utf-8')
handoff='''# 최신 결과 — 2026-10-01 영상 결합 임시 관측 / 결론 B

저장20영상/10장면/5배치,전체188후보에서 자동 watershed 기본mask+고정seed4변화와 Radar 공통자세 archive를 결합했다. CARLA/모델추론/설치/센서변경/live/commit/push/Notion0. 공식 유효구간0·확정선택0 유지, 모든 임시출력 control_valid=False/velocity None/REAR_NOT_IDENTIFIED.

32개 저장자세(17후보) 전부 평가했지만 과거 feasible35,740개 전체는 저장되지 않았다. 미저장 자세/연속영역/부분집합 미해결. 새로운 격자생성0. source identity/point IDs 유지, GT는 출력저장 후 evaluator만.

후보ON 출력14/미결정3/없음171; 영상ON7/3/10. 같은장면 반대방향은합산하지 않는다. sensor-only 대상 확정0. 아래는 실제 자동 archive대표이며 제어선택이 아니다.

TABLE

핵심: difficult8790 c41 gap15.414944→20.277861, error−4.585041→+.277875; c8도같은遠pose 지지(score margin .635127). donor0 공유라 독립증거아님. 전체source는 c0 18.688554/20.241891 점수차.001016로 미결정. entry6927/6947도 영상ON 미결정, middle7855는−2.534630m, straight6037/exit9724는 약−3.40395m 오류가남음. 동일 양쪽출력13후보 MAE2.274871→1.943551m(중복bbox포함,독립scene통계아님); ON최대abs3.403951m/과대+.277875m.

mask136donor 중43영향보류,17witness후보 seed minIoU.994746, 대표순위변화0. 안정mask가 정확gap은 아님. 규칙: residual/.15 + quality×mean(미포함비+좌우관측경계차이)/2, 8높이/폭/지면 끝값과5seed 평균, tie.05 사전고정/GT조정0. nuisance 범위겹침·mesh/가림·미보정.15오차 유지. 큰상자빈공간은벌점없음, 좌우정합soft penalty만. 가까운 별도후보는보존/identity확정안함.

비용합: mask읽기+추가민감도6.379s / 투영점수1.685s / PNG·영상별JSON12.664s; source조립.000339s. 기존mask추출·pose생성(.103–1.283s/후보)·최종aggregate저장비용별도. end-to-end/live보장아님. 관련고유15검사PASS(최종신규9 tests.log), staged0. 정상종료 receipt 재시험0; split-static-02 exit0미충족그대로.

신규파일: src/autonomy/m3_image_observation.py, scripts/replay_m3_image_observation.py, scripts/summarize_m3_image_observation.py, tests/test_m3_image_observation.py. 기존 extract에 default0 seed_offset만추가. 상세 docs/M3_URBAN_IMAGE_OBSERVATION_2026-10-01.md. 실제표/출력 results/m3/urban-image-observation-20261001/; 대표 mask difficult-8790-left-d0-seed0.png, 대표실패 overlay middle-7855-left-c0-representative.png(직접시각확인,선택에는사용안함). 원RGB는 기존 urban-image-probe(-full)-20261001 및 split-static-02 원본 유지.

**다음 결정: 차량 후면/방향의 영상 대응 정보 하나가 필요.** 정지사진 mask threshold/point-only격자 반복으로 돌아가지 않는다. 이번에 그기능구현/추가actual하지 않았고 대기한다. 기존 성공범위, 두신호static actor33/44의세션한정성, 과거FAIL 보존.

---

'''.replace('TABLE',table)
pth=Path('CHATGPT_HANDOFF.md');pth.write_text(handoff+pth.read_text(encoding='utf-8'),encoding='utf-8')
for file in ('STATUS.md','NEXT_ACTIONS.md'):
 pth=Path(file);prefix='## 2026-10-01 — 영상 결합 임시 관측: B\n\n실제20영상/188후보 replay 완료. 후보 임시14/미결정3/없음171, source7/3/10. 공식valid0/대상확정0, control_valid=False. 일부극단 개선, 최대abs3.403951m로 gap불충분. 다음 필요한 정보는 차량 후면/방향 영상대응 하나; 추가작업 승인대기. actual/추론/commit/push0. 상세 docs/M3_URBAN_IMAGE_OBSERVATION_2026-10-01.md.\n\n'
 pth.write_text(prefix+pth.read_text(encoding='utf-8'),encoding='utf-8')
for file in ('docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md'):
 with Path(file).open('a',encoding='utf-8') as f:f.write('\n\n## 2026-10-01 — 저장 영상+Radar 임시 gap 초안\n\n고정watershed seed4민감도,관측좌우경계+포함률+Radar잔차 점수를구현. GT조정0, 저장32자세만평가/전체feasible미저장한계보존.20영상188후보 평가와JSON출력, 관련고유15검사PASS. B: 일부순위개선이나최대abs3.403951m. 공식valid/확정0 유지. 다음정보는 후면/방향 영상대응, 격자/threshold반복하지않음. 상세 M3_URBAN_IMAGE_OBSERVATION_2026-10-01.md. actual/추론/live/commit/push0.\n')
files=['src/autonomy/m3_image_region.py','src/autonomy/m3_image_observation.py','scripts/replay_m3_image_observation.py','scripts/summarize_m3_image_observation.py','tests/test_m3_image_observation.py']
(p/'final-source-receipt.json').write_text(json.dumps({f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in files},indent=2))
print('report/handoff/state written')

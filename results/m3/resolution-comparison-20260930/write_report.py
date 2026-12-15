import json,hashlib,subprocess
from pathlib import Path
C=Path(__file__).parent;read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));s=read(C/'summary.json');p=read(C/'plan.json');results={r:read(C/f'{r}-complete/result.json') for r in (384,512)}
head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
files=list(C.glob('*.py'))+[C/'plan.json',Path('results/m3/prepare_resolution_comparison.py'),Path('config/m1_route.json'),Path('config/m3_combined_road15_route.json')]+list(Path('src/autonomy').glob('*.py'))+list(Path('src/autonomy/adapters').glob('*.py'))
manifest={'head':head,'weights_sha256':p['weight_sha256'],'files':{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files},'data':'plan.json contains original RGB/bundle hashes and exact embedded Radar/pose/config/route context','historical_route_match':s['route_hashes']}
(C/'provenance.json').write_text(json.dumps(manifest,indent=2),encoding='utf8')
lines=['# RF-DETR Nano 384 → 512 offline comparison — A: 후속 actual 후보','',
'2026-09-30. CARLA server/Client/RPC/actual **0회**. 실제 저장 영상 모델 추론 **198회**. live 기본384 및 confidence/support6/P10/median/route/안전 정책 수정0. commit/push/Notion0. 원본 historical FAIL/PASS 유지; RED actual PASS 아님.','',
'## 실행 방식과 provenance',
f'- main `{head}` + 기존 미커밋 소스. 이 작업의 production/config/test 변경0. 분석 코드·테스트·산출물은 `results/m3/resolution-comparison-20260930/`에 별도 보존.',
f'- WSL Ubuntu-22.04 `/home/taeho/.venvs/m3-perception-rfdetr/bin/python`, RF-DETR1.10.1, torch2.10.0+cu128, RTX4060Ti. Nano 동일 weights SHA256 `{p["weight_sha256"]}`. 두 프로세스에서 각각 hash 확인. batch1/FP32/eager; 모델 순차 실행; 새 설치/다운로드/학습 없음. 네트워크 socket.connect 금지 audithook.',
'- 같은 RFDETRNano(resolution=384) 구성에서 공식 predict(shape=(384,384)) 또는 (512,512)만 변경. 원본1280×720 BGRA→기존RGB 변환→공식 전처리; 384 결과를 512로 키우지 않음. forward 직전 모든91회/해상도에 [1,3,384,384] 또는 [1,3,512,512], FP32 assertion 통과. postprocess target_sizes는 [720,1280]; 출력 bbox 재스케일 없음.',
'- 설치 detr.py predict: shape 정의2359–2362, shape 검사2446, 원size기록2561–2562, resize2605–2608, postprocess target2665. `installed-predict.txt` 참조. dinov2_with_windowed_attn.py356–414의 공식 위치인코딩 bicubic 보간(FP32/align_corners=False) 및455 호출 재사용. weights.py622–624의 공식 checkpoint load와 보간 사용; 사용자 측 state-dict 제거/구조 수정/재초기화 없음. 같은 기본384 model construction이며 입력shape만 차이. 일반 초기backbone 안내를 새 weights 교체로 해석하지 않음.',
'- source/config/data/weights 대응은 provenance.json 및 사전 고정 plan.json. FOLLOW/B4G config/m1_route.json hash는 두 과거 plan과 일치. GREEN은 combined road15 route, core는 원 bundle에 저장된 실제 perception route 그대로. GT는 replay 입력에 넣지 않음.',
'', '## 고정 자료와 검증 범위',
'- 모델 실행 전20장 고정: core11690/11692/11694/11696; GREEN12236/12291/12298/12305; FOLLOW5811/5817/5823/5829; B4G7163/7169/7175/7181; empty15795/15850/15857/15864. 추가그룹은 가용 원본의 first/1⁄3/2⁄3/last 사전선정.',
'- 핵심4는 failure 개발자료이고 독립 holdout 아님. 16장 Radar/pose/route 완비 → 실제 기존 association/selector replay. empty4는 RGB_ONLY → 차량후보/시각검토까지만. 반복추론은 독립 이미지로 합산하지 않음.',
'- false-near7289와7153 전체 원본 BGRA NOT_AVAILABLE. 따라서 해당 이상치에 대한512 detector 회귀는 NOT_VERIFIED. 다른 정상 B4G4장을 대체 성공증거로 쓰지 않음.',
'- 같은 source Camera/Radar frame/time 유지. replay clock=source+0.05s로 geometry/selection을 비교; 이는 새모델 실제 runtime freshness 검증이 아님. 현재 저장 replay의 max_age3.2s 사용은 geometry 분석 호출 설정이며 live inclusive0.25s를 바꾸지 않음.',
'', '## 384 baseline 및 핵심4',
'- 당시 core4 raw class/confidence/bbox와 새384 출력 **모두 exact equal**. 최대 score차0, bbox차0. 실제 동일trace/선택 재현;11696 valid absence 및 support4 탈락 재현. 따라서512 효과를 baseline 비재현과 혼동하지 않음.',
'|source|입력|raw/vehicle/assoc≥.10|실제 선택 class/confidence|support|exists/on_route|gap m|relative m/s|',
'|---|---:|---|---|---:|---|---:|---:|']
for z in s['frames'][:8]:
 label=f"{z['label']} / {z['confidence']:.6f}" if z['label'] else '없음'
 gap=f"{z['gap']:.6f}" if z['gap'] is not None else '—';vel=f"{z['relative_speed']:.6f}" if z['relative_speed'] is not None else '—'
 lines.append(f"|{z['id']}|{z['resolution']}|{z['raw']}/{z['vehicle']}/{z['association']}|{label}|{z['support']}|{z['exists']}/{z['on_route']}|{gap}|{vel}|")
lines += ['',
'- 11696 384: 전체차체 관련 bench.544455, 같은 bbox truck.087856<.10; car30.136312은 상단 부분만 포함하여 support4<6, 다른 적격차량3개는 support0. 최종없음. 새512: 전체차체 car0.695022 bbox[593.924561,378.833496,685.060730,455.787384], support30 → 기존 nearest P10 selector가 실제 index0 선택. truck25.139515도 전체차체이며 threshold통과. bbox 선택에 GT/수동선택 없음. 차체 bench혼동 감소를 시각확인했지만 전체scene bench출력이 모두 제거됐다는 뜻 아님.',
'- 512 frame11692는 가장 높은 confidence car가 아니라 기존 nearest-gap 규칙에 의해 truck.249408 선택. 기존 알고리즘 그대로임을 유지. 각후보의 bbox/원class/지원점/탈락조건은 각 frame.json 및 trace, 전체요약은 frame-comparison.csv.',
'', '## 부작용 / 가용 evaluator 결과',
'- 기존 core 정상3/3과 외부 정상12/12 관측 유지. 외부12장 gap 변화 최대 약0.004926m. 명확한 새 false-near 선택/관측상실은 이 자료에서 관측되지 않음. 전체class/bbox일관성 보장은 아님.',
'- GT가 있는 FOLLOW+B4G8장: 384→512 gap MAE0.034541→0.034479m, max0.080987→0.085913m; relative-speed MAE0.026036→0.026062m/s. GT IoU≥.5는8/8→8/8, ≥.7은7/8→6/8. minIoU .654542→.577711.',
'- 부정적 변화: FOLLOW5817 IoU .886807→.577711 (512에서 차체하단bbox 선택, support23→20); B4G7169 IoU .825964→.628244 (support12→9). 둘 모두 실제앞차와 겹치며 gap오차 각각.022070/.038836m로 유지. bbox 안정성 개선을 일괄 주장하지 않음.',
'- empty의 confidence≥.10 차량후보수 [1,1,1,1]→[1,0,0,0]. 384의 car는 좌측원경,512첫장 truck.134454 bbox[575.262146,341.795135,616.832520,373.303619]는 시각적으로 원경건물/도로변 영역을 포함하는 오검출. 후보수감소가 모든FP개선은 아님. 이4장은 동일프레임 sensorpose가 없어 selector/false-lead 결과 NOT_EVALUATED. GT라벨없는 나머지후보를 모두FP로 단정하지 않음.',
'- 384/512 각각 정상반복60/60 rawhash와selection이 해당 첫accuracy출력과 exact일치. 정확도는 각source 첫출력만사용; 좋은반복을 골라보고하지않음.',
'', '## 동일조건 시간/메모리',
'- 해상도별 first1 + warm10 + 첫accuracy20 + 정상측정60 =91호출. A=기존전처리+모델+후처리+bbox검증, CUDA synchronize 전후. B=저장Radar/pose association+selector. A60/B48 (empty12반복은B없음). PNG/JSON저장은별도20. 모델을 동시상주시켜 비교하지않음.',
'|구간 (ms mean/P50/P95/max)|384|512|','|---|---|---|']
for key in ('A','B','warmup','file_png_write_ms'):
 vals=[]
 for res in (384,512):
  z=results[res][key];vals.append('/'.join(f"{z[k]:.3f}" for k in ('mean_ms','p50_ms','p95_ms','max_ms')))
 lines.append('|'+key+'|'+'|'.join(vals)+'|')
lines += ['','- CPU model load384/512:2.086836/2.192132s; transfer .198643/.188341s; first inference1249.164/800.035ms。firstはprocess/cache/order影響あり、512が初期化高速という結論にしない。'.replace('。firstはprocess/cache/order影響あり、512が初期化高速という結論にしない。','. 첫호출은 process/cache/순서영향이 있어512초기화가 더빠르다고 판단하지않음.'),
'- GPU peak allocated384/512=168,234,496/186,234,368 bytes; reserved195,035,136/226,492,416 bytes (정상60측정구간). CPU process lifetime maxRSS1,955,209,216/1,963,417,600 bytes (load포함, GPU와분리). OOM없음.',
'- 512 A median은15.718→20.092ms로 증가. A P95는이번표본에서낮지만 측정변동/순서가있으므로512가본질적으로빠르다고주장하지않음. 측정Amax양쪽<100ms는후속검증근거이며, CARLA동시부하/nominal10Hz/observation age≤.25s/실시간보장은미검증. 파일IO 약250ms는추론구간에포함하지않고별도로공개.',
'', '## 분석 실행 오류 / tests / 보존',
'- 첫384 시도: Windows경로구분자 때문에 inference0에서분석기중단. 다음384-run: route의yaw메타데이터를Point에넘긴TypeError, 추론16회후중단. analysis path표준화 및runtime와같이xyz만읽도록수정; 결과별디렉터리그대로보존. 모델/OOM/renderer/actual실패아님. 완료38491+51291+부분16=실제모델198회. 추가추론안함.',
'- 최초test의tuple/list표현비교실패는JSON표현정규화로만수정; 수치/geometry비교를완화하지않음. 최종 핵심경계5개Windows5/5,WSL5/5 PASS(동일5개를고유10개라하지않음). 자료hash/source stamp/원config/all16context/live384검사. production모듈변경없어전체suite재실행안함.',
'- 새분석source는 compare.py/replay_helpers.py/test_boundaries.py/summarize.py/visuals.py/prepare_resolution_comparison.py. provenance.json에hash. 20원영상/core4bundle hash불변; before.json의기존수정·미추적파일모두불변(handoff갱신전확인). 과거결과overwrite없음.',
'', '## 결론과 다음 행동',
'**A — 512 후속 actual 후보로 추천.** 실패source의실제차체선택복구, 정상관측유지, 가용GTgap/속도결과와측정비용이근거. 다만부분bbox/새empty오검출, false-near7289원본부재,소규모개발자료라는제약을명시. production detector/selector 검증이나 RED actual PASS 아님.',
'다음 행동 하나: 사용자 승인 후 동일 RED 시나리오에서 실제모델입력512만변경한 fresh actual1회를검토한다. 현재 live384유지,이턴자동actual없음. support/confidence/안전/시나리오유지. 다음실행에서는same-source원본보존과독립age/새false-near/빈도로오검출통과여부를관측해야함.',
'', 'Evidence: plan.json, provenance.json, summary.json, frame-comparison.csv; 384-complete 및512-complete 각각원source별JSON/overlay. `512-core-11696-detail.png`는원본동일source의표시용crop이며모델입력crop아님. 512-contact.png/384-contact.png 및empty-detail로시각확인. 원본raw는기존results에그대로.',
'']
text='\n'.join(lines)
(C/'REPORT.md').write_text(text,encoding='utf8')
h=Path('CHATGPT_HANDOFF.md');old=h.read_text(encoding='utf-8-sig');h.write_text(text+'\n---\n\n이하 이전 작업 기록(당시 관측/판정 보존):\n\n'+old,encoding='utf8')
print('REPORT and handoff updated')

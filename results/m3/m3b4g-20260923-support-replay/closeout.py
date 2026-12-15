import json,hashlib,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];out=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
r=read(out/'final-comparison/comparison.json')
doc='''# M3-B4G — minimum Radar support-only offline replay

**Temporary Shadow minimum Radar support = 6 (offline recommendation).**

既存B4G actual FAILは原本のまま保存する。
원본 actual FAIL은 변경하지 않는다. 이번은저장79frame calibration이며corrected actual NOT_RUN,production selector/estimators NOT_VERIFIED다. Duplicate suppression 및point-level lane relevance는insufficient로유지하며runtime에연결하지않는다.

## 한 가지 변경과 데이터

Baseline은기존VEHICLE/confidence≥0.10/same-frameRadar/positiveP10/Route relevance→nearest gap이다. 후보별원래bbox에속한Radar점수≥2/3/4/5/6조건만앞에추가했다. 개별point를재필터하지않고ambiguous point도해당bboxsupport로세었다. P10/eligible radial median,기존tie-break/좌표계/시간정책은그대로다. GT는분포/평가에만사용하고gate함수는candidate/points/integer threshold만받는다.

원run `m3b4g-20260923-sensor-only-lead-01`의same-frame79개만사용;baseline전체selection79/79원본과serialization-aware exact일치. Confidence0.10이후전체1,475candidate의support/confidence/P10/selected여부를candidate-census.json에보존했다. NoRadar후보의support0/P10null도누락하지않았다.

## Support 분포

분위수는선형보간이므로소수일수있다. GT-best는frame마다최대GTIoU bbox하나(동률confidence/index). GTIoU≥0.5와<0.3은평가용cohort이며gate/새정확도합격기준이아니다. LowIoU선택을모두확정된잘못된물체선택이라고부르지않는다. 원본에서확인된false-near실패는frame7289하나며support5이다. Original selected zero-overlap은0건이다.

| 집단 | count | min | P5 | P25 | median | P75 | P95 | max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
'''
labels={'all_candidates':'전체candidate','gt_best_per_frame':'GT-best/frame','gt_iou_at_least_0.5_candidates':'GT IoU≥0.5 후보','baseline_selected':'기존선택','selected_low_iou_below_0.3_diagnostic':'기존선택 GTIoU<0.3 진단','selected_zero_overlap':'기존선택 GTIoU=0','confirmed_7289_gap_failure':'확정frame7289실패'}
for key,s in r['support_distributions'].items():
    vals=[s[k] for k in ('count','min','p5','p25','median','p75','p95','max')]
    doc+='| '+labels[key]+' | '+' | '.join('—' if v is None else f'{v:g}' for v in vals)+' |\n'
doc+='''
GT-best support최솟값6과확인된문제후보5는이번run에서분리된다. 다만일부low-IoU후보는16점까지있으므로point count만으로일반적인falsepositive를모두제거하는규칙은아니다.

## 2~6 replay — retention과gap

| 규칙 | valid lead | absence/invalid | GT overlap | IoU≥.3/.5/.7 | bias(m) | MAE(m) | RMSE(m) | P95(m) | max(m) |
|---|---:|---|---:|---|---:|---:|---:|---:|---:|
'''
for name,s in r['variants'].items():
    m=s['gap'];i=s['iou_frame_counts']
    doc+=f"| {name} | {s['valid_lead_frames']} | {s['valid_absence_frames']}/{s['invalid_frames']} | {s['selected_gt_overlap_frames']} | {i['0.3']}/{i['0.5']}/{i['0.7']} | {m['bias']:.6f} | {m['mae']:.6f} | {m['rmse']:.6f} | {m['p95_absolute_error']:.6f} | {m['max_absolute_error']:.6f} |\n"
doc+='''
## 注目frame

| 규칙 | frame7289 candidate/gap/error/support | frame7153 candidate/gap/error/support |
|---|---|---|
'''
for name,s in r['variants'].items():
    cells=[]
    for f in (7289,7153):
        x=s['frame'+str(f)]
        cells.append(f"{x['candidate_index']} / {x['gap_estimate_m']:.6f} / {x['gap_estimate_m']-x['gt_gap_m']:+.6f}m / {x['diagnostics']['supporting_point_count']}")
    doc+='| '+name+' | '+' | '.join(cells)+' |\n'
doc+='''
Frame7289는≥6에서5점문제candidate10을제외하고15점candidate1을sensor-only로선택한다. GTIoU0.092453→0.809212, gap22.677373→26.526934m, error−3.832208→+0.017353m. GT bbox를선택입력으로주지않았다.

Frame7153의6.435956m실패는**이전에거절한lane-filter replay에서만발생**했다. 이번에는lane filter를사용하지않으므로baseline부터정상candidate8/support10/gap33.226850m/error+0.101330m이며2~6모두그대로다. 해당실패를support gate가원본에서교정했다고과장하지않는다.

## 추천 근거와 한계

≥2/3은baseline선택과동일,≥4/5는3frame선택만바뀌며7289실패를유지한다. ≥6은14frame선택이변하고79/79lead유지/absence0/overlap79로큰false-near gap을제거한다. Gapmaxadjacent3.951513→0.430310m. Frame-local index변화는72→71이며물체tracking지표가아니다.

B4F GT-matched gap MAE0.027558/RMSE0.033897/P950.064769/max0.114139m 대비≥6의0.028157/0.039953/0.066222/0.210600m다. 평균/P95는가깝게회복되나최대오차는동등하지않다. 남은최대오차frame7177의selectedIoU0.824398/support8/estimate32.437221m/GT32.647821m/error−0.210600m를보존한다. 다른78frame 중13개는절대오차가조금증가했으며결과를모두동일하게보존했다고쓰지않는다.

Relative-speed MAE0.033152/RMSE0.052915/P950.104498/max0.207109m/s로기존수준이다. Eligible median함수는불변이며supportgate는bbox선택만변경한다.

**temporary Shadow minimum Radar support=6을추천한다.** 동일run calibration이므로production기준/독립검증/모든거리·가림조건의retention보장은아니다. 더멀거나부분가림이면실제lead가6점미만일수있다. 이번데이터에서79개를유지했다는범위로만해석한다. Threshold는2~6외추가탐색하지않았다. Coherence/새clustering는구현하지않았다.

## 변경·테스트·보존

이번생성: `scripts/analyze_m3_lead_support.py`, `tests/test_m3_lead_support.py`, 이보고서및상태문서. Gate는**분석utility에만구현**했고runtime selector/adapter에는아직연결하지않았다. Actualrun0/새inference0/commitpush0/Notion0.

신규7개포함관련135/135 PASS(exit0):≥경계,ambiguous membership,0point,threshold검사,기존P10/median/startup제외,GT입력금지/불변,분위수. 기존sensorlead/gap/association/M3-A회귀포함. Windows/WSL전체는새로실행하지않았다. 원run63hash와기존unrelated파일불변,staged0.

근거: `results/m3/m3b4g-20260923-support-replay/final-comparison/`의comparison,candidate-census,support-gate-audit,각threshold의observations/evaluation. 초기comparison도삭제하지않고분포/7153기록보완본을final-comparison에별도저장했다.

## 다음 행동 하나

**승인 후 최소support≥6만runtime에연결하고 corrected actual B4G sensor-only lead Shadow를정확히1회검증한다.** Threshold선택의오프라인근거는충분하며추가coherence milestone은필요하지않다. 다만이번에는실제실행준비를완료했다고주장하지않고runtime최소연결/해당회귀/preflight는다음승인작업에서수행한다. FOLLOW는아직하지않는다.
'''
doc=doc.replace('既存B4G actual FAILは原本のまま保存する。\n','').replace('注目frame','두 frame 상세')
(ROOT/'docs/M3_B4G_MIN_SUPPORT_2026-09-23.md').write_text(doc,encoding='utf-8')
before=read(out/'before.json');allowed={'STATUS.md','NEXT_ACTIONS.md','docs/DECISIONS.md','docs/DEVELOPMENT_LOG.md'}
bad=[p for p,h in before['hashes'].items() if p not in allowed and hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
run=ROOT/'results/m3/m3b4g-20260923-sensor-only-lead-01';manifest=read(ROOT/'results/m3/m3b4g-20260923/run-original-manifest.json')
rawbad=[p['path'] for p in manifest if hashlib.sha256((run/p['path']).read_bytes()).hexdigest()!=p['sha256']]
result=dict(original_run_files=len(manifest),original_changed=rawbad,existing_files_changed=bad,production_changes=0,
    new_tests=7,related_tests=135,actual_runs=0,inference_calls=0,recommendation='temporary Shadow minimum support >= 6',
    runtime_integration='NOT_IMPLEMENTED',corrected_actual='NOT_RUN; recommended after approved minimal wiring/regression/preflight',
    head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),staged=subprocess.check_output(['git','diff','--cached','--name-only'],text=True).splitlines())
(out/'final-integrity.json').write_text(json.dumps(result,indent=2),encoding='utf-8');print(json.dumps(result))

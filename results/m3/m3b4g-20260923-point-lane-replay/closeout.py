import csv,json,hashlib,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];out=Path(__file__).parent;comp=out/'comparison'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
r=read(comp/'comparison.json');b=r['variants']['baseline'];c=r['variants']['point_lane']
table=list(csv.DictReader((comp/'frame7289-points.csv').open(encoding='utf-8-sig')))
doc='''# M3-B4G — point-level route/lane relevance offline replay

**point-level lane relevance insufficient.** Temporary corrected selector 미선정, corrected actual B4G NOT_RUN/보류. `duplicate suppression = rejected as fix` 확정 유지. Original B4G FAIL/M2 COMPLETE/B4F PASS 유지.

## 범위와 기준

기존 `m3b4g-20260923-sensor-only-lead-01`의79frame만 사용했다. CARLA/API/재추론/commit/push/Notion0. 새로운 분석 utility와 tests만 추가했으며 runtime selector/adapter/estimator는 수정하지 않았다. Support-count/coherence gate, NMS, confidence상향, pixel ROI, height gate, tracker, FOLLOW를 넣지 않았다.

정적 Route JSON hash가 actual run의source hash와 동일함을 확인했다. 당시 저장한 map lane width4.0m(half-width±2.0m), 기존 Route.project 검색과 same-frame sensor EgoState, Radar mount를 사용했다. Radar local x/y-right/z-up을 ego-local로 변환하고 sensor EgoState로 프로젝트 x/y-left 좌표에 옮겼다. 각 점의 route lateral 및 finite route distance≤2m, ego 전방/route progress앞 조건을 적용했다. 차선 폭을 줄이거나 허용치를 새로 조정하지 않았다.

표의 lane-center offset은 저장된 route centerline 투영값이다. 이번에 CARLA map을 다시 조회해 개별 점의 road/lane identity를 확인한 것은 아니다. 기존 static lane/path corridor의2D 의미를 그대로 재사용했다. 높이는 기록만 하고 filter로 쓰지 않았다. Filter는 GT bbox/gap/velocity를 받지 않는다. 이후 evaluator만GT를사용한다.

## Frame7289 — 문제점의 실제 위치

22.677373m는 raw point가 아니라5점에서보간된 **P10 추정 gap**이다. 이를 낮춘 raw Radar index0의 depth19.651878m, ego-origin longitudinal22.129597m, front-bumper clearance19.689695m, ego lateral-left−0.763412m, route lane-center offset−0.763361m다. **±2m corridor 내부**이므로 제거되지 않는다. 높이는ego-origin2.162859m이며 이 정보로 새조건을 만들지 않았다.

문제candidate10의5점 중 far-tail index6만제거되어4점이남는다. 정상GT-bestcandidate1의15점도 같은index6이빠져14점이남는다. Raw index는 해당frame의Radar순서이며object ID가아니다.

| Candidate | Point | ego X(m) | ego Y-left(m) | route s(m)/segment | lane offset(m) | depth(m) | radial(m/s) | ±2m corridor |
|---|---:|---:|---:|---|---:|---:|---:|---|
'''
for p in table:
    doc+=f"| {p['candidate']} | {p['radar_index']} | {float(p['ego_longitudinal_m']):.6f} | {float(p['ego_lateral_left_m']):.6f} | {float(p['route_s_m']):.6f}/{p['route_segment']} | {float(p['lane_center_offset_m']):.6f} | {float(p['depth_m']):.6f} | {float(p['radial_velocity_mps']):.6f} | {'IN' if p['corridor_inside']=='True' else 'OUT'} |\n"
doc+='''
Far-tail index6은 lateral−2.181475m이며route종점밖으로도나가므로기존finite route조건에서도제외된다. Nearhit19.689695m는그대로남아 P10 보간순위가0.4→0.3으로변한다. 그결과22.677373→21.930454m로더낮아진다. 이는P10알고리즘변경이아니라support집합변경의영향이다.

## 전체79frame 비교 — 두 규칙만

Baseline79/79 전체selection이원본과serialization-aware exact일치했다. 모든Camera후보/association/frame/time/measurement age는그대로두고점집합만filter했다. Filter후P10 gap과eligible radial median은기존함수를그대로사용했다.

| 규칙 | valid/absence/invalid | GT overlap | IoU≥.3/.5/.7 | bias(m) | MAE(m) | RMSE(m) | P95(m) | max(m) |
|---|---|---|---|---:|---:|---:|---:|---:|
'''
for name,s in [('Baseline',b),('Point lane',c)]:
    m=s['gap'];i=s['iou_counts']
    doc+=f"| {name} | {s['valid_lead_frames']}/{s['valid_absence_frames']}/{s['invalid_frames']} | {s['selected_gt_overlap_frames']} | {i['0.3']}/{i['0.5']}/{i['0.7']} | {m['bias']:.6f} | {m['mae']:.6f} | {m['rmse']:.6f} | {m['p95_absolute_error']:.6f} | {m['max_absolute_error']:.6f} |\n"
doc+='\n| 規則 | selected point min/mean/max | gap max adjacent(m) | relative-speed MAE(m/s) | selected GT IoU mean |\n|---|---|---:|---:|---:|\n'
for name,s in [('Baseline',b),('Point lane',c)]:
    p=s['supporting_points']
    doc+=f"| {name} | {p['min']}/{p['mean']:.6f}/{p['max']} | {s['gap']['max_adjacent_change']:.6f} | {s['relative_speed']['mae']:.6f} | {s['selected_gt_iou']['mean']:.6f} |\n"
doc+='''
총3,992 Radar point-frame 중1,941제거/2,051유지. Camera bbox에하나이상포함된unique point-frame1,166 중98제거/1,068유지. 겹치는bbox membership을중복합산하지않은수치다. Bbox point제거는frame당min0/mean1.240506/P954/max7. Frame별전체/box제거수와최종선택support수는per-frame-counts/selection-changes에보존했다.

Frame7289: candidate10 유지, GTIoU0.092453 그대로. Filter후gap21.930454m, GT26.509581m, error−4.579127m. **Corrected 아님**.

## 다른 정상frame 영향

다른78frame 중7153에서gapabs error가약0.101330→6.435956m로악화했다. Filter후candidate31, support1개, GTIoU0.0을선택했다. 기존candidate8에서선택이바뀌며새outlier가발생했고전체maxerror가6.435956m가되었다. 나머지77frame에는gapabs error증가가없다(계산비교1e-12m수치범위). 단이결과로다른정확도나모든후보상태가동일하다고주장하지않는다.

이단일점후보를제외하기위해support-count threshold를이번작업에서추가하지않았다. 평가결과에맞춰차선폭/threshold를줄이지않았다. Original gap/relative-speed결과를overwrite하지않았다.

## 코드·검증·보존

이번생성: `scripts/analyze_m3_point_lane.py`, `tests/test_m3_point_lane.py`, 이보고서와최신상태문서. 분석전용point_lane은기존Route/project·좌표변환을재사용하며production경로미연결이다.

신규5개포함관련133/133 PASS(exit0): 실제nearhit가4m lane안임, 경계/외부, yaw/mount변환, 전후방/route종점, GT입력금지 및기존sensorlead/gap/association/M3-A. Windows/WSL전체는재실행하지않았다. 단위PASS는필터교정효과PASS를뜻하지않는다.

근거폴더: `results/m3/m3b4g-20260923-point-lane-replay/comparison/`. point-audit.json(전Radar점),frame7289-points.csv(5+15 membership20행),baseline/point_lane observations/evaluation,comparison.json,per-frame-counts,selection-changes 별도저장. Originalrun63개hash불변,기존파일보존. Commit/push/stage없음.

## 판정과 다음 행동 하나

**point-level lane relevance insufficient.** Temporary filtered selector는추천하지않는다. Production은NOT_VERIFIED,corrected actual준비는계속보류한다.

다음하나: **저장B4G evidence에서 minimum Radar support/coherence gate 하나를검토한다.** 이번에는구현하지않았다. CARLA/FOLLOW/추가규칙은자동진행하지않는다.
'''
report=ROOT/'docs/M3_B4G_POINT_LANE_REPLAY_2026-09-23.md';report.write_text(doc,encoding='utf-8')
before=read(out/'before.json');allowed={'STATUS.md','NEXT_ACTIONS.md','docs/DECISIONS.md','docs/DEVELOPMENT_LOG.md'}
bad=[p for p,h in before['hashes'].items() if p not in allowed and hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
run=ROOT/'results/m3/m3b4g-20260923-sensor-only-lead-01'
manifest=read(ROOT/'results/m3/m3b4g-20260923/run-original-manifest.json')
rawbad=[p['path'] for p in manifest if hashlib.sha256((run/p['path']).read_bytes()).hexdigest()!=p['sha256']]
result=dict(original_run_files=len(manifest),original_changed=rawbad,existing_files_changed=bad,
    production_changes=0,tests=133,new_tests=5,actual_runs=0,inference_calls=0,
    conclusion='point-level lane relevance insufficient',corrected_actual='NOT_READY',
    head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),staged=subprocess.check_output(['git','diff','--cached','--name-only'],text=True).splitlines())
(out/'final-integrity.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result));print(json.dumps(dict(baseline_support=b['supporting_points'],filtered_support=c['supporting_points'])))

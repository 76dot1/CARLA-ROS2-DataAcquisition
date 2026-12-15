import json,sys,statistics,time,hashlib
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_image_observation import source_observation,write_json
p=Path('results/m3/urban-image-observation-20261001');rows=json.loads((p/'observations.json').read_text());ev=json.loads((p/'evaluation.json').read_text())
start=time.perf_counter()
sources=[dict(setup=r['setup'],frame=r['frame'],direction=r['direction'],**source_observation(r['candidates'])) for r in rows]
assembly=time.perf_counter()-start
write_json(p/'source-observations.json',sources)  # before source-level evaluator
stats={};table=['|source/direction|image-off gap/status|image-on gap/status|GT reference|on error|candidate/hypothesis|','|---|---|---|---|---|---|']
for s in sources:
    matching=[e for e in ev if (e['setup'],e['frame'],e['direction'])==(s['setup'],s['frame'],s['direction'])]
    ref=matching[0]['evaluation_only'].get('reference_m') if matching else None
    a,b=s['image_off'],s['image_on'];gap=b.get('gap_m');error=gap-ref if gap is not None and ref is not None else None
    s['evaluation_only']=dict(reference_m=ref,error_m=error,definition='rear-center route progress minus ego front; yaw/position approximation; pitch/roll/mesh unverified')
    fmt=lambda o: f"{o['gap_m']:.6f}" if o.get('gap_m') is not None else o['status']
    table.append(f"|{s['setup']}{s['frame']}/{s['direction']}|{fmt(a)}|{fmt(b)}|{ref}|{error}|{b.get('hypothesis_id')}|")
write_json(p/'source-evaluation.json',sources)
(p/'TABLE.md').write_text('\n'.join(table)+'\n')
cs=[c for r in rows for c in r['candidates']];uniqueq={}
for r in rows:
 for c in r['candidates']:uniqueq[(r['setup'],r['frame'],r['direction'],c['quality']['donor_index'])]=c['quality']
for mode in ('image_off','image_on'):
 vals=[e[mode]['error_m'] for e in ev if e[mode]['error_m'] is not None]
 stats[mode]=dict(candidate_counts=dict(Counter(c[mode]['status'] for c in cs)),candidate_output_mae=statistics.mean(abs(v) for v in vals),candidate_max_abs=max(abs(v) for v in vals),candidate_max_over=max(vals),
    source_counts=dict(Counter(s[mode]['status'] for s in sources)))
paired=[e for e in ev if all(e[m]['error_m'] is not None for m in ('image_off','image_on'))]
stats['paired']=dict(n=len(paired),off_mae=statistics.mean(abs(e['image_off']['error_m']) for e in paired),on_mae=statistics.mean(abs(e['image_on']['error_m']) for e in paired))
stats['seed_changes']=sum(len(set(e['seed_representatives_m']))>1 for e in ev)
stats['unique_donors']=len(uniqueq);stats['image_deferred']=sum(q['image_weight']==0 for q in uniqueq.values())
stats['seed_iou_min']=min(min(q['seed_iou']) for q in uniqueq.values());stats['seed_iou_min_with_poses']=min(min(e['quality']['seed_iou']) for e in ev)
stats['timing_total_s']={k:sum(r['timing'][k] for r in rows) for k in rows[0]['timing']};stats['source_assembly_s']=assembly
stats['candidate_archived_pose_evaluations']=sum(c['evaluated_pose_count'] for c in cs);stats['unassessed_archived']=sum(c['unassessed_archived'] for c in cs)
stats['timing_source_min_median_max_s']={k:[min(r['timing'][k] for r in rows),statistics.median(r['timing'][k] for r in rows),max(r['timing'][k] for r in rows)] for k in rows[0]['timing']}
write_json(p/'summary.json',stats)
files=['src/autonomy/m3_image_region.py','src/autonomy/m3_image_observation.py','scripts/replay_m3_image_observation.py','scripts/summarize_m3_image_observation.py','tests/test_m3_image_observation.py']
write_json(p/'source-receipt.json',{f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in files})
print(json.dumps(stats,indent=2));print('\n'.join(table))

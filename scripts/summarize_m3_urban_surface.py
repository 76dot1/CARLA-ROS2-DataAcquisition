import json,statistics,hashlib
from collections import Counter
from pathlib import Path
p=Path('results/m3/urban-surface-full-20261001');rows=json.loads((p/'observations.json').read_text());ev=json.loads((p/'evaluation.json').read_text())
old=json.loads(Path('results/m3/urban-image-observation-20261001/evaluation.json').read_text());oldmap={(r['setup'],r['frame'],r['direction'],r['candidate']):r for r in old}
raw=Path('results/m3/m3urban-20261001-split-static-02');samples=[x for x in map(json.loads,(raw/'analysis/samples.jsonl').read_text().splitlines()) if x['phase']=='OBSERVATION']
iou={(s['setup'],s['frame'],s['direction'],c['candidate']['raw_detection_index']):c['evaluation_iou'] for s in samples for c in s['candidates']}
summary=dict(candidate_statuses=Counter(e['status'] for e in ev),image_count=len(rows),scene_count=len({(r['setup'],r['frame']) for r in rows}),setups=5)
source_rows=[];unique=[];table=['|source/direction|temporary candidate(s)|raw→used rear/side|surface kind|new gap / reference / error m|archive output|nonoutput reason|','|---|---|---|---|---|---|---|']
for r in rows:
 successes=[]
 for c in r['candidates']:
  o=c['observation'];idx=c['candidate']['raw_detection_index']
  if o['gap_m'] is None:continue
  valid=[m for m in o['models'] if m['gap_m'] is not None and m['reason'] is None];m=min(valid,key=lambda x:x['score'])
  e=next(e for e in ev if (e['setup'],e['frame'],e['direction'],e['candidate'])==(r['setup'],r['frame'],r['direction'],idx))
  successes.append(dict(candidate=idx,gap=o['gap_m'],error=e['error_m'],reference=e['reference_gap_m'],raw=len(c['point_ids']),used=m['supporting_point_count'],rear=len(m['rear_ids']),side=len(m['side_ids']),kind=m['surface_kind'],range=o['numerical_gap_range_m'],iou=iou[(r['setup'],r['frame'],r['direction'],idx)],
    old=oldmap.get((r['setup'],r['frame'],r['direction'],idx),{}).get('image_on'),local_attempts_failed=sum(not x['optimizer_success'] for x in o['models'])))
 record=dict(setup=r['setup'],frame=r['frame'],direction=r['direction'],candidates=successes,identity_confirmed=False)
 source_rows.append(record)
 if successes:
  # Same-source same-point-set duplicates share the same estimate; no identity proof.
  q=successes[0];unique.append(q)
  table.append(f"|{r['setup']}{r['frame']}/{r['direction']}|{[s['candidate'] for s in successes]}|{q['raw']}→{q['used']} ({q['rear']}/{q['side']})|{q['kind']}|{q['gap']:.6f}/{q['reference']:.6f}/{q['error']:+.6f}|{q['old']}|local failed starts {q['local_attempts_failed']}|")
 elif any(c['observation']['models'] for c in r['candidates']):
  reasons=Counter(m['reason'] for c in r['candidates'] for m in c['observation']['models'])
  table.append(f"|{r['setup']}{r['frame']}/{r['direction']}|none|—|—|NOT_ESTIMATED|preserved|{dict(reasons)}|")
 else:table.append(f"|{r['setup']}{r['frame']}/{r['direction']}|none|support<6|—|NOT_ESTIMATED|preserved|NO_FIT_INPUT|")
summary['scene_outputs']=len(unique);summary['no_scene_output']=10-len(unique)
errors=[x['error'] for x in unique];summary['per_scene_output_errors']=dict(n=len(errors),bias=statistics.mean(errors),mae=statistics.mean(abs(x) for x in errors),max_abs=max(abs(x) for x in errors),max_over=max(errors),min_error=min(errors),under_count=sum(x<0 for x in errors))
cs=[c for r in rows for c in r['candidates']];attempts=[m for c in cs if not c['identical_point_set_reused'] for m in c['observation']['models']]
summary['unique_attempts']=len(attempts);summary['optimizer_incomplete']=sum(not m['optimizer_success'] for m in attempts)
summary['candidate_model_reasons']=Counter(m['reason'] or 'ELIGIBLE' for m in attempts)
summary['raw_to_output_s']=sum(r['raw_to_output_s'] for r in rows)
costs=[c['raw_to_output_s'] for c in cs if not c['identical_point_set_reused'] and c['observation']['models']]
summary['fit_candidate_seconds_min_median_max']=[min(costs),statistics.median(costs),max(costs)]
summary['source_elapsed_min_median_max']=[min(r['raw_to_output_s'] for r in rows),statistics.median(r['raw_to_output_s'] for r in rows),max(r['raw_to_output_s'] for r in rows)]
summary['json_io_s']=json.loads((p/'cost.json').read_text())['json_io_s']+json.loads(Path('results/m3/urban-surface-core-20261001/cost.json').read_text())['json_io_s']
for name,value in [('summary.json',summary),('source-summary.json',source_rows)]:
 if (p/name).exists():assert json.loads((p/name).read_text())==value
 else:
  with (p/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
(p/'TABLE.md').write_text('\n'.join(table),encoding='utf-8')
print(json.dumps(summary,indent=2));print('UTF-8 table saved to',p/'TABLE.md')

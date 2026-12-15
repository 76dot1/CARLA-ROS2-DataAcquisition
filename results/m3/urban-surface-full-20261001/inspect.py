import json,statistics
from pathlib import Path
from collections import Counter
p=Path('results/m3/urban-surface-full-20261001');rows=json.loads((p/'observations.json').read_text());ev=json.loads((p/'evaluation.json').read_text())
print('source',rows[0]['identity']);print('statuses',Counter(e['status'] for e in ev));print('reason',Counter(e['reason'] for e in ev))
for r in rows:
 for c in r['candidates']:
  o=c['observation']
  if o['models']:
   print(r['setup'],r['frame'],r['direction'],c['candidate']['raw_detection_index'],'raw',len(c['point_ids']),o['gap_m'],[(m['surface_kind'],m['supporting_point_count'],len(m['rear_ids']),len(m['side_ids']),m['reason'],m['gap_m'],m['jacobian_rank']) for m in o['models']])
print('errors',[e['error_m'] for e in ev if e['error_m'] is not None]);print('cost',(p/'cost.json').read_text())

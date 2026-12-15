import json,statistics
from pathlib import Path
p=Path('results/m3/urban-surface-full-20261001');s=json.loads((p/'source-summary.json').read_text());old=json.loads(Path('results/m3/urban-image-observation-20261001/source-evaluation.json').read_text());om={(r['setup'],r['frame'],r['direction']):r for r in old}
paired=[]
for r in s:
 if r['candidates']:
  prev=om[r['setup'],r['frame'],r['direction']]
  if prev['evaluation_only']['error_m'] is not None:paired.append((prev['evaluation_only']['error_m'],r['candidates'][0]['error']))
print('paired scene',len(paired),statistics.mean(abs(a) for a,b in paired),statistics.mean(abs(b) for a,b in paired))
rows=json.loads((p/'observations.json').read_text())
for r in rows:
 if r['setup']=='entry' and r['frame']==6927 and r['direction']=='left':
  for c in r['candidates']:
   if c['candidate']['raw_detection_index']==0:print('near', [m['unexplained_nearer_ids'] for m in c['observation']['models']])
print('plot-cost',(p/'plot-cost.json').read_text())

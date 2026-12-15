import json
from pathlib import Path
r=json.loads(Path('results/m3/urban-image-observation-20261001/observations.json').read_text())
for s in r:
 if (s['setup'],s['frame']) not in [('entry',6927),('entry',6947),('difficult',8790),('middle',7855)]:continue
 for c in s['candidates']:
  if c['hypotheses']:
   print(s['setup'],s['frame'],c['index'],[(h['gap_m'],h['radar_score'],h['image_score'],h['nuisance_ranges'][0]) for h in c['hypotheses']],c['image_on'].get('score_margin'))

import json
from collections import Counter
from pathlib import Path
p=Path('results/m3/urban-image-observation-20261001')
r=json.loads((p/'observations.json').read_text());e=json.loads((p/'evaluation.json').read_text())
print('counts',Counter(c['image_on']['status'] for s in r for c in s['candidates']))
for x in e:
 print(x['setup'],x['frame'],x['direction'],x['candidate'],x['image_off'],x['image_on'],'seeds',x['seed_representatives_m'],'q',x['quality']['image_weight'])
print('times', {k:sum(s['timing'][k] for s in r) for k in r[0]['timing']})

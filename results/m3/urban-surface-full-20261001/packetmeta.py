import json
from pathlib import Path
p=Path('results/m3/m3urban-20261001-split-static-02/straight/front/packets.jsonl')
r=next(x for x in map(json.loads,p.read_text().splitlines()) if x['kind']=='radar')
print({k:v for k,v in r.items() if k not in ('detections',)})

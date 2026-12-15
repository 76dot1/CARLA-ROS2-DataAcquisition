import sys,json,importlib.metadata as m
from pathlib import Path
r=dict(python=sys.version,packages={k:m.version(k) for k in ['carla','rfdetr','torch','torchvision']})
Path('results/m3/m3urban-20261001-split-static-02-checks/analysis-environment.json').write_text(json.dumps(r,indent=2))
print(json.dumps(r))

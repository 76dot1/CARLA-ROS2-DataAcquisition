from importlib.metadata import version
import json
from pathlib import Path
p=Path('results/m3/urban-surface-full-20261001')
(p/'environment.json').write_text(json.dumps({x:version(x) for x in ('carla','numpy','scipy')},indent=2))
print((p/'environment.json').read_text())

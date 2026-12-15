from pathlib import Path
import json,sys,struct,importlib.metadata,os
out=Path(__file__).resolve().parent
import carla
r=dict(executable=sys.executable,version=sys.version,bits=struct.calcsize('P')*8,carla_path=carla.__file__,carla_version=importlib.metadata.version('carla'),client_constructed=0,environment={k:os.environ.get(k) for k in ('PYTHONHOME','PYTHONPATH','VIRTUAL_ENV')})
assert sys.version_info[:3]==(3,12,14) and r['bits']==64 and r['carla_version']=='0.9.16'
with (out/'python-preflight.json').open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
print(json.dumps(r,indent=2))

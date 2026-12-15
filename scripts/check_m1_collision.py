"""Explicit sensor validation by deliberate contact; never a successful route run."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.carla_adapter import CarlaAdapter


def main():
    output=ROOT/'results/m1/collision-diagnostic.json'
    if output.exists():raise RuntimeError('Evidence already exists')
    adapter=CarlaAdapter()
    result={'status':'FAIL','scope':'Deliberate low-speed collision sensor diagnostic, excluded from route outcomes'}
    try:
        adapter.connect('172.29.80.1')
        result['environment']=adapter.prepare(json.loads((ROOT/'config/m1_route.json').read_text()))
        result['probe']=adapter.collision_probe()
        result['status']=result['probe']['status']
    except Exception as exc:result['error']=f'{type(exc).__name__}: {exc}'
    finally:
        result['cleanup']=adapter.close()
        if not result['cleanup']['ok']:result['status']='FAIL'
        output.write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result))
    return 0 if result['status']=='PASS' else 1


if __name__=='__main__':raise SystemExit(main())

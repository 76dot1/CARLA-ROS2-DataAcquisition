"""Run the actual project loop in the already prepared empty Town02 world."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.runner import run


def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument('--host',required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--speed-kmh',type=float,default=20)
    p.add_argument('--offset',type=float,default=0)
    p.add_argument('--interrupt-at',type=int)
    p.add_argument('--capture',action='store_true')
    args=p.parse_args(argv)
    if not math.isfinite(args.speed_kmh) or not math.isfinite(args.offset) or not 0<args.speed_kmh<=20 or abs(args.offset)>.5:p.error('Outside approved M1 envelope')
    if args.interrupt_at is not None and not 1<=args.interrupt_at<2400:p.error('Invalid interruption step')
    try:
        config=json.loads((ROOT/'config/m1_route.json').read_text(encoding='utf-8'))
        if config['map_route_verified'] is not True or config['dt']!=.05 or config['initial_speed_mps']!=0:
            raise ValueError('Unverified M1 configuration')
        for key in ('map','route','cruise_speed_mps'):
            if key not in config:raise ValueError(f'Missing configuration key: {key}')
    except (OSError,ValueError,KeyError,TypeError) as exc:
        p.error(f'Invalid M1 configuration: {exc}')
    try:
        result=run(config,args.output,args.host,args.speed_kmh/3.6,args.offset,args.interrupt_at,args.capture)
        print(json.dumps({k:v for k,v in result.items() if k not in ('images','hashes','config','environment')},ensure_ascii=False,allow_nan=False))
    except Exception as exc:
        print(f'M1 execution failed: {type(exc).__name__}: {exc}',file=sys.stderr)
        return 1
    return 0 if result['status'] in ('PASS','EXPECTED_INTERRUPT') else 1


if __name__=='__main__':raise SystemExit(main())

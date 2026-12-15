"""Offline join of same-run runtime and Windows cleanup evidence; no CARLA."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--run-id',required=True)
    args=parser.parse_args()
    if not args.run_id.startswith('m4sr-') or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in args.run_id):
        parser.error('Explicit M4 run ID required')
    from autonomy.adapters.scenario_runtime import finalize_result
    folder=ROOT/'results/m4'/args.run_id
    paths=[folder/'result.json',ROOT/'results/m4'/(args.run_id+'-checks')/'supervisor-result.json']
    result=finalize_result(*(json.loads(p.read_text(encoding='utf-8-sig')) for p in paths))
    result['evidence_sha256']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    with (folder/'final-result.json').open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS' else 1


if __name__=='__main__':raise SystemExit(main())

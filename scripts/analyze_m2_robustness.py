"""Analyze one existing run once into a NEW directory; never connects to CARLA."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.shadow_robustness import analyze_run,check_gates


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--frozen',type=Path)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    metric,speed=analyze_run(args.input)
    metric['analyzed_at']=datetime.now(timezone.utc).isoformat()
    metric['input_sha256']=hashlib.sha256((args.input/'sensors/shadow.jsonl').read_bytes()).hexdigest()
    if args.frozen:
        frozen=json.loads(args.frozen.read_text());metric['gate_sha256']=hashlib.sha256(args.frozen.read_bytes()).hexdigest()
        metric['entry_evaluation']=check_gates(metric,frozen)
    (args.output/'metrics.json').write_text(json.dumps(metric,indent=2,allow_nan=False),encoding='utf-8')
    with (args.output/'speed-comparison.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(speed[0]));w.writeheader();w.writerows(speed)
    print(json.dumps(metric,allow_nan=False))
    return 0


if __name__=='__main__':raise SystemExit(main())

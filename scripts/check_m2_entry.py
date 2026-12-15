"""Offline saved-evidence Entry check ONLY. No simulator or drive CLI exists here."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m2_entry import assess_entry


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--metrics',type=Path,required=True)
    p.add_argument('--frozen',type=Path,default=ROOT/'config/m2_entry_gates_v1.json')
    p.add_argument('--profile',choices=('N0','N1','N2'),default='N0')
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    result=assess_entry(args.frozen,args.metrics,profile=args.profile)
    args.output.mkdir(parents=True,exist_ok=False)
    (args.output/'entry-assessment.json').write_text(json.dumps(asdict(result),indent=2),encoding='utf-8')
    print(json.dumps(asdict(result)))
    return 0 if result.passed else 1


if __name__=='__main__':raise SystemExit(main())

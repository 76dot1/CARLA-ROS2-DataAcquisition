"""Evaluate new straight runs only; exclusive output, no simulator imports."""
import argparse,json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_pi_metrics import evaluate_folder,compare_runs
from autonomy.pi_trial_io import write_json_new

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('baseline');p.add_argument('candidate')
    p.add_argument('output');p.add_argument('--criteria',default='config/m3_pi_straight_criteria.json');a=p.parse_args()
    c=json.loads(Path(a.criteria).read_text('utf-8'))
    baseline,br=evaluate_folder(a.baseline,c);candidate,cr=evaluate_folder(a.candidate,c)
    comparison=compare_runs(baseline,candidate,br,cr,c)
    write_json_new(a.output,dict(baseline=baseline,candidate=candidate,comparison=comparison))
    print(json.dumps(comparison,indent=2))

if __name__=='__main__':main()

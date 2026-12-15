"""Read a small explicit catalog; write derived evidence exclusively to a new folder."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.evaluation import load_record,summarize


def main():
    p=argparse.ArgumentParser();p.add_argument('--catalog',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();root=Path(__file__).resolve().parents[1]
    records=[load_record(root,**row) for row in json.loads(a.catalog.read_text(encoding='utf-8-sig'))]
    summary=summarize(records)
    a.output.mkdir(parents=True,exist_ok=False)
    for name,data in (('records.json',records),('summary.json',summary)):
        with (a.output/name).open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)
    print(json.dumps(summary,ensure_ascii=False))


if __name__=='__main__':main()

"""Owned core entry only; never a CARLA client/actuator or standalone approval."""
import argparse
from pathlib import Path
import sys

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',required=True,type=Path);p.add_argument('--folder',required=True,type=Path)
    a=p.parse_args();root=a.root.resolve()
    if Path.cwd()!=root or Path(__file__).resolve()!=root/'scripts/run_m4_live3_core.py':
        raise ValueError('LIVE3_CORE_ENTRY_CWD')
    sys.path[:0]=[str(root/'src'),str(root/'scripts')]
    from autonomy.adapters.scenario_live3_process import run_core
    return run_core(root,a.folder)

if __name__=='__main__':raise SystemExit(main())

"""Single SR stopped-lead entry. Default is a no-RPC plan; --execute needs approval."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
SR=ROOT/'results/dependencies/scenario_runner-v0.9.16'
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts'),str(SR),'/mnt/d/CARLA/0.9.16/PythonAPI/carla']


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--read-only-diagnostic',action='store_true')
    parser.add_argument('--approval',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--preparation-receipt',type=Path)
    args=parser.parse_args()
    if args.read_only_diagnostic:
        if args.execute or args.approval is None or args.output is None or args.preparation_receipt is None:
            parser.error('read-only diagnostic excludes --execute and requires supervisor receipts')
        from autonomy.adapters.session_identity import execute_diagnostic
        result=execute_diagnostic(ROOT,args.output,args.approval,args.preparation_receipt)
        print(json.dumps(result,indent=2))
        return 0 if result['status']=='READ_ONLY_DIAGNOSTIC_COMPLETED' else 1
    if not args.execute:
        print(json.dumps({'execution':'DISABLED','scenario':'m4_town02_stationary_lead',
            'requires':'explicit fresh approval, observation readiness or explicit same-run waiver, numeric criteria, diagnostics, local WSL host',
            'CARLA_Client':'NOT_CREATED'}));return 0
    if args.approval is None or args.output is None or args.preparation_receipt is None:
        parser.error('--execute requires --approval, --output and --preparation-receipt from Windows supervisor')
    from autonomy.adapters.scenario_runtime import approval_data,execute
    approval=approval_data(args.approval)
    if approval.get('phase_brake_profile') in ('phase_brake_only_live3_v1','phase_brake_only_live3_functional_v1','phase_brake_only_live3_functional_v2','remote_follow_limited_v1','conflict_stop_diagnostic_v1','moving_crossing_stop_v1'):
        from autonomy.adapters.scenario_live3_authority import validate,write_new
        validate(approval,ROOT)
        if Path.cwd()!=ROOT:raise ValueError('LIVE3_RUNTIME_CWD')
        checks=ROOT/'results/m4'/(approval['run_id']+'-checks')
        if (args.preparation_receipt.resolve()!=checks/'runtime-dispatch.json' or
                args.output.resolve()!=ROOT/'results/m4'/approval['run_id']):
            raise ValueError('LIVE3_RUNTIME_PATH_BINDING')
        write_new(args.preparation_receipt.parent/'wsl-runner-identity.json',dict(pid=os.getpid(),
            start_ticks=Path('/proc/self/stat').read_text().split()[21],argv=sys.argv))
    os.environ['SCENARIO_RUNNER_ROOT']=str(SR)
    os.environ['MPLCONFIGDIR']=str(args.output.parent/'mpl-cache')
    result=execute(ROOT,args.output,approval,approval_path=args.approval,preparation_path=args.preparation_receipt)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='RUNTIME_COMPLETED_PENDING_EXTERNAL_CLEANUP' else 1


if __name__=='__main__':raise SystemExit(main())

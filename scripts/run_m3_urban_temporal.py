"""One stationary ego, one physical NPC movement; no retries or ego control."""
import argparse,json,sys,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.m3_urban_temporal import UrbanTemporalAdapter
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots,now


def execute(output,config='config/m3_urban_temporal_candidate.json'):
    out=Path(output);out.mkdir(parents=True,exist_ok=False)
    r=dict(status='FAIL',run_id=out.name,started=now(),setups=[],errors=[],actual_driving='NPC_COLLECTION_ONLY_EGO_STATIONARY',signal_mutations=0)
    before=None;observer=SessionObserver()
    try:
        plan=json.loads(Path(config).read_text());doc=json.loads(Path(plan['route_file']).read_text())
        write_json(out/'plan.json',plan)
        initial=observer.snapshot('localhost');write_json(out/'initial.json',initial)
        validate_snapshot(initial,expected_map=initial['map'])
        if initial['settings']['fixed_delta_seconds'] is not None:raise ValueError('Unexpected initial fixed delta')
        prepared=observer.snapshot('localhost',prepare_town02=True) if initial['map']!='Town02' else initial
        write_json(out/'prepared.json',prepared);validate_snapshot(prepared)
        if prepared['settings']['fixed_delta_seconds'] is not None:raise ValueError('Unexpected prepared fixed delta')
        before=prepared;write_json(out/'pre.json',before)
        for setup in plan['setups']:
            folder=out/setup['name'];folder.mkdir();a=None
            row=dict(name=setup['name'],status='FAIL',completed=0,errors=[]);r['setups'].append(row)
            try:
                a=UrbanTemporalAdapter(folder,doc,plan,setup);a.connect();row['environment']=a.prepare()
                # No signal mutation or extra signal binding query.
                with (folder/'ticks.jsonl').open('x',encoding='utf-8') as stream:
                    for index in range(430):
                        sample=a.sample(index);stream.write(json.dumps(sample,allow_nan=False)+'\n');stream.flush();row['completed']=index+1
                row['status']='COLLECTED'
            except BaseException:row['errors'].append(traceback.format_exc())
            finally:
                if a is not None:
                    try:a.emergency_brake()
                    except Exception:row['errors'].append(traceback.format_exc())
                    try:row['cleanup']=a.close()
                    except Exception:row['errors'].append(traceback.format_exc())
                write_json(folder/'result.json',row)
            if row['errors'] or not row.get('cleanup',{}).get('ok'):raise RuntimeError('SETUP_FAILED_NO_RETRY')
        r['status']='COLLECTION_COMPLETE_PENDING_POST_AND_SERVER_EXIT'
    except BaseException:r['errors'].append(traceback.format_exc())
    finally:
        write_json(out/'baseline-events.json',observer.events)
        if before is not None:
            try:
                post=SessionObserver().snapshot('localhost');write_json(out/'post.json',post);r['restoration']=compare_snapshots(before,post)
                if not r['restoration']['ok']:r['status']='FAIL'
            except Exception:r['errors'].append(traceback.format_exc());r['status']='FAIL'
        r['bytes_before_result']=sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
        if r['bytes_before_result']>2*1024**3:r['errors'].append('BUDGET_EXCEEDED');r['status']='FAIL'
        r['finished']=now();write_json(out/'result.json',r)
    return r


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');a=p.parse_args();r=execute(a.output)
    print(json.dumps(r,indent=2));sys.exit(0 if not r['errors'] and r['status']!='FAIL' else 1)

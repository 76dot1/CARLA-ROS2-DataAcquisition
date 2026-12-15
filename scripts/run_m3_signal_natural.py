"""One stationary natural-cycle signal observer on the known-good B2B path."""
import argparse,json,sys,traceback,hashlib,platform
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.m3_signal_natural import NaturalSignalAdapter, PLANNED_BYTES, BUDGET
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots,now
from autonomy.m3_raw_writer import png_from_bgra

HISTORICAL='m3b2b-20260922-front-empty-geometry-03'


def execute(output,target_path):
    out=Path(output);out.mkdir(parents=True,exist_ok=False)
    a=None;before=None
    r=dict(run_id=out.name,historical_reference=HISTORICAL,status='FAIL',started_at=now(),
           errors=[],startup_planned=30,observation_planned=1200,observation_completed=0,
           nominal_observation_s=60.,actual_driving='NOT_RUN',signal_mutations=0,
           renderer_verification='UNVERIFIED',rhi_evidence_policy='RECORD_ONLY',
           python_executable=sys.executable,python_version=platform.python_version())
    try:
        target=json.loads(Path(target_path).read_text(encoding='utf-8'))
        cfg=dict(map='Town02',dt=.05,blueprint='vehicle.lincoln.mkz_2020',route=target['route'])
        write_json(out/'static-target.json',target)
        r['config_sha256']=hashlib.sha256(Path(target_path).read_bytes()).hexdigest()
        write_json(out/'scenario.json',dict(config=cfg,startup_ticks=30,observation_ticks=1200,
            stationary_brake=True,front_path='M3FrontAdapter RGB + Radar, original bridge/ingress/consumer/writer',
            dynamic_spectator_follow='original B2B ON',tick_pacing='NO_CATCH_UP',signal_control=False))
        before=SessionObserver().snapshot('localhost');write_json(out/'preflight.json',before)
        validate_snapshot(before)
        if before['settings']['fixed_delta_seconds'] is not None:raise RuntimeError('Unexpected fixed delta')
        a=NaturalSignalAdapter(out,target);a.connect()
        r['registered_target']=a.register_static_target()
        r['environment']=a.prepare(cfg);r['prepare_returned']=True
        a.observation_start=a.clock().frame
        r['observation_start_frame']=a.clock().frame;r['observation_start_time']=a.clock().timestamp_s
        with (out/'observation-ticks.jsonl').open('x',encoding='utf-8') as log:
            for index in range(1200):
                clock=a.stationary_step()
                row=dict(index=index,frame=clock.frame,timestamp_s=clock.timestamp_s)
                log.write(json.dumps(row)+'\n');log.flush()
                r['observation_completed']=index+1
        r['observation_end_frame']=a.clock().frame;r['observation_end_time']=a.clock().timestamp_s
    except Exception:r['errors'].append(traceback.format_exc())
    finally:
        if a is not None:
            try:a.emergency_brake()
            except Exception:r['errors'].append(traceback.format_exc())
            try:r['cleanup']=a.close()
            except Exception:r['errors'].append(traceback.format_exc())
            try:a.finish_observer()
            except Exception:r['errors'].append(traceback.format_exc())
            r['natural_color_counts']={v:sum(x['label']==v for x in a.rows) for v in ('RED','YELLOW','GREEN','UNLABELED')}
            r['roi_status_counts']={v:sum(x['roi_status']==v for x in a.rows) for v in set(x['roi_status'] for x in a.rows)}
            r['startup_completed']=a.startup_completed;r['callbacks']=dict(a.callback_counts)
            r['worker_error']=a.worker_error
            write_json(out/'tick-requests.json',a.tick_requests)
            try:
                if a.first_writer.ledger:
                    first=a.first_writer.ledger[0];r['first_image']=first
                    r['first_image_integrity']=a.first_writer.audit(first['frame'])
                    data=(a.first_writer.folder/first['file']).read_bytes()
                    with (a.first_writer.folder/'first-preview.png').open('xb') as f:
                        f.write(png_from_bgra(data,first['width'],first['height']))
                packets=a.front_folder/'packets.jsonl'
                rgb=[json.loads(l) for l in packets.read_text().splitlines() if json.loads(l)['kind']=='rgb'] if packets.exists() else []
                frames=[p['stamp']['frame'] for p in rgb]
                expected=range(r.get('observation_start_frame',0)+1,r.get('observation_end_frame',r.get('observation_start_frame',0))+1)
                r['rgb_valid_payloads']=len(rgb);r['rgb_frame_range']=[min(frames),max(frames)] if frames else None
                r['rgb_observation_frames']=sum(f in expected for f in frames)
                r['observation_missing_rgb_frames']=[f for f in expected if f not in set(frames)]
                r['rgb_frame_gaps']=[dict(after=x,before=y,missing=y-x-1) for x,y in zip(frames,frames[1:]) if y-x!=1]
            except Exception:r['errors'].append(traceback.format_exc())
        if before is not None:
            try:
                post=SessionObserver().snapshot('localhost');write_json(out/'post.json',post)
                r['restoration']=compare_snapshots(before,post)
            except Exception:r['errors'].append(traceback.format_exc())
        if (r['observation_completed']==1200 and r.get('rgb_observation_frames')==1200
            and not r.get('observation_missing_rgb_frames') and not r.get('rgb_frame_gaps')
            and r.get('first_image_integrity',{}).get('passed') and r.get('cleanup',{}).get('ok')
            and r.get('restoration',{}).get('ok') and not r['errors']):
            r['status']='COLLECTION_PASS_PENDING_SERVER_EXIT_AND_IMAGE_REVIEW'
        r['planned_evidence_bytes']=PLANNED_BYTES
        r['actual_evidence_bytes_before_result']=sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
        if r['actual_evidence_bytes_before_result']>BUDGET:
            r['errors'].append('TOTAL_EVIDENCE_BUDGET_EXCEEDED');r['status']='FAIL'
        r['finished_at']=now();write_json(out/'result.json',r)
    return r


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--target',required=True)
    args=p.parse_args();result=execute(args.output,args.target)
    print(json.dumps(result,indent=2));sys.exit(0 if result['status'].startswith('COLLECTION_PASS') else 1)

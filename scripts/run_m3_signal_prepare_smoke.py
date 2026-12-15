import sys,json,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.m3_signal_prepare_smoke import PrepareSmokeAdapter, normalize_json_structure
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots

def write(p,v):p.write_text(json.dumps(v,indent=2),encoding='utf-8')
def main():
 out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
 result=dict(status='FAIL',prepare_returned=False,actual_attempts=0,errors=[])
 a=PrepareSmokeAdapter(out)
 try:
  first=SessionObserver().snapshot('localhost');write(out/'fresh.json',first);validate_snapshot(first,expected_map=first['map'])
  if first['settings']['fixed_delta_seconds'] is not None:raise RuntimeError('Unexpected baseline')
  if first['map']!='Town02':SessionObserver().snapshot('localhost',prepare_town02=True)
  before=SessionObserver().snapshot('localhost');validate_snapshot(before);write(out/'baseline.json',before)
  a.connect();target=json.loads(Path('results/m3/m3signal-20260928-shadow-01/selected-target.json').read_text())
  candidates=a.inspect_target()
  match=[t for t in candidates if t['signal_id']==28]
  matched=len(match)==1 and normalize_json_structure(match[0])==normalize_json_structure(target)
  result['static_target_preflight']=dict(candidate_count=len(match),semantic_match=matched,actor_id=target['signal_id'],road=target['road'],lane=target['lane'],stop_s=target['stop_xodr_s'],geometry_count=len(target['lamp_world_points']))
  a.record('static_target_preflight','SUCCESS' if matched else 'EXCEPTION',**result['static_target_preflight'])
  if not matched:raise RuntimeError('Static target changed')
  config=json.loads(Path('results/m3/m3signal-20260928-shadow-01/scenario.json').read_text())['config'];write(out/'frozen-config.json',config)
  result['actual_attempts']=1;a.setup_signal(target);result['environment']=a.prepare(config);result['prepare_returned']=True;result['iterations']=a.iteration;a.safe()
 except Exception:result['errors'].append(traceback.format_exc())
 finally:
  result['group_ids_order']=a.group
  result['cleanup']=a.close()
  try:
   post=SessionObserver().snapshot('localhost');write(out/'post.json',post);result['restoration']=compare_snapshots(before,post)
  except Exception:result['errors'].append(traceback.format_exc())
  result['status']='PREPARE_PASS_PENDING_SERVER_EXIT' if result['prepare_returned'] and result['cleanup']['ok'] and not result['cleanup']['signal_restore_errors'] and result.get('restoration',{}).get('ok') else 'FAIL'
  write(out/'result.json',result);a.log.close()
 return 0 if result['status']=='PREPARE_PASS_PENDING_SERVER_EXIT' else 1
if __name__=='__main__':sys.exit(main())

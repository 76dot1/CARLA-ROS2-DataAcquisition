"""One frozen-policy replay; raw support reconstruction, saved face fits, no inference."""
import sys,json,time,hashlib
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_urban_lateral import observations,LateralTrack,POLICY
from autonomy.m3_urban_surface import rebuild
from autonomy.m3_raw import SensorMount
from autonomy.route import Route
from autonomy.types import Point

def lines(p):return [json.loads(l) for l in p.read_text().splitlines()]
def run(root,destination):
 root=Path(root);out=Path(destination);out.mkdir(parents=True,exist_ok=False)
 (out/'policy.json').write_text(json.dumps(POLICY,indent=2))
 plan=json.loads((root/'plan.json').read_text());d=json.loads(Path(plan['route_file']).read_text());route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in d['route']])
 folder=root/'temporal';sensor_ticks={r['frame']:r['sensor_estimate'] for r in lines(folder/'ticks.jsonl')}
 configs=json.loads((folder/'sensor-configs.json').read_text());packets={s:{p['stamp']['frame']:p for p in lines(folder/s/'packets.jsonl') if p['kind']=='radar'} for s in ('front','left')}
 detector={(r['frame'],r['direction']):r for r in lines(root/'analysis/samples.jsonl')};baseline=lines(root/'temporal-analysis/baseline.jsonl');byframe={}
 for r in baseline:byframe.setdefault(r['frame'],[]).append(r)
 tracker=LateralTrack(route);prep_s=0;update_s=0;write_s=0;started=time.perf_counter()
 with (out/'observations.jsonl').open('x') as sink,(out/'surface-inputs.jsonl').open('x') as diag:
  for frame,rows in sorted(byframe.items()):
   groups=[];rejections=[];t0=time.perf_counter()
   for row in rows:
    direction=row['direction'];identity=dict(row['identity'],direction=direction);ego=sensor_ticks[frame]['ego']
    e=NS(position=Point(**ego['position']),yaw_rad=ego['yaw_rad']);rad=configs[direction][1];mount=SensorMount(tuple(rad['mounting']['translation_m']),tuple(rad['mounting']['rotation_deg']))
    actual={c['candidate']['raw_detection_index']:c for c in detector[frame,direction]['candidates']};seen=set()
    for c in row['candidates']:
     key=tuple(c['point_ids'])
     if key in seen:continue
     seen.add(key)
     points,origin=rebuild(actual[c['candidate']['raw_detection_index']]['support'],packets[direction][frame],e,mount,identity)
     oo,rr=observations(c,points,origin,identity)
     if oo:groups.append(oo)
     if rr:rejections.append(dict(direction=direction,candidate=c['candidate']['raw_detection_index'],rejections=rr))
   prep_s+=time.perf_counter()-t0;t0=time.perf_counter();result=tracker.update(rows[0]['time'],groups,rows[0]['front_s']);elapsed=time.perf_counter()-t0;update_s+=elapsed
   record=dict(frame=frame,**result,update_s=elapsed);t0=time.perf_counter()
   sink.write(json.dumps(record,allow_nan=False)+'\n');sink.flush();diag.write(json.dumps(dict(frame=frame,groups=groups,rejections=rejections),allow_nan=False)+'\n');diag.flush();write_s+=time.perf_counter()-t0
   print(frame,result['state'],result['estimate']['gap'] if result['estimate'] else None,flush=True)
 (out/'cost.json').write_text(json.dumps(dict(wall_s=time.perf_counter()-started,raw_rebuild_saved_surface_validation_s=prep_s,state_update_s=update_s,file_write_s=write_s,surface_fitting='reused frozen baseline: total16.494120s; max258.980ms;85/1638 incomplete preserved',new_model_inference=0),indent=2))
if __name__=='__main__':run(*sys.argv[1:])

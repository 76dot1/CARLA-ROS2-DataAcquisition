"""Local installed carla.Map integration check; never creates Client or a server."""
import argparse,copy,hashlib,importlib.metadata,json,struct
from pathlib import Path
from types import SimpleNamespace
from run_m3_signal_recovery import write,load_target
from autonomy.adapters.m3_signal_route import canonical_signal_target,validate_signal_route
from autonomy.adapters.route_map_validation import validate_route_map


def main():
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--xodr',required=True);p.add_argument('--output',required=True)
 a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=False)
 import carla
 xodr=Path(a.xodr);m=carla.Map('Town02-local',xodr.read_text(encoding='utf-8'))
 old=load_target(a.source);before=copy.deepcopy(old)
 target=canonical_signal_target(m,old)
 write(out/'corrected-target.json',target);target=load_target(out/'corrected-target.json')
 assert old==before
 stops=[SimpleNamespace(transform=carla.Transform(carla.Location(*old['stop_world'])))]
 full=validate_signal_route(m,target,carla.Location,stops)
 checks=[]
 try:validate_route_map(m,old['route'],carla.Location,stops)
 except RuntimeError as ex:checks.append(dict(case='original failure reproduced',status='PASS',error=str(ex)))
 else:raise AssertionError('Original bad config unexpectedly accepted')
 mutations=[('road','road_id',999),('lane','lane_id',-1),('s','s',target['route'][0]['s']+1),
            ('position','x_m',target['route'][0]['x_m']+.3),('section','section_id',99),('junction','is_junction',True)]
 for label,key,value in mutations:
  bad=copy.deepcopy(target);bad['route'][0][key]=value;unchanged=copy.deepcopy(bad)
  try:validate_signal_route(m,bad,carla.Location,stops)
  except RuntimeError as ex:checks.append(dict(case=label+' rejected',status='PASS',error=str(ex)))
  else:raise AssertionError('Accepted bad '+label)
  assert bad==unchanged
 bad=copy.deepcopy(target);bad['route'][1],bad['route'][2]=bad['route'][2],bad['route'][1]
 try:validate_signal_route(m,bad,carla.Location,stops)
 except RuntimeError as ex:checks.append(dict(case='order rejected',status='PASS',error=str(ex)))
 else:raise AssertionError('Accepted bad order')
 requested=old['route'][0]['s']
 report=dict(status='PASS',api='local carla.Map only; Client/RPC=0',carla_version=importlib.metadata.version('carla'),
   binding_doc=carla.Map.get_waypoint_xodr.__doc__,xodr_path=str(xodr),xodr_sha256=hashlib.sha256(xodr.read_bytes()).hexdigest(),
   config_sha256=hashlib.sha256((out/'corrected-target.json').read_bytes()).hexdigest(),
   float32_requested_s=struct.unpack('f',struct.pack('f',requested))[0],generation=target['route_generation'],full_gate=full,
   offline_stops_scope='selected physical stop boundary; runtime additionally checks all traffic-light stop waypoints',rejections=checks)
 write(out/'offline-full-gate.json',report);print(json.dumps(report,indent=2))

if __name__=='__main__':main()

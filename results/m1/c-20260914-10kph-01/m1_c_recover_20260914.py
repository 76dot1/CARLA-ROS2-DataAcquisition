"""Restore saved session state on the restarted server; never drive or reload a map."""
import json
from datetime import datetime
from pathlib import Path
import sys
import carla
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.m1_adapter import settings_data
BASE=ROOT/'results/m1/c-20260914-10kph-01'
output=BASE/'recovery-result.json'
if output.exists():raise RuntimeError('Preserve recovery evidence')
before=json.loads((BASE/'session-before.json').read_text())
r={'status':'FAIL','scope':'restore saved state after server restart; no drive',
   'server_pid_windows':2408,'original_server_exit_code':3,
   'started_at':datetime.now().astimezone().isoformat()}
try:
    c=carla.Client(before['host'],2000);c.set_timeout(15)
    w=c.get_world()
    r['map']=w.get_map().name
    if r['map']!=before['original_map']:raise RuntimeError('Restart map differs; no reload attempted')
    r['actors']={p:[a.id for a in w.get_actors().filter(p)] for p in ('vehicle.*','walker.*','sensor.*')}
    if any(r['actors'].values()):raise RuntimeError('Existing actors; refusing restore')
    s=w.get_settings()
    for k,v in before['original_settings'].items():setattr(s,k,v)
    weather=w.get_weather()
    for k,v in before['original_weather'].items():setattr(weather,k,v)
    view=carla.Transform(carla.Location(**before['original_view']['location']),
                         carla.Rotation(**before['original_view']['rotation']))
    w.set_weather(weather);w.get_spectator().set_transform(view);w.apply_settings(s)
    actual=w.get_spectator().get_transform()
    r['settings']=settings_data(w.get_settings())
    r['settings_restored']=r['settings']==before['original_settings']
    r['weather']={k:getattr(w.get_weather(),k) for k in before['original_weather']}
    r['weather_restored']=all(abs(r['weather'][k]-v)<1e-5 for k,v in before['original_weather'].items())
    r['view_position_error_m']=actual.location.distance(view.location)
    r['view_angle_error_deg']=max(abs((getattr(actual.rotation,k)-getattr(view.rotation,k)+180)%360-180) for k in ('pitch','yaw','roll'))
    r['status']='RECOVERED' if r['settings_restored'] and r['weather_restored'] and r['view_position_error_m']<.001 and r['view_angle_error_deg']<.001 else 'FAIL'
except Exception as exc:r['error']=f'{type(exc).__name__}: {exc}'
r['finished_at']=datetime.now().astimezone().isoformat()
output.write_text(json.dumps(r,indent=2,allow_nan=False),encoding='utf-8')
print(json.dumps(r))
sys.exit(0 if r['status']=='RECOVERED' else 1)

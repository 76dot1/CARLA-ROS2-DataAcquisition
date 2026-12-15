"""One approved C run and session restoration; no retry or controller changes."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import carla

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.m1_adapter import settings_data

BASE=ROOT/'results/m1/c-20260914-10kph-01'
BASE.mkdir(exist_ok=False)
RUN=BASE/'run'
HOST='172.29.80.1'
def save(name,data):
    (BASE/name).write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf-8')
def pose(t):
    return {'location':{k:getattr(t.location,k) for k in ('x','y','z')},
            'rotation':{k:getattr(t.rotation,k) for k in ('pitch','yaw','roll')}}
def hashes():
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in ('src','config','scripts','tests')
            for p in sorted((ROOT/folder).rglob('*'))
            if p.is_file() and p.suffix in ('.py','.json','.ps1')}

c=carla.Client(HOST,2000)
c.set_timeout(30)
w=c.get_world()
if any(w.get_actors().filter(pattern) for pattern in ('vehicle.*','walker.*','sensor.*')):
    raise RuntimeError('Refusing map change with existing actors')
if c.get_client_version()!='0.9.16' or c.get_server_version()!='0.9.16':
    raise RuntimeError('Version mismatch')
original_map=w.get_map().name
short=original_map.rsplit('/',1)[-1]
available=c.get_available_maps()
restore_map=next(m for m in available if m.rsplit('/',1)[-1]==short)
town02=next(m for m in available if m.rsplit('/',1)[-1]=='Town02')
original_settings=w.get_settings()
original_weather=w.get_weather()
original_view=w.get_spectator().get_transform()
before=hashes()
free=shutil.disk_usage(BASE).free
if free<1024**3:raise RuntimeError('Less than 1GiB free for C run')
weather_keys=('cloudiness','precipitation','precipitation_deposits','wind_intensity',
              'sun_azimuth_angle','sun_altitude_angle','fog_density','fog_distance',
              'fog_falloff','wetness','scattering_intensity','mie_scattering_scale',
              'rayleigh_scattering_scale','dust_storm')
weather_before={k:getattr(original_weather,k) for k in weather_keys}
session={'started_at':datetime.now().astimezone().isoformat(),'host':HOST,
         'original_map':original_map,'restore_map_identifier':restore_map,
         'original_settings':settings_data(original_settings),
         'original_weather':weather_before,'original_view':pose(original_view),
         'code_hashes':before,'free_before_bytes':free,'drive_attempts':0,
         'server_pid_windows':33056,'status':'NOT_RUN'}
save('session-before.json',session)
try:
    if short!='Town02':w=c.load_world(town02)
    save('town02-before.json',{'map':w.get_map().name,'settings':settings_data(w.get_settings()),
                             'view':pose(w.get_spectator().get_transform())})
    command=[sys.executable,'-B',str(ROOT/'scripts/run_m1.py'),'--host',HOST,
             '--output',str(RUN),'--speed-kmh','10','--capture']
    session['command']=command
    session['drive_attempts']=1
    save('session-started.json',session)
    print('C RUN START: 10km/h, capture ON, one attempt',flush=True)
    result=subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
    (BASE/'stdout.log').write_text(result.stdout,encoding='utf-8')
    (BASE/'stderr.log').write_text(result.stderr,encoding='utf-8')
    session['drive_exit_code']=result.returncode
    session['status']='PASS' if result.returncode==0 else 'FAIL'
    print(result.stdout,flush=True)
    if result.stderr:print(result.stderr,file=sys.stderr,flush=True)
except Exception as exc:
    session['status']='FAIL'
    session['error']=f'{type(exc).__name__}: {exc}'
finally:
    restored={'ok':False}
    try:
        w=c.get_world()
        actors=w.get_actors()
        remaining={pattern:[a.id for a in actors.filter(pattern)]
                   for pattern in ('vehicle.*','walker.*','sensor.*')}
        restored['remaining_before_map_restore']=remaining
        if any(remaining.values()):
            raise RuntimeError('Actors remain: refusing map reload to hide cleanup failure')
        if w.get_map().name.rsplit('/',1)[-1]!=short:w=c.load_world(restore_map)
        w.set_weather(original_weather)
        w.get_spectator().set_transform(original_view)
        w.apply_settings(original_settings)
        view=w.get_spectator().get_transform()
        restored.update(map=w.get_map().name,settings=settings_data(w.get_settings()),
                        view=pose(view),weather={k:getattr(w.get_weather(),k) for k in weather_keys})
        restored['map_restored']=restored['map'].rsplit('/',1)[-1]==short
        restored['settings_restored']=restored['settings']==session['original_settings']
        restored['weather_restored']=all(abs(restored['weather'][k]-v)<1e-5 for k,v in weather_before.items())
        restored['view_position_error_m']=view.location.distance(original_view.location)
        restored['view_angle_error_deg']=max(abs((getattr(view.rotation,k)-getattr(original_view.rotation,k)+180)%360-180)
                                             for k in ('pitch','yaw','roll'))
        restored['ok']=(restored['map_restored'] and restored['settings_restored'] and restored['weather_restored']
                        and restored['view_position_error_m']<.001 and restored['view_angle_error_deg']<.001)
    except Exception as exc:restored['error']=f'{type(exc).__name__}: {exc}'
    session['restoration']=restored
    session['code_unchanged']=before==hashes()
    session['free_after_bytes']=shutil.disk_usage(BASE).free
    session['finished_at']=datetime.now().astimezone().isoformat()
    if not restored['ok'] or not session['code_unchanged']:session['status']='FAIL'
    save('session-result.json',session)
    print(json.dumps({'session_status':session['status'],'restoration':restored,'code_unchanged':session['code_unchanged']}),flush=True)
sys.exit(0 if session['status']=='PASS' else 1)

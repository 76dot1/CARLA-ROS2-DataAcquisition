"""One unchanged CLI invocation after externally recorded screen/user gates."""
from pathlib import Path
from datetime import datetime,timezone
import _thread,hashlib,json,os,runpy,sys,threading,time,traceback
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];os.chdir(ROOT)
policy=sys.argv[1];assert policy in ('baseline','candidate')
OUT=ROOT/f'results/m3/m3pi-20261011-straight-{policy}-01-checks'
RUN=ROOT/f'results/m3/m3pi-20261011-straight-{policy}-01'
sys.path.insert(0,str(ROOT/'src'))
from autonomy.pi_trial_io import write_json_new
def read(p):return json.loads(p.read_text('utf-8-sig'))
for n,h in read(HERE/'source-manifest-before.json').items():
 if hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h:raise RuntimeError('SOURCE_CHANGED: '+n)
assert read(OUT/'final-preflight.json')['Status']=='PASS_READY_FOR_ONE_RUN'
assert read(OUT/'user-ready-before-drive.json')['ready'] is True
if policy=='candidate':assert read(HERE/'baseline-gate.json')['status']=='BASELINE_VALID_FOR_COMPARISON'
if RUN.exists():raise RuntimeError('OUTPUT_ALREADY_EXISTS')
receipt=dict(scope='ONE_AUTHORIZED_STRAIGHT_'+policy.upper(),runner_invoked=0,watchdog_fired=False,
 timeout_s=300,pid=os.getpid(),python=sys.executable,started_utc=datetime.now(timezone.utc).isoformat())
write_json_new(OUT/'actual-started.json',receipt)
def interrupt():receipt['watchdog_fired']=True;_thread.interrupt_main()
timer=threading.Timer(300,interrupt);timer.daemon=True;started=time.monotonic();code=1
try:
 sys.argv=[str(ROOT/'scripts/run_m3_pi_straight.py'),'--config',f'config/m3_pi_straight_{policy}.json','--output',str(RUN),'--actual-authorized','--host','127.0.0.1','--port','2000','--connect-timeout','30']
 receipt['argv']=sys.argv;receipt['runner_invoked']=1;write_json_new(OUT/'invocation.json',receipt)
 timer.start();runpy.run_path(sys.argv[0],run_name='__main__');code=0
except SystemExit as ex:code=ex.code if isinstance(ex.code,int) else 1
except BaseException:receipt['wrapper_exception']=traceback.format_exc();traceback.print_exc()
finally:
 timer.cancel();receipt.update(exit_code=code,wall_s=time.monotonic()-started,finished_utc=datetime.now(timezone.utc).isoformat())
 write_json_new(OUT/'runner-receipt.json',receipt)
sys.exit(code)

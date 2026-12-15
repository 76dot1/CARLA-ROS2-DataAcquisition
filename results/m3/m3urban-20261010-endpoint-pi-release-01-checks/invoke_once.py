"""Single authorized unchanged runner invocation; interrupt, never force-kill."""
from pathlib import Path
import _thread
from datetime import datetime, timezone
import hashlib
import json
import os
import runpy
import sys
import threading
import time
import traceback

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
os.chdir(ROOT)
RUN=ROOT/'results/m3/m3urban-20261010-endpoint-pi-release-01'
receipt=dict(scope='ONE_AUTHORIZED_PI_CANDIDATE_ACTUAL',runner_invoked=0,watchdog_fired=False,
    timeout_s=300,pid=os.getpid(),python=sys.executable,started_utc=datetime.now(timezone.utc).isoformat())
manifest=json.loads((OUT/'source-manifest-before.json').read_text('utf-8'))
for name,digest in manifest.items():
    if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:raise RuntimeError('SOURCE_CHANGED: '+name)
gate=json.loads((OUT/'final-preflight.json').read_text('utf-8-sig'))
assert gate['Status']=='PASS_READY_FOR_ONE_RUN'
assert hashlib.sha256((OUT/'evaluation-criteria.json').read_bytes()).hexdigest()==gate['CriteriaSha256']
if RUN.exists():raise RuntimeError('OUTPUT_ALREADY_EXISTS')
with (OUT/'actual-started.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
def interrupt():
    receipt['watchdog_fired']=True
    _thread.interrupt_main()
timer=threading.Timer(300,interrupt);timer.daemon=True
started=time.monotonic();code=1
try:
    sys.argv=[str(ROOT/'scripts/run_m3_urban_ego.py'),str(RUN),'--config','config/m3_urban_ego_endpoint_pi_release.json']
    receipt['argv']=sys.argv;receipt['runner_invoked']=1
    with (OUT/'invocation.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    timer.start()
    runpy.run_path(sys.argv[0],run_name='__main__')
    code=0
except SystemExit as ex:
    code=ex.code if isinstance(ex.code,int) else 1
except BaseException:
    receipt['wrapper_exception']=traceback.format_exc();traceback.print_exc()
finally:
    timer.cancel();receipt['exit_code']=code;receipt['wall_s']=time.monotonic()-started
    receipt['finished_utc']=datetime.now(timezone.utc).isoformat()
    with (OUT/'runner-receipt.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
sys.exit(code)

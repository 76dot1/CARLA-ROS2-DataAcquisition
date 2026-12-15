"""One bounded foreground WSL session; read-only networking, no services."""
import datetime
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import time

out=Path(sys.argv[1])
MAX_SECONDS=int(sys.argv[2])
if not 1 <= MAX_SECONDS <= 1800:raise ValueError("BOUNDED_LIFETIME_REQUIRED")
started=time.monotonic()
utc=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
identity={'pid':os.getpid(),'parent_pid':os.getppid(),'started_utc':utc(),
          'proc_start_ticks':Path('/proc/self/stat').read_text().split()[21],
          'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
          'distribution':os.environ.get('WSL_DISTRO_NAME'),'max_lifetime_s':MAX_SECONDS}
def save(name,value):
    pending=out/(name+'.partial')
    with pending.open('x',encoding='utf8') as f:json.dump(value,f,indent=2)
    pending.rename(out/name)
def finish(reason,code):
    save('linux-exit.json',dict(identity,ended_utc=utc(),reason=reason,exit_code=code,
         elapsed_s=time.monotonic()-started,foreground_returning=True))
    raise SystemExit(code)
signal.signal(signal.SIGALRM,lambda *_:finish('MAX_LIFETIME',124))
signal.alarm(MAX_SECONDS)
commands=[]
def run(args):
    entry={'argv':args,'start_utc':utc()}
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=10)
        entry.update(exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr)
    except (OSError,subprocess.TimeoutExpired) as e:
        entry.update(exit_code=None,error=str(e),stdout='',stderr='')
    entry['end_utc']=utc();commands.append(entry)
    return entry
try:
    addresses=run(['ip','-j','-4','address','show'])
    routes=run(['ip','-j','-4','route','show'])
    mode=run(['wslinfo','--networking-mode'])
    if addresses['exit_code']!=0 or routes['exit_code']!=0:
        raise RuntimeError('LINUX_ADDRESS_OR_ROUTE_QUERY_FAILED')
    addr=json.loads(addresses['stdout']);route=json.loads(routes['stdout'])
    defaults=[r for r in route if r.get('dst')=='default' and r.get('gateway')]
    if len(defaults)!=1:raise RuntimeError('SINGLE_DEFAULT_GATEWAY_NOT_VERIFIED')
    host_route=run(['ip','-j','-4','route','get',defaults[0]['gateway']])
    if host_route['exit_code']!=0:raise RuntimeError('HOST_ROUTE_QUERY_FAILED')
    save('linux-network.json',dict(identity,status='COLLECTED_HOLDING',observed_utc=utc(),
         addresses=addr,routes=route,host_route=json.loads(host_route['stdout']),
         networking_mode=mode['stdout'].strip() if mode['exit_code']==0 else 'UNKNOWN',commands=commands))
    print('NETWORK_COLLECTED_HOLDING',flush=True)
except Exception as e:
    save('linux-network.json',dict(identity,status='NETWORK_NOT_VERIFIED',error=str(e),commands=commands))
    finish('COLLECTION_FAILED',2)
while True:
    remaining=MAX_SECONDS-(time.monotonic()-started)
    if remaining<=0:finish('MAX_LIFETIME',124)
    ready,_,_=select.select([sys.stdin],[],[],remaining)
    if not ready:finish('MAX_LIFETIME',124)
    message=sys.stdin.readline()
    save('stop-request.json',{'received_utf8_bytes':list(message.encode('utf8')),'utc':utc()})
    if message=='STOP\n':finish('OWNER_STOP',0)
    if not message:finish('OWNER_PIPE_CLOSED',3)
    finish('UNEXPECTED_OWNER_MESSAGE',4)

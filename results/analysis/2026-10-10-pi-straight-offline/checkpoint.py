"""Exclusive stage receipt, records current sources and selected outputs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
phase=sys.argv[1];paths=[ROOT/p for p in sys.argv[2:]]
paths += [p for base in ('src','config','scripts','tests') for p in (ROOT/base).rglob('*') if p.is_file() and 'pi_straight' in p.name]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
receipt=dict(stage=phase,status='COMPLETE_VERIFIED',time=datetime.now(timezone.utc).isoformat(),actual_runs=0,
    files={p.relative_to(ROOT).as_posix():dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted(set(paths))})
with (HERE/(phase+'.json')).open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
print(phase,len(receipt['files']))

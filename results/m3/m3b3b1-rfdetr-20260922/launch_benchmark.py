from pathlib import Path
import subprocess,sys,json
O=Path(__file__).parent
with (O/'benchmark.log').open('xb') as f:
 p=subprocess.run([sys.executable,'-B','scripts/benchmark_m3_rfdetr.py','--output',str(O)],stdout=f,stderr=subprocess.STDOUT)
with (O/'benchmark-exit.json').open('x') as f:json.dump(dict(exit_code=p.returncode),f)
print('BENCHMARK_EXIT',p.returncode);sys.exit(p.returncode)

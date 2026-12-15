from pathlib import Path
import json,subprocess,sys
O=Path(__file__).parent
items=json.loads((O/'selected-packages.json').read_text())
(O/'requirements-resolved.txt').write_text(''.join(x['name']+'=='+x['version']+'\n' for x in items))
args=[sys.executable,'-m','pip','--isolated','install','--only-binary=:all:','--extra-index-url','https://download.pytorch.org/whl/cu128','--report',str(O/'pip-installed.json'),'-r',str(O/'requirements-resolved.txt')]
with (O/'pip-install.log').open('xb') as f:r=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT)
print('INSTALL_EXIT',r.returncode,flush=True)
if r.returncode:sys.exit(r.returncode)
with (O/'inference-freeze.txt').open('xb') as f:subprocess.run([sys.executable,'-m','pip','freeze'],stdout=f,check=True)
r=subprocess.run([sys.executable,'-m','pip','check'],capture_output=True,text=True)
(O/'pip-check.log').write_text(r.stdout+r.stderr)
print(r.stdout,r.stderr);sys.exit(r.returncode)

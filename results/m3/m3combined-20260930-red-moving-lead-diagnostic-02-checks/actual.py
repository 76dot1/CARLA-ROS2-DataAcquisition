from pathlib import Path
import subprocess,json,sys,datetime
c=Path(__file__).parent
out='results/m3/m3combined-20260930-red-moving-lead-diagnostic-02'
assert not Path(out).exists()
cmd=[sys.executable,'-B','scripts/run_m3_combined_red.py',out,'--host','172.29.80.1','--weights','/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth','--scenario','config/m3_combined_red_scenario.json']
(c/'invocation.json').write_text(json.dumps(cmd,indent=2))
with (c/'runtime.log').open('x') as f:
 r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
(c/'client-exit.json').write_text(json.dumps(dict(exit_code=r.returncode,ended_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())))
print('runner exit',r.returncode)

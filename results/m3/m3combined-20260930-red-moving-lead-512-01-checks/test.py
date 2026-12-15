import os,sys,subprocess,json
from pathlib import Path
c=Path(__file__).parent
os.environ['PYTHONPATH']='src:tests'
names=['test_m3_detector_input','test_m3_combined_red.RedTests','test_m3_combined_runner','test_m3_rfdetr','test_m3_lead_loss_evidence']
with (c/'wsl-tests.log').open('x') as f:r=subprocess.run([sys.executable,'-B','-m','unittest',*names],stdout=f,stderr=subprocess.STDOUT)
print((c/'wsl-tests.log').read_text());sys.exit(r.returncode)

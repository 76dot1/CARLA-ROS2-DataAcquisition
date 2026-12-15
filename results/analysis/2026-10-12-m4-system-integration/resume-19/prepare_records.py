"""Fresh authorization records; no process launch or CARLA imports."""
import hashlib,json
from pathlib import Path
ROOT=Path.cwd(); HERE=Path(__file__).resolve().parent; OLD=HERE.parent/'resume-16'
def write(name,value):
    with (HERE/name).open('x',encoding='utf8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
run='m4sr-20261013-town02-follow-19'
instruction=hashlib.sha256((HERE/'user-instruction.txt').read_bytes()).hexdigest()
write('request-scope.json',dict(run_id=run,approval_id='m4-resume19',instruction_sha256=instruction,
    observation_answer='이번 FOLLOW 시험을 관찰할 준비가 됐습니다',
    max_server_starts=1,max_driving_attempts=1,apply_requests=1,automatic_retry=0))
a=json.loads((OLD/'approval-pending-diagnostics.json').read_text(encoding='utf-8-sig'))
for k in ('observation_confirmation_waiver','max_positive_throttle_applications'):a.pop(k)
a.update(approval_id='m4-resume19',run_id=run,scope='FOLLOW',observation_ready=True,
    observation_status='CURRENT_USER_CONFIRMED',normal_driving_authorized=True,max_driving_attempts=1,
    saved_rgb_warmup_iterations=0,instruction_sha256=instruction,
    authorization='Fresh resume19 instruction and current observation readiness; one FOLLOW attempt; no reused receipts.')
write('approval-pending-diagnostics.json',a)
for name in ('invoke-admin.ps1','readback.ps1','run-once.ps1'):
    s=(OLD/name).read_text(encoding='utf-8-sig')
    s=s.replace('m4sr-20261013-town02-brake-only-16',run).replace('resume16-user-town02-brake-only','resume19-user-town02-follow')
    s=s.replace('DrivingBudget=0;PositiveThrottleBudget=0','DrivingBudget=1;PositiveThrottleScope=\'NORMAL_FOLLOW_WITH_READBACK_ONLY\'')
    if name=='run-once.ps1':
        s=s.replace(" $sources=Get-Content", " if((Get-Content (Join-Path $PSScriptRoot 'preflight-assessment.json') -Raw|ConvertFrom-Json).status -cne 'PASS'){throw 'PREFLIGHT_NOT_PASSED'}\n $sources=Get-Content")
    with (HERE/name).open('x',encoding='utf8') as f:f.write(s)

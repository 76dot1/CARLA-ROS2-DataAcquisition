"""Post-run report extraction only. Does not change the frozen evaluator or raw files."""
from pathlib import Path
import hashlib,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[3]
PAIR=ROOT/'results/m3/m3pi-20261011-straight-pair-04-checks'
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def new(p,x):
    with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def lines(p):return [json.loads(x) for x in p.read_text('utf-8').splitlines()]
j=read(PAIR/'comparison.json');manifest=read(PAIR/'source-manifest-v2.json')
assert all(sha(ROOT/p)==h for p,h in manifest.items())
assert not j['comparison']['reasons'] and j['comparison']['status']=='FAIL'
summary={};images={}
for policy in ('baseline','candidate'):
    raw=ROOT/f'results/m3/m3pi-20261011-straight-{policy}-05';checks=raw.with_name(raw.name+'-checks')
    result=read(raw/'result.json');metrics=j[policy];gate=read(checks/'completion-gate.json')
    life=read(checks/'lifecycle.json');runner=read(checks/'runner-receipt.json')
    assert metrics['conditions']=='VALID' and not gate['reasons'] and life['Status']=='SERVER_EXIT_PASS' and runner['exit_code']==0
    rows=lines(raw/'control.jsonl');sensor=lines(raw/'sensor-states.jsonl');origin=metrics['origin']
    first_ready=next(x for x in sensor if x['status']=='READY')
    # Startup has no endpoint cap: omit it, rather than inventing a cap value.
    endpoint_start=next(x for x in rows if x['mode']=='ENDPOINT_STOP' or
                        ('endpoint' in x['caps'] and x['caps']['endpoint']<result['plan']['request_mps']))
    counts=dict(rows=len(rows),command_attempts=result['command_attempts'],command_returns=result['command_returns'],
        completed_cycles=result['completed_cycles'],collisions=len(result['cleanup']['collisions']),
        control_invalid=sum(x['command']['stamp']['valid'] is not True for x in rows),
        abort=sum(bool(x['abort']) for x in rows),safety_stop=sum(x['mode']=='SAFETY_STOP' for x in rows))
    assert counts['control_invalid']==counts['abort']==counts['collisions']==0
    summary[policy]=dict(run_id=raw.name,functional='FUNCTIONAL_PASS',measurement_validity=metrics['conditions'],counts=counts,
        first_sensor_ready=first_ready['clock'],first_positive_throttle=origin,distance_end=result['measurement']['distance_end'],
        time_end=result['measurement']['time_end'],endpoint_deceleration=dict(frame=endpoint_start['frame'],relative_s=endpoint_start['time']-origin['time'],progress_m=endpoint_start['progress_m']),
        endpoint=result['endpoint_evaluation'],min_body_margin_m=metrics['min_whole_body_margin_m'],runner_wall_s=runner['wall_s'],
        runner_started=runner['started'],runner_finished=runner['finished'],connection_status={p:result['connection'][p]['status'] for p in ('pre','adapter','post')},
        connection_requested=result['connection']['requested'],server_lifecycle=life['Status'],runner_exit=runner['exit_code'],
        server_exit=life['ServerExitCode'],supervisor_exit=life['SupervisorExitCode'],
        all_run_peak_kmh=dict(sensor=max(x['sensor_speed_mps']*3.6 for x in rows),gt=max(x['evaluation_only']['ego']['speed_mps']*3.6 for x in rows)),
        fixed_windows=metrics['windows'],absolute_checks=metrics['absolute_checks'])
    inventory=lines(raw/'front/images/inventory.jsonl')
    frame=min([x for x in inventory if x['frame']>=origin['frame']],key=lambda x:abs(x['timestamp_s']-origin['time']-1.5))
    source=raw/'front/images'/frame['file'];data=source.read_bytes();assert hashlib.sha256(data).hexdigest()==frame['sha256']
    image=Image.frombytes('RGBA',(frame['width'],frame['height']),data,'raw','BGRA').convert('RGB')
    image_path=PAIR/(policy+'-front-frame.png');assert not image_path.exists();image.save(image_path)
    images[policy]=dict(source=source.relative_to(ROOT).as_posix(),source_sha256=frame['sha256'],frame=frame['frame'],
        simulation_time=frame['timestamp_s'],relative_time=frame['timestamp_s']-origin['time'],output=image_path.relative_to(ROOT).as_posix(),
        scope='Exact BGRA decoding, no content edit. Sensor frame; not full-run video.')
new(PAIR/'visual-evidence.json',images)
servers=[]
for rid in ('baseline-04','baseline-05','candidate-05'):
    stem=ROOT/f'results/m3/m3pi-20261011-straight-{rid}';check=stem.with_name(stem.name+'-checks');server=stem.with_name(stem.name+'-server')
    receipt=read(server/'server-started.json');prep=read(check/'preparation-invocation/gate.json');life=read(check/'lifecycle.json')
    servers.append(dict(run_id=stem.name,pid=receipt['ServerPid'],created_utc=receipt['CreatedAt'],preparation_seconds=prep['Last']['AgeSeconds'],
        preparation_status=prep['Status'],rpc_precheck=read(check/'server-precheck.json')['status'],runner_attempts=int((check/'actual-started.json').exists()),
        server_exit=life['ServerExitCode'],supervisor_exit=life['SupervisorExitCode']))
counts=dict(server_starts=len(list(PAIR.glob('server-attempt-*.json'))),runner_attempts=len(list(PAIR.glob('runner-attempt-*.json'))),
    baseline_actual=1,candidate_actual=1,preparation_calls=3,rpc_prechecks=3,confirmed_infrastructure_retry=1,performance_retry=0,force_kill=0,wm_close=3)
assert counts['server_starts']==3 and counts['runner_attempts']==2
assessment=dict(termination='A_VALID_COMPARISON_COMPLETE',experiment='VALID_COMPARISON',
    infrastructure='FINAL_PAIR_PASS_AFTER_ONE_RECOVERED_WINDOW_TIMESTAMP_ERROR',baseline_functional='FUNCTIONAL_PASS',
    candidate_functional='FUNCTIONAL_PASS',candidate_performance='CANDIDATE_FAIL',lifecycle='SERVER_EXIT_PASS_BOTH_RUNS',counts=counts,
    servers=servers,runs=summary,comparison=j['comparison'],candidate_failed_absolute=[k for k,v in j['candidate']['absolute_checks'].items() if not v],
    tracking_checks_passed=sum(j['comparison']['tracking_checks'].values()),tracking_checks_total=8,candidate_default_adopted=False,
    default_policy='baseline',original_source_files_unchanged=308,actual_source_manifest_count=len(manifest),visual_evidence=images,
    remote_main='NOT_VERIFIED',statistical_claim='ONE_PAIR_ONLY')
new(PAIR/'final-assessment.json',assessment)
raw_hashes={p.relative_to(ROOT).as_posix():sha(p) for policy in ('baseline','candidate')
            for p in (ROOT/f'results/m3/m3pi-20261011-straight-{policy}-05').rglob('*') if p.is_file()}
new(PAIR/'raw-manifest.json',raw_hashes)
print(json.dumps(dict(counts=counts,failed_absolute=assessment['candidate_failed_absolute'],tracking_passed=assessment['tracking_checks_passed'],
    rows={k:v['counts'] for k,v in summary.items()},servers=servers,raw_files=len(raw_hashes)),ensure_ascii=False,indent=2))

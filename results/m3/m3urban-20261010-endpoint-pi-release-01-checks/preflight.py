"""Read-only source checks and offline connection tests before one approved actual."""
from pathlib import Path
import hashlib,json,os,sys,tempfile,unittest,subprocess
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
os.chdir(ROOT);sys.path[:0]=[str(ROOT/n) for n in ('src','scripts','tests')]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,x):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False)
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,encoding='utf-8')
prior=ROOT/'results/analysis/2026-10-10-pi-integral-release-offline'
before=read(prior/'before.json');after=read(prior/'preservation-after.json')
expected=dict(before['files']);expected.update(after['source_hashes_after'])
for e in read(prior/'documentation-edits.json'):expected[e['path']]=e['new_sha256']
changes=[n for n,h in expected.items() if sha(ROOT/n)!=h];assert not changes,changes
assert git('rev-parse','HEAD').strip()==after['HEAD']
assert git('status','--porcelain=v1','--untracked-files=all')==after['status_after']
for name,digest in read(prior/'output-manifest.json').items():assert sha(prior/name)==digest,name
names=set(expected)
for d in ['src','scripts','config','tests','docs','results/analysis/2026-10-10-pi-integral-release-offline']:
    names.update(p.relative_to(ROOT).as_posix() for p in (ROOT/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
save('before.json',dict(HEAD=after['HEAD'],status=git('status','--porcelain=v1','--untracked-files=all'),staged=git('diff','--cached','--name-only'),
                      locks=[p.relative_to(ROOT).as_posix() for p in (ROOT/'.git').rglob('*.lock')],files={n:sha(ROOT/n) for n in sorted(names)},remote_main='NOT_VERIFIED'))
source={p.relative_to(ROOT).as_posix():sha(p) for d in ('src','scripts','config','tests') for p in (ROOT/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
save('source-manifest-before.json',source)
for n in ('PROJECT.md','STATUS.md','NEXT_ACTIONS.md','CHATGPT_HANDOFF.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md'):
    p=HERE/'documents-before'/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
baseline=read(ROOT/'config/m3_urban_ego_endpoint.json');plan=read(ROOT/'config/m3_urban_ego_endpoint_pi_release.json')
assert plan==dict(baseline,controller_integral_policy='release_positive_on_target')
assert baseline==read(ROOT/'results/m3/m3urban-20261010-endpoint-01/scenario.json')
old=read(ROOT/'results/m3/m3urban-20261010-endpoint-01-checks/source-manifest-after.json')
actual_differences=[n for n,h in old.items() if sha(ROOT/n)!=h]
assert set(actual_differences)=={'src/autonomy/controller.py','scripts/run_m3_urban_ego.py'},actual_differences
temp=HERE/'offline-temp';temp.mkdir(exist_ok=False);tempfile.tempdir=str(temp)
for k in ('TEMP','TMP','TMPDIR'):os.environ[k]=str(temp)
with (HERE/'candidate-wiring-tests.log').open('x',encoding='utf-8') as stream:
    r=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_controller_integral_release'))
assert r.wasSuccessful() and r.testsRun==27 and not r.skipped
save('offline-precheck.json',dict(status='PASS',files_since_offline_unchanged=len(expected),prior_baseline_exact_commands=3341,prior_regression_pass=465,
    current_wiring_test_total=27,failures=len(r.failures),errors=len(r.errors),skipped=len(r.skipped),python=sys.version,executable=sys.executable,
    source_files=len(source),source_changes_since_baseline_actual=actual_differences,actual_runs=0,external_runtime_loaded=[n for n in ('carla','torch','rclpy','rfdetr') if n in sys.modules]))
criteria=dict(status='FROZEN_BEFORE_ACTUAL',at_utc=datetime.now(timezone.utc).isoformat(),source_report='docs/M3_URBAN_PI_INTEGRAL_RELEASE_OFFLINE_2026-10-10.md',
    source_report_sha256=sha(ROOT/'docs/M3_URBAN_PI_INTEGRAL_RELEASE_OFFLINE_2026-10-10.md'),run_id='m3urban-20261010-endpoint-pi-release-01',
    baseline='m3urban-20261010-endpoint-01',policy='release_positive_on_target',policy_json_key='controller_integral_policy',candidate_config_sha256=sha(ROOT/'config/m3_urban_ego_endpoint_pi_release.json'),
    scope='initial contiguous normal CRUISE from first applied positive throttle, route s in [0,40.1] m with final target 20 km/h; whole-run peaks also reported',
    comparable='must cover the same initial route segment without earlier signal intervention; otherwise NOT_COMPARABLE, never PASS',
    gt_peak_limit_kmh=21.,sensor_peak_limit_kmh=21.,max_excess_kmh=1.,gt_exceed_zoh_limit_s=1.,
    zoh='sum timestamp[n+1]-timestamp[n] for in-scope GT[n]>20; no extrapolated duration after final recorded row; also report first-to-last observed span',
    reach='simulation timestamp of first GT>=20 minus simulation timestamp of first NORMAL applied throttle>0',reach_limit_s=5.,
    tracking='sample MAE and RMSE of GT-target from first GT>=20 to last in-scope row; each run aligned to its own first reach; no reach is FAIL, not empty PASS',
    mae_limit_kmh=1.396892,rmse_limit_kmh=1.514676,tracking_round_decimals=6,
    unnecessary_brake='normal initial segment: brake>0 while both sensor and GT <= target-0.5 km/h; report samples and contiguous episodes',unnecessary_brake_limit=0,
    switch='direct adjacent-row throttle>0 to brake>0 or reverse; neutral zero is not a switch; no magnitude deadband',minimum_positive_command_exclusive=0.,
    switch_window='[t,t+1 second) in simulation time, timestamp of second row of the pair',max_switches_per_window_exclusive=4,
    episode_switch='sensor>=target contiguous episode, entering and leaving boundary transitions combined <=2',max_episode_boundary_switches=2,
    settling='diagnostic only: first interval within target +/-0.5 km/h for >=1s, NOT_SETTLED vs NOT_EXERCISED distinguished; not additional adoption gate',
    signals='each A/B RED normal STOP_SIGNAL, sensor/GT<=0.2m/s continuously>=1s; distinct fresh GREEN2 and restart; neither red artificially forced; missing required event NOT_EXERCISED',
    corridor_min_m=.4,route='unchanged road5 -> road224/junction188 -> road8,213 points; existing whole-body guard',
    endpoint=dict(each_planar_distance_max_m=.5,each_abs_remaining_max_m=.5,each_speed_max_mps=.2,continuous_hold_min_s=1.,normal_braking=True,AB_passed=True),
    zero_required=['collision','observed red violation','control INVALID','ABORT'],lifecycle='command attempt/return/completion match, cleanup/restoration OK, runner/server exit0, ports free',
    max_runs=1,baseline_new_runs=0,max_control_ticks=2400,wall_watchdog_s=300,cleanup_server_grace_s=60,
    outcomes=dict(A='CANDIDATE ACTUAL PASS',B='FUNCTIONAL PASS / CONTROL CRITERIA FAIL',C='ACTUAL FAIL',D='BLOCKED / NOT_EXERCISED'),
    no_new_overspeed_clamp=True,no_runtime_or_logging_changes=True)
save('evaluation-criteria.json',criteria)
print(json.dumps(dict(status='PASS_OFFLINE_PREFLIGHT',source_files=len(source),wiring_tests=27,baseline_hash_changes=actual_differences,criteria_sha256=sha(HERE/'evaluation-criteria.json')),indent=2))

"""Preserve the observed precheck failure; no simulator/network operations."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.metadata,json,os,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'src'))
from autonomy.pi_trial_io import write_json_new
BASE=ROOT/'results/m3/m3pi-20261010-straight-baseline-01-checks'
SERVER=ROOT/'results/m3/m3pi-20261010-straight-baseline-01-server'
def read(p):return json.loads(p.read_text('utf-8-sig'))
message='RuntimeError: time-out of 30000ms while waiting for the simulator, make sure the simulator is ready and connected to localhost:2000'
failure=dict(status='BLOCKED_PRECHECK',stage='SessionObserver.snapshot -> server_version -> client.get_server_version',
 command='D:/CARLA/client-check/Scripts/python.exe -B -X utf8 results/m3/m3pi-20261010-straight-pilot-checks/server_precheck.py baseline',
 command_exit_code=1,message=message,traceback_locations=['server_precheck.py:10','m1_session_adapter.py:87','m1_session_adapter.py:69'],
 evidence_origin='Tool command output f50d81 / eadd51; transcribed after command completion, not an original redirected stderr file',
 execution_context='use_default sandbox; localhost RPC response not obtained',
 server_context='require_escalated; owned server 8984 remained present at Show and Close identity checks',
 local_carla_package_version=importlib.metadata.version('carla'),server_version='NOT_VERIFIED',actual_map='NOT_VERIFIED',
 client_construction_attempts=1,successful_server_version_queries=0,map_load_calls=0,spawn_calls=0,tick_calls=0,
 baseline_runner_invocations=0,candidate_runner_invocations=0,positive_throttle_commands=0,
 root_cause='NOT_CONFIRMED',hypotheses=['restricted execution context / loopback access','server readiness or RPC responsiveness'],
 hypothesis_limits='Port ownership and visible window do not prove RPC readiness. No repeated connection probe or changed-timeout attempt was made.',
 user_observation_ready=True,user_ready_scope='Both current straight pilot runs; reply received before failed precheck completion',
 recorded_utc=datetime.now(timezone.utc).isoformat())
write_json_new(BASE/'precheck-failure.json',failure)
before=read(HERE/'before.json');after=read(BASE/'environment-after.json');exit_receipt=read(SERVER/'server-observation.json')
assert exit_receipt['State']=='EXIT_OBSERVED' and exit_receipt['ExitCode']==0
assert after['PortsReleased'] and after['NoRemainingProcess']
assert not (ROOT/'results/m3/m3pi-20261010-straight-baseline-01').exists()
assert not (ROOT/'results/m3/m3pi-20261010-straight-candidate-01').exists()
assessment=dict(report_category='BLOCKED_PRECHECK / NOT_RUN',actual_driving_runs=dict(baseline=0,candidate=0),
 server_starts=dict(baseline_preparation=1,candidate=0),baseline='NOT_RUN_PRECHECK_RPC_TIMEOUT',
 candidate='NOT_RUN_BASELINE_GATE_FAILED',candidate_performance='NOT_RUN',comparison='NOT_EVALUATED_NO_ACTUAL_DRIVING_DATA',
 baseline_gate='BLOCKED',live_map='NOT_VERIFIED',live_vehicle_sensor_initialization='NOT_RUN',
 evaluation_windows=dict(spatial='NOT_RUN',temporal='NOT_RUN',late='NOT_RUN'),first_throttle=None,
 runner_exit_code=None,actor_cleanup='NOT_APPLICABLE_NO_ACTORS_CREATED_BY_THIS_ATTEMPT',
 world_restoration='NOT_APPLICABLE_NO_SETTINGS_OR_MAP_MUTATION_BY_CLIENT',
 server_exit_code=exit_receipt['ExitCode'],ports_released=after['PortsReleased'],forced_termination=False,
 criteria_sha256=before['criteria_file_sha256'],source_config_test_files=before['source_files'],
 source_offline_match=before['source_matches_final_offline_test'],config_pair=before['pair'],
 performance_metrics='NOT_MEASURED',graphs='NOT_CREATED_NO_DRIVING_SAMPLES',actual_reruns=0,
 prior_results='UNCHANGED',candidate_default_adopted=False,root_cause='NOT_CONFIRMED',
 next_minimum_task='One no-drive localhost RPC diagnosis in a verified host execution context, including one fresh owned server and normal shutdown; separate approval required',
 remote_main='NOT_VERIFIED',OneDrive='OUT_OF_SCOPE')
write_json_new(HERE/'final-assessment.json',assessment)
write_json_new(HERE/'baseline-gate.json',dict(status='BLOCKED_PRECHECK',candidate='NOT_RUN_BASELINE_GATE_FAILED',reason=message))
print(json.dumps(assessment,indent=2))

"""One-run assessment of preserved partial evidence; never substitutes runtime result.json."""
from pathlib import Path
import json,hashlib,xml.etree.ElementTree as ET
root=Path.cwd();run='m4sr-20261012-stopped-lead-06'
folder=root/'results/analysis/2026-10-12-m4-system-integration/resume-06'
raw=root/'results/m4'/run;checks=root/'results/m4'/(run+'-checks')
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
rows=[json.loads(line) for line in (raw/'sensors/actuation-evaluation.jsonl').read_text().splitlines()]
decision=next(r for r in rows if r['event']=='DECISION')
applications=[r for r in rows if r['event']=='APPLICATION']
arm=next(r for r in rows if r['event']=='ARMED')
worker=read(raw/'worker/cleanup.json');life=read(checks/'lifecycle.json')
# Unreal wrote a UTF-16 BOM despite an UTF-8 XML declaration. Decode the BOM;
# leave the copied original bytes and their hash unchanged.
crash=ET.fromstring((folder/'unreal-crash/CrashContext.runtime-xml').read_text(encoding='utf-16')).find('RuntimeProperties')
assert int(crash.findtext('ProcessId'))==15136
assert all(a['command']['throttle']==0 and a['command']['brake']==1 for a in applications)
assert decision['ready'] is False and decision['supervisor_reasons']==['STATIONARY_LEAD_MOVED']
assert decision['gt']['gap']['lead_gt_velocity_world_mps'][:2]==[0.,0.]
assert not (raw/'result.json').exists() and not (raw/'world-after.json').exists()
assert life['RuntimeExitCode']==134 and life['ServerExitCode']==3
assert read(folder/'restored-readback.json')['Status']=='RESTORED_READBACK_PASS'
result=dict(run_id=run,status='NOT_PASSED',evidence_type='DERIVED_FROM_PARTIAL_ACTUAL_LOGS_NOT_RUNTIME_VERDICT',
    original_runtime_result='MISSING_AFTER_NATIVE_PROCESS_ABORT; NOT_RECREATED',finalize_script='NOT_RUN_MISSING_REQUIRED_RAW_RESULT',
    server_starts=1,positive_throttle_attempts=sum(a['command']['throttle']>0 and a['attempted'] for a in applications),
    driving_attempts_under_user_definition=0,additional_run=0,
    stages=dict(initial_world=read(raw/'initial-identity.json')['map_raw'],loaded_world=read(raw/'loaded-identity.json')['map_raw'],
        version_pair=[read(raw/'loaded-identity.json')[k] for k in ('client_version','server_version')],
        official_parser='EXERCISED_TO_SCENARIO_MANAGER',ego_id=arm['borrowed_ego_id'],lead_id=arm['borrowed_lead_id'],
        sensors_created=read(raw/'sensors/sensor-ownership.json')['sensors'],
        localization_callbacks=read(raw/'sensors/localization/collector.json')['callback_count'],
        live_front_observation_rows=len((raw/'sensors/front-observations.jsonl').read_text().splitlines()),
        worker_warmup='PASS_SAVED_RGB_ONLY',live_inference='NOT_RUN',lead_selection='NOT_RUN',
        behavior_controller_normal_follow='NOT_RUN',brake_applications=len(applications),
        brake_api_returns=sum(a['api_returned'] for a in applications),physical_normal_stop='NOT_VERIFIED'),
    first_abort=dict(clock=decision['clock'],state='WAITING_FOR_FIRST_TICK',reason='STATIONARY_LEAD_MOVED',
        ego_velocity_world_mps=decision['gt']['gap']['ego_gt_velocity_world_mps'],
        lead_velocity_world_mps=decision['gt']['gap']['lead_gt_velocity_world_mps'],
        gt_gap_m=decision['gt']['gap']['longitudinal_gt_gap_m'],gt_progress_m=decision['gt']['sample']['progress_m'],
        ego_z_m=decision['gt']['sample']['z_m'],lead_z_m=decision['gt']['gap']['lead_transform']['location_m'][2],
        collisions_in_this_sample=len(decision['gt']['collisions'])),
    performance=dict(normal_approach_m=None,minimum_driving_gap_m=None,final_driving_gap_m=None,
        sensor_stop_speed_mps=None,gt_final_stop_speed_mps=None,normal_stop_hold_s=None,
        invalid_stale='NOT_EVALUATED_NO_SENSOR_CONTROL_FRAMES',safety_intervention='EXERCISED_PREPARATION_ABORT'),
    cleanup=dict(project_sensors=read(raw/'sensors/cleanup.json'),worker=worker,
        scenario_actors='NOT_CONFIRMED_INDEPENDENT_FINAL_ACTOR_SNAPSHOT_MISSING',
        world_restoration='NOT_CONFIRMED_WORLD_AFTER_AND_COMPARISON_MISSING',
        runtime_exit=life['RuntimeExitCode'],server_exit=life['ServerExitCode'],supervisor_exit=life['SupervisorExitCode'],
        processes_released=life['ProcessesReleased'],ports_released=life['PortsReleased'],windows='RESTORED_READBACK_PASS'),
    server_crash=dict(error=crash.findtext('ErrorMessage'),pid=15136,seconds_since_start=crash.findtext('SecondsSinceStart'),
        source='same-PID Unreal CrashContext and minidump',trigger='UNKNOWN',wer_dumps=0,unreal_minidump_bytes=595343),
    prior_resume04_world_restoration='NOT_CONFIRMED_UNCHANGED',ros2_in_control_path=False)
evidence=[*sorted(raw.rglob('*')),*sorted(checks.rglob('*')),*(folder/'unreal-crash').glob('*')]
result['evidence_sha256']={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in evidence if p.is_file()}
with (folder/'partial-actual-assessment.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
print(json.dumps({k:result[k] for k in ('status','server_starts','driving_attempts_under_user_definition','first_abort','performance')},indent=2))

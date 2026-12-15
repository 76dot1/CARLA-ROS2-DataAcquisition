"""Read-only CARLA identity evidence. No map load, tick, actor or control API."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys


def classify_identity(data):
    required=('client_version','server_version','map_raw','expected_version','expected_map','phase')
    if (data.get('errors') or any(not isinstance(data.get(k),str) or not data[k] for k in required)):
        return 'MISSING_OR_INVALID_SNAPSHOT'
    version_bad=any(data[k]!=data['expected_version'] for k in ('client_version','server_version'))
    map_bad=data['map_raw'].split('/')[-1]!=data['expected_map']
    if version_bad and map_bad:return 'BOTH_MISMATCH'
    if version_bad:return 'CLIENT_SERVER_VERSION_MISMATCH'
    if map_bad:return 'MAP_MISMATCH'
    return 'MATCH'


def collect_identity(client, *, run_id, module_path, expected_version, expected_map,
                     phase, persist):
    """Save every partial result BEFORE classification; preserve API strings verbatim."""
    data=dict(run_id=run_id,session_id=run_id,python_executable=sys.executable,
              carla_module_path=module_path,expected_version=expected_version,
              expected_map=expected_map,phase=phase,client_version=None,server_version=None,
              map_raw=None,errors=[],events=[],world_mutation_calls=[])
    def save():
        data['observed_utc']=datetime.now(timezone.utc).isoformat()
        persist(json.loads(json.dumps(data)))
    def read(name,fn):
        try:
            value=fn();data[name]=value
            data['events'].append(dict(api=name,ok=True))
            return value
        except Exception as exc:
            data['errors'].append(dict(api=name,error=type(exc).__name__+':'+str(exc)))
            data['events'].append(dict(api=name,ok=False))
        finally:save()
    save()
    read('client_version',client.get_client_version)
    read('server_version',client.get_server_version)
    world=None
    try:world=client.get_world()
    except Exception as exc:
        data['errors'].append(dict(api='get_world',error=type(exc).__name__+':'+str(exc)));save()
    if world is not None:
        read('map_raw',lambda:world.get_map().name)
    data['classification']=classify_identity(data)
    data['map_identifier']=data['map_raw'].split('/')[-1] if isinstance(data['map_raw'],str) else None
    save()
    return data


def validate_diagnostic_approval(data):
    if (data.get('scope')!='SESSION_IDENTITY_READ_ONLY' or data.get('execution_authorized') is not False
            or data.get('read_only_diagnostic_authorized') is not True
            or data.get('diagnostics_ready') is not True or data.get('max_server_starts')!=1
            or data.get('host')!='172.29.80.1' or type(data.get('port')) is not int or data['port']!=2000
            or data.get('observation_status')!='NOT_CONFIRMED'
            or data.get('run_id')!='m4sr-20261012-session-diagnostic-05'):
        raise ValueError('READ_ONLY_DIAGNOSTIC_APPROVAL_REQUIRED')
    return data


def execute_diagnostic(root, output, approval_path, preparation_path):
    """Explicit supervisor dispatch only. Does not import ScenarioRunner or a model."""
    from .scenario_runtime import validate_preparation
    root,output=Path(root).resolve(),Path(output).resolve()
    approval=validate_diagnostic_approval(json.loads(Path(approval_path).read_text(encoding='utf-8-sig')))
    proof=validate_preparation(root,preparation_path,approval,approval_path)
    if output!=root/'results/m4'/approval['run_id']:raise ValueError('WRONG_DIAGNOSTIC_OUTPUT')
    output.mkdir(parents=True,exist_ok=False)
    def write(name,data):
        with (output/name).open('x',encoding='utf8') as f:json.dump(data,f,indent=2,allow_nan=False)
    with (Path(preparation_path).parent/'runtime-consumed.json').open('x') as f:json.dump(proof,f)
    write('approval.json',approval);write('preparation-receipt.json',proof)
    config=json.loads((root/'config/scenarios/m4_town02_stationary_lead.json').read_text())
    result=dict(run_id=approval['run_id'],status='DIAGNOSTIC_FAILED',actual_driving='NOT_RUN',
                world_mutation_calls=[],scenario_runner='NOT_RUN',model='NOT_RUN',errors=[])
    sequence=0
    def persist(data):
        nonlocal sequence
        write('identity-%02d.json'%sequence,data);sequence+=1
    try:
        import carla
        client=carla.Client(approval['host'],approval['port']);client.set_timeout(10.)
        identity=collect_identity(client,run_id=approval['run_id'],module_path=carla.__file__,
            expected_version=config['carla_version'],expected_map=config['map'],phase='BEFORE_SCENARIO_MAP_LOADING',persist=persist)
        write('identity.json',identity)
        from .m1_session_adapter import SessionObserver,validate_snapshot
        observer=SessionObserver(client_factory=lambda h,p:client)
        try:
            snapshot=observer.snapshot(approval['host'],port=approval['port'],rpc_timeout_s=10.)
            write('world-before-validation.json',snapshot)
            try:validate_snapshot(snapshot,expected_map=config['map'])
            except Exception as exc:write('original-guard-error.json',dict(error=type(exc).__name__+':'+str(exc)))
        finally:write('observer-events.json',observer.events)
        result.update(status='READ_ONLY_DIAGNOSTIC_COMPLETED',classification=identity['classification'])
    except BaseException as exc:
        result['errors'].append(type(exc).__name__+':'+str(exc))
    write('result.json',result)
    return result

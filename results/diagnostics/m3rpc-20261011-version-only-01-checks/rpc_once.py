"""Single approved version RPC; no project imports, world APIs, or retry."""
import json
import os
from pathlib import Path
import platform
import struct
import sys
import time
import traceback
from datetime import datetime, timezone
from importlib.metadata import version

HERE = Path(__file__).resolve().parent
SERVER = HERE.with_name('m3rpc-20261011-version-only-01-server')
def utc():
    return datetime.now(timezone.utc).isoformat()
def save(name, data):
    with (HERE / name).open('x', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
def environment():
    import carla
    data = dict(utc=utc(), pid=os.getpid(), executable=sys.executable,
                python=sys.version, architecture_bits=struct.calcsize('P') * 8,
                platform=platform.platform(), carla_file=carla.__file__,
                local_client_version=version('carla'), host='127.0.0.1', port=2000,
                timeout_s=30.0, execution_context='Windows host require_escalated',
                environment={k:os.environ.get(k) for k in ('PYTHONHOME','PYTHONPATH','VIRTUAL_ENV')})
    assert Path(sys.executable).resolve() == Path('D:/CARLA/client-check/Scripts/python.exe').resolve()
    assert sys.version_info[:3] == (3, 12, 14) and data['architecture_bits'] == 64
    assert data['local_client_version'] == '0.9.16'
    assert Path(carla.__file__).resolve().is_relative_to(Path('D:/CARLA/client-check/Lib/site-packages/carla').resolve())
    return carla, data

if sys.argv[1:] == ['preflight']:
    _, data = environment()
    save('python-preflight.json', data)
    print('LOCAL_ENVIRONMENT_PASS; Client=0 RPC=0', flush=True)
    raise SystemExit(0)
assert sys.argv[1:] == ['request-once']
save('client-attempt-sentinel.json', dict(utc=utc(), pid=os.getpid(), maximum_client=1, maximum_rpc=1))
result = dict(status='RPC_EXCEPTION_OR_INDETERMINATE', request_state='NOT_STARTED',
              client_construction_attempts=0, client_constructions=0, rpc_call_attempts=0,
              spawn_calls=0, tick_calls=0, actual_runs=0, started_utc=utc())
exit_code = 1
try:
    carla, env = environment()
    save('python-request-environment.json', env)
    server = json.loads((SERVER / 'server-started.json').read_text('utf-8-sig'))
    created = datetime.fromisoformat(server['CreatedAt'].replace('Z', '+00:00'))
    elapsed = (datetime.now(timezone.utc) - created).total_seconds()
    if not 240 <= elapsed < 300:
        result.update(status='BLOCKED_PRECHECK', reason='REQUEST_OUTSIDE_240_300_SECONDS', server_age_s=elapsed)
    else:
        result['client_construction_attempts'] = 1
        client = carla.Client('127.0.0.1', 2000)
        result['client_constructions'] = 1
        save('client-created.json', dict(utc=utc(), pid=os.getpid(), client_constructions=1, rpc_calls=0))
        client.set_timeout(30.0)
        started = utc()
        age = (datetime.now(timezone.utc) - created).total_seconds()
        if age >= 300:
            result.update(status='BLOCKED_PRECHECK', reason='DEADLINE_BEFORE_RPC', server_age_s=age)
        else:
            save('rpc-request-started.json', dict(utc=started, monotonic=time.monotonic(),
                 server_age_s=age, host='127.0.0.1', port=2000, timeout_s=30, intended_rpc_calls=1))
            result.update(rpc_started_utc=started, server_age_at_rpc_s=age,
                          rpc_call_attempts=1, request_state='IN_PROGRESS')
            t0 = time.monotonic()
            try:
                response = client.get_server_version()
                result.update(status='RPC_READ_ONLY_PASS', request_state='RESPONSE_RECEIVED',
                              server_version=response, local_client_version=env['local_client_version'],
                              version_compatibility='MATCH' if response == '0.9.16' else 'MISMATCH')
                exit_code = 0
            except BaseException as error:
                result.update(exception_type=type(error).__name__, message=str(error), traceback=traceback.format_exc(),
                              request_state='EXCEPTION_OBSERVED')
                result['status'] = 'RPC_TIMEOUT' if 'time-out of 30000ms' in str(error) else 'RPC_EXCEPTION_OR_INDETERMINATE'
                print(result['traceback'], file=sys.stderr, flush=True)
            finally:
                result.update(rpc_finished_utc=utc(), rpc_elapsed_s=time.monotonic() - t0)
except BaseException as error:
    result.update(exception_type=type(error).__name__, message=str(error), traceback=traceback.format_exc())
    print(result['traceback'], file=sys.stderr, flush=True)
finally:
    result.update(finished_utc=utc(), process_exit_code=exit_code)
    save('rpc-result.json', result)
    print(json.dumps(result, ensure_ascii=False), flush=True)
raise SystemExit(exit_code)

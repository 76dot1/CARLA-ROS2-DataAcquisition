"""Resume49 capability: only the consumed, bounded CARLA-free DDS test batch.

Not a general runtime enable flag. No ROS import, process launch, or vehicle API.
"""
from dataclasses import asdict
import hashlib,json,os,sys,time
from pathlib import Path

PROFILE='phase_dds_test5_v1'
POLICY='sr_step_bound_v1'
CASES=('NORMAL3','PARK_MISSING','BEGIN_DELAY','END_MISSING','ACK_AFTER_ABORT')
SCOPE=dict(wsl_new_start_max=1,ros_children=10,sessions=5,samples_max=3,
    case_seconds=40,retries=0,carla=0,uac=0,install=0,system_changes=0,
    concurrency=1,holder_seconds=1200,request_publish_max=3)
LIMITS=dict(startup_seconds=8,case_seconds=40,cleanup_seconds=7,batch_seconds=600,
    holder_seconds=1200,control_request_publish_max=3,control_reply_publish_max=3,
    phase_request_publish_max=9,phase_ack_publish_max=9,hello_max=1,ready_max=1,
    negative_drain_seconds=2,cleanup_messages_max=1)
CONTRACT=dict(version='resume49-phase-test-v1',time_contract=POLICY,cases=list(CASES),
    world_kind='TEST_DOUBLE',actuation_kind='TEST_DOUBLE',carla_enabled=False,limits=LIMITS)
REPLAY_PROFILE='phase163_original_test_v1'
REPLAY_SCOPE=dict(wsl_new_start_max=1,ros_children=2,sessions=1,samples_max=163,
    case_seconds=40,retries=0,carla=0,uac=0,install=0,system_changes=0)
REPLAY_LIMITS={**LIMITS,'batch_seconds':40,'holder_seconds':300,
    'control_request_publish_max':163,'control_reply_publish_max':163,
    'phase_request_publish_max':489,'phase_ack_publish_max':489,'negative_drain_seconds':0}
REPLAY_CONTRACT=dict(version='resume50-phase163-v1',time_contract=POLICY,cases=['PHASE163'],
    world_kind='TEST_DOUBLE',actuation_kind='TEST_DOUBLE',carla_enabled=False,limits=REPLAY_LIMITS,
    timing_sha256='1f0ae6967f0043915bedd9a7866cea9ea9fb5f1f39abe3aa5754c51dd49b76b4',
    mapping='saved_input_provided_after_park_ack',intervals=162,fidelity_tolerance_s=.010,arithmetic_epsilon_s=1e-9,
    no_catchup='max_fixed_target_previous_actual_plus_original_gap',
    fidelity_failure='latch_and_continue_only_while_safe')
C7_PROFILE='phase_brake_only_c7_v1'
C7_CASES=('C01','C05','C09-PREPARE','C09-REQUEST','C10','C11','C12')
C7_SCOPE={**SCOPE,'ros_children':14,'sessions':7}
C7_CONTRACT={**CONTRACT,'version':'resume53-phase-c7-v1','cases':list(C7_CASES)}
_SEAL=object()

def read(path):return json.loads(Path(path).read_text(encoding='utf8'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def validate_profile(value):
    if value.get('test_profile')==C7_PROFILE:
        if (value.get('time_contract')!=POLICY or value.get('scope')!=C7_SCOPE or
                value.get('phase_test_contract')!=C7_CONTRACT):
            raise ValueError('PHASE_C7_PROFILE_OR_BUDGET')
        return
    if value.get('test_profile')==REPLAY_PROFILE:
        if (value.get('time_contract')!=POLICY or value.get('scope')!=REPLAY_SCOPE or
                value.get('phase_test_contract')!=REPLAY_CONTRACT):
            raise ValueError('PHASE163_PROFILE_OR_BUDGET')
        return
    if (value.get('test_profile')!=PROFILE or value.get('time_contract')!=POLICY or
            value.get('scope')!=SCOPE or value.get('phase_test_contract')!=CONTRACT):
        raise ValueError('PHASE_TEST_PROFILE_OR_BUDGET')

class PhaseTestAuthority:
    def __init__(self,seal,binding,role,folder,profile=PROFILE):
        if seal is not _SEAL:raise ValueError('PHASE_TEST_AUTHORITY_PRIVATE')
        self._seal=seal;self.binding=binding;self.role=role;self.pid=os.getpid()
        self.folder=Path(folder);self.until=time.monotonic()+40.;self.profile=profile
    def check(self,binding=None,role=None):
        if (self._seal is not _SEAL or self.pid!=os.getpid() or time.monotonic()>self.until or
                (binding is not None and binding!=self.binding) or (role is not None and role!=self.role)):
            raise ValueError('PHASE_TEST_AUTHORITY_EXPIRED_OR_FOREIGN')
        return True
    def world(self,world):
        self.check(role='peer')
        from m4_phase_test_world import TestWorld
        raw=getattr(world,'_world',world)
        if type(raw) is not TestWorld or raw.binding!=self.binding:
            raise ValueError('PHASE_TEST_WORLD_REQUIRED_NO_CARLA')
        return True

def require(authority,binding=None,role=None):
    if type(authority) is not PhaseTestAuthority:raise ValueError('ACTUAL_PHASE_PROTOCOL_DISABLED')
    return authority.check(binding,role)

def validate_c7_bindings(batch,folder,manifest):
    bindings=batch.get('bindings',{})
    if (folder.name!=manifest.get('case_id') or set(bindings)!=set(C7_CASES) or
            len({v.get('run_id') for v in bindings.values()})!=7 or
            len({v.get('session_id') for v in bindings.values()})!=7):
        raise ValueError('C7_CASE_OR_DUPLICATE_RUN_SESSION')

def claim(root,folder,manifest,role):
    """Before rclpy import/init; durable single-use claim by this exact child."""
    from ..ros2_contract import ScenarioBinding
    root=Path(root).resolve();folder=Path(folder).resolve()
    if (sys.platform!='linux' or os.environ.get('WSL_DISTRO_NAME')!='Ubuntu-22.04' or
            not folder.is_relative_to(root/'results') or role not in ('peer','core')):
        raise ValueError('PHASE_TEST_APPROVED_WSL_CHILD_ONLY')
    validate_profile(manifest)
    if manifest.get('case_id') not in manifest['phase_test_contract']['cases'] or manifest.get('supervisor_pid')!=os.getppid():
        raise ValueError('PHASE_TEST_CHILD_OWNER_OR_CASE')
    batch_path=folder.parent/'batch-manifest.json';batch=read(batch_path)
    if manifest['test_profile']==C7_PROFILE:validate_c7_bindings(batch,folder,manifest)
    approval_path=folder.parent.parent/'approval.json';approval=read(approval_path)
    used=read(str(approval_path)+'.used.json')
    validate_profile(approval)
    if (approval.get('test_profile')!=manifest.get('test_profile') or
            approval.get('approved') is not True or approval.get('phase1_status')!='PASS' or
            not approval.get('user_confirmation') or not approval.get('approval_id') or
            batch.get('approval_sha256')!=sha(approval_path) or used.get('approval_sha256')!=sha(approval_path) or
            manifest.get('batch_sha256')!=sha(batch_path) or
            used.get('batch_id')!=batch.get('batch_id') or manifest.get('batch_id')!=batch.get('batch_id') or
            manifest.get('source_manifest')!=approval.get('source_manifest') or
            manifest.get('binding')!=batch.get('bindings',{}).get(manifest['case_id'])):
        raise ValueError('PHASE_TEST_CONSUMED_BATCH_AUTHORITY')
    for name,h in manifest['source_manifest'].items():
        p=(root/name).resolve()
        if not p.is_relative_to(root) or not p.is_file() or sha(p)!=h:
            raise ValueError('PHASE_TEST_SOURCE_CHANGED:'+name)
    binding=ScenarioBinding(**manifest['binding'])
    with (folder/(role+'-phase-activation.json')).open('x',encoding='utf8') as f:
        json.dump(dict(profile=manifest['test_profile'],case_id=manifest['case_id'],binding=asdict(binding),
            pid=os.getpid(),ppid=os.getppid(),world_kind='TEST_DOUBLE',carla=0,local_s=time.monotonic()),f)
    return PhaseTestAuthority(_SEAL,binding,role,folder,manifest['test_profile'])

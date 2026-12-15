"""Optional ROS2 Humble factory; no rclpy import or startup on module import."""
from types import SimpleNamespace
import hashlib
import json
from pathlib import Path

from .scenario_dds import ScenarioRosIO, ScenarioDdsCore
from .scenario_bridge import load_stationary_lead_bridge


def create_scenario_io(binding, role, guard, *, context=None, use_sim_time=False, _test_api=None):
    """Caller owns an initialized rclpy Context. Test API is explicitly offline.

No ROS interface package beyond installed std_msgs is required. No actuator
topics, CARLA objects or use of general ThinCore. Namespace is session-bound.
"""
    api=_test_api
    if _test_api is None and getattr(guard,'time_contract','legacy')!='legacy':
        from .scenario_live3_authority import require_guard
        require_guard(guard,binding,role)
    if api is None:
        from rclpy.node import Node
        from rclpy.executors import SingleThreadedExecutor
        from rclpy.parameter import Parameter
        from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
        from std_msgs.msg import String
        api=SimpleNamespace(Node=Node,SingleThreadedExecutor=SingleThreadedExecutor,
            Parameter=Parameter,QoSProfile=QoSProfile,ReliabilityPolicy=ReliabilityPolicy,
            DurabilityPolicy=DurabilityPolicy,HistoryPolicy=HistoryPolicy,String=String)
    return ScenarioRosIO(binding,role,guard,api=api,context=context,use_sim_time=use_sim_time,
                         api_double=_test_api is not None)


def load_scenario_dds_core(root, binding, io, *, requested_speed_mps):
    """Bind the existing exact Scenario config/geometry; no ThinCore defaults."""
    root=Path(root)
    from ..scenario_conflict import core_files,load_config,PROFILE,load_profile_config
    authority=getattr(io.guard,'phase_live_authority',None)
    profile=authority.approval['phase_brake_profile'] if authority else getattr(io.guard,'profile',None)
    files={name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in
           core_files(profile)}
    payload=dict(files=files,requested_speed_mps=requested_speed_mps)
    digest=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    if binding.core_config_sha256!=digest:raise ValueError('SCENARIO_CORE_CONFIG_HASH_MISMATCH')
    return ScenarioDdsCore(binding,load_stationary_lead_bridge(root,requested_speed_mps=requested_speed_mps,
                           conflict_config=load_profile_config(root,profile)),io,
                           time_contract=getattr(io.guard,'time_contract','legacy'))


def assemble_phase_child(root,binding,role,*,requested_speed_mps,monotonic,worker=None,
                         context=None,_test_api=None,test_authority=None):
    """The child-use assembly, tested with external ROS API doubles only.

    Actual activation is blocked before imports/context/node/worker startup.
    Removing this gate is NOT authorized by a legacy DDS approval.
    """
    from .scenario_phase import CONTRACT, PhaseGuard, PhaseContract, RemotePhase
    from .scenario_phase_dds import DdsPhaseLink
    from .scenario_dds import ScenarioDdsPeer
    if role not in ('peer','core'):raise ValueError('PHASE_CHILD_ROLE')
    if _test_api is None:
        from .scenario_phase_test_authority import require
        require(test_authority,binding,role)
    if role=='peer' and (worker is None or worker.session_id!=binding.session_id):
        raise ValueError('PHASE_CHILD_WORKER_BINDING')
    guard=PhaseGuard(monotonic,offline_only=_test_api is not None,test_authority=test_authority)
    if role=='core':
        # Phase activation is TestWorld-only. Reuse the already bounded case,
        # never invent a new idle/PREPARE allowance or renew it on messages.
        from .scenario_phase_test_authority import LIMITS
        if _test_api is None:
            import time
            remaining=test_authority.until-time.monotonic()
        else:remaining=LIMITS['case_seconds']
        guard.bind_session_deadline(monotonic()+remaining)
    return _assemble_phase_services(root,binding,role,guard,requested_speed_mps=requested_speed_mps,
        worker=worker,context=context,_test_api=_test_api)


def _assemble_phase_services(root,binding,role,guard,*,requested_speed_mps,worker=None,
                             context=None,_test_api=None):
    """Shared service wiring; callers must establish authority and lifetime first."""
    from .scenario_phase import CONTRACT, PhaseContract, RemotePhase
    from .scenario_phase_dds import DdsPhaseLink
    from .scenario_dds import ScenarioDdsPeer
    phase=RemotePhase(binding,guard) if role=='core' else None
    io=None
    try:
        io=create_scenario_io(binding,role,guard,context=context,use_sim_time=True,_test_api=_test_api)
        if role=='peer':
            link=DdsPhaseLink(io)
            phase=PhaseContract(binding,guard,link,offline_only=_test_api is not None)
            service=ScenarioDdsPeer(binding,io,worker,time_contract=CONTRACT)
        else:service=load_scenario_dds_core(root,binding,io,requested_speed_mps=requested_speed_mps)
        return SimpleNamespace(io=io,guard=guard,phase=phase,service=service,
            time_contract=CONTRACT,actual=('NOT_RUN' if _test_api is not None else
                'LIVE_RUNTIME' if getattr(guard,'phase_live_authority',None) is not None else 'ACTUAL_DDS_TEST_ONLY'),close=service.close)
    except BaseException as exc:
        cleanup={'io':{'status':'PASS','reason':'NOT_CREATED'},'errors':[]}
        try:cleanup['guard']=guard.close()
        except Exception as error:cleanup['errors'].append('GUARD:'+str(error))
        if io is not None:
            try:cleanup['io']=io.close()
            except Exception as error:cleanup['io']={'status':'FAIL','error':str(error)}
        # A caller owning Context must not destroy it while partial IO survives.
        exc.phase_assembly_cleanup=cleanup
        raise

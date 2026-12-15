"""Runtime assembly with explicit external-double ports. Actual activation CLOSED.

SR owns the peer/context/phase and an exact child handle. Child launch is injected,
not inferred from a PID. No CARLA, rclpy, subprocess, or environment imports here.
"""
from dataclasses import asdict
import hashlib,json
from pathlib import Path
from threading import get_ident

from .scenario_diagnostic import PROFILE,require_offline_profile
from .scenario_ros2_node import assemble_phase_child
from .scenario_worker import OwnedScenarioWorker
from ..ros2_contract import ScenarioBinding


class InitializationTicks:
    """SR initialization tick/cue accounting; delegates once, never adds a tick."""
    def __init__(self):
        self.owner=get_ident();self.events=[];self.count=0;self.inflight=False;self.phase=None

    def call(self,kind,fn):
        if get_ident()!=self.owner or self.inflight:raise RuntimeError('INITIAL_TICK_OWNER_OR_INFLIGHT')
        if self.phase is not None:
            if kind!='WORLD_TICK' or self.phase.inflight is None:
                self.phase.guard.abort('OUT_OF_PHASE_TICK_CUE');raise RuntimeError('OUT_OF_PHASE_TICK_CUE')
        elif self.count>=8:raise RuntimeError('INITIAL_TICK_BUDGET')
        self.inflight=True;self.events.append({'kind':kind,'event':'START'})
        try:
            result=fn();self.events.append({'kind':kind,'event':'RETURN'})
            if self.phase is None:self.count+=1
            self.inflight=False;return result
        except BaseException:
            self.events.append({'kind':kind,'event':'FAIL_PROGRESS_UNKNOWN'})
            raise  # Keep in-flight: a native timeout cannot authorize retry.


class InitializationClient:
    def __init__(self,client,ledger):self.client,self.ledger=client,ledger
    def __getattr__(self,name):return getattr(self.client,name)
    def get_world(self):
        ledger=self.ledger;raw=self.client.get_world()
        class InitialWorld:
            initial_tick_port=True
            def __getattr__(self,name):return getattr(raw,name)
            def tick(self,*a,**kw):return ledger.call('WORLD_TICK',lambda:raw.tick(*a,**kw))
        return InitialWorld()
    def apply_batch_sync(self,batch,do_tick=False):
        if do_tick:return self.ledger.call('BATCH_TICK_CUE',lambda:self.client.apply_batch_sync(batch,True))
        return self.client.apply_batch_sync(batch,False)


class OfflinePhaseRuntime:
    """Future runtime binding shape, currently requires all external API doubles."""
    offline_only=True
    def __init__(self,root,*,profile,ros_api,monotonic,child_factory,context=None):
        if profile!=PROFILE or ros_api is None or not callable(child_factory):
            raise ValueError('PHASE_BRAKE_ONLY_ACTUAL_DISABLED_OR_INVALID_PROFILE')
        self.root=Path(root);self.profile=profile;self.api=ros_api;self.clock=monotonic
        self.child_factory=child_factory;self.context=context;self.child=None;self.used=False
        self.initial_ticks=InitializationTicks()

    def bind(self,session_id,world,ego,*,requested_speed_mps):
        if self.used:raise RuntimeError('PHASE_RUNTIME_ALREADY_BOUND')
        self.used=True
        if getattr(world,'evidence_source',None)!='TEST_DOUBLE_NOT_CARLA':
            raise ValueError('ACTUAL_WORLD_ACTIVATION_DISABLED')
        if ego.get_world().id!=world.id or world.get_actor(ego.id) is not ego:
            raise ValueError('PHASE_RUNTIME_EGO_BINDING')
        files={n:hashlib.sha256((self.root/n).read_bytes()).hexdigest() for n in
               ('config/scenarios/m4_town02_stationary_lead.json','config/m1_route.json')}
        digest=hashlib.sha256(json.dumps(dict(files=files,requested_speed_mps=requested_speed_mps),
            sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        self.binding=ScenarioBinding(session_id,session_id,world.id,ego.id,digest)
        # Factory owns precisely the handle returned for this binding/worker/token.
        def create(session,worker,token):
            return self.child_factory(self.binding,session,worker,token)
        worker=OwnedScenarioWorker(session_id,session_id+'-core',create,close_timeout_s=5.)
        self.child=assemble_phase_child(self.root,self.binding,'peer',requested_speed_mps=requested_speed_mps,
            monotonic=self.clock,worker=worker,context=self.context,_test_api=self.api)
        try:
            world.bind_diagnostic_phase(self.child.phase,self.profile)
        except BaseException:
            self.child.close('RUNTIME_BIND_FAILURE')
            raise
        world.diagnostic_initial_ticks=self.initial_ticks
        self.proof={'status':'CONNECTED_OFFLINE','binding':asdict(self.binding),
            'actual':'NOT_RUN','sensor_input':'CURRENT_SESSION_ONLY','core_process_owner':'SR_PARENT'}
        return self.child

    def session_options(self):
        if self.child is None:raise RuntimeError('PHASE_RUNTIME_NOT_BOUND')
        return dict(backend='offline_remote',offline_backend_factory=lambda *a:self.child.service,
            time_contract='sr_step_bound_v1',phase_contract=self.child.phase,phase_brake_profile=self.profile)

    def close(self):
        return self.child.close('RUNTIME_CLEANUP') if self.child else {'status':'NOT_CREATED'}

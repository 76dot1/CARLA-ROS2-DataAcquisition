"""One project verdict/stop owner; SR retains ticks, tree and cleanup ownership."""
from dataclasses import asdict
import math


class FollowTermination:
    window_s=18.

    def __init__(self, stop_scenario, record):
        if not callable(stop_scenario):raise ValueError('SR_STOP_CALLBACK_REQUIRED')
        self.stop_scenario,self.record=stop_scenario,record
        self.start=None;self.last_clock=None;self.request=None;self.result=None

    def activate(self,clock):
        if self.request is not None:raise RuntimeError('FOLLOW_RESTART_FORBIDDEN')
        if not clock.valid():raise RuntimeError('INVALID_FOLLOW_CLOCK')
        if self.start is None:
            self.start=clock
            self.record({'event':'FOLLOW_ACTIVE','clock':asdict(clock),'window_s':self.window_s})

    def decision(self,clock,*,normal_stop=False):
        if not clock.valid() or (self.last_clock and (
                clock.frame<self.last_clock.frame or clock.timestamp_s<self.last_clock.timestamp_s)):
            raise RuntimeError('INVALID_TERMINATION_CLOCK')
        self.last_clock=clock
        if self.start is None:return None
        elapsed=clock.timestamp_s-self.start.timestamp_s
        # Completion must already have been observed within the bounded window.
        if elapsed>self.window_s and not math.isclose(elapsed,self.window_s,rel_tol=0,abs_tol=1e-9):
            return 'TIME_WINDOW_EXPIRED'
        if normal_stop:return 'NORMAL_STOP_CANDIDATE'
        if elapsed>=self.window_s or math.isclose(elapsed,self.window_s,rel_tol=0,abs_tol=1e-9):
            return 'TIME_WINDOW_EXPIRED'
        return None

    def begin_stop(self,reason,clock):
        if self.request is None:
            self.request={'reason':reason,'clock':asdict(clock),
                'follow_active_start':asdict(self.start) if self.start else None,
                'elapsed_follow_s':clock.timestamp_s-self.start.timestamp_s if self.start else None}
            self.record({'event':'FOLLOW_STOP_REQUEST',**self.request})

    def complete(self,*,brake_confirmed,error=None):
        if self.result is not None:
            # A later callback/evidence failure may veto success, never reopen
            # control or call SR stop twice.
            if error:self.result.update(status='NOT_PASSED',error=error)
            return self.result
        if self.request is None:raise RuntimeError('NO_TERMINATION_REQUEST')
        self.result={**self.request,'brake_confirmed':brake_confirmed,'error':error,
            'status':'NORMAL_STOP_CANDIDATE' if self.request['reason']=='NORMAL_STOP_CANDIDATE'
                and brake_confirmed and not error else 'NOT_PASSED',
            'follow':'EXERCISED' if self.start else 'NOT_RUN'}
        try:self.record({'event':'FOLLOW_TERMINATED',**self.result})
        finally:self.stop_scenario()  # Official manager flag; its run loop owns cleanup.
        return self.result


class BrakeDiagnosticTermination(FollowTermination):
    """Three completed ENDs, not FOLLOW approach/stop performance. One stop owner."""
    def __init__(self,stop_scenario,record,phase):
        super().__init__(stop_scenario,record)
        self.phase=phase

    def activate(self,clock):
        if self.request is not None:raise RuntimeError('DIAGNOSTIC_RESTART_FORBIDDEN')
        if self.start is None:
            self.start=clock
            self.record({'event':'PHASE_BRAKE_ACTIVE','clock':asdict(clock),'cycles':3})

    def decision(self,clock,*,normal_stop=False):
        if not clock.valid():raise RuntimeError('INVALID_TERMINATION_CLOCK')
        completed=sum(e['event']=='CYCLE_COMPLETE' for e in self.phase.events)
        if completed>3:raise RuntimeError('DIAGNOSTIC_CYCLE_BUDGET_EXCEEDED')
        return 'DIAGNOSTIC_COMPLETE' if completed==3 else None

    def complete(self,*,brake_confirmed,error=None):
        if self.result is not None:
            if error:self.result.update(status='NOT_PASSED',error=error)
            return self.result
        if self.request is None:raise RuntimeError('NO_TERMINATION_REQUEST')
        normal=self.request['reason']=='DIAGNOSTIC_COMPLETE'
        live=getattr(self.phase.guard,'phase_live_authority',None) is not None
        self.result={**self.request,'brake_confirmed':brake_confirmed,'error':error,
            'status':('DIAGNOSTIC_COMPLETE' if live else 'DIAGNOSTIC_COMPLETE_OFFLINE') if normal and brake_confirmed and not error
                and not self.phase.guard.fault.is_set() else 'NOT_PASSED',
            'termination_kind':'NORMAL_DIAGNOSTIC' if normal else 'ABORT',
            'follow':'NOT_RUN','actual':'LIVE_RUNTIME' if live else 'NOT_RUN'}
        try:self.record({'event':'PHASE_BRAKE_TERMINATED',**self.result})
        finally:self.stop_scenario()
        return self.result


class ConflictStopTermination(FollowTermination):
    """Three distinct new RISK measurements after END/readback, at most 20 calls."""
    def __init__(self,stop_scenario,record,phase,*,require_continuity=False):
        super().__init__(stop_scenario,record)
        self.phase=phase;self.proposals={};self.confirmed={}
        self.require_continuity=require_continuity;self.max_requests=40 if require_continuity else 20

    def proposed(self,detail):
        c=detail['conflict_constraint']
        if self.phase.epoch in self.proposals:raise RuntimeError('DUPLICATE_CONFLICT_PROPOSAL')
        self.proposals[self.phase.epoch]=dict(c)

    def decision(self,clock,*,normal_stop=False):
        if not clock.valid():raise RuntimeError('INVALID_TERMINATION_CLOCK')
        completed={e['epoch'] for e in self.phase.events if e['event']=='CYCLE_COMPLETE'}
        if len(completed)>self.max_requests:raise RuntimeError('CONFLICT_REQUEST_BUDGET')
        self.confirmed={k:v for k,v in self.proposals.items() if k in completed}
        fresh={v['measurement_frame'] for v in self.confirmed.values()
            if v['status']=='RISK' and v['new_measurement'] and not v['reused']}
        constrained=any(v['status']=='RISK' and v['base_target']['speed_mps']>0 for v in self.confirmed.values())
        from ..scenario_continuity import verified_risk_links
        continuous=not self.require_continuity or len(verified_risk_links(self.confirmed.values()))>=2
        if len(fresh)>=3 and constrained and continuous:return 'CONFLICT_STOP_COMPLETE'
        if len(completed)>=self.max_requests:return 'CONFLICT_EVIDENCE_LIMIT_NOT_MET'
        return None

    def complete(self,*,brake_confirmed,error=None):
        if self.result is not None:
            if error:self.result.update(status='NOT_PASSED',error=error)
            return self.result
        if self.request is None:raise RuntimeError('NO_TERMINATION_REQUEST')
        ok=self.request['reason']=='CONFLICT_STOP_COMPLETE' and brake_confirmed and not error and not self.phase.guard.fault.is_set()
        self.result={**self.request,'brake_confirmed':brake_confirmed,'error':error,
            'status':'CONFLICT_STOP_COMPLETE' if ok else 'NOT_PASSED',
            'confirmed_constraints':self.confirmed,'follow':'NOT_RUN',
            'meaning':('Moving surface tentative association to remote stop; no clearance or avoidance' if self.require_continuity
                       else 'Stopped surface RISK to remote stop only; no clearance or moving avoidance')}
        try:self.record({'event':'CONFLICT_STOP_TERMINATED',**self.result})
        finally:self.stop_scenario()
        return self.result

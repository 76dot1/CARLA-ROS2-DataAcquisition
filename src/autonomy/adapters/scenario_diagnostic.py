"""External-double diagnostic only. C7 DDS requires its sealed test authority.
No CARLA runtime activation authority; the old offline profile stays offline.
"""
from threading import get_ident

PROFILE='phase_brake_only_offline_v1'
MODE='PHASE_BRAKE_ONLY'


def require_offline_profile(profile,world,phase):
    from .scenario_live3_runtime import LIVE_PROFILES,require_live3_double
    if profile in LIVE_PROFILES:
        authority=getattr(getattr(phase,'guard',None),'phase_live_authority',None)
        if authority is not None:
            from .scenario_live3_authority import require
            require(authority,phase.binding,'peer');authority.world(world)
            if authority.approval['phase_brake_profile']!=profile:raise ValueError('LIVE3_PROFILE_BINDING')
        else:
            require_live3_double(world,phase)
            if phase.live3_world_binding.runtime.profile!=profile:raise ValueError('LIVE3_PROFILE_BINDING')
        return
    from .scenario_phase_test_authority import C7_PROFILE,require
    if profile==C7_PROFILE:
        from m4_phase_test_world import TestWorld
        raw=getattr(world,'_world',world)
        if type(raw) is not TestWorld or phase is None or raw.binding!=phase.binding:
            raise ValueError('PHASE_C7_TEST_WORLD_ONLY')
        authority=getattr(phase.guard,'phase_test_authority',None)
        if not phase.guard.offline_only:
            require(authority,phase.binding,'peer')
            if authority.profile!=C7_PROFILE:raise ValueError('PHASE_C7_AUTHORITY_REQUIRED')
            authority.world(world)
        elif authority is not None:raise ValueError('PHASE_C7_MIXED_AUTHORITY')
        if phase.owner_thread!=get_ident():raise ValueError('PHASE_C7_OWNER_THREAD')
        return
    if (profile!=PROFILE or getattr(world,'evidence_source',None)!='TEST_DOUBLE_NOT_CARLA'
            or phase is None or not getattr(phase.guard,'offline_only',False)
            or getattr(phase.guard,'phase_test_authority',None) is not None
            or phase.owner_thread!=get_ident()):
        raise ValueError('PHASE_BRAKE_ONLY_ACTUAL_DISABLED_OR_INVALID_PROFILE')
    if phase.binding.world_id!=world.id:
        raise ValueError('PHASE_BRAKE_WORLD_BINDING')


def reject_actual_diagnostic(approval):
    """Called before imports/actors/processes; a saved test receipt cannot open it."""
    if approval.get('phase_brake_profile') in ('phase_brake_only_live3_v1','phase_brake_only_live3_functional_v1','phase_brake_only_live3_functional_v2','remote_follow_limited_v1','conflict_stop_diagnostic_v1','moving_crossing_stop_v1'):
        from .scenario_live3_authority import validate
        try:validate(approval)
        except ValueError as exc:raise ValueError('PHASE_BRAKE_ONLY_ACTUAL_DISABLED:'+str(exc)) from exc
        return
    if (approval.get('scope')==MODE or approval.get('mode')==MODE or
            'phase_brake_profile' in approval):
        raise ValueError('PHASE_BRAKE_ONLY_ACTUAL_DISABLED')

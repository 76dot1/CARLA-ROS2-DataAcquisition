"""Durable M4 cleanup stages and a single final-World restoration owner."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import threading
import time


class LifecycleJournal:
    def __init__(self, output, filename='lifecycle-stages.jsonl', *, durable=True):
        self.path=Path(output)/filename
        self.durable=durable
        self.lock=threading.Lock()

    def record(self, stage, state, **data):
        with self.lock, self.path.open('a',encoding='utf8') as f:
            f.write(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),
                monotonic_ns=time.monotonic_ns(),pid=os.getpid(),thread_id=threading.get_native_id(),
                stage=stage,state=state,**data),allow_nan=False)+'\n')
            f.flush()
            if self.durable:os.fsync(f.fileno())

    def call(self, stage, operation):
        self.record(stage,'STARTED')
        try:value=operation()
        except BaseException as exc:
            self.record(stage,'FAILED',error=type(exc).__name__+':'+str(exc));raise
        self.record(stage,'RETURNED')
        return value


def record_world_boundary(client,journal,stage,*,expected_id=None,expected_map=None):
    """Read server episode identity, never Python object identity or a tick."""
    world=journal.call(stage+'_GET_WORLD',client.get_world)
    raw_map=journal.call(stage+'_GET_MAP',lambda:world.get_map().name)
    snapshot=journal.call(stage+'_GET_SNAPSHOT',world.get_snapshot)
    data=dict(world_id=world.id,map_raw=raw_map,frame=snapshot.frame,
              simulation_time_s=snapshot.timestamp.elapsed_seconds)
    journal.record(stage,'OBSERVED',**data)
    if type(world.id) is not int or not 0 < world.id < 2**64:
        raise ValueError('INVALID_WORLD_EPISODE_ID')
    if expected_id is not None and world.id!=expected_id:
        raise ValueError('WORLD_EPISODE_CHANGED:'+stage)
    if expected_map is not None and raw_map.split('/')[-1]!=expected_map:
        raise ValueError('WORLD_MAP_CHANGED:'+stage)
    return data


class SameWorldClient:
    """M4Town02 scope: record and reject map API attempts before forwarding.

    All SR/project consumers use this Client; engine-internal map transitions
    are independently detected by episode identity at the runtime boundaries.
    """
    def __init__(self,client,journal,write):
        self._client=client;self._journal=journal;self._write=write
        self.record={'scope':'SUPPLIED_SR_AND_PROJECT_CLIENT','attempts':[],
                     'forwarded_map_calls':0}
        write('map-api-calls.json',self.record)
    def __getattr__(self,name):return getattr(self._client,name)
    def _block(self,method,args,kwargs):
        self.record['attempts'].append({'method':method,'args':repr(args),'kwargs':repr(kwargs),'status':'BLOCKED_BEFORE_API'})
        self._write('map-api-calls.json',self.record)
        self._journal.record('MAP_API_'+method,'BLOCKED_BEFORE_API',reason='SAME_WORLD_REQUIRED')
        raise RuntimeError('MAP_TRANSITION_FORBIDDEN:'+method)
    def load_world(self,*args,**kwargs):return self._block('load_world',args,kwargs)
    def reload_world(self,*args,**kwargs):return self._block('reload_world',args,kwargs)
    def generate_opendrive_world(self,*args,**kwargs):return self._block('generate_opendrive_world',args,kwargs)


def actor_removal_readback(world,journal,stage,handles=()):
    """Two snapshot brackets, not an atomic query or an engine render fence.

    No tick/wait/destroy. is_alive is recorded separately from the World list.
    """
    world_id=world.id
    raw_map=journal.call(stage+'_MAP',lambda:world.get_map().name)
    first=journal.call(stage+'_SNAPSHOT_BEFORE',world.get_snapshot)
    actors=journal.call(stage+'_ACTORS',world.get_actors)
    alive={str(a.id):bool(a.is_alive) for a in handles}
    last=journal.call(stage+'_SNAPSHOT_AFTER',world.get_snapshot)
    data=dict(world_id=world_id,map_raw=raw_map,
        frame_before=first.frame,frame_after=last.frame,
        simulation_time_before=first.timestamp.elapsed_seconds,
        simulation_time_after=last.timestamp.elapsed_seconds,
        handle_is_alive=alive,actor_ids=sorted(a.id for a in actors),
        actors=[{'id':a.id,'type_id':a.type_id} for a in actors],
        remaining_actors={p:sorted(a.id for a in actors.filter(p)) for p in ('vehicle.*','walker.*','sensor.*')})
    journal.record(stage,'OBSERVED',**data)
    return data


def validate_initial_map_profile(snapshot,profile):
    if profile not in ('Legacy','M4Town02'):raise ValueError('INVALID_INITIAL_MAP_PROFILE')
    if profile=='M4Town02' and snapshot['map']!='Town02':
        raise ValueError('INITIAL_TOWN02_REQUIRED_NO_SCENARIO_MAP_FALLBACK:'+snapshot['map'])


def restore_world(client,before,old_values,write,journal,observe,compare,*,unavailable_reason=None,
                  cleanup_progress=None,expected_world_id=None,initial_actor_identity=None):
    """One attempt, no retries or old-world actor use after loading.

    observe/compare inject existing SessionObserver and comparison, or test doubles.
    Native abort may bypass Python handlers; STARTED remains honest evidence.
    """
    receipt={'owner':'project_runtime_final_world_restore','ok':False,
             'status':'RESTORE_NOT_VERIFIED','last_stage':'NOT_STARTED',
             'actor_cleanup_status':'NOT_VERIFIED','cleanup_progress':cleanup_progress,
             'all_new_actor_cleanup':{'status':'NOT_VERIFIED','reason':'NO_SAME_WORLD_INITIAL_INVENTORY'},
             'map_load_calls':0}
    write('world-restoration.json',receipt)
    def call(stage,operation):
        receipt['last_stage']=stage;write('world-restoration.json',receipt)
        return journal.call(stage,operation)
    try:
        if unavailable_reason:raise TimeoutError('Prior cleanup already lost server response: '+unavailable_reason)
        if before is None or old_values is None:raise RuntimeError('INITIAL_WORLD_VALUES_NOT_AVAILABLE')
        current=call('RESTORE_GET_CURRENT_WORLD',client.get_world)
        if expected_world_id is not None and current.id!=expected_world_id:
            raise RuntimeError('UNEXPECTED_WORLD_RELOAD_BEFORE_RESTORE')
        if expected_world_id is not None:
            receipt['world_boundary_d']=record_world_boundary(client,journal,'WORLD_D_AFTER_CLEANUP',
                expected_id=expected_world_id,expected_map=before['map'])
        final=call('RESTORE_FINAL_ACTOR_READBACK',lambda:actor_removal_readback(current,journal,'RESTORE_ACTORS'))
        receipt['final_actor_readback']=final
        receipt['remaining_actors']=final['remaining_actors']
        if initial_actor_identity is not None and initial_actor_identity['world_id']==final['world_id']:
            initial_ids={a['id'] for a in initial_actor_identity['actors']}
            remaining_new=[a for a in final['actors'] if a['id'] not in initial_ids]
            receipt['all_new_actor_cleanup']={'status':'FAIL' if remaining_new else 'PASS',
                'remaining_new_actors':remaining_new,'world_id':final['world_id'],
                'automatic_destroy':False}
            # Unknown actors are never deleted here. Restore settings even when
            # this separate full-inventory verdict fails; runtime must fail closed.
        if cleanup_progress and cleanup_progress['world_id']!=final['world_id']:
            raise RuntimeError('WORLD_CHANGED_SINCE_PROVIDER_CLEANUP')
        receipt['actor_cleanup_status']='FINAL_REMAINING' if any(receipt['remaining_actors'].values()) else 'FINAL_EMPTY'
        if any(receipt['remaining_actors'].values()):raise RuntimeError('ACTORS_REMAIN_NO_MAP_RELOAD')
        current_map=call('RESTORE_GET_CURRENT_MAP',current.get_map).name.split('/')[-1]
        receipt['map_decision']={'observed':current_map,'initial':before['map'],
            'action':'LOAD_INITIAL_MAP' if current_map!=before['map'] else 'SAME_MAP_NO_LOAD'}
        journal.record('RESTORE_MAP_DECISION','OBSERVED',**receipt['map_decision'])
        write('world-restoration.json',receipt)
        if current_map!=before['map']:
            previous_id=current.id
            receipt['map_load_calls']=1
            call('RESTORE_LOAD_INITIAL_MAP',lambda:client.load_world(before['map']))
            current=call('RESTORE_REACQUIRE_WORLD',client.get_world)
            loaded_map=call('RESTORE_REACQUIRED_MAP',lambda:current.get_map().name)
            receipt['reacquired_world']={'world_id':current.id,'map_raw':loaded_map}
            if loaded_map.split('/')[-1]!=before['map'] or current.id==previous_id:
                raise RuntimeError('RESTORE_NEW_WORLD_ID_OR_MAP_NOT_CONFIRMED')
        settings,weather,view=old_values
        call('RESTORE_SETTINGS',lambda:current.apply_settings(settings))
        call('RESTORE_WEATHER',lambda:current.set_weather(weather))
        call('RESTORE_VIEW',lambda:current.get_spectator().set_transform(view))
        after=call('RESTORE_READBACK',observe);write('world-after.json',after)
        if expected_world_id is not None:
            receipt['world_boundary_e']=record_world_boundary(client,journal,'WORLD_E_AFTER_RESTORE',
                expected_id=expected_world_id,expected_map=before['map'])
        receipt.update(compare(before,after))
        receipt['status']='RESTORE_VERIFIED' if receipt['ok'] is True else 'RESTORE_NOT_VERIFIED_READBACK_MISMATCH'
    except BaseException as exc:
        text=type(exc).__name__+':'+str(exc)
        unavailable=isinstance(exc,(TimeoutError,ConnectionError)) or any(s in str(exc).lower() for s in ('time-out','timed out','connection refused'))
        receipt.update(ok=False,status='RESTORE_NOT_VERIFIED_SERVER_UNAVAILABLE' if unavailable else 'RESTORE_NOT_VERIFIED',error=text)
    write('world-restoration.json',receipt)
    return receipt

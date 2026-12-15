"""Bounded startup diagnostics only; no ROS imports, active guard or core changes."""
from collections import Counter
from dataclasses import asdict
import copy
import json
import time


def emit(io,event,**fields):
    try:io.record(event,**fields)
    except Exception as exc:
        errors=getattr(io,'startup_diagnostic_errors',[])
        if len(errors)<8:errors.append(dict(event=event,error=repr(exc)))
        io.startup_diagnostic_errors=errors
        raise RuntimeError('STARTUP_DIAGNOSTIC_ERROR') from exc


def graph(io):
    """One graph query is both evidence and decision; never discard duplicates."""
    clock=io.guard.monotonic if hasattr(io,'guard') else time.monotonic
    start=clock();raw=None;error=None
    try:raw=copy.deepcopy(io.node.get_node_names_and_namespaces())
    except Exception as exc:error=repr(exc)
    end=clock();expected=[('scenario_core',io.namespace),('scenario_peer',io.namespace)]
    state=getattr(io,'startup_state',None);startup=bool(state and state['phase']=='STARTUP')
    valid=error is None and isinstance(raw,(list,tuple)) and all(isinstance(v,(list,tuple)) and len(v)==2 and all(type(x) is str for x in v) for v in raw)
    normalized=[tuple(v) for v in raw] if valid else []
    counts=Counter(normalized);missing=[v for v in expected if v not in counts]
    unexpected=sorted(set(normalized)-set(expected));duplicates=[dict(node=list(k),count=v) for k,v in counts.items() if v>1]
    connections=copy.deepcopy(state.get('connections')) if startup else None
    connection_conflict=bool(connections and any(type(v) is not int or v<0 or v>1 for v in connections.values()))
    connection_missing=bool(connections and any(v==0 for v in connections.values()))
    status=('ERROR' if not valid else 'CONFLICT' if unexpected or duplicates or connection_conflict else
            'PENDING' if missing or connection_missing else 'READY')
    predicates=dict(query_valid=valid,no_unexpected=not unexpected,no_duplicate=not duplicates,
        exact_nodes=len(normalized)==2 and set(normalized)==set(expected),connection_conflict=connection_conflict,
        connections_complete=None if connections is None else all(v==1 for v in connections.values()))
    row=dict(query_start_s=start,query_end_s=end,expected_nodes=expected,expected_count=2,raw_nodes=raw,
        normalized_nodes=normalized,missing=missing,unexpected=unexpected,duplicates=duplicates,
        status=status,predicates=predicates,query_error=error,scope='entire participant-visible graph; no namespace filtering',
        connections=connections,connections_observed_s=state.get('connections_observed_s') if state else None,
        identity=getattr(io,'startup_identity',None),
        owned_children=copy.deepcopy(getattr(io,'startup_owned_children',None)),
        startup_start_s=state.get('start_s') if state else None,deadline_s=state.get('deadline_s') if state else None,
        elapsed_s=end-state['start_s'] if state else None,
        hello_sent=state.get('hello_sent',False) if state else None,hello_received=state.get('hello_received',False) if state else None,
        ready_received=state.get('ready_received',False) if state else None,phase=state.get('phase') if state else 'STRICT_SINGLE_CHECK')
    if state is not None:state['last_graph']=row;state['queries']+=1
    signature=json.dumps([raw,status,connections,row['hello_sent'],row['hello_received'],row['ready_received']],sort_keys=True)
    recording_error=None
    try:
        if state is None or signature!=state.get('last_signature') or status in ('ERROR','CONFLICT'):
            if state and state['recorded_graphs']>=256:raise RuntimeError('STARTUP_DIAGNOSTIC_LIMIT')
            emit(io,'startup_graph_snapshot',**row)
            if state:state['last_signature']=signature;state['recorded_graphs']+=1
    except Exception as exc:recording_error=exc
    if status in ('ERROR','CONFLICT') or (status=='PENDING' and not startup):
        raise RuntimeError('DDS_GRAPH_QUERY_ERROR' if status=='ERROR' else 'DDS_GRAPH_CONFLICT_OR_NOT_READY')
    if recording_error is not None:raise recording_error
    if status=='READY' and not startup:emit(io,'graph_verified',nodes=raw)
    return status=='READY'


def handshake(io,nonce,role,probe,check=lambda:None,limit_s=8.,ready_check=lambda:None):
    """Same fixed startup deadline; missing-only observations may remain pending.

Owner thread waits using existing IO wait; executor keeps processing. No extra
spin, callback wait, activation, probe resend or deadline reset is introduced.
"""
    if role not in ('core','peer'):raise ValueError('STARTUP_ROLE')
    if getattr(io,'startup_state',None) is not None or io.guard.anchor is not None:
        raise RuntimeError('STARTUP_CANNOT_REENTER_ACTIVE_OR_ABORTED')
    start=io.guard.monotonic()
    state=dict(start_s=start,deadline_s=start+limit_s,phase='STARTUP',hello_sent=False,hello_received=False,
        ready_received=False,queries=0,recorded_graphs=0,last_graph=None)
    io.startup_state=state
    if not hasattr(io,'startup_identity'):
        io.startup_identity=dict(binding=asdict(io.binding),role=role,case_id='NOT_SPECIFIED')
    try:
        emit(io,'startup_begin',identity=io.startup_identity,start_s=start,deadline_s=state['deadline_s'])
        while True:
            owned_ready=check() is not False;io.guard.check()
            now=io.guard.monotonic()
            if now>state['deadline_s']:raise RuntimeError('STARTUP_TIMEOUT')
            if hasattr(io,'publisher') and hasattr(io.node,'count_publishers'):
                state['connections']=dict(subscriptions=io.publisher.get_subscription_count(),publishers=io.node.count_publishers(io.sub_topic))
                if getattr(io,'phase',None) is not None:
                    state['connections'].update(phase_subscriptions=io.phase.publisher.get_subscription_count(),
                        phase_publishers=io.node.count_publishers(io.phase.sub_topic))
                state['connections_observed_s']=io.guard.monotonic()
                connected=all(v==1 for v in state['connections'].values())
            else:connected=io.ready()  # minimal offline protocol doubles only
            graph_ready=ready_check() is not False
            if state.get('connections') and any(type(v) is not int or v<0 or v>1 for v in state['connections'].values()):
                raise RuntimeError('DDS_ENDPOINT_CONFLICT')
            if connected and owned_ready and role=='peer' and not state['hello_sent']:
                io.send(probe(io.binding,nonce,'HELLO'));state['hello_sent']=True
            row=io.take()
            if row is not None:
                expected=probe(io.binding,nonce,'HELLO' if role=='core' else 'READY')
                if row[0]!=expected or state['hello_received'] or state['ready_received']:
                    raise RuntimeError('STARTUP_PROBE_MISMATCH')
                state['hello_received' if role=='core' else 'ready_received']=True
                emit(io,'startup_probe_matched',kind='HELLO' if role=='core' else 'READY',received_s=row[1])
            matched=state['hello_received'] if role=='core' else state['ready_received']
            if io.guard.monotonic()>state['deadline_s']:raise RuntimeError('STARTUP_TIMEOUT')
            if connected and owned_ready and graph_ready and matched:
                # The final graph evidence is the query used above, not a later replacement.
                emit(io,'startup_ready_decision',identity=io.startup_identity,graph=state['last_graph'],
                    start_s=start,deadline_s=state['deadline_s'],decision_s=io.guard.monotonic(),probe_matched=True)
                if state['last_graph'] is not None:emit(io,'graph_verified',nodes=state['last_graph']['raw_nodes'])
                emit(io,'graph_ready',role=role)
                if role=='core':io.send(probe(io.binding,nonce,'READY'))
                state['phase']='READY'
                emit(io,'bidirectional_ready' if role=='peer' else 'ready_reply_queued',role=role)
                return
            io.wait(.005)
    except BaseException as exc:
        state['phase']='ABORTED';state['error']=str(exc);state['failure_s']=io.guard.monotonic()
        try:emit(io,'startup_rejected',identity=io.startup_identity,error=str(exc),
                 graph=state['last_graph'],start_s=start,deadline_s=state['deadline_s'],failure_s=state['failure_s'],
                 owned_children=getattr(io,'startup_owned_children',None),
                 hello_sent=state['hello_sent'],hello_received=state['hello_received'],ready_received=state['ready_received'])
        except Exception:pass  # independent diagnostic_errors retained; do not replace primary rejection
        raise

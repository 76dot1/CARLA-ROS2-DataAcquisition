"""M3 owned-actor cleanup action and world-enumeration verification.

Pure data, no simulator calls. Actor descriptions/handles never prove liveness.
Enumeration covers vehicles, walkers and sensors; static map actors are excluded.
Missing observation/action evidence is UNVERIFIED, never an empty-world PASS.
"""

CATEGORIES = ('vehicle.*', 'walker.*', 'sensor.*')

# Reviewed original B3B4 adapter: both false destroy returns and exceptions
# populate detector_errors. Do not infer action success for another version.
HISTORICAL_ADAPTER_SHA256 = '0d1b98fbe4e40da0486cde3f511f1b042e4b0a780e88db41f9ff83f4fbcb09dd'


def cleanup_audit(owned_actor_ids, requested_destroy_ids, destroy_call_results,
                  post_world_actor_ids, *, verification_error=None,
                  handle_level_diagnostics=None):
    def ids(values):
        return (isinstance(values, (list, tuple))
                and all(type(v) is int and v>0 for v in values)
                and len(values)==len(set(values)))
    if not ids(owned_actor_ids) or not ids(requested_destroy_ids):
        raise ValueError('Explicit unique positive actor IDs required')
    owned=set(owned_actor_ids);requested=set(requested_destroy_ids)
    if not requested<=owned:
        raise ValueError('Destroy request outside owned actor scope')
    results={}
    for row in destroy_call_results:
        actor_id=row.get('actor_id')
        if actor_id not in owned or actor_id in results or not (row.get('result') is None or type(row['result']) is bool):
            raise ValueError('Invalid/duplicate destroy result')
        results[actor_id]=row
    action=('FAIL' if any(r.get('result') is False for r in results.values()) else
            'PASS' if requested==owned and set(results)==owned and all(r.get('result') is True for r in results.values())
            else 'UNVERIFIED')
    valid=(verification_error is None and type(post_world_actor_ids) is dict
           and set(post_world_actor_ids)==set(CATEGORIES)
           and all(ids(post_world_actor_ids[k]) for k in CATEGORIES))
    if valid:
        all_ids=[i for k in CATEGORIES for i in post_world_actor_ids[k]]
        valid=len(all_ids)==len(set(all_ids))
    remaining=sorted(owned&set(all_ids)) if valid else None
    unexpected=sorted(set(all_ids)-owned) if valid else None
    absence=('PASS' if not remaining and not unexpected else 'FAIL') if valid else 'UNVERIFIED'
    verdict=('FAIL' if 'FAIL' in (action,absence) else
             'PASS' if action==absence=='PASS' else 'UNVERIFIED')
    return dict(owned_actor_ids=sorted(owned),requested_destroy_ids=sorted(requested),
        destroy_call_results=list(destroy_call_results),action_verdict=action,
        post_world_actor_ids=post_world_actor_ids,enumeration_scope=list(CATEGORIES),
        owned_actor_ids_remaining=remaining,unexpected_actor_ids_remaining=unexpected,
        all_dynamic_actors_absent=(not all_ids) if valid else None,
        verification_error=verification_error,absence_verdict=absence,
        handle_level_diagnostics=handle_level_diagnostics or {},cleanup_verdict=verdict)


def historical_cleanup(record, post, executed_source_sha256):
    """Read-only interpretation of B3B4's original schema, not a new live result.

    Lead/child destroy booleans were NOT serialized. Their success is inferred
    only from the reviewed executed source and its explicitly empty error list.
    The independent actor-ID enumeration proves final absence separately.
    """
    cleanup=record['cleanup'];initial=record['lead_initial'];setup=record['run']['environment']
    owned=sorted(set([initial['ego_id'],initial['lead_id'],*setup['sensor_ids']]))
    direct={int(k[8:]):v for k,v in cleanup.items() if k.startswith('destroy_')}
    missing=set(owned)-set(direct)
    # Original scenario has exactly the lead and its collision child outside
    # base cleanup. Lead ID comes from lead_initial, child from setup ownership.
    inference=(executed_source_sha256==HISTORICAL_ADAPTER_SHA256
        and record.get('source_hashes',{}).get('src/autonomy/adapters/m3_detector_adapter.py')==executed_source_sha256
        and cleanup.get('detector_errors')==[] and cleanup.get('errors')==[]
        and len(missing)==2 and initial['lead_id'] in missing
        and len(missing&set(setup['sensor_ids']))==1)
    rows=[];requested=[]
    for actor_id in owned:
        if actor_id in direct:
            requested.append(actor_id)
            rows.append(dict(actor_id=actor_id,result=direct[actor_id],evidence='ORIGINAL_EXPLICIT_RETURN'))
        else:
            if inference:requested.append(actor_id)
            rows.append(dict(actor_id=actor_id,result=True if inference else None,
                evidence='SOURCE_AND_ERROR_LOG_INFERENCE' if inference else 'NOT_RECORDED',
                raw_destroy_return='NOT_RECORDED'))
    audit=cleanup_audit(owned,requested,rows,post.get('actors') if post else None,
        handle_level_diagnostics=dict(original_lead_absent=cleanup.get('lead_absent'),
                                      original_cleanup_ok=cleanup.get('ok')))
    audit['historical_inference_used']=inference
    audit['live_new_verification']='NOT_RUN'
    return audit

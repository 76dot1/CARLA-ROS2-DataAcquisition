"""Small lead/signal connection contract; no CARLA or evaluator input."""
from .m3_follow import follow_stamp_fresh,TIMING
from .m3_sensor_lead import LeadSelection
from .types import Source


def validate_lead(selection,clock):
    if selection is None:return 'MISSING_LEAD_OBSERVATION'
    if type(selection) is not LeadSelection:return 'INVALID_LEAD_TYPE'
    obs=selection.observation;proof=selection.evidence;stamps=[o.stamp for o in proof.origins]
    if not proof.coverage_valid or proof.invalid_reason or not obs.stamp.valid:return 'INVALID_LEAD_OBSERVATION'
    if obs.stamp.source not in (Source.SENSOR,Source.DERIVED) or len(stamps)<2 or any(s.source is not Source.SENSOR for s in stamps):return 'NON_SENSOR_LEAD_LINEAGE'
    if not all(follow_stamp_fresh(s,clock) for s in [obs.stamp,*stamps]):return 'STALE_OR_FUTURE_LEAD_OBSERVATION'
    if max(s.timestamp_s for s in stamps)-min(s.timestamp_s for s in stamps)>TIMING.max_skew_s:return 'LEAD_TIME_SKEW'
    return None

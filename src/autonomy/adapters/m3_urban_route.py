"""Explicit single-junction candidate gate; existing M1/M2 gate is unchanged."""
import math

from .route_map_validation import POSITION_TOLERANCE_M


def validate_urban_route(road_map, document):
    points = document['route']
    corridor = [tuple(x) for x in document['approved_corridor']]
    if len(points) < 2 or len(set(corridor)) != len(corridor):
        raise ValueError('Invalid explicit corridor')
    observed = []
    previous = None
    errors = []
    for index, p in enumerate(points):
        if not all(math.isfinite(p[k]) for k in ('x_m','y_m','z_m','yaw_rad','s','lane_width_m')):
            raise ValueError('Nonfinite route geometry')
        w = road_map.get_waypoint_xodr(p['road_id'], p['lane_id'], p['s'])
        if w is None:
            raise ValueError('Missing canonical waypoint')
        key = (w.road_id, w.lane_id, w.junction_id)
        if (key not in corridor or p['junction_id'] != w.junction_id
                or (w.road_id,w.lane_id)!=(p['road_id'],p['lane_id'])
                or abs(w.s-p['s'])>1e-6):
            raise ValueError('Unapproved junction/lane')
        if not observed or observed[-1] != key:
            observed.append(key)
        t = w.transform
        error = math.dist((p['x_m'], p['y_m'], p['z_m']),
                          (t.location.x, -t.location.y, t.location.z))
        yaw_error = math.remainder(p['yaw_rad'] + math.radians(t.rotation.yaw), 2*math.pi)
        if (not math.isfinite(error) or error > POSITION_TOLERANCE_M
                or not math.isfinite(yaw_error) or abs(yaw_error) > .001
                or abs(p['lane_width_m']-w.lane_width) > .05
                or p['section_id'] != w.section_id or p['is_junction'] != w.is_junction):
            raise ValueError('Canonical geometry mismatch')
        if previous is not None:
            # Recorded generation distance, not Euclidean chord or across-road ds.
            step = p['advance_m']
            if not math.isfinite(step) or not 0 < step <= 1.0:
                raise ValueError('Invalid sampling advance')
            matches = [n for n in previous.next(step)
                       if (n.road_id, n.lane_id, n.section_id) ==
                          (w.road_id, w.lane_id, w.section_id)
                       and n.transform.location.distance(t.location) <= POSITION_TOLERANCE_M]
            if len(matches) != 1:
                raise ValueError('Route successor mismatch')
        errors.append(error)
        previous = w
    if observed != corridor:
        raise ValueError('Corridor order/incompleteness')
    if [points[-1][k] for k in ('road_id', 'lane_id', 's')] != document['endpoint_address']:
        raise ValueError('Endpoint mismatch')
    return dict(points=len(points), transitions=len(observed)-1,
                max_canonical_error_m=max(errors), actual=False,
                scope='static centerline/connectivity only; body envelope separate')

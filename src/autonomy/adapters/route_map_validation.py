"""Static map consistency only; never alters Route geometry or vehicle control."""
import math


POSITION_TOLERANCE_M = .15  # Original gate, now compared at the same road/lane/s.
WIDTH_TOLERANCE_M = .05
HEADING_TOLERANCE_RAD = .001  # Stored map pose agreement, not tracking tolerance.
S_TOLERANCE_M = 1e-6  # Address round-trip tolerance, not a sampling allowance.


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def _heading(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def validate_route_map(road_map, points, location_factory, stops=()):
    """Return plain diagnostics, or reject before spawn. No dynamic ego inputs.

    All-s routes use canonical XODR addresses. Entirely s-less historical
    routes keep the original nearest-waypoint distance gate; mixed/invalid
    metadata must not silently downgrade to that legacy path.
    """
    if not points:
        raise RuntimeError('Route map mismatch: empty route')
    addressed = ['s' in p for p in points]
    if any(addressed) and not all(addressed):
        raise RuntimeError('Route map mismatch: partial canonical metadata')
    canonical = all(addressed)
    diagnostics = []
    previous = None
    previous_ds = None
    for index, p in enumerate(points):
        def reject(reason):
            raise RuntimeError(f'Route map mismatch: point {index}: {reason}')

        if (type(p.get('road_id')) is not int or type(p.get('lane_id')) is not int
                or any(not _finite(p.get(k)) for k in
                       ('x_m', 'y_m', 'z_m', 'yaw_rad', 'lane_width_m'))):
            reject('invalid identity/pose metadata')
        loc = location_factory(x=p['x_m'], y=-p['y_m'], z=p['z_m'])
        nearest = road_map.get_waypoint(loc, project_to_road=False)
        if (nearest is None or nearest.is_junction
                or (nearest.road_id, nearest.lane_id) != (p['road_id'], p['lane_id'])
                or not _finite(nearest.lane_width)
                or abs(nearest.lane_width - p['lane_width_m']) > WIDTH_TOLERANCE_M):
            reject('nearest lane identity/junction/width')
        target = nearest
        if canonical:
            if not _finite(p['s']) or p['s'] < 0:
                reject('invalid s')
            target = road_map.get_waypoint_xodr(p['road_id'], p['lane_id'], p['s'])
            if (target is None or target.is_junction
                    or (target.road_id, target.lane_id) != (p['road_id'], p['lane_id'])
                    or not _finite(target.s) or abs(target.s - p['s']) > S_TOLERANCE_M
                    or not _finite(target.lane_width)
                    or abs(target.lane_width - p['lane_width_m']) > WIDTH_TOLERANCE_M):
                reject('canonical lane/s/junction/width')
        t = target.transform
        if not all(_finite(v) for v in (t.location.x, t.location.y, t.location.z, t.rotation.yaw)):
            reject('non-finite map pose')
        distance = math.dist((loc.x, loc.y, loc.z), (t.location.x, t.location.y, t.location.z))
        yaw_error = _heading(p['yaw_rad'], -math.radians(t.rotation.yaw))
        if distance > POSITION_TOLERANCE_M:
            reject('canonical position' if canonical else 'legacy nearest position')
        if canonical and abs(yaw_error) > HEADING_TOLERANCE_RAD:
            reject('canonical heading')
        if canonical and previous is not None:
            if (p['road_id'], p['lane_id']) == (previous['road_id'], previous['lane_id']):
                ds = p['s'] - previous['s']
                forward = ((p['x_m'] - previous['x_m']) * math.cos(previous['yaw_rad'])
                           + (p['y_m'] - previous['y_m']) * math.sin(previous['yaw_rad']))
                if abs(ds) <= S_TOLERANCE_M or (previous_ds is not None and ds * previous_ds <= 0) or forward <= 0:
                    reject('canonical order/direction')
                previous_ds = ds
            else:
                previous_ds = None
        if any(loc.distance(stop.transform.location) < 8 for stop in stops):
            raise RuntimeError('Signal boundary near route')
        n = nearest.transform
        if not all(_finite(v) for v in (n.location.x, n.location.y, n.location.z, n.rotation.yaw)):
            reject('non-finite nearest pose')
        dx, dy, dz = n.location.x-loc.x, n.location.y-loc.y, n.location.z-loc.z
        yaw = math.radians(n.rotation.yaw)
        diagnostics.append(dict(index=index, mode='canonical_xodr' if canonical else 'legacy_nearest',
            road_id=p['road_id'], lane_id=p['lane_id'], stored_s=p.get('s'),
            canonical_position_error_m=distance if canonical else None,
            canonical_heading_error_rad=yaw_error if canonical else None,
            nearest_s=getattr(nearest, 's', None), nearest_distance_m=math.sqrt(dx*dx+dy*dy+dz*dz),
            nearest_along_m=dx*math.cos(yaw)+dy*math.sin(yaw),
            nearest_cross_m=-dx*math.sin(yaw)+dy*math.cos(yaw),
            nearest_heading_error_rad=_heading(p['yaw_rad'], -yaw)))
        previous = p
    return dict(status='PASS', mode='canonical_xodr' if canonical else 'legacy_nearest',
                position_tolerance_m=POSITION_TOLERANCE_M,
                heading_tolerance_rad=HEADING_TOLERANCE_RAD if canonical else None,
                points=diagnostics)

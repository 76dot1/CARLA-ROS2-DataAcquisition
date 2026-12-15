"""Track a directed polyline from a pose in the ROS map frame."""
import math


def tracking_target(points, pose, index, acquired, lookahead):
    x, y, yaw = pose
    hx, hy = math.cos(yaw), math.sin(yaw)
    best = None
    # On a replacement path the car may already be partway along it. Take
    # the first contiguous set of compatible segments at a crossing.
    start = max(0, index - 1) if acquired else 0
    stop = min(len(points) - 1, index + 15) if acquired else len(points) - 1
    for i in range(start, stop):
        ax, ay = points[i]
        bx, by = points[i + 1]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        if length < 0.01:
            continue
        if hx * dx + hy * dy < 0.45 * length:
            continue
        u = min(1., max(0., ((x - ax) * dx + (y - ay) * dy) / length**2))
        px, py = ax + u * dx, ay + u * dy
        offset = math.hypot(px - x, py - y)
        if offset > 1.8:
            if best is not None:
                break
            continue
        if best is None or offset < best[0]:
            best = offset, i, px, py
    if best is None:
        return None
    _, segment, tx, ty = best
    for i in range(segment + 1, len(points)):
        bx, by = points[i]
        length = math.hypot(bx - tx, by - ty)
        if length >= lookahead:
            tx += (bx - tx) * lookahead / length
            ty += (by - ty) * lookahead / length
            break
        lookahead -= length
        tx, ty = bx, by
    dx, dy = tx - x, ty - y
    if dx * hx + dy * hy <= 0.05:
        return None
    lateral = dy * hx - dx * hy
    steer = math.atan2(-2 * 2.9 * lateral, dx * dx + dy * dy) / math.radians(70)
    return segment, max(-1., min(1., steer))

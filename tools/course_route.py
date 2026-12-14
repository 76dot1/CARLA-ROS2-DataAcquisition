"""Read maneuvers from the directed route chosen before departure in RViz."""
from itertools import groupby
from math import hypot
from agents.navigation.local_planner import RoadOption

from junction_movements import Movement
from collision_avoidance_system.lane_guidance import connector_direction


def initial_connector_section(route):
    """Survey a lane cross section inside the connector, upstream of the start.

    Return its centre and unit travel direction (map XY). The driver checks its
    actual GNSS/compass footprint against this section on the first exposure.
    """
    if not route or not route[0][0].is_junction:
        return None
    start = route[0][0]
    current = start
    for _ in range(12):
        previous = current.previous(.5)
        if len(previous) != 1:
            break
        upstream = previous[0]
        if not upstream.is_junction or upstream.junction_id != start.junction_id:
            break
        section = upstream.transform
        tangent = section.get_forward_vector()
        step = current.transform.location - section.location
        if step.dot(tangent) <= .1 or step.length() > .85:
            return None
        current = upstream
    if current is start:
        return None
    pose = current.transform
    tangent = pose.get_forward_vector()
    norm = hypot(tangent.x, tangent.y)
    if norm < .9:
        return None
    return ((pose.location.x, pose.location.y), (tangent.x/norm, tangent.y/norm))


def lane_changes(route):
    result = []
    for i, ((origin,action),(target,following)) in enumerate(zip(route, route[1:])):
        if action != following or action not in (RoadOption.CHANGELANELEFT,RoadOption.CHANGELANERIGHT):
            continue
        tf = origin.transform
        lateral = (target.transform.location-tf.location).dot(tf.get_right_vector())
        if abs(lateral) > .55 * origin.lane_width:
            result.append((i,'right' if lateral>0 else 'left'))
    return result


def junction_checks(route):
    checks=[]
    for inside, group in groupby(range(len(route)),lambda i:route[i][0].is_junction):
        if not inside:
            continue
        indices=list(group)
        a,b=indices[0],indices[-1]
        approach=route[max(0,a-1)][0]
        departure=route[min(len(route)-1,b+1)][0]
        turn=connector_direction(approach.transform.rotation.yaw,departure.transform.rotation.yaw)
        labels={action for _,action in route[a:b+1]}
        if turn=='straight' and (a==0 or b==len(route)-1):
            if RoadOption.RIGHT in labels:
                turn='right'
            elif RoadOption.LEFT in labels:
                turn='left'
        checks.append((a,b,Movement(turn,[wp for wp,_ in route[a:b+1]],approach,departure,route[a][1])))
    return checks


def right_branch_exits(checks):
    """Find right turns off a two-way main road into a sole-entry branch at planning time."""
    import carla
    from collision_avoidance_system.lane_geometry import coincides

    result = set()
    for entry, _, move in checks:
        if move.name.split('-')[-1] != 'right' or not move.inside:
            continue
        junction = move.inside[0].get_junction()
        if junction is None:
            continue
        edges = junction.get_waypoints(carla.LaneType.Driving)
        incoming = move.approach.transform.get_forward_vector()
        outgoing = move.departure.transform.get_forward_vector()
        if abs(incoming.dot(outgoing)) > .35:
            continue
        # Every directed connector must belong to the simple T pattern.
        # An extra feeder, crossing, partial route or ambiguous bearing falls
        # back to normal merge observation. No road identifiers are used.
        def bearing(wp):
            heading = wp.transform.get_forward_vector()
            for name, axis in [('main', incoming), ('branch', outgoing)]:
                projection = axis.dot(heading)
                if abs(projection) > .95:
                    return name if projection > 0 else 'reverse_' + name
            return 'unknown'

        pairs = [(bearing(a), bearing(b)) for a,b in edges]
        branch = ('main','branch')
        pattern = {('main','main'), ('reverse_main','reverse_main'),
                   ('reverse_branch','main'), branch}
        if set(pairs) != pattern or pairs.count(branch) != 1:
            continue
        a,b = edges[pairs.index(branch)]
        if (coincides(a.transform, move.approach.transform, 3.) and
                coincides(b.transform, move.departure.transform, 3.)):
            result.add(entry)
    return result


def prepare_right_entries(route, planner):
    """Retain the chosen endpoints and junction; enter and exit in the curb lane."""
    import carla
    from directed_route import route_from_lane
    from turn_entry import adjacent_driving

    prepared=list(route)
    after=0
    while True:
        bad=next(((a,b,m) for a,b,m in junction_checks(prepared)
                  if a>=after and m.name=='right' and
                  (adjacent_driving(m.approach,'right') or adjacent_driving(m.departure,'right'))),None)
        if bad is None:
            return prepared
        a,b,turn=bad
        upstream=a-1
        while upstream>after and not prepared[upstream-1][0].is_junction:
            upstream-=1
        fixed=False
        for k in range(upstream,a-1):
            src=prepared[k][0]
            if not src.lane_change & carla.LaneChange.Right or not adjacent_driving(src,'right'):
                continue
            dst=src.get_right_lane()
            tail=route_from_lane(planner,dst,prepared[-1][0])
            legs=junction_checks(tail)
            if not legs:
                continue
            first,last,leg=legs[0]
            if (leg.name!='right' or first<22 or adjacent_driving(leg.approach,'right')
                    or adjacent_driving(leg.departure,'right')):
                continue
            # Require the same junction mouth and outbound heading, allowing
            # the lateral displacement to the neighbouring lane.
            original,outer=turn.departure.transform,leg.departure.transform
            delta=outer.location-original.location
            if (delta.length()>12. or abs(delta.dot(original.get_forward_vector()))>5.
                    or original.get_forward_vector().dot(outer.get_forward_vector())<.9):
                continue
            action=RoadOption.CHANGELANERIGHT
            prepared=prepared[:k]+[(src,action),(dst,action)]+tail[1:]
            after=k+last+2
            fixed=True
            break
        if not fixed:
            raise ValueError('No connected curb-lane right turn with sufficient merge space')

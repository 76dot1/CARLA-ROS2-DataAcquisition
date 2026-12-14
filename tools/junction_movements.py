"""Enumerate legal lane-to-lane movements for junction demonstrations."""
from dataclasses import dataclass

import carla
from agents.navigation.local_planner import RoadOption

from collision_avoidance_system.lane_geometry import coincides
from collision_avoidance_system.lane_guidance import connector_direction
from turn_entry import adjacent_driving


@dataclass
class Movement:
    name: str
    inside: list
    approach: object
    departure: object
    action: RoadOption


def through_feeders(edges, exit_wp):
    """Through lanes that end in this same directed junction exit."""
    for source, dest in edges:
        if (coincides(dest.transform, exit_wp.transform, 1.)
                and source.transform.get_forward_vector().dot(dest.transform.get_forward_vector()) > .95):
            yield source


def movements(road, signals, *, require_stream_merge=True):
    junctions = {p.junction_id: p.get_junction() for edge in road.get_topology() for p in edge if p.is_junction}
    result = []
    for junction in junctions.values():
        edges = junction.get_waypoints(carla.LaneType.Driving)
        bearings = []
        for a,b in edges:
            for yaw in (a.transform.rotation.yaw+180, b.transform.rotation.yaw):
                if all(abs((yaw-other+180)%360-180)>48 for other in bearings):
                    bearings.append(yaw)
        for a,b in edges:
            before, after = a.previous(.5), b.next(.5)
            if len(before)!=1 or len(after)!=1 or before[0].is_junction or after[0].is_junction:
                continue
            entry, exit_lane = before[0], after[0]
            direction = connector_direction(entry.transform.rotation.yaw,exit_lane.transform.rotation.yaw)
            if direction=='uturn':
                continue
            if direction in ('left','right') and (adjacent_driving(entry,direction) or adjacent_driving(exit_lane,direction)):
                continue
            approaches = [ap for ap,stop,_ in signals.stops_for(entry) if coincides(stop.transform,entry.transform,2)]
            if not approaches:
                continue
            unsigned = approaches[0].yield_only
            # The streamed-traffic fixture needs a through approach feeding the same exit.
            if require_stream_merge and unsigned and direction == 'right' and not any(through_feeders(edges, b)):
                continue
            name = f'{len(bearings)}-' + ('unsigned-' if unsigned else '') + direction
            action = {'left':RoadOption.LEFT,'right':RoadOption.RIGHT,'straight':RoadOption.STRAIGHT}[direction]
            result.append(Movement(name,[a]+list(a.next_until_lane_end(1.))+[b],entry,exit_lane,action))
    return result

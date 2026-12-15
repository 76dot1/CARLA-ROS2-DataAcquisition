"""Choose an approach on the selected route where a real rear vehicle can pass."""
from dataclasses import dataclass
import random

from collision_avoidance_system.lane_geometry import LaneIndex

import carla
from agents.navigation.local_planner import RoadOption

CHANGES = (RoadOption.CHANGELANELEFT, RoadOption.CHANGELANERIGHT)


def rear_path(lane, distance, allow_connector=False):
    """Follow continuous driving lanes behind and ahead, stopping before a junction."""
    back = [lane]
    while len(back) <= distance or back[-1].is_junction:
        prev = back[-1].previous(1.)
        if not prev or len(back) > distance+60:
            return []
        if not allow_connector and (len(prev) != 1 or prev[0].is_junction):
            return []
        heading = back[-1].transform.get_forward_vector()
        back.append(max(prev, key=lambda wp: heading.dot(wp.transform.get_forward_vector())))
    path = list(reversed(back))
    for _ in range(90):
        nxt = path[-1].next(1.)
        if len(nxt) != 1 or nxt[0].is_junction:
            break
        path.append(nxt[0])
    if len(path) < len(back) + 35:
        return []
    return [(p, RoadOption.LANEFOLLOW) for p in path]


@dataclass
class MergeSite:
    first: int
    station: int
    last: int
    lanes: LaneIndex


def select_sites(route):
    sites = []
    for i, ((source, action), (dest, following)) in enumerate(zip(route, route[1:])):
        if action not in CHANGES or action != following or source.lane_id == dest.lane_id:
            continue
        first, last = i, i + 1
        while (first > 0 and i - first < 64 and not route[first-1][0].is_junction
               and route[first-1][1] not in CHANGES):
            first -= 1
        while (last + 1 < len(route) and not route[last+1][0].is_junction
               and route[last+1][1] not in CHANGES):
            last += 1
        left = action == RoadOption.CHANGELANELEFT
        permission = carla.LaneChange.Left if left else carla.LaneChange.Right
        lanes, possible = LaneIndex(), []
        for j in range(first, last + 1):
            wp = route[j][0]
            if j <= i:
                origin, target = wp, wp.get_left_lane() if left else wp.get_right_lane()
            else:
                origin, target = (wp.get_right_lane() if left else wp.get_left_lane()), wp
            if not origin or not target or not origin.lane_change & permission:
                continue
            if (origin.lane_type != carla.LaneType.Driving or target.lane_type != carla.LaneType.Driving
                    or origin.lane_id * target.lane_id <= 0 or wp.is_junction):
                continue
            lanes.add(target, True)
            # Leave room to yield, recheck the gap, then complete the blend.
            if j % 3 == 0 and last - j >= 36 and j < i + 50 and rear_path(target, 18):
                possible.append(j)
        if possible:
            rolling = [j for j in possible if j >= 12] or possible
            # Prefer enough runway for an aborted attempt and a second blend.
            retry_room = [j for j in rolling if last - j >= 65]
            sites.append(MergeSite(first, random.choice(retry_room or rolling), last, lanes))
    return sites

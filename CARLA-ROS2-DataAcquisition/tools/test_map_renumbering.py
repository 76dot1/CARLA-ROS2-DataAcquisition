"""Use the installed maps to check that changing every road ID preserves driver decisions."""
from collections import Counter
import math
import os
from pathlib import Path
import xml.etree.ElementTree as ET
from unittest.mock import Mock

import carla
import pytest
from agents.navigation.global_route_planner import GlobalRoutePlanner

from collision_avoidance_system.signal_timing import JunctionSignals
from directed_route import nearby_lanes, select_connected_route
from drive_to import maneuver
from indicators import turn_indicators
from route_picker import centerline_marker


def renumber(xml):
    root = ET.fromstring(xml)
    ids = {road.get('id'): str(i) for i, road in enumerate(reversed(root.findall('road')), 10000)}
    for road in root.findall('road'):
        road.set('id', ids[road.get('id')])
    for node in root.iter():
        if node.get('elementType') == 'road':
            node.set('elementId', ids[node.get('elementId')])
        for attr in ('incomingRoad', 'connectingRoad', 'linkedRoad', 'roadId'):
            if node.get(attr) in ids:
                node.set(attr, ids[node.get(attr)])
    return ET.tostring(root, encoding='unicode')


def pose_key(tf):
    p = tf.location
    return round(p.x, 1), round(p.y, 1), round(p.z, 1), round(tf.rotation.yaw % 360, 1)


def signals_and_markings(road):
    world = Mock()
    world.get_actors.return_value.filter.return_value = []
    net = JunctionSignals(world, road)
    approaches = {pose_key(line): (a.plan, tuple(a.phase(t) for t in range(180)),
                                   tuple(sorted(a.movements[index])))
                  for a in net.approaches for index, (_, line) in a.lanes.items()}
    samples = [(w.transform, w) for w in road.generate_waypoints(1.5)]
    lines = centerline_marker(road, samples, 1.5)
    return approaches, Counter((round(p.x, 2), round(p.y, 2), round(p.z, 2)) for p in lines.points)


@pytest.mark.parametrize('name', ['Town01', 'Town02', 'Town03', 'Town04', 'Town05_Opt', 'Town06', 'Town07', 'Town10HD'])
def test_decisions_survive_road_renumbering(name):
    f = Path(os.getenv('CARLA_ROOT', '')) / 'CarlaUE4/Content/Carla/Maps/OpenDrive' / (name + '.xodr')
    if not f.is_file():
        pytest.skip(f'{name} is not installed')
    xml = f.read_text()
    orig, changed = (carla.Map(name, doc) for doc in (xml, renumber(xml)))
    assert signals_and_markings(orig) == signals_and_markings(changed)
    if name == 'Town05_Opt':
        # Replay the actual RViz click and drag, including its map-plane height.
        endpoints = [(carla.Location(-9.99631, 205.411), -.00599927),
                     (carla.Location(-224.035, -116.591), -1.17445)]
    else:
        lanes = sorted((w for w in orig.generate_waypoints(15) if not w.is_junction),
                       key=lambda w: pose_key(w.transform))
        first, last = next((start, end) for start in lanes for end in start.next(90.)
                           if not end.is_junction and start.transform.location.distance(end.transform.location) > 40)
        endpoints = [(w.transform.location, math.radians(w.transform.rotation.yaw)) for w in (first, last)]
    results = []
    for road in (orig, changed):
        planner = GlobalRoutePlanner(road, 1.)
        points = [(w.transform,w) for w in road.generate_waypoints(1.5)]
        start, goal = (nearby_lanes(points, p, yaw) for p,yaw in endpoints)
        delta = endpoints[1][0] - endpoints[0][0]
        _, _, route = select_connected_route(planner, start, goal, math.atan2(delta.y, delta.x), False)
        assert route
        results.append(([(pose_key(w.transform), option) for w, option in route], turn_indicators(route),
                        [maneuver(route[i:i+70], w)[:2] for i,(w, _) in enumerate(route)]))
    assert results[0] == results[1]

"""Validate the roadside objects that identify an unsigned approach to cameras."""
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import carla
import pytest

from collision_avoidance_system.signal_timing import JunctionSignals
from collision_avoidance_system.yield_signs import draw_yield_signs, make_yield_sign, yield_signs


MAPS = Path(os.environ.get('CARLA_ROOT', ''))/'CarlaUE4/Content/Carla/Maps/OpenDrive'


@pytest.mark.parametrize('path', sorted(p for p in MAPS.glob('*.xodr') if not p.stem.endswith('_Opt')),
                         ids=lambda path: getattr(path, 'stem', ''))
def test_each_unsigned_approach_has_a_right_roadside_sign(path):
    road = carla.Map(path.stem, path.read_text())
    world = Mock()
    world.get_actors.return_value.filter.return_value = []
    network = JunctionSignals(world, road, survey_lines=False)
    approaches = [a for a in network.approaches if a.yield_only]
    signs = yield_signs(road, network.approaches)
    assert len(signs)==len(approaches)
    for approach, sign in zip(approaches, signs):
        lane = approach.lanes_left_to_right[-1][0]
        tf, foot = lane.transform, sign.foot
        delta = foot-tf.location
        assert -5.5 <= delta.dot(tf.get_forward_vector()) <= -.4
        assert delta.dot(tf.get_right_vector()) > lane.lane_width/2+1.
        for offset in (0., -.85, .85):
            probe = foot+tf.get_right_vector()*offset
            below = road.get_waypoint(probe, False, carla.LaneType.Driving)
            assert below is None or abs(below.transform.location.z-foot.z)>2.


def test_unsigned_triangle_and_blue_tab_face_upstream_and_are_rendered_together():
    lane = SimpleNamespace(transform=carla.Transform(carla.Location(0.,0.,1.),
                                                     carla.Rotation(yaw=90.)),lane_width=3.5)
    road = Mock()
    road.get_waypoint.return_value = None
    sites = Mock()
    sites.clear.return_value = True
    sign = make_yield_sign(road, sites, lane)
    debug = Mock()
    draw_yield_signs(debug, [sign], sign.foot, 12.)
    assert debug.draw_line.call_count==len(sign.strokes)
    draw_yield_signs(debug, [sign], sign.foot, 12.2)
    assert debug.draw_line.call_count==len(sign.strokes)

    layers = {}
    for a,b,width,color in sign.strokes:
        rgb = color.r,color.g,color.b
        layers.setdefault(rgb, []).append((a,b,width))
        if rgb!=(0,0,0):
            assert (a-sign.foot).dot(lane.transform.get_forward_vector())<-.04
    red = layers[1,0,0]
    bottom = min(red, key=lambda bar: bar[0].z)
    top = max(red, key=lambda bar: bar[0].z)
    assert top[0].z-bottom[0].z==pytest.approx(1.4)
    assert bottom[0].distance(bottom[1])<.025
    assert top[0].distance(top[1])==pytest.approx(1.6)
    blue = layers[0,0,1]
    assert max(a.z for a,_,_ in blue)<bottom[0].z
    assert any(a.z<b.z and (b-a).dot(lane.transform.get_right_vector())>0
               for a,b,_ in layers[4,4,4] if a.z<bottom[0].z)

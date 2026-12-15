from types import SimpleNamespace

import carla
import pytest

from collision_avoidance_system.lane_guidance import (
    LaneGuidance, WHITE, arrow_paths, connector_direction,
)


@pytest.mark.parametrize('incoming,exit_yaw,direction', [
    (88, 0, 'left'), (0, 90, 'right'), (-177, 178, 'straight'), (25, -149, 'uturn')])
def test_connector_direction(incoming, exit_yaw, direction):
    assert connector_direction(incoming, exit_yaw) == direction


def test_short_approach_has_matching_ground_and_overhead_arrows():
    wp = SimpleNamespace(transform=carla.Transform(), lane_width=3.5, previous=lambda _: [])
    movements = {'straight', 'left'}
    approach = SimpleNamespace(lanes={0: (wp, wp.transform)}, movements={0: movements})
    guidance = LaneGuidance([approach])
    strokes = guidance.displays[0].strokes
    road = [(a, b) for a, b, _, color in strokes if color is WHITE and a.z < 1]
    sign = [(a, b) for a, b, _, color in strokes if color is WHITE and a.z > 4]
    expected = sum(len(path)-1 for path in arrow_paths(movements))
    assert len(road) == len(sign) == expected
    for (a, b), (c, d) in zip(road, sign):
        assert b.y-a.y == pytest.approx(d.y-c.y, abs=1e-5)
        assert (b.x-a.x)/1.4 == pytest.approx((d.z-c.z)/1.30, abs=1e-5)

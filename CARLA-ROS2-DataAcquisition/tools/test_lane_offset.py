import math

import numpy as np
import pytest

from course_sensor_driver import lane_center_offset


@pytest.mark.parametrize('signed_width', [-3.5, 3.5])
@pytest.mark.parametrize('signed_radius', [-40., 40.])
def test_longitudinally_staggered_lane_centres_on_a_bend(signed_width, signed_radius):
    heading = 6. / signed_radius
    tangent = np.array([math.cos(heading), math.sin(heading)])
    normal = np.array([-tangent[1], tangent[0]])
    source_ahead = signed_radius * np.array([math.sin(heading), 1. - math.cos(heading)])
    target = source_ahead + signed_width * normal
    points = np.array([[-.065, 0.], [0., 0.], target, target + tangent])
    assert lane_center_offset(points, 1, tangent) == pytest.approx(-signed_width)


@pytest.mark.parametrize('signed_width', [-3., 4.])
def test_straight_spacing_ignores_station_difference_and_repeated_samples(signed_width):
    points = np.array([[-1., 0.], [0., 0.], [0., 0.], [6., signed_width]])
    assert lane_center_offset(points, 2, np.array([.7, 0.])) == pytest.approx(-signed_width)


def test_start_or_incompatible_incoming_tangent_uses_target_normal():
    points = np.array([[1., 0.], [0., 0.], [5., -3.5]])
    tangent = np.array([1., 0.])
    assert lane_center_offset(points[1:], 0, tangent) == 3.5
    assert lane_center_offset(points, 1, tangent) == 3.5
    assert lane_center_offset(points, 1, np.zeros(2)) == 0.

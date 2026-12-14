from types import SimpleNamespace

import carla
import numpy as np
import pytest

from collision_avoidance_system.left_turn_camera import (
    FOCAL, HEIGHT, WIDTH, LeftTurnCamera, sample_path,
)


def images():
    tags = np.ones((HEIGHT, WIDTH), dtype=np.uint8)  # road
    depth = np.full(tags.shape, 1000., dtype=np.float32)
    return tags, depth


def scene():
    camera = np.eye(4)
    camera[2, 3] = 1.85
    x = np.arange(4., 16., .6)
    path = np.stack([x, x*0., x*0.], axis=1)
    return camera, path


def mark(tags, depth, y, tag):
    x, z = 10., .9
    col = round(WIDTH/2 - .5 + FOCAL*y/x)
    row = round(HEIGHT/2 - .5 - FOCAL*(z-1.85)/x)
    tags[row-2:row+3, col-1:col+2] = tag
    depth[row-2:row+3, col-1:col+2] = x


@pytest.mark.parametrize(('tag', 'expected'), [(14, 'vehicle'), (12, 'pedestrian')])
def test_observe_stationary_target_and_clear_after_departure(tag, expected):
    monitor = LeftTurnCamera()
    camera, path = scene()
    tags, depth = images()
    mark(tags, depth, 0., tag)
    assert monitor.classify(tags, depth, camera, path, 1., 1.) == expected
    assert monitor.classify(*images(), camera, path, 1., 1.1) == 'clear'


def test_approaching_target_predicted_from_successive_exposures():
    monitor = LeftTurnCamera()
    camera, path = scene()
    tags, depth = images()
    mark(tags, depth, 2.8, 12)
    assert monitor.classify(tags, depth, camera, path, 1., 1.) == 'clear'
    monitor.last_stamp = 1.
    tags, depth = images()
    mark(tags, depth, 2.3, 12)
    assert monitor.classify(tags, depth, camera, path, 1., 1.2) == 'pedestrian'


def test_hidden_or_out_of_frame_sweep_cannot_grant_clearance():
    camera, path = scene()
    tags, depth = images()
    monitor = LeftTurnCamera()
    assert monitor.classify(tags, depth, camera, path, 1., 1.) == 'clear'
    assert monitor.classify(tags, depth*0 + 2., camera, path, 1., 1.1) == 'view obstructed'
    path[:, 0] *= -1.
    assert monitor.classify(tags, depth, camera, path, 1., 1.2) == 'view obstructed'


def test_only_recent_synchronized_frames_with_odometry_enable_release():
    monitor = LeftTurnCamera()
    pose = carla.Transform()
    ego = SimpleNamespace(bounding_box=carla.BoundingBox(carla.Location(z=1.),
                                                        carla.Vector3D(2., 1., .8)))
    turn = SimpleNamespace(key=(1,), movement=[carla.Location(x=12.), carla.Location(x=18.)],
                           line=carla.Transform(carla.Location(x=5.)))
    monitor.sensors, monitor.key = [True], turn.key
    monitor.mount = np.eye(4)
    monitor.mount[2, 3] = 1.85
    raw = np.full((HEIGHT, WIDTH, 4), 255, np.uint8)
    tags = np.ones_like(raw)

    def measure(stamp):
        return monitor.status_for(None, ego, turn, 0, [(stamp, pose)], stamp)

    def send(index, stamp):
        for queue, pixels in zip(monitor.images, [tags, raw]):
            queue.append(SimpleNamespace(frame=index, timestamp=stamp, raw_data=pixels.tobytes()))

    assert measure(.1) == 'waiting for camera'
    send(1, .1)
    assert measure(.1) == 'clear'
    assert measure(.6) == 'waiting for camera'
    send(6, .6)
    assert measure(.6) == 'waiting for camera'  # a genuine gap resets continuous clearance
    send(7, .7)
    assert measure(.7) == 'clear'
    monitor.images[0].clear()
    assert measure(.8) == 'waiting for camera'


def test_sweep_advances_on_connector_and_curves_left():
    turn = SimpleNamespace(line=carla.Transform(), movement=[
        carla.Location(x=4.), carla.Location(x=12.), carla.Location(x=17., y=-4.),
        carla.Location(x=18., y=-10.)])
    pose = carla.Transform(carla.Location(x=8.))
    path = sample_path(turn, 1, pose, 2.)
    assert np.linalg.norm(path[0, :2] - [10., 0.]) < .4
    assert path[-1, 1] < -10.

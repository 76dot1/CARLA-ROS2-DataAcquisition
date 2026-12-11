from collections import deque

import numpy as np

from collision_avoidance_system.right_turn_depth import LaneStrip


def test_yield_for_closing_depth_contact_and_wait_for_clear_view():
    strip = LaneStrip.__new__(LaneStrip)
    strip.gaps = np.arange(40., -8., -1.)
    strip.track = deque()
    strip.clearance_time = 5.
    visible = np.ones((len(strip.gaps), 6), bool)
    hits = np.zeros_like(visible)
    for index, gap in enumerate((33, 31, 29, 27, 25)):
        hits[:] = False
        hits[strip.gaps == gap, 0] = True
        assert strip.evaluate(visible.ravel(), hits.ravel(), index*.2) == 'traffic'
    hits[:] = False
    visible[3] = False
    assert strip.evaluate(visible.ravel(), hits.ravel(), 1.) == 'view obstructed'
    visible[:] = True
    assert strip.evaluate(visible.ravel(), hits.ravel(), 1.2) == 'clear'


def test_late_contact_revokes_clearance_inside_turn(monkeypatch):
    import math
    from types import SimpleNamespace
    import carla
    from collision_avoidance_system import right_turn_depth as depth

    monitor = depth.RightTurnDepth()
    line = carla.Transform(carla.Location(x=0.))
    boundary = carla.Transform(carla.Location(x=7.))
    turn = SimpleNamespace(key=('test',), line=line)
    ego = SimpleNamespace(bounding_box=carla.BoundingBox())
    camera_frames = deque(maxlen=1)
    monitor.sensors = [(None, np.eye(4), camera_frames)] * 2
    monitor.key = turn.key
    seen = np.ones(6, dtype=bool)
    hits = np.zeros(6, dtype=bool)
    monkeypatch.setattr(depth, 'read_probes', lambda *args: (seen, hits))
    strip = SimpleNamespace(boundary=boundary, probes=None, entered=False, inspected=False,
                            evaluate=lambda *args: 'traffic' if hits.any() else 'clear')
    monitor.strips = [strip]

    def tick(t, x):
        camera_frames.append(SimpleNamespace(frame=round(t*10), timestamp=t))
        pose = carla.Transform(carla.Location(x=x))
        return monitor.limit(None, None, ego, turn, [(t, pose)], t)

    for i in range(11):
        tick(i/10, 1)
    assert not strip.entered
    assert tick(1.1, 5) == 0  # A fresh observation at the peek point.
    for i in range(12, 22):
        tick(i/10, 5.1)
    hits[:] = True
    assert tick(2.2, 5.2) == 0
    assert not strip.entered
    hits[:] = False
    assert tick(2.3, 5.2) == 0
    for i in range(24, 34):
        tick(i/10, 5.3)
    assert 0 < tick(3.4, 6.8) < math.inf
    hits[:] = True
    assert tick(3.5, 7.) == 0  # A new contact on the boundary still vetoes entry.
    hits[:] = False
    for i in range(36, 45):
        tick(i/10, 7.)
    assert strip.entered


def test_clearance_observes_intermediate_exposures_between_control_ticks(monkeypatch):
    from types import SimpleNamespace
    import carla
    from collision_avoidance_system import right_turn_depth as depth

    monitor = depth.RightTurnDepth()
    pose = carla.Transform(carla.Location(x=4.))
    turn = SimpleNamespace(key=('buffered',), line=carla.Transform())
    strip = SimpleNamespace(boundary=carla.Transform(carla.Location(x=6.)),
                            probes=None, entered=False, inspected=False,
                            evaluate=lambda seen, hits, stamp: 'traffic' if hits.any() else 'clear')
    ego = SimpleNamespace(bounding_box=carla.BoundingBox())
    queue = deque(maxlen=6)
    odometry = deque(maxlen=24)
    monitor.key, monitor.strips = turn.key, [strip]
    monitor.sensors = [(None, np.eye(4), queue)] * 2
    monkeypatch.setattr(depth, 'read_probes',
                        lambda img, *_: (np.ones(6, bool), np.full(6, img.frame == 10)))

    def observe(frames):
        for frame in frames:
            stamp = frame / 10
            queue.append(SimpleNamespace(frame=frame, timestamp=stamp))
            odometry.append((stamp, pose))
        return monitor.limit(None, None, ego, turn, odometry, stamp)

    assert observe([0]) == 0
    assert observe(range(1, 5)) == 0
    assert observe(range(5, 9)) > 0
    assert observe(range(9, 13)) == 0  # Vehicle was visible in the middle frame.
    assert observe(range(13, 17)) == 0
    assert observe(range(17, 21)) > 0
    assert observe([26]) == 0  # A genuine gap in acquisition still revokes clearance.

from types import SimpleNamespace

import carla

from demo_sensor_course import StagedCrossing


def snapshot(position):
    return SimpleNamespace(get_transform=lambda:carla.Transform(position))


def test_wait_for_real_spawn_frame_then_measure_full_curb_to_curb_crossing():
    line=carla.Transform(carla.Location(-54.6,-26.6,0.),carla.Rotation(yaw=90))
    crossing=StagedCrossing(line,[3.685,14.185])
    assert crossing.observe(None,1.) is None
    assert crossing.observe(snapshot(carla.Location()),1.1) is None
    assert crossing.observe(snapshot(crossing.origin),float('nan')) is None
    far=crossing.origin-crossing.side*(crossing.distance+.04)
    assert crossing.observe(snapshot(far),1.2) is None
    assert not crossing.started
    assert crossing.observe(snapshot(crossing.origin),1.3)=='start'
    assert crossing.observe(snapshot(far),1.3) is None
    assert crossing.observe(snapshot(far),1.4) is None
    for i in range(1,18):
        point=crossing.origin-crossing.side*i
        assert crossing.observe(snapshot(point),1.3+i) is None
    assert crossing.observe(snapshot(far),19.3)=='crossed'


def test_nearer_left_sidewalk_reverses_crossing_direction():
    line=carla.Transform(carla.Location(15.,20.,.1),carla.Rotation(yaw=0))
    crossing=StagedCrossing(line,[11.,2.8])
    assert abs(crossing.origin.y-(20.-2.8))<.01
    assert crossing.observe(snapshot(crossing.origin),5.)=='start'
    for t in range(1,14):
        assert crossing.observe(snapshot(crossing.origin-crossing.side*t),5.+t) is None
    assert crossing.observe(snapshot(crossing.origin-crossing.side*14.),19.)=='crossed'

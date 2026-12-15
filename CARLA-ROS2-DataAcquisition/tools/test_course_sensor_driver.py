import math
from unittest.mock import Mock

import numpy as np

from course_sensor_driver import CourseDriver


def course():
    points = np.column_stack([np.arange(50), np.zeros(50)])
    return CourseDriver(points, [(25, 35, 'left')], [], np.zeros(2), np.eye(2))


def test_localization_uses_fix_and_compass():
    driver = course()
    driver.localize(7, 2, math.pi / 2)
    np.testing.assert_allclose(driver.position, [7, 2])
    np.testing.assert_allclose(driver.axes, np.eye(2))


def test_left_turn_waits_through_green_without_arrow(monkeypatch):
    from collision_avoidance_system.rgb_signal import LampReading
    driver = course()
    driver.index = 20
    driver.localize(23, 0, math.pi / 2)
    monkeypatch.setattr(driver, 'obstacle_gap', lambda *args: math.inf)
    monkeypatch.setattr('course_sensor_driver.painted_bar', lambda *args: None)
    monkeypatch.setattr('course_sensor_driver.find_signal', lambda rgb: (LampReading('green'), None))
    for t in (1., 1.1, 1.2):
        throttle, brake, _ = driver.step(t, None, [], Mock(mounts=[]), 0.)
        assert brake > .5 and throttle == 0 and not driver.permitted


def test_straight_green_releases_even_with_stop_line(monkeypatch):
    from collision_avoidance_system.rgb_signal import LampReading
    driver = course()
    driver.junctions = [(25,35,'straight')]
    driver.index=20
    driver.localize(23., 0., math.pi/2)
    monkeypatch.setattr('course_sensor_driver.painted_bar',lambda *args:(.7,0.))
    monkeypatch.setattr('course_sensor_driver.find_signal',lambda *_:(LampReading('red'),None))
    empty = Mock(mounts=[])
    for t in (1.,1.1):
        assert driver.step(t,None,[],empty,0.)[1] > .5
    monkeypatch.setattr('course_sensor_driver.find_signal',lambda *_:(LampReading('green'),None))
    driver.step(1.2,None,[],empty,0.)
    throttle,brake,_=driver.step(1.3,None,[],empty,0.)
    assert throttle>0 and brake==0 and not driver.permitted


def test_overhead_returns_clear_body_but_obstruction_at_chest_height_stops():
    from course_clearance import body_returns
    mount = np.eye(4)
    mount[2,3] = 1.
    rays = np.array([[[1.]*8], [[0.]*8], [[.25]*4+[0.]*4]])
    strip = Mock(mounts=[mount],rays=rays,f=50.)
    depth = np.array([[5.]*8])
    surfaces = body_returns([depth],strip)
    assert len(surfaces)==4 and course().obstacle_gap(surfaces,[[5.,0.]])<3.
    depth[0,4:] = np.inf
    assert math.isinf(course().obstacle_gap(body_returns([depth],strip),[[5.,0.]]))


def test_right_turn_yields_until_cross_vehicle_clears(monkeypatch):
    from course_clearance import CrossingWatch
    monkeypatch.setattr('course_clearance.visible_stations',
                        lambda centers,*args: np.ones(len(centers),dtype=bool))
    mount=np.eye(4)
    mount[1,3]=mount[1,0]=-1.
    strip=Mock(mounts=[mount])
    watch = CrossingWatch()
    def evaluate(t,distance):
        exit_point = np.array([5.,4.])
        direction = np.array([0.,1.])
        points = np.empty((0,2)) if distance is None else np.tile(exit_point-distance*direction,(10,1))
        monkeypatch.setattr('course_clearance.body_returns',lambda *args:points)
        return watch.limit(t,np.zeros(2),np.eye(2),exit_point,direction,[np.ones((2,2))],strip)
    for frame in range(8):
        limit,status=evaluate(frame*.1,18.-frame*.6)
    assert watch.yielded and limit<1.35 and 'traffic' in status
    for frame in range(8,17):
        limit,status=evaluate(frame*.1,None)
    assert status!='clear'
    for frame in range(17,38):
        limit,status=evaluate(frame*.1,None)
    assert status=='clear' and limit>1.35


def test_merge_checks_new_rear_range_while_crossing_and_retries(monkeypatch):
    monkeypatch.setattr('course_sensor_driver.visible_stations',
                        lambda centers,*args:np.ones(len(centers),dtype=bool))
    for side, lateral in [('left',-3.5),('right',3.5)]:
        source=np.column_stack((np.arange(12.),np.zeros(12)))
        dest=np.column_stack((np.arange(11.,100.),np.full(89,lateral)))
        driver=CourseDriver(np.concatenate([source,dest]),[],[(11,side)],np.zeros(2),np.eye(2))
        driver.localize(11.,0.,math.pi/2)
        empty=np.empty((0,2))
        def sample(t,points):
            return driver.merge_control(t,.1,side,11,[],None,5.,points)
        for k in range(8):
            sample(k*.1,empty)
        assert driver.merge=='merge'
        driver.localize(13.,lateral*.2,math.pi/2)
        close=np.tile([-4.8,lateral*.8],(12,1))
        sample(.8,close)
        assert driver.merge=='return'
        driver.localize(15.,0.,math.pi/2)
        sample(.9,close)
        assert driver.merge=='observe'
        for k in range(10,19):
            sample(k*.1,empty)
        assert driver.merge=='merge'


def test_hazards_release_when_emergency_braking_ends():
    driver=course()
    driver.front_limit(1.,7.,6.,7.)
    assert driver.hazards
    for k in range(15):
        driver.front_limit(1.1+.1*k,5.,0.,7.)
    assert driver.hazards
    for k in range(60):
        t=2.7+.1*k
        driver.front_limit(t,math.inf,0. if k<5 else 6.,7.)
        if k>=5:
            assert not driver.hazards and t>=driver.hold_until


def test_already_stopped_and_slow_queue_braking_do_not_request_hazards():
    driver=course()
    for k in range(30):
        driver.front_limit(k*.1,2.9,0. if k<15 else .8,6.)
        assert not driver.hazards

def test_other_cameras_cannot_grant_a_right_turn_if_left_camera_is_blind():
    from course_clearance import CrossingWatch
    left=np.eye(4)
    left[1,3]=left[1,0]=-1.
    strip=Mock(mounts=[left,np.eye(4)])
    views=[np.zeros((4,4)),np.full((4,4),100.)]
    watch=CrossingWatch()
    limit,_=watch.limit(3.,np.zeros(2),np.eye(2),np.ones(2),np.array([0.,1.]),views,strip)
    assert limit==0. and watch.clear_since is None


def test_arrival_latches_brake_while_ego_settles():
    driver=course()
    driver.index=45
    driver.localize(48.1,0.,math.pi/2)
    assert driver.step(2.,None,[],Mock(mounts=[]),1.5)[:2]==(0.,1.)
    assert not driver.finished
    driver.localize(49.2,0.,math.pi/2)
    assert driver.step(2.3,None,[],Mock(mounts=[]),.05)[:2]==(0.,1.)
    assert driver.finished


def test_acquired_lane_stays_acquired_when_rear_gap_closes(monkeypatch):
    monkeypatch.setattr('course_sensor_driver.visible_stations',
                        lambda centers,*args: np.ones(len(centers),dtype=bool))
    for side, y in [('right',3.5), ('left',-3.5)]:
        points=np.array([(x,0.) for x in range(12)]+[(x,y) for x in range(11,90)])
        driver=CourseDriver(points,[],[(11,side)],np.zeros(2),np.eye(2))
        driver.localize(12.,0.,math.pi/2)
        for tick in range(8):
            driver.merge_control(tick*.1,.1,side,11,[],None,5.,np.empty((0,2)))
        driver.localize(27.,y*.88,math.pi/2)
        car_close_behind=np.tile([-4.,y*.12],(12,1))
        driver.merge_control(.8,.1,side,11,[],None,5.,car_close_behind)
        assert driver.merged==[(11,side)] and driver.changes==[] and driver.merge is None


def test_abort_cannot_steer_back_into_an_occupied_source_lane(monkeypatch):
    monkeypatch.setattr('course_sensor_driver.visible_stations',
                        lambda centers,*args: np.ones(len(centers),dtype=bool))
    points=np.array([(x,0.) for x in range(12)]+[(x,3.5) for x in range(11,90)])
    driver=CourseDriver(points,[],[(11,'right')],np.zeros(2),np.eye(2))
    driver.localize(12.,0.,math.pi/2)
    for tick in range(8):
        driver.merge_control(tick*.1,.1,'right',11,[],None,5.,np.empty((0,2)))
    driver.localize(17.,1.6,math.pi/2)
    both_lanes=np.repeat([[-4.,-1.6],[-4.,1.9]],12,axis=0)
    driver.merge_control(.8,.1,'right',11,[],None,5.,both_lanes)
    assert driver.merge=='hold' and not driver.merged


def test_crossing_depth_returns_during_merge_trigger_braking_and_lamps(monkeypatch):
    from course_clearance import CrossingObjects
    crossing=CrossingObjects()
    for tick in range(7):
        metres=tick*.45
        position=np.array([metres,0.])
        points=np.tile([12.-metres,3.-tick*.18],(12,1))
        gap=crossing.gap(tick*.1,points,position,np.eye(2),4.5)
    assert gap<8.
    driver=course()
    driver.localize(3.,0.,math.pi/2)
    monkeypatch.setattr('course_sensor_driver.visible_stations',
                        lambda centers,*args: np.ones(len(centers),dtype=bool))
    driver.points=np.array([(x,0.) for x in range(5)]+[(x,3.5) for x in range(4,55)])
    driver.changes=[(4,'right')]
    throttle,brake,_=driver.merge_control(1.,.1,'right',4,[],None,5.,np.empty((0,2)),crossing_gap=gap)
    assert throttle==0 and brake==1 and driver.hazards


def test_outgoing_lane_heading_excludes_the_next_left_change():
    points=np.array([(x,0.) for x in range(12)]+[(x,-3.5) for x in range(11,60)])
    driver=CourseDriver(points,[(3,10,'right')],[(11,'left')],np.zeros(2),np.eye(2))
    np.testing.assert_allclose(driver.exit_tangent(10),[1.,0.])


def test_left_change_for_next_junction_waits_until_clear_of_right_exit(monkeypatch):
    points=np.array([(x,0.) for x in range(12)]+[(x,-3.5) for x in range(11,60)])
    driver=CourseDriver(points,[(3,10,'right')],[(11,'left')],np.zeros(2),np.eye(2))
    monkeypatch.setattr('course_sensor_driver.CrossingWatch.limit',lambda *args:(4.,'joined'))
    driver.index=10
    driver.localize(14.,0.,math.pi/2)
    driver.step(1.,None,[],Mock(mounts=[]),3.)
    assert driver.merge is None and abs(driver.steer)<.01
    driver.localize(19.,0.,math.pi/2)
    monkeypatch.setattr('course_sensor_driver.visible_stations',
                        lambda centers,*args: np.ones(len(centers),dtype=bool))
    driver.step(1.1,None,[],Mock(mounts=[]),3.)
    assert driver.merge=='observe'


def test_left_entry_on_arrow_does_not_stop_inside_for_a_farther_crosswalk(monkeypatch):
    from collision_avoidance_system.rgb_signal import LampReading
    driver=course()
    driver.localize(24.,0.,math.pi/2)
    driver.index=24
    images=Mock(mounts=[])
    monkeypatch.setattr('course_sensor_driver.painted_bar',lambda *args:(9.,0.))
    monkeypatch.setattr('course_sensor_driver.find_signal',lambda *args:(LampReading('red',True),None))
    driver.step(1.,None,[],images,2.)
    driver.step(1.1,None,[],images,2.)
    assert not driver.permitted
    driver.localize(25.,0.,math.pi/2)
    driver.step(1.2,None,[],images,2.)
    assert driver.permitted
    monkeypatch.setattr('course_sensor_driver.find_signal',lambda *args:(None,None))
    driver.localize(27.,0.,math.pi/2)
    assert driver.step(1.4,None,[],images,2.)[0]>0


def test_partial_junction_requires_first_fix_beyond_boundary_and_clear_depth(monkeypatch):
    points=np.column_stack([np.arange(50.),np.zeros(50)])
    def start(section):
        return CourseDriver(points,[(0,7,'straight'),(20,29,'left')],[],
                            np.zeros(2),np.eye(2),initial_section=section)
    monkeypatch.setattr('course_sensor_driver.find_signal',lambda *args:(None,None))
    monkeypatch.setattr('course_sensor_driver.painted_bar',lambda *args:None)
    strip=Mock(mounts=[])
    for section,fix in [(None,[0.,0.]), (((-1.,0.),(1.,0.)),[0.,0.]),
                        (((-6.,0.),(1.,0.)),[0.,3.5])]:
        d=start(section)
        d.localize(*fix,math.pi/2)
        assert d.step(0.,None,[],strip,0.)[:2]==(0.,.8)
        assert d.exit_watch is None
    d=start(((-6.,0.),(1.,0.)))
    d.localize(0.,0.,math.pi/2)
    monkeypatch.setattr('course_sensor_driver.JunctionExitWatch.limit',lambda *args:(0.,'cross traffic'))
    assert d.step(0.,None,[],strip,0.)[:2]==(0.,.8)
    monkeypatch.setattr('course_sensor_driver.JunctionExitWatch.limit',lambda *args:(1.35,'clear'))
    assert d.step(.1,None,[],strip,0.)[0]>0 and not d.green_entries
    d.localize(20.,0.,math.pi/2)
    assert d.step(.2,None,[],strip,0.)[:2]==(0.,.8)


def test_partial_junction_watch_hands_off_after_rear_clears_exit(monkeypatch):
    points=np.column_stack((np.arange(0.,100.,3.),np.zeros(34)))
    driver=CourseDriver(points,[(0,7,'straight')],[],np.zeros(2),np.eye(2),
                        initial_section=((-6.,0.),(1.,0.)))
    def limit(self,t,position,axes,path,*args):
        assert np.max(path[:,0])>6.
        return 1.35,'clear'
    monkeypatch.setattr('course_sensor_driver.JunctionExitWatch.limit',limit)
    strip=Mock(mounts=[])
    for t,x in enumerate([0.,21.,23.,27.]):
        driver.localize(x,0.,math.pi/2)
        assert driver.step(float(t),None,[],strip,0.)[0]>0
    assert driver.initial_exit_cleared and driver.reason=='route'

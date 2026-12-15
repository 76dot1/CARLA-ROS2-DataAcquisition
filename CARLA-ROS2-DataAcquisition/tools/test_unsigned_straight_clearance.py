import math

import numpy as np
import pytest

from course_clearance import UnsignalizedStraightWatch
from test_junction_exit_clearance import cameras


def sample(watch, stamp, x, views, surfaces=()):
    strip, images = views
    return watch.limit(stamp, np.array([x, 0.]), np.eye(2), np.array([0., 0.]),
                       np.array([20., 0.]), images, strip, np.asarray(surfaces).reshape(-1, 2))


def test_clear_after_fresh_views_then_continue_to_monitor_until_past_exit():
    watch = UnsignalizedStraightWatch()
    views = cameras()
    for k in range(8):
        sample(watch, k*.1, -3.5, views)
    assert sample(watch, .8, -3.5, views) == (3.5, 'clear')
    views[1][2] = None
    assert sample(watch, .9, 5., views) == (0., 'depth camera unavailable')
    assert sample(watch, 1., 21., views) == (0., 'depth camera unavailable')
    assert sample(watch, 1.1, 23., views) == (math.inf, 'cleared')


@pytest.mark.parametrize('side', [-1, 1])
def test_approaching_vehicle_revokes_an_existing_permission_from_either_side(side):
    watch = UnsignalizedStraightWatch()
    views = cameras()
    for k in range(8):
        sample(watch, k*.1, -3.5, views)
    for k in range(8, 15):
        cross_car = [[6.+dx, side*(18.-.8*(k-8)+dy)]
                     for dx in [-.45,0.,.45] for dy in [-.55,-.18,.18,.55]]
        speed, reason = sample(watch, k*.1, -3.5, views, cross_car)
    assert speed == 0. and reason == 'crossing or occupied path'
    for k in range(15, 23):
        speed, _ = sample(watch, k*.1, -3.5, views)
    assert speed > 0.


def test_limited_sight_allows_approach_but_never_a_timeout_release_at_the_edge():
    watch = UnsignalizedStraightWatch()
    views = cameras()
    for image in views[1][3:6]:
        image.fill(1.4)
    for k, x in enumerate([-21.,-12.,-5.,-3.5]):
        speed, reason = sample(watch, .1*k, x, views)
        assert reason == 'side view obstructed'
        assert (speed > 0.) == (x < -4.)
    assert sample(watch, 90., -3.5, views) == (0., 'side view obstructed')


def test_occupied_path_including_pedestrian_after_the_entry_stays_protected():
    watch = UnsignalizedStraightWatch()
    views = cameras()
    pedestrian = [[3.8,-.1],[3.9,-.1],[4.1,.1],[4.2,.1]]
    for k in range(15):
        assert sample(watch, .1*k, 5., views, pedestrian) == (0., 'crossing or occupied path')


def test_near_wall_and_farther_side_road_are_distinguished_through_exit(monkeypatch):
    strip,images=cameras()
    watch=UnsignalizedStraightWatch()
    position=np.array([-3.5,0.])
    blind=False
    def visible(centers,normals,images,strip,views):
        # Right-side wall and a 7m wide opening well into a long connector.
        if views != [3,4,5]:
            return np.ones(len(centers),bool)
        station=centers[:,0]+position[0]
        opening=(station>=13.) & (station<=20.) & (not blind)
        return (centers[:,1]<=6.5) | opening
    monkeypatch.setattr('course_clearance.visible_stations',visible)
    def measure(t):
        return watch.limit(t,position,np.eye(2),np.zeros(2),np.array([32.,0.]),
                           images,strip,np.empty((0,2)))
    for i in range(9):
        result=measure(i*.1)
    assert result==(3.5,'clear')
    position[0]=16.
    blind=True
    assert measure(.9)==(0.,'side view obstructed')
    blind=False
    for i in range(10,20):
        result=measure(i*.1)
    assert result==(3.5,'clear')
    # Don't drive on blind memory while the rear is still passing the mouth.
    position[0]=21.
    blind=True
    assert measure(2.)==(0.,'side view obstructed')
    blind=False
    position[0]=26.
    for i in range(21,30):
        result=measure(i*.1)
    assert result==(1.8,'past side openings')
    position[0]=35.
    assert measure(3.)==(math.inf,'cleared')


def test_exit_with_visible_near_flanks_still_yields_to_traffic_at_rear_corner(monkeypatch):
    watch=UnsignalizedStraightWatch()
    views=cameras()
    near_only=False
    near_obstructed=False
    def visible(centres,normals,images,strip,indices):
        if indices==[3,4,5] and near_only:
            result=centres[:,1]<=6.5
            if near_obstructed:
                result &= ~((centres[:,0]<0.) & (centres[:,1]>3.))
            return result
        return np.ones(len(centres),bool)
    monkeypatch.setattr('course_clearance.visible_stations',visible)
    for k in range(9):
        sample(watch,.1*k,0.,views)
    near_only=True
    assert sample(watch,.9,21.,views)==(1.35,'clearing rear')
    near_obstructed=True
    assert sample(watch,1.,21.,views)==(0.,'exit flank obstructed')
    near_obstructed=False
    for k in range(11,19):
        speed,_=sample(watch,.1*k,21.,views)
    assert speed==1.35
    for k in range(19,25):
        cross_car=[[-1.+dx,12.-.65*(k-19)+dy] for dx in [-.4,0.,.4] for dy in [-.4,0.,.4]]
        speed,reason=sample(watch,.1*k,21.,views,cross_car)
    assert speed==0. and reason=='crossing or occupied path'

import math

import numpy as np
import pytest

from course_clearance import JunctionExitWatch
from optical_merge import DepthStrip


def cameras():
    mounts=[]
    for x,y,degrees in [(2.,-1.08,-26),(0.,-1.08,-90),(-2.,-1.08,-156),
                        (2.,1.08,26),(0.,1.08,90),(-2.,1.08,156),(2.62,0.,0.)]:
        angle=math.radians(degrees)
        c,s=math.cos(angle),math.sin(angle)
        mounts.append(np.array([[c,-s,0.,x],[s,c,0.,y],[0.,0.,1.,1.08],[0.,0.,0.,1.]]))
    return DepthStrip(mounts,288,144,148.), [np.full((144,288),1000.) for _ in mounts]


PATH=np.column_stack((np.arange(0.,20.),np.zeros(20)))
EMPTY=np.empty((0,2))


def observe(watch,t,strip,images,surfaces=EMPTY,position=(0.,0.)):
    return watch.limit(t,np.array(position),np.eye(2),PATH,images,strip,surfaces)


@pytest.mark.parametrize('side', [-1,1])
def test_approaching_cross_traffic_cancels_clearance_on_either_side(side):
    strip,images=cameras()
    watch=JunctionExitWatch()
    for k in range(8):
        speed_limit,_=observe(watch,k*.1,strip,images)
    assert speed_limit>0.
    # Depth returns first appear at a distance, then move toward the path.
    for k in range(8,14):
        surfaces=np.array([[6.+x,side*(15.-(k-8)*.75+y)]
                           for x in [-.45,0.,.45] for y in [-.55,-.18,.18,.55]])
        speed_limit,reason=observe(watch,k*.1,strip,images,surfaces)
    assert speed_limit==0. and reason=='crossing or occupied path'
    for k in range(14,24):
        speed_limit,_=observe(watch,k*.1,strip,images)
    assert speed_limit>0.


def test_near_stationary_pedestrian_holds_the_vehicle_until_clear():
    strip,images=cameras()
    watch=JunctionExitWatch()
    person=np.array([[4.8,-.2],[5.,.05],[5.1,0.],[5.2,.2]])
    for k in range(20):
        speed_limit,reason=observe(watch,k*.1,strip,images,person)
    assert speed_limit==0. and 'occupied' in reason
    for k in range(20,28):
        speed_limit,_=observe(watch,k*.1,strip,images)
    assert speed_limit>0.


def test_side_occlusion_and_invalid_frames_revoke_permission():
    strip,images=cameras()
    watch=JunctionExitWatch()
    for k in range(8):
        assert observe(watch,k*.1,strip,images)[0] == (0. if k<7 else 1.35)
    for i in (3,4,5):
        images[i].fill(1.4)
    assert observe(watch,.8,strip,images)==(0.,'side view obstructed')
    images[0].fill(np.inf)
    assert observe(watch,.9,strip,images)==(0.,'depth camera unavailable')
    images[0]=None
    assert observe(watch,1.,strip,images)==(0.,'depth camera unavailable')


def test_delivery_gap_requires_fresh_observation():
    strip,images=cameras()
    watch=JunctionExitWatch()
    for k in range(8):
        observe(watch,k*.1,strip,images)
    assert observe(watch,1.3,strip,images)[0]==0.


def test_following_cross_car_has_to_clear_even_if_range_temporarily_flattens(monkeypatch):
    from course_clearance import CrossingWatch
    strip,images=cameras()
    watch=CrossingWatch()
    near_edge=np.array([5., 4.7])
    direction=np.array([0.,1.])
    monkeypatch.setattr('course_clearance.visible_stations',
                        lambda centers,*args:np.ones(len(centers),dtype=bool))
    def sample(frame, gap):
        surfaces=EMPTY if gap is None else np.tile(near_edge-direction*gap,(10,1))
        monkeypatch.setattr('course_clearance.body_returns',lambda *args:surfaces)
        return watch.limit(.1*frame,np.zeros(2),np.eye(2),near_edge,direction,images,strip)
    sample(0,6.)
    for i in range(1,24):
        assert sample(i,None)[0]==0.   # Beyond the preceding car, still reacquiring.
    for i in range(24,40):
        limit,status=sample(i,17.)
        assert limit==0. and 'traffic' in status
    for i in range(40,71):
        limit,status=sample(i,None)
    assert status=='clear' and limit>0.


def test_occlusion_in_distant_part_of_cross_lane_cannot_approve_entry(monkeypatch):
    from course_clearance import CrossingWatch
    strip,images=cameras()
    watch=CrossingWatch()
    monkeypatch.setattr('course_clearance.body_returns',lambda *args:EMPTY)
    # A side view can see the nearest 28 m, but a following car can be hidden
    # in the remainder of the required approach corridor.
    monkeypatch.setattr('course_clearance.visible_stations',
                        lambda centers,*_:centers[:,1]>-24.)
    for frame in range(42):
        limit,status=watch.limit(.1*frame,np.zeros(2),np.eye(2),np.array([5.,4.7]),
                                 np.array([0.,1.]),images,strip)
    assert limit==0. and 'inspecting' in status


def test_rotating_vehicle_sees_same_fence_as_its_exposed_length_shrinks():
    watch=JunctionExitWatch()
    # The far end disappears behind a foreground screen. The newly estimated
    # midpoint moves toward our path, but the observed leading edge is fixed.
    heights=np.arange(3.,9.,.08)
    fence=np.column_stack((np.full_like(heights,6.),heights))
    for k in range(9):
        yaw=k*.026
        axes=np.array([[math.cos(yaw),math.sin(yaw)],[-math.sin(yaw),math.cos(yaw)]])
        position=np.array([.13*k,.015*k])
        visible=fence if k<7 else fence[fence[:,1]<5.7]
        cloud=(visible-position) @ axes.T
        path=(PATH-position) @ axes.T
        assert not watch._crossing(.1*k,position,axes,cloud,path,3.)


@pytest.mark.parametrize('width,speed,side', [(4.4,.84,-1), (4.4,3.,1), (.5,1.2,-1)])
def test_real_leading_surface_motion_on_both_sides_remains_a_conflict(width,speed,side):
    watch=JunctionExitWatch()
    for k in range(10):
        # A vehicle moves along its length. Much of its side overlaps the
        # old surface, but the approaching edge occupies new space.
        y=side*(np.arange(0.,width,.07)+2.7-.1*k*speed)
        points=np.column_stack((np.full_like(y,7.),y))
        yaw=k*.02
        axes=np.array([[math.cos(yaw),math.sin(yaw)],[-math.sin(yaw),math.cos(yaw)]])
        risk=watch._crossing(k*.1,np.zeros(2),axes,points @ axes.T,PATH @ axes.T,3.)
    assert risk


def test_unexplained_silhouette_change_with_stationary_ego_still_yields():
    watch=JunctionExitWatch()
    y=np.arange(3.,9.,.08)
    fence=np.column_stack((np.full_like(y,6.),y))
    for k in range(8):
        visible=fence if k<7 else fence[y<5.7]
        risk=watch._crossing(.1*k,np.zeros(2),np.eye(2),visible,PATH,3.)
    assert risk


@pytest.mark.parametrize('width', [.4, 1.8], ids=['pedestrian','car'])
def test_branch_exit_watches_for_incoming_traffic_even_without_a_legal_feeder(width):
    from course_clearance import BranchExitWatch

    strip,images=cameras()
    watch=BranchExitWatch()
    def drive(k,cloud):
        return watch.limit_turn(k*.1,np.zeros(2),np.eye(2),PATH,images,strip,cloud)

    assert [drive(k,EMPTY)[0] for k in range(8)][-1] == pytest.approx(12/3.6)
    for k in range(8,17):
        cloud=np.array([[6.+x, -6.+.26*(k-8)+y] for x in np.linspace(-width/2,width/2,5)
                        for y in np.linspace(-width/2,width/2,5)])
        limit,reason=drive(k,cloud)
    assert limit == 0. and reason == 'traffic approaching turn path'
    for k in range(17,24):
        assert drive(k,np.array([[6.,0.],[6.1,.1],[6.2,0.]]))[0]==0.
    assert [drive(k,EMPTY)[0] for k in range(24,31)][-1]>0.
    images[1]=None
    assert drive(31,EMPTY)[0]==0.

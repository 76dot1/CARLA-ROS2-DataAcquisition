"""Front-camera tests for the special unsigned-approach face."""
import cv2
import numpy as np
import pytest

from collision_avoidance_system.unsigned_sign_camera import UnsignedSignTracker, find_unsigned_sign


def scene(depth=18., lateral=3.65, *, orientation=0., reverse=False,
          plaque=True, slash=True, invert=True, second=False):
    """Project the installed metric sign model into an independent pinhole camera."""
    image=np.full((288,480,4),85,np.uint8)
    f=240.
    yaw=np.radians(orientation)
    def draw(y0):
        def uv(y,z):
            x=depth-y*np.sin(yaw)
            return (int(round(239.5+f*(y0+y*np.cos(yaw))/x)),
                    int(round(143.5-f*(z-2.)/x)))
        vertices=[(-.80,3.47),(.80,3.47),(0.,2.07)]
        if not invert:
            vertices=[(y,5.54-z) for y,z in vertices]
        triangle=np.array([uv(y,z) for y,z in vertices])
        cv2.fillConvexPoly(image,triangle,(55,55,55) if reverse else (10,15,225))
        centroid=np.mean(vertices,axis=0)
        inner=.66*np.array(vertices)+.34*centroid
        cv2.fillConvexPoly(image,np.array([uv(y,z) for y,z in inner]),
                           (55,55,55) if reverse else (232,234,232))
        if plaque:
            rectangle=np.array([uv(y,z) for y,z in [(-.56,1.53),(.56,1.53),(.56,1.97),(-.56,1.97)]])
            cv2.fillConvexPoly(image,rectangle,(52,52,52) if reverse else (205,30,10))
            if slash and not reverse:
                cv2.line(image,uv(-.28,1.62),uv(.28,1.88),(230,230,230),max(1,round(f*.095/depth)))
    draw(lateral)
    if second:
        draw(lateral+4.)
    return image


@pytest.mark.parametrize('depth,lateral',[(8.,3.65),(16.,3.65),(24.,7.2),(30.,7.2)])
def test_visual_right_side_triangle_and_supplemental_plaque(depth,lateral):
    sign=find_unsigned_sign(scene(depth,lateral),depth+3.)
    assert sign is not None
    assert sign.forward_m == pytest.approx(depth+2.,rel=.12)


@pytest.mark.parametrize('kwargs',[{'reverse':True},{'plaque':False},{'invert':False},
                                   {'lateral':-3.65},{'orientation':80.},{'second':True},
                                   {'depth':11.,'slash':False}])
def test_ordinary_yield_other_approach_back_and_ambiguous_faces_do_not_authorize(kwargs):
    assert find_unsigned_sign(scene(**kwargs)) is None


def test_future_intersection_cannot_authorize_the_current_entry():
    image=scene(25.)
    assert find_unsigned_sign(image,28.) is not None
    assert find_unsigned_sign(image,8.) is None


def test_a_single_face_plausible_at_either_of_two_entrances_cannot_authorize():
    image=scene(18.)
    # Either range by itself is plausible for the same optical face.
    assert find_unsigned_sign(image,16.) is not None
    assert find_unsigned_sign(image,22.) is not None
    tracker=UnsignedSignTracker()
    for i in range(12):
        assert not tracker.update(i*.1,image,16.,next_entrance_ahead_m=22.)
    assert find_unsigned_sign(image,16.,next_entrance_ahead_m=48.) is not None


def test_new_ambiguity_resets_partial_confirmation_for_the_current_connector():
    tracker=UnsignedSignTracker()
    image=scene(18.)
    assert not tracker.update(0.,image,19.,48.)
    assert not tracker.update(.1,image,19.,48.)
    assert not tracker.update(.2,image,19.,25.)
    assert not tracker.update(.3,image,19.,48.)
    assert not tracker.update(.4,image,19.,48.)
    assert tracker.update(.5,image,19.,48.)


def test_confirmation_needs_distinct_consistent_fresh_exposures():
    tracker=UnsignedSignTracker()
    sign=scene(18.)
    assert not tracker.update(.0,sign,21.)
    assert not tracker.update(.0,sign,21.)
    assert not tracker.update(.11,sign,21.)
    assert tracker.update(.21,sign,21.)
    assert not tracker.update(.32,scene(plaque=False),21.)
    assert not tracker.update(.42,sign,21.)
    assert not tracker.update(1.,sign,21.)
    assert not tracker.update(1.1,sign,21.)
    assert tracker.update(1.2,sign,21.)
    assert not tracker.update(1.3,scene(16.,8.),19.)


def test_ground_reflection_and_scene_colors_are_insufficient():
    world=scene()
    image=np.flipud(world).copy()
    image[:120]=[180,190,170,255]
    assert find_unsigned_sign(image) is None

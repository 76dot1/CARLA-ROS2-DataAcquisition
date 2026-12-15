"""Right-turn permission from rendered left-camera depths at a merge edge."""
import math

import numpy as np
import pytest

from course_clearance import CrossingWatch
from optical_merge import DepthStrip


# Ego faces +x. The joining lane runs towards +y at x=4.9 m.
EXIT = np.array([4.9, 5.])
DIRECTION = np.array([0., 1.])
POSITION = np.zeros(2)
AXES = np.eye(2)

# Each solid specifies its two opposite corners in the fixed scene coordinates.
FENCE = ((-8., -14.4, 0.), (18., -14., 3.5))
STOPPED_CAR = ((3.85, -10.2, .22), (5.95, -5.6, 1.68))
PEDESTRIAN = ((4.65, -1.6, .05), (5.15, -1.15, 1.72))


class LeftCameras:
    """Render metric camera-axis depth to the nearest ground or solid surface."""

    def __init__(self, with_bumper=False):
        width, height = 288, 144
        mounts = []
        for x, degrees in [(2., -26.), (0., -90.), (-2., -156.)]:
            yaw, pitch = math.radians(degrees), math.radians(-2.)
            cy, sy = math.cos(yaw), math.sin(yaw)
            cp, sp = math.cos(pitch), math.sin(pitch)
            mounts.append(np.array([[cy*cp, -sy, -cy*sp, x],
                                    [sy*cp,  cy, -sy*sp, -1.08],
                                    [sp,     0.,     cp, 1.08],
                                    [0.,     0.,     0., 1.]]))
        if with_bumper:
            mounts.append(np.array([[cp, 0., -sp, 2.62], [0., 1., 0., 0.],
                                    [sp, 0., cp, 1.08], [0., 0., 0., 1.]]))
        self.strip = DepthStrip(mounts, width, height, 148.)
        row, col = np.indices((height, width))
        self.shape = (height, width)
        camera_rays = np.stack((np.ones_like(row), (col+.5-width/2)/self.strip.f,
                                (height/2-.5-row)/self.strip.f)).reshape(3, -1)
        self.rays = [mount[:3, :3] @ camera_rays for mount in mounts]

    def images(self, *solids, position=POSITION, axes=AXES, visible_fence_span=None,
               fence_y=FENCE[1][1]):
        images = []
        for mount, rays in zip(self.strip.mounts, self.rays):
            world_origin = mount[:3, 3].copy()
            world_origin[:2] = world_origin[:2] @ axes + position
            origin = world_origin[:, None]
            rays = np.vstack((axes.T @ rays[:2], rays[2]))
            with np.errstate(divide='ignore', invalid='ignore'):
                depth = np.where(rays[2] < 0., -origin[2, 0]/rays[2], 1000.)
                for low, high in solids:
                    first = (np.asarray(low)[:, None] - origin)/rays
                    last = (np.asarray(high)[:, None] - origin)/rays
                    enter = np.minimum(first, last).max(axis=0)
                    leave = np.maximum(first, last).min(axis=0)
                    hit = (enter > .1) & (enter <= leave)
                    depth[hit] = np.minimum(depth[hit], enter[hit])
                if visible_fence_span is not None:
                    # Model missing depth at the ends of the fixed face. Keep
                    # the real depth to every nearer object and road sample.
                    hit_x = origin[0]+depth*rays[0]
                    hit_y = origin[1]+depth*rays[1]
                    unavailable = ((abs(hit_y-fence_y) < .02)
                                   & (abs(hit_x-EXIT[0]) > visible_fence_span/2.))
                    depth[unavailable] = np.nan
            images.append(depth.reshape(self.shape).astype(np.float32))
        return images

    def limits(self, watch, images, start, end, position=POSITION, axes=AXES):
        return [watch.limit(k*.2, position, axes, EXIT, DIRECTION,
                            images, self.strip)[0] for k in range(start, end)]


@pytest.fixture(scope='module')
def cameras():
    return LeftCameras()


def test_open_lane_in_front_of_a_continuous_static_fence_allows_entry(cameras):
    watch = CrossingWatch()
    speeds = cameras.limits(watch, cameras.images(FENCE), 0, 40)
    assert speeds[0] == 0.
    assert speeds[-1] > 0.


@pytest.mark.parametrize('obstacle', [STOPPED_CAR, PEDESTRIAN], ids=['stopped-car', 'pedestrian'])
def test_near_obstacle_overrides_a_previously_visible_fence(cameras, obstacle):
    watch = CrossingWatch()
    clear_near_side = cameras.images(FENCE)
    assert cameras.limits(watch, clear_near_side, 0, 40)[-1] > 0.
    occupied = cameras.images(FENCE, obstacle)
    assert all(speed == 0. for speed in cameras.limits(watch, occupied, 40, 78))
    recovered = cameras.limits(watch, clear_near_side, 78, 118)
    assert recovered[0] == 0.
    assert recovered[-1] > 0.


def test_wall_between_left_camera_and_road_cannot_certify_the_hidden_lane(cameras):
    watch = CrossingWatch()
    # The wall is on the near roadside verge, parallel to the incoming lane.
    # A car can approach immediately behind it; it does not bound the lane.
    screen = ((2.5, -28., 0.), (2.9, -3., 3.6))
    occluded = cameras.images(screen)
    assert all(speed == 0. for speed in cameras.limits(watch, occluded, 0, 40))
    assert cameras.limits(watch, cameras.images(), 40, 80)[-1] > 0.


@pytest.mark.parametrize(('opening', 'width'), [(4.6, 2.1), (3.5, 2.4)],
                         ids=['car-at-wide-gate', 'van-at-single-lane-gate'])
def test_car_width_face_and_a_roadside_wall_with_a_lane_wide_opening_hold(cameras, opening, width):
    # Neither parked car nor walls to either side certify that the road ends.
    # The opening in the wall leaves physical space for another vehicle.
    center = EXIT[0]
    left_wall = ((-8., -14.4, 0.), (center-opening/2., -14., 3.5))
    right_wall = ((center+opening/2., -14.4, 0.), (18., -14., 3.5))
    waiting_vehicle = ((center-width/2., -18.5, .22), (center+width/2., -13.9, 1.68))
    occupied = cameras.images(left_wall, right_wall, waiting_vehicle)
    assert all(speed == 0. for speed in cameras.limits(CrossingWatch(), occupied, 0, 40))


def test_wide_moving_face_does_not_qualify_as_a_static_boundary(cameras):
    watch = CrossingWatch()
    for k in range(30):
        # Even a continuous broadside return is moving towards the merge.
        # Over 5.8 s it travels 7 m in the world-fixed frame.
        front = -19.+.24*k
        moving = ((-8., front-.4, .15), (18., front, 3.5))
        assert cameras.limits(watch, cameras.images(moving), k, k+1) == [0.]


def test_approaching_car_on_near_side_revokes_clearance_before_it_passes(cameras):
    watch = CrossingWatch()
    clear = cameras.images(FENCE)
    assert cameras.limits(watch, clear, 0, 40)[-1] > 0.
    # A car comes into view in front of the boundary, travels along the
    # merging lane and clears it. Its length keeps it in conflict as the nose
    # passes the merge point. The ego remains at the same observation point.
    for k in range(40, 55):
        rear = -13.5+(k-40)*1.05
        car = ((3.85, rear, .22), (5.95, rear+4.4, 1.68))
        assert cameras.limits(watch, cameras.images(FENCE, car), k, k+1) == [0.]
    reacquired = cameras.limits(watch, clear, 55, 95)
    assert reacquired[0] == 0.
    assert reacquired[-1] > 0.


def test_missing_view_invalidates_previously_verified_fence(cameras):
    watch = CrossingWatch()
    frames = cameras.images(FENCE)
    assert cameras.limits(watch, frames, 0, 40)[-1] > 0.
    missing = [frames[0], None, frames[2]]
    assert cameras.limits(watch, missing, 40, 41) == [0.]
    assert cameras.limits(watch, frames, 41, 42) == [0.]


def heading(degrees):
    yaw = math.radians(degrees)
    return np.array([[math.cos(yaw), math.sin(yaw)], [-math.sin(yaw), math.cos(yaw)]])


def midturn_pose(fraction=1.):
    return np.array([1.05*fraction, .30*fraction*fraction]), heading(28.*fraction)


def begin_turn(cameras):
    watch = CrossingWatch()
    speeds = cameras.limits(watch, cameras.images(FENCE), 0, 35)
    assert speeds[-1] > 0.
    for k in range(35, 40):
        pos, axes = midturn_pose((k-34)/6.)
        frames = cameras.images(FENCE, position=pos, axes=axes)
        assert cameras.limits(watch, frames, k, k+1, pos, axes)[0] > 0.
    return watch


def test_midturn_partial_view_reconfirms_a_surveyed_face(cameras):
    pos, axes = midturn_pose()
    frames = cameras.images(FENCE, position=pos, axes=axes, visible_fence_span=9.4)
    # The current partial view alone must be insufficient at the very same
    # position and heading. It can corroborate the earlier full observation.
    assert all(v == 0. for v in cameras.limits(CrossingWatch(), frames, 0, 45, pos, axes))
    watch = begin_turn(cameras)
    assert all(v > 0. for v in cameras.limits(watch, frames, 40, 85, pos, axes))


@pytest.mark.parametrize('condition', ['moving-face', 'blind-flank', 'stopped-vehicle', 'blocked-sight'])
def test_previous_barrier_cannot_waive_a_current_midturn_veto(cameras, condition):
    pos, axes = midturn_pose()
    watch = begin_turn(cameras)
    current = dict(position=pos, axes=axes, visible_fence_span=9.4)
    frames = cameras.images(FENCE, **current)
    assert cameras.limits(watch, frames, 40, 41, pos, axes)[0] > 0.
    if condition == 'moving-face':
        other_plane = ((-8., -12.4, 0.), (18., -12., 3.5))
        frames = cameras.images(other_plane, fence_y=-12., **current)
    elif condition == 'blind-flank':
        frames = [frames[0], None, frames[2]]
    elif condition == 'stopped-vehicle':
        frames = cameras.images(FENCE, STOPPED_CAR, **current)
    else:
        # Near-side wall hides the lane before the old fence.
        screen = ((2.5, -28., 0.), (3.5, -3., 3.6))
        frames = cameras.images(FENCE, screen, **current)
    assert all(v == 0. for v in cameras.limits(watch, frames, 41, 80, pos, axes))
    if condition == 'blind-flank':
        partial = cameras.images(FENCE, **current)
        assert all(v == 0. for v in cameras.limits(watch, partial, 80, 120, pos, axes))


def final_pose(fraction=1.):
    pos = np.array([1.05+3.3*fraction, .30+2.5*fraction*fraction])
    return pos, heading(28.+37.*fraction)


@pytest.fixture(scope='module')
def final_join_cameras():
    return LeftCameras(with_bumper=True)


def approach_final_join(cameras):
    watch = begin_turn(cameras)
    for k in range(40, 54):
        pos, axes = final_pose((k-40)/14.)
        frames = cameras.images(FENCE, position=pos, axes=axes)
        cameras.limits(watch, frames, k, k+1, pos, axes)
    return watch


def drop_road_slice(cameras, frames, current_view, indices, y):
    # Drop only rays that would pass through this particular cross section.
    patch = ((2.85, y, .30), (6.95, y+.65, 1.48))
    projected = cameras.images(FENCE, patch, **current_view)
    for index in indices:
        frames[index][projected[index] < frames[index]-.01] = np.nan
        assert np.isfinite(frames[index]).mean() > .9


def test_final_join_needs_prior_admission_and_a_visible_piece_of_the_same_face(final_join_cameras):
    cameras = final_join_cameras
    watch = approach_final_join(cameras)
    pos, axes = final_pose()
    current = dict(position=pos, axes=axes, visible_fence_span=3.8)
    frames = cameras.images(FENCE, **current)
    assert all(v == 0. for v in cameras.limits(CrossingWatch(), frames, 0, 40, pos, axes))
    assert cameras.limits(watch, frames, 54, 85, pos, axes)[-1] > 0.
    # An optical view that only resolves the face of a narrow object cannot
    # corroborate the previous lane-wide boundary, even after time passes.
    incomplete = cameras.images(FENCE, position=pos, axes=axes, visible_fence_span=.65)
    assert all(v == 0. for v in cameras.limits(watch, incomplete, 85, 120, pos, axes))


@pytest.mark.parametrize('condition', ['left-camera', 'forward-camera', 'left-pixels',
                                       'forward-pixels', 'oncoming-car', 'outbound-person'])
def test_final_join_requires_current_approach_and_outbound_clearance(final_join_cameras, condition):
    cameras = final_join_cameras
    watch = approach_final_join(cameras)
    pos, axes = final_pose()
    current = dict(position=pos, axes=axes, visible_fence_span=3.8)
    frames = cameras.images(FENCE, **current)
    assert cameras.limits(watch, frames, 54, 85, pos, axes)[-1] > 0.
    if condition == 'left-camera':
        frames[1] = None
    elif condition == 'forward-camera':
        frames[-1] = None
    elif condition in ('forward-pixels', 'left-pixels'):
        y = 8.8 if condition == 'forward-pixels' else -2.3
        indices = [-1] if condition == 'forward-pixels' else [0, 1, 2]
        drop_road_slice(cameras, frames, current, indices, y)
    elif condition == 'oncoming-car':
        # A vehicle approaching from behind the joining point on the left.
        frames = cameras.images(FENCE, STOPPED_CAR, **current)
    else:
        walker = ((4.65, 9.0, .03), (5.15, 9.45, 1.72))
        frames = cameras.images(FENCE, walker, **current)
    speeds = cameras.limits(watch, frames, 85, 120, pos, axes)
    assert all(v == 0. for v in speeds)


@pytest.mark.parametrize(('yaw', 'lane_offset'), [(56., .55), (65., 1.15)])
def test_narrow_face_does_not_allow_early_release_before_final_join(final_join_cameras, yaw, lane_offset):
    cameras = final_join_cameras
    watch = approach_final_join(cameras)
    axes = heading(yaw)
    pos = np.array([EXIT[0]-lane_offset, 2.8])
    frames = cameras.images(FENCE, position=pos, axes=axes, visible_fence_span=3.8)
    assert all(v == 0. for v in cameras.limits(watch, frames, 54, 90, pos, axes))


@pytest.mark.parametrize('hazard', ['incoming-vehicle', 'left-view-occluded'])
def test_partial_alignment_still_yields_until_tail_is_within_outbound_lane(final_join_cameras, hazard):
    cameras = final_join_cameras
    watch = approach_final_join(cameras)
    pos, axes = final_pose()
    frames = cameras.images(FENCE, position=pos, axes=axes, visible_fence_span=3.8)
    assert cameras.limits(watch, frames, 54, 65, pos, axes)[-1] > 0.
    # At 15 degrees off the outbound heading, the tail still protrudes.
    axes = heading(75.)
    current = dict(position=pos, axes=axes, visible_fence_span=3.8)
    clear = cameras.images(FENCE, **current)
    if hazard == 'incoming-vehicle':
        unavailable = cameras.images(FENCE, STOPPED_CAR, **current)
    else:
        unavailable = [frame.copy() for frame in clear]
        drop_road_slice(cameras, unavailable, current, [0, 1, 2], -2.3)
    assert all(v == 0. for v in cameras.limits(watch, unavailable, 65, 90, pos, axes))
    assert cameras.limits(watch, clear, 90, 120, pos, axes)[-1] > 0.

    # Once the road is clear, the car finishes the turn and aligns bodily
    # with the lane. Longitudinal following can take over at that point.
    for k in range(120, 132):
        fraction = (k-119)/12.
        aligned_pos = pos+fraction*np.array([.55, 3.])
        aligned_axes = heading(75.+15.*fraction)
        frames = cameras.images(FENCE, position=aligned_pos, axes=aligned_axes, visible_fence_span=3.8)
        cameras.limits(watch, frames, k, k+1, aligned_pos, aligned_axes)
    settled = cameras.limits(watch, frames, 132, 146, aligned_pos, aligned_axes)
    assert settled[-1] == math.inf


@pytest.mark.parametrize('with_van', [False, True], ids=['open-driveway', 'waiting-van'])
def test_new_opening_in_surveyed_wall_revokes_shortened_approach(final_join_cameras, with_van):
    cameras = final_join_cameras
    watch = approach_final_join(cameras)
    pos, axes = final_pose()
    current = dict(position=pos, axes=axes, visible_fence_span=3.8)
    clear = cameras.images(FENCE, **current)
    assert cameras.limits(watch, clear, 54, 85, pos, axes)[-1] > 0.
    center = EXIT[0]
    wall_left = ((-8., -14.4, 0.), (center-1.75, -14., 3.5))
    wall_right = ((center+1.75, -14.4, 0.), (18., -14., 3.5))
    # The single-lane gate has opened, so the longer incoming road might
    # carry traffic. The view down it is obstructed by a narrower screen.
    distant_screen = ((center-1.8, -25., 0.), (center+1.8, -24.5, 3.5))
    solids = [wall_left, wall_right, distant_screen]
    if with_van:
        # Its nose, flush with the fence, produces central bumper-height
        # returns, but above the roof the open gate is directly visible.
        solids.append(((center-1.2, -18.5, .22), (center+1.2, -13.9, 1.68)))
    frames = cameras.images(*solids, **current)
    assert all(v == 0. for v in cameras.limits(watch, frames, 85, 120, pos, axes))

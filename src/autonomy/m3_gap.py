"""Shadow gap candidates only. No GT, lead selection, velocity or Behavior.

Longitudinal axis is ego-local +X (CARLA forward), NOT radial range or route s.
Rigid sensor extrinsics and the ego's actual local bbox vertices are inputs.
"""
from dataclasses import dataclass
from math import isfinite

from .m3_raw import SensorMount
from .m3_radar_camera import radar_to_camera


IDENTITY_MOUNT = SensorMount((0., 0., 0.), (0., 0., 0.))
QUANTILES = {'minimum': 0., 'P10': .10, 'P25': .25, 'median': .50}


def _xyz(point):
    if len(point) != 3 or any(type(v) not in (int, float) or not isfinite(v) for v in point):
        raise ValueError('FINITE_XYZ_REQUIRED')


def longitudinal_clearances(radar_local_points, radar_mount, ego_bbox_corners):
    if type(radar_mount) is not SensorMount or len(ego_bbox_corners) != 8:
        raise ValueError('RIGID_MOUNT_AND_EIGHT_EGO_CORNERS_REQUIRED')
    for corner in ego_bbox_corners:
        _xyz(corner)
    front = max(corner[0] for corner in ego_bbox_corners)
    values = []
    for point in radar_local_points:
        _xyz(point)
        ego_point = radar_to_camera(point, radar_mount, IDENTITY_MOUNT)
        values.append(ego_point[0]-front)
    return tuple(values)


def percentile(values, q):
    if not values or type(q) not in (int, float) or not isfinite(q) or not 0 <= q <= 1:
        raise ValueError('NONEMPTY_VALUES_AND_VALID_QUANTILE_REQUIRED')
    if any(type(v) not in (int, float) or not isfinite(v) for v in values):
        raise ValueError('FINITE_VALUES_REQUIRED')
    ordered = sorted(values)
    rank = (len(ordered)-1)*q
    low = int(rank)
    return ordered[low]+(ordered[min(low+1, len(ordered)-1)]-ordered[low])*(rank-low)


@dataclass(frozen=True)
class ShadowGap:
    gap_m: float | None
    gap_valid: bool
    supporting_radar_point_count: int
    ambiguity_present: bool
    source_camera_frame: int
    source_radar_frame: int
    reason: str | None = None


def estimate_gap(points, radar_mount, ego_bbox_corners, *, estimator,
                 camera_frame, radar_frame, ambiguity_present):
    """Caller selects a bbox; do not discard a point solely for bbox overlap.

    Estimator must be explicit: B4C does not pick a production/default quantile.
    Supporting count means input bbox points, not interpolated quantile endpoints.
    """
    if estimator not in QUANTILES or type(ambiguity_present) is not bool:
        raise ValueError('EXPLICIT_ESTIMATOR_AND_AMBIGUITY_REQUIRED')
    if any(type(f) is not int or f < 0 for f in (camera_frame, radar_frame)):
        raise ValueError('VALID_SOURCE_FRAMES_REQUIRED')
    def result(value, reason=None):
        return ShadowGap(value, reason is None, len(points), ambiguity_present,
                         camera_frame, radar_frame, reason)
    if camera_frame != radar_frame:
        return result(None, 'FRAME_MISMATCH')
    clearance = longitudinal_clearances(points, radar_mount, ego_bbox_corners)
    if not clearance:
        return result(None, 'NO_RADAR_EVIDENCE')
    value = percentile(clearance, QUANTILES[estimator])
    if value < 0:
        return result(None, 'NEGATIVE_LONGITUDINAL_CLEARANCE')
    return result(value)

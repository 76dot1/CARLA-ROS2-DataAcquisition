"""Explicit CARLA 0.9.16 spherical-TM profile; not a generic PROJ parser.

Formula reference: CARLA 0.9.16 LibCarla/source/carla/geom/GeoLocation.cpp.
Actual installed map/profile agreement is NOT_RUN; never infer from ego truth.
"""
from dataclasses import dataclass
import math
import xml.etree.ElementTree as ET

from .types import Point, finite

PROFILE = 'carla-0.9.16-spherical-tmerc'
EARTH_RADIUS_M = 6378137.0
SCALE = 0.9996


def wrap_yaw(angle):
    if not finite(angle):
        raise ValueError('Non-finite angle')
    return (angle + math.pi) % (2 * math.pi) - math.pi


def compass_to_yaw(compass_rad, mounting_yaw_rad=0.0):
    """North=0, east=pi/2 compass -> project x-forward/y-left yaw.

    Static mounting yaw is sensor relative to vehicle, project convention.
    Cardinal directions follow CARLA IMU ComputeCompass, not world transform.
    """
    if not finite(compass_rad) or not finite(mounting_yaw_rad):
        raise ValueError('Non-finite compass or mounting yaw')
    return wrap_yaw(math.pi / 2 - compass_rad - mounting_yaw_rad)


@dataclass(frozen=True)
class MapGeoReference:
    latitude_origin_deg: float
    longitude_origin_deg: float
    map_id: str
    projection: str

    def __post_init__(self):
        if (not finite(self.latitude_origin_deg) or not -90 < self.latitude_origin_deg < 90
                or not finite(self.longitude_origin_deg) or not -180 <= self.longitude_origin_deg <= 180
                or not isinstance(self.map_id, str) or not self.map_id.strip()
                or self.projection != PROFILE):
            raise ValueError('Explicit supported map georeference required')

    @classmethod
    def from_opendrive(cls, xml_text, *, map_id, projection):
        root = ET.fromstring(xml_text)
        if root.tag != 'OpenDRIVE' or root.find('header/offset') is not None:
            raise ValueError('Unsupported OpenDRIVE root/offset')
        text = root.findtext('header/geoReference')
        if not text:
            raise ValueError('Missing georeference; no default/fallback origin')
        values = {}
        # CARLA GeoReferenceParser consumes lat_0/lon_0, NOT arbitrary PROJ parameters.
        for token in text.split():
            key, separator, value = token.partition('=')
            if separator and key in ('+lat_0', '+lon_0'):
                if key in values:
                    raise ValueError('Duplicate georeference origin')
                values[key] = float(value)
        if set(values) != {'+lat_0', '+lon_0'}:
            raise ValueError('Explicit lat_0 and lon_0 required')
        return cls(values['+lat_0'], values['+lon_0'], map_id, projection)

    def to_project(self, latitude_deg, longitude_deg, altitude_m):
        if (not all(finite(v) for v in (latitude_deg, longitude_deg, altitude_m))
                or not -90 < latitude_deg < 90 or not -180 <= longitude_deg <= 180):
            raise ValueError('Invalid geodetic measurement')
        phi = math.radians(latitude_deg)
        origin_phi = math.radians(self.latitude_origin_deg)
        delta = wrap_yaw(math.radians(longitude_deg - self.longitude_origin_deg))
        if abs(delta) >= math.pi / 2:
            raise ValueError('Outside supported local projection branch')
        b = math.cos(phi) * math.sin(delta)
        if abs(b) >= 1:
            raise ValueError('Singular projection')
        x = EARTH_RADIUS_M * SCALE * math.atanh(b)
        carla_y = EARTH_RADIUS_M * SCALE * (math.atan2(math.tan(phi), math.cos(delta)) - origin_phi)
        # Official parser origin altitude is zero; nonzero vertical datum unsupported.
        point = Point(x, -carla_y, altitude_m)
        if not point.valid():
            raise ValueError('Non-finite local coordinate')
        return point


@dataclass(frozen=True)
class PlanarMount:
    """Metres in vehicle x-forward/y-left/z-up; level-road/yaw-only foundation."""
    gnss_x_m: float = 0.0
    gnss_y_m: float = 0.0
    gnss_z_m: float = 0.0
    imu_yaw_rad: float = 0.0

    def __post_init__(self):
        if not all(finite(v) for v in vars(self).values()):
            raise ValueError('Non-finite mounting transform')

    def vehicle_position(self, antenna_position, vehicle_yaw):
        if not antenna_position.valid() or not finite(vehicle_yaw):
            raise ValueError('Invalid mounting input')
        c, s = math.cos(vehicle_yaw), math.sin(vehicle_yaw)
        return Point(antenna_position.x_m - (c * self.gnss_x_m - s * self.gnss_y_m),
                     antenna_position.y_m - (s * self.gnss_x_m + c * self.gnss_y_m),
                     antenna_position.z_m - self.gnss_z_m)

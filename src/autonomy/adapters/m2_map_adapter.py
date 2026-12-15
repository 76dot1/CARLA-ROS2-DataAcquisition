"""Static map diagnostic boundary; never observes a dynamic vehicle."""
from dataclasses import asdict
import math
from ..sensor_coordinates import MapGeoReference, PROFILE


def static_map_crosscheck(host, points, *, client_factory=None, location_factory=None):
    """Return plain static metadata/results; native CARLA objects stay here."""
    if client_factory is None or location_factory is None:
        import carla
        client_factory, location_factory = carla.Client, carla.Location
    client=client_factory(host,2000)
    client.set_timeout(15)
    road_map=client.get_world().get_map()
    xodr=road_map.to_opendrive()
    geo=MapGeoReference.from_opendrive(xodr,map_id=road_map.name,projection=PROFILE)
    checks=[]
    for x,y,z in points:
        geodetic=road_map.transform_to_geolocation(location_factory(x=x,y=y,z=z))
        local=geo.to_project(geodetic.latitude,geodetic.longitude,geodetic.altitude)
        checks.append(dict(carla_local=[x,y,z],project_expected=[x,-y,z],
            gnss_from_static_map=[geodetic.latitude,geodetic.longitude,geodetic.altitude],
            project_estimate=[local.x_m,local.y_m,local.z_m],
            roundtrip_error_m=math.dist([x,-y,z],[local.x_m,local.y_m,local.z_m])))
    return dict(georeference=asdict(geo),native_inverse_available=hasattr(road_map,'geolocation_to_transform'),points=checks),xodr

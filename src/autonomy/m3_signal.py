"""Single route-selected lamp ROI, offline only. No CARLA/GT state/model input.

HSV bands and support requirements MUST be supplied: no calibrated defaults.
ROI selection/stop boundary come from static route geometry and sensor ego pose.
An unlit/ambiguous/out-of-view relevant lamp is never valid absence or GREEN.
"""
from colorsys import rgb_to_hsv
from dataclasses import dataclass, replace
from math import cos, sin, floor, ceil
from .types import Signal, Source, Stamp, Point, TrafficSignalObservation, finite
from .m3_raw import FrontRgbPacket, FrontSensorConfig, RgbSpec, raw_packet_error
from .m3_world import ObservationEvidence
from .sensor_contract import MeasurementOrigin
from .m3_radar_camera import project_camera


@dataclass(frozen=True)
class ColorPolicy:
    # Hue degrees: wrapping interval allowed (e.g. red near 360/0).
    bands: tuple[tuple[Signal, float, float], ...]
    min_saturation: float
    min_value: float
    min_pixels: int
    min_fraction: float

    def __post_init__(self):
        if (len(self.bands)!=3 or any(not isinstance(s,Signal) for s,_,_ in self.bands) or {s for s,_,_ in self.bands}!={Signal.RED,Signal.YELLOW,Signal.GREEN}
            or any(not finite(x) or not 0<=x<360 for _,a,b in self.bands for x in (a,b))
            or any(a==b for _,a,b in self.bands)
            or any(not finite(x) or not 0<x<=1 for x in (self.min_saturation,self.min_value,self.min_fraction))
            or type(self.min_pixels) is not int or self.min_pixels<1):
            raise ValueError('Explicit finite HSV/support policy required; not production calibration')


@dataclass(frozen=True)
class SignalRegion:
    relevant: bool
    geometry_verified: bool
    roi: tuple[int,int,int,int] | None  # x0,y0,x1,y1; exclusive upper bounds
    stop_line_distance_m: float | None
    frame: int
    timestamp_s: float


@dataclass(frozen=True)
class SignalEstimate:
    observation: TrafficSignalObservation
    evidence: ObservationEvidence
    reason: str
    color_counts: tuple[tuple[str,int], ...]


def stop_line_distance(route, stop_s, ego, front_bumper_m, hint=0):
    """Project SENSOR/DERIVED ego front bumper, not actor GT or pole distance."""
    if (ego.stamp.source not in (Source.SENSOR,Source.DERIVED) or not ego.stamp.valid
        or not ego.position.valid() or not finite(ego.yaw_rad)
        or not finite(stop_s) or not 0<=stop_s<=route.length
        or not finite(front_bumper_m) or front_bumper_m<0):
        raise ValueError('Static stop arclength and valid sensor ego required')
    front=Point(ego.position.x_m+front_bumper_m*cos(ego.yaw_rad),
                ego.position.y_m+front_bumper_m*sin(ego.yaw_rad),ego.position.z_m)
    return stop_s-route.project(front,hint).s


def projected_roi(camera_points, spec):
    """Reuse pinhole geometry; caller transforms static lamp bounds with sensor pose.
    Clipped/behind-camera bounds return None: not observed absence.
    """
    if not isinstance(spec,RgbSpec) or len(camera_points)<2:
        raise ValueError('Camera specification and lamp bounds required')
    if any(len(p)!=3 or not all(map(finite,p)) for p in camera_points):
        raise ValueError('Finite camera-local bounds required')
    uv=[project_camera(p,spec) for p in camera_points]
    if any(p is None for p in uv): return None
    box=(floor(min(p[0] for p in uv)),floor(min(p[1] for p in uv)),
         ceil(max(p[0] for p in uv)),ceil(max(p[1] for p in uv)))
    x0,y0,x1,y1=box
    return box if 0<=x0<x1<=spec.width and 0<=y0<y1<=spec.height else None


def observe_signal(packet, config, region, clock, policy, *, max_age_s):
    """Classify a supplied single-signal ROI; original Camera stamp is retained.
    Missing packets/type/config errors raise before any observation exists.
    Valid packets with bad coverage return an invalid observation, never absence.
    """
    if not isinstance(packet,FrontRgbPacket) or not isinstance(config,FrontSensorConfig) or not isinstance(config.spec,RgbSpec):
        raise ValueError('Typed Front RGB packet/config required')
    if not isinstance(region,SignalRegion) or not isinstance(policy,ColorPolicy):
        raise ValueError('Explicit static region and color policy required')
    if not finite(max_age_s) or max_age_s<0: raise ValueError('Explicit age policy required')
    if not isinstance(packet.stamp,Stamp): raise ValueError('Measurement stamp required')
    origins=(MeasurementOrigin(packet.sensor_id,packet.stamp),)
    def result(state, valid, coverage, reason, counts=()):
        relevant=region.relevant if type(region.relevant) is bool else True
        obs=TrafficSignalObservation(relevant,state,region.stop_line_distance_m if relevant else None,
             replace(packet.stamp,source=Source.DERIVED,valid=valid))
        return SignalEstimate(obs,ObservationEvidence(origins,coverage,None if coverage else reason),reason,counts)
    error=raw_packet_error(packet,config,clock,max_image_bytes=config.spec.width*config.spec.height*4,max_radar_detections=0)
    if error: return result(Signal.UNKNOWN,False,False,error)
    if not packet.stamp.fresh(clock.timestamp_s,max_age_s,clock.frame):
        return result(Signal.UNKNOWN,False,False,'STALE_IMAGE')
    if packet.payload is None: return result(Signal.UNKNOWN,False,False,'IMAGE_BYTES_UNAVAILABLE')
    if (type(region.relevant) is not bool or region.geometry_verified is not True
        or type(region.frame) is not int or region.frame!=packet.stamp.frame
        or region.timestamp_s!=packet.stamp.timestamp_s):
        return result(Signal.UNKNOWN,False,False,'UNVERIFIED_OR_MISALIGNED_GEOMETRY')
    if not region.relevant:
        if region.roi is not None or region.stop_line_distance_m is not None:
            return result(Signal.UNKNOWN,False,False,'INCONSISTENT_ABSENCE')
        return result(Signal.UNKNOWN,True,True,'VALID_ABSENCE')
    box=region.roi
    if (type(box) is not tuple or len(box)!=4 or any(type(v) is not int for v in box)
        or not (0<=box[0]<box[2]<=packet.width and 0<=box[1]<box[3]<=packet.height)
        or not finite(region.stop_line_distance_m)):
        return result(Signal.UNKNOWN,False,False,'INVALID_OR_OUT_OF_VIEW_ROI')
    counts={s:0 for s in (Signal.RED,Signal.YELLOW,Signal.GREEN)}
    for y in range(box[1],box[3]):
        for x in range(box[0],box[2]):
            i=4*(y*packet.width+x);b,g,r=packet.payload[i:i+3]
            hue,sat,value=rgb_to_hsv(r/255,g/255,b/255);hue*=360
            if sat<policy.min_saturation or value<policy.min_value: continue
            matches=[s for s,a,z in policy.bands if (a<=hue<=z if a<z else hue>=a or hue<=z)]
            if len(matches)>1: return result(Signal.UNKNOWN,True,True,'AMBIGUOUS_COLOR_POLICY')
            if matches: counts[matches[0]]+=1
    area=(box[2]-box[0])*(box[3]-box[1])
    supported=[s for s,n in counts.items() if n>=policy.min_pixels and n/area>=policy.min_fraction]
    state=supported[0] if len(supported)==1 else Signal.UNKNOWN
    return result(state,True,True,'IMAGE_COLOR' if len(supported)==1 else 'UNKNOWN_OR_AMBIGUOUS_IMAGE',
                  tuple((s.value,n) for s,n in counts.items()))

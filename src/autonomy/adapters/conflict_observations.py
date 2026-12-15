"""Sensor-only same-frame conflict evidence; no tracker/free-space authority.

Consumes the existing detector result BEFORE its vehicle-only candidate filter,
and the existing raw Radar packet. Projects supported reflections, not object
centres or footprints. No CARLA objects, model call, GT, tick or actuation.
"""
from dataclasses import dataclass
from math import cos, sin, isclose

from ..crossing_yield import ConflictZone, CrossingObservation
from ..m3_raw import FrontSensorConfig, FrontRadarPacket, RgbSpec, RadarSpec, SensorMount, raw_packet_error
from ..m3_radar_camera import polar_to_local, radar_to_camera, project_camera, ASSOCIATION_CONFIDENCE
from ..m3_vehicle_detection import CameraMeasurement, VehicleShadowResult, _detection_error
from ..sensor_contract import EgoEstimate, MeasurementOrigin, SimulationClock, stamp_error
from ..types import EgoState, Source, Stamp, finite


@dataclass(frozen=True)
class ConflictEvidence:
    status: str
    reason: str
    observation: CrossingObservation
    objects: tuple[dict, ...]
    origins: tuple
    continuity: str
    coverage: str = 'UNKNOWN'
    occlusion: str = 'UNKNOWN'
    exit_status: str = 'NOT_PROVEN'
    free_space_source: str | None = None


_ZERO_MOUNT = SensorMount((0., 0., 0.), (0., 0., 0.))
_VEHICLES = ('car', 'motorcycle', 'bus', 'truck')


class ConflictObservationAdapter:
    status = 'NOT_READY'
    missing = ('Cartesian perception tracks with footprint/uncertainty',
               'current-frame coverage/occlusion/free-space evidence',
               'validated crossing vehicle and pedestrian identities')

    def __init__(self, camera=None, radar=None, *, zones=None, max_age_s=.1,
                 geometry_evidence=None):
        self.last = None
        self.ego_sensor_ids = None
        self.last_evidence = {}
        self.camera, self.radar = camera, radar
        self.zones = dict(zones or {})
        self.max_age_s = max_age_s
        self.geometry_evidence = geometry_evidence
        if camera is None and radar is None and not self.zones:
            return  # Preserve the unconfigured, default-disabled boundary.
        if (type(camera) is not FrontSensorConfig or type(camera.spec) is not RgbSpec
                or type(radar) is not FrontSensorConfig or type(radar.spec) is not RadarSpec
                or camera.parent_ego_reference != radar.parent_ego_reference
                or camera.sensor_id == radar.sensor_id or not finite(max_age_s) or max_age_s <= 0
                or not isinstance(geometry_evidence, str) or not geometry_evidence.strip()
                or not self.zones or set(self.zones) - {'crossing', 'pedestrian'}
                or any(type(z) is not ConflictZone or not z.valid() or
                       z.coordinates != 'project_world_xy_m' for z in self.zones.values())):
            raise ValueError('EXPLICIT_CONFLICT_SENSOR_GEOMETRY_REQUIRED')
        self.status = 'RISK_ONLY_NOT_READY_FOR_DRIVING'

    def collect(self, detection=None, radar=None, estimate=None, clock=None):
        if self.camera is None:
            return {'crossing': None, 'pedestrian': None}
        if type(clock) is not SimulationClock or not clock.valid():
            raise ValueError('VALID_SIMULATION_CLOCK_REQUIRED')
        continuity = 'FIRST_FRAME' if self.last is None else 'INCREASING_FRAME_UNTRACKED'
        error = None
        if self.last is not None:
            old_frame, old_time = self.last
            if clock.frame <= old_frame or clock.timestamp_s <= old_time:
                error = 'NONINCREASING_CLOCK'
            elif (clock.timestamp_s - old_time > self.max_age_s and not
                    isclose(clock.timestamp_s-old_time,self.max_age_s,rel_tol=0.,abs_tol=1e-7)):
                error = 'OBSERVATION_GAP'
        self.last = (clock.frame, clock.timestamp_s)
        origins = ()
        objects = []
        if error is None:
            try:
                origins, objects = self._measure(detection, radar, estimate, clock)
            except ValueError as exc:
                error = str(exc)
        self.last_evidence = {}
        result = {'crossing': None, 'pedestrian': None}
        for feature, zone in self.zones.items():
            rows = []
            for obj in objects:
                if obj['feature'] != feature:
                    continue
                inside = tuple(i for i, p in enumerate(obj['world_surface_points_m'])
                               if zone.x_min <= p[0] <= zone.x_max and zone.y_min <= p[1] <= zone.y_max)
                rows.append(dict(obj, zone_id=zone.identity, inside_point_indices=inside,
                    relation='SUPPORTED_RETURN_IN_ZONE' if inside else
                    'NO_SUPPORTED_RETURN_IN_ZONE_NOT_OBJECT_CLEAR'))
            status = ('STALE' if error in ('STALE_INPUT', 'OBSERVATION_GAP') else 'INVALID') if error else (
                'RISK' if any(r['inside_point_indices'] for r in rows) else 'UNKNOWN')
            reason = error or ('RGB_RADAR_RETURN_OVERLAPS_ZONE' if status == 'RISK' else 'CLEARANCE_NOT_PROVEN')
            if status == 'RISK' and any(
                    r['radar_support_provenance'][i]['source'] == 'FEATURE_LEVEL_MULTI_BBOX'
                    for r in rows for i in r['inside_point_indices']):
                reason = 'FEATURE_LEVEL_MULTI_BBOX_RETURN_OVERLAPS_ZONE'
            # No fabricated identity/size/Cartesian velocity can enter a prediction.
            # coverage=false stops the opt-in core even when detections are empty.
            observation = CrossingObservation(zone.identity, zone.coordinates,
                (self.camera.sensor_id, self.radar.sensor_id),
                Stamp(Source.SENSOR, clock.timestamp_s, clock.frame, error is None),
                (), False, False, None, 0.)
            result[feature] = observation
            self.last_evidence[feature] = ConflictEvidence(status, reason, observation,
                tuple(rows), origins, 'DISCONTINUOUS' if error else continuity)
        return result

    def _measure(self, detection, radar, estimate, clock):
        if (type(detection) is not VehicleShadowResult or detection.status != 'SUCCESS'
                or detection.failure_reason is not None or type(detection.origin) is not CameraMeasurement
                or type(detection.raw_detections) is not tuple or len(detection.raw_detections) > 300
                or type(radar) is not FrontRadarPacket or type(estimate) is not EgoEstimate
                or estimate.status != 'READY' or type(estimate.ego) is not EgoState
                or type(estimate.origins) is not tuple or len(estimate.origins) != 4
                or any(type(o) is not MeasurementOrigin or type(o.stamp) is not Stamp for o in estimate.origins)
                or any(type(s) is not Stamp for s in (detection.origin.stamp, radar.stamp, estimate.ego.stamp))):
            raise ValueError('MISSING_OR_FAILED_SENSOR_INPUT')
        origin, ego = detection.origin, estimate.ego
        if (origin.sensor_id != self.camera.sensor_id or origin.config_reference != self.camera.reference
                or (origin.width, origin.height, origin.horizontal_fov_deg, origin.encoding) !=
                (self.camera.spec.width, self.camera.spec.height, self.camera.spec.horizontal_fov_deg, 'BGRA8')
                or len(estimate.origins) != 4 or not ego.position.valid()
                or not finite(ego.yaw_rad) or not finite(ego.speed_mps) or ego.speed_mps < 0):
            raise ValueError('SENSOR_GEOMETRY_OR_EGO_CONTRACT')
        previous, current = estimate.origins[:2], estimate.origins[2:]
        if (any(not o.sensor_id for o in estimate.origins)
                or tuple(o.sensor_id for o in previous) != tuple(o.sensor_id for o in current)
                or len({o.sensor_id for o in current}) != 2
                or previous[0].stamp != previous[1].stamp or current[0].stamp != current[1].stamp
                or current[0].stamp.frame != ego.stamp.frame
                or current[0].stamp.timestamp_s != ego.stamp.timestamp_s
                or previous[0].stamp.frame+1 != current[0].stamp.frame
                or previous[0].stamp.timestamp_s >= current[0].stamp.timestamp_s):
            raise ValueError('EGO_FOUR_ORIGIN_MISMATCH')
        stamps = (origin.stamp, radar.stamp, ego.stamp) + tuple(o.stamp for o in estimate.origins)
        if (ego.stamp.source not in (Source.SENSOR,Source.DERIVED) or
                any(stamp_error(s, clock) for s in (origin.stamp,radar.stamp) + tuple(o.stamp for o in estimate.origins))):
            raise ValueError('INVALID_SOURCE_OR_STAMP')
        if any(not s.fresh(clock.timestamp_s, self.max_age_s + 1e-9, clock.frame) for s in stamps):
            raise ValueError('STALE_INPUT')
        if any(s.frame != clock.frame or abs(s.timestamp_s-clock.timestamp_s) > 1e-9 for s in stamps[:3]):
            raise ValueError('SAME_FRAME_TIME_REQUIRED')
        error = raw_packet_error(radar, self.radar, clock, max_image_bytes=1, max_radar_detections=256)
        if error or any(_detection_error(d, origin) for d in detection.raw_detections):
            raise ValueError(error or 'MALFORMED_RAW_DETECTION')
        current_ids = tuple(o.sensor_id for o in current)
        if self.ego_sensor_ids is not None and self.ego_sensor_ids != current_ids:
            raise ValueError('EGO_SENSOR_IDENTITY_CHANGED')
        self.ego_sensor_ids = current_ids
        candidates = [(i, d) for i, d in enumerate(detection.raw_detections)
                      if d.confidence >= ASSOCIATION_CONFIDENCE]
        by_index = dict(candidates)
        features = {i: ('crossing' if d.raw_label in _VEHICLES else
                       'pedestrian' if d.raw_label == 'person' else None) for i, d in candidates}
        rows = []
        for index, d in candidates:
            feature = features[index]
            if feature is None:
                continue
            support, world_points, radial, provenance = [], [], [], []
            ambiguous = 0
            for j, point in enumerate(radar.detections):
                local = polar_to_local(point)
                pixel = project_camera(radar_to_camera(local, self.radar.mounting, self.camera.mounting), self.camera.spec)
                if pixel is None:
                    continue
                matches = [k for k, box in candidates if box.bbox_xyxy_px[0] <= pixel[0] < box.bbox_xyxy_px[2]
                           and box.bbox_xyxy_px[1] <= pixel[1] < box.bbox_xyxy_px[3]]
                if index not in matches:
                    continue
                if any(features[k] != feature for k in matches):
                    ambiguous += 1
                    continue
                # This is feature-level surface support, never an identity merge.
                # Store each raw return once even if distinct objects' boxes overlap.
                representative = min(matches, key=lambda k: (-by_index[k].confidence, k))
                if index != representative:
                    continue
                x, right, z = radar_to_camera(local, self.radar.mounting, _ZERO_MOUNT)
                left = -right  # CARLA local y-right -> project y-left.
                c, s = cos(ego.yaw_rad), sin(ego.yaw_rad)
                world_points.append((ego.position.x_m+c*x-s*left, ego.position.y_m+s*x+c*left, ego.position.z_m+z))
                support.append(j);radial.append(point.velocity_mps)
                provenance.append(dict(radar_index=j, feature=feature,
                    source='FEATURE_LEVEL_MULTI_BBOX' if len(matches) > 1 else 'UNIQUE_BBOX',
                    matching_raw_detections=tuple(dict(raw_detection_index=k,
                        raw_label=by_index[k].raw_label, confidence=by_index[k].confidence) for k in matches),
                    representative_raw_detection_index=representative,
                    representative_rule='HIGHEST_CONFIDENCE_THEN_LOWEST_RAW_INDEX',
                    object_identity_confirmed=False))
            rows.append(dict(feature=feature, measurement_id=f'{origin.sensor_id}/{origin.stamp.frame}/{index}',
                tracking_id=None, identity_status='UNTRACKED_FRAME_LOCAL_DETECTION', raw_detection_index=index,
                raw_label=d.raw_label, raw_class_id=d.raw_class_id, confidence=d.confidence,
                bbox_xyxy_px=d.bbox_xyxy_px, radar_indices=tuple(support),
                ambiguous_support_count=ambiguous, world_surface_points_m=tuple(world_points),
                radar_support_provenance=tuple(provenance),
                raw_radial_velocity_mps=tuple(radial), cartesian_velocity_mps=None,
                object_extent_m=None, position_uncertainty_m=None, exit_confirmed=False,
                geometry_evidence=self.geometry_evidence, geometry_source=Source.DERIVED.value,
                limitation='SURFACE_RETURN_NOT_OBJECT_CENTRE_OR_VALIDATED_IDENTITY'))
        return (MeasurementOrigin(origin.sensor_id,origin.stamp), MeasurementOrigin(radar.sensor_id,radar.stamp), *estimate.origins), rows

    def step(self, core, world, *, detection, radar, estimate, clock, **core_options):
        """Existing optional Behavior/Controller only; never an actual-run enable."""
        if estimate is None or world.ego != estimate.ego or world.stamp.frame != clock.frame or world.stamp.timestamp_s != clock.timestamp_s:
            raise ValueError('CONFLICT_CORE_WORLD_BINDING')
        observations = self.collect(detection, radar, estimate, clock)
        return core.step(world, **observations, ego_origins=estimate.origins, **core_options), dict(self.last_evidence)

    def require_actual_ready(self):
        raise RuntimeError('CONFLICT_SENSOR_PRODUCERS_NOT_READY')

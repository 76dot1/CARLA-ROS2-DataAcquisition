"""Minimal same-frame Shadow association; no GT, tracking, gap or speed estimate.

Rigid mounts use CARLA x-forward/y-right/z-up, metres; rotation pitch/yaw/roll
degrees. Camera pixels use right/down. Pinhole projection assumes the existing
undistorted Front RGB configuration (lens_k/lens_kcube=0).
"""
from collections import Counter,deque
from dataclasses import asdict
from math import cos, sin, radians, tan, isclose

from .m3_raw import FrontRadarPacket, RgbSpec, RadarSpec, raw_packet_error
from .m3_radar_startup import RadarGeneration, RadarVelocityValidity


ASSOCIATION_CONFIDENCE = .10  # Input selection only; raw detector stays at .05.
TIMESTAMP_ABS_TOL_S = 1e-9  # Same simulation frame; roundoff only, not sensor skew.


def polar_to_local(point):
    """Validated RadarDetection -> sensor-local Cartesian (m), not route-local."""
    d, a, e = point.depth_m, point.azimuth_rad, point.altitude_rad
    return (d*cos(e)*cos(a), d*cos(e)*sin(a), d*sin(e))


def _rotation(mount):
    # CARLA 0.9.16 LibCarla geom/Rotation.h RotateVector; inverse = transpose.
    p, y, r = map(radians, mount.rotation_deg)
    cp, sp, cy, sy, cr, sr = cos(p), sin(p), cos(y), sin(y), cos(r), sin(r)
    return ((cp*cy, cy*sp*sr-sy*cr, -cy*sp*cr-sy*sr),
            (cp*sy, sy*sp*sr+cy*cr, -sy*sp*cr+cy*sr), (sp, -cp*sr, cp*cr))


def radar_to_camera(point, radar_mount, camera_mount):
    """Static radar -> ego -> camera extrinsics; never read a GT vehicle pose."""
    rr, rc = _rotation(radar_mount), _rotation(camera_mount)
    ego = tuple(sum(rr[i][j]*point[j] for j in range(3))
                + radar_mount.translation_m[i]-camera_mount.translation_m[i] for i in range(3))
    return tuple(sum(rc[j][i]*ego[j] for j in range(3)) for i in range(3))


def project_camera(point, spec):
    x, y, z = point
    if x <= 0:
        return None
    focal = spec.width/(2*tan(radians(spec.horizontal_fov_deg)/2))
    return (spec.width/2+focal*y/x, spec.height/2-focal*z/x)


class RadarCameraShadow:
    """Single-consumer bridge. Call under adapter bridge.lock, never a callback.

    History holds at most 64 frames * 256 detections (3.2 simulated seconds at
    20Hz). Detector results are consumed in single-worker publication order.
    Missing/evicted Radar is explicit, never replaced with a newer measurement.
    Records cap 128 matches the existing 8s runner's detector-result budget.
    """
    def __init__(self, session, camera, radar, *, history_frames=64, record_capacity=128):
        if (type(camera.spec) is not RgbSpec or type(radar.spec) is not RadarSpec
                or camera.parent_ego_reference != radar.parent_ego_reference
                or not session or type(history_frames) is not int or history_frames <= 0
                or type(record_capacity) is not int or record_capacity <= 0):
            raise ValueError('INVALID_ASSOCIATION_CONFIGURATION')
        self.camera, self.radar = camera, radar
        self.generation = RadarGeneration(session, radar.sensor_id, radar.reference)
        self.history_frames, self.record_capacity = history_frames, record_capacity
        self._history = {}
        self._high = -1
        self._last_result = -1
        self._rows = []
        self.evicted = 0
        self.candidate_trace_sink = None
        self.candidate_trace_errors = deque(maxlen=4)

    def retain(self, packet, validity, *, clock):
        if type(packet) is not FrontRadarPacket:
            raise ValueError('EXPECTED_RADAR_PACKET')
        error = raw_packet_error(packet, self.radar, clock,
                                 max_image_bytes=1, max_radar_detections=256)
        if error:
            raise ValueError(error)
        if (type(validity) is not RadarVelocityValidity or validity.generation != self.generation
                or validity.stamp != packet.stamp or not validity.raw_packet_valid
                or not validity.geometry_usable):
            raise ValueError('RADAR_VALIDITY_PROVENANCE_MISMATCH')
        frame = packet.stamp.frame
        if frame in self._history:
            raise ValueError('DUPLICATE_RADAR_FRAME')
        self._high = max(self._high, frame)
        # Fixed frame span, including holes; late expired packets cannot resurrect history.
        floor = self._high-self.history_frames+1
        for old in tuple(self._history):
            if old < floor:
                del self._history[old]
                self.evicted += 1
        if frame < floor:
            return
        self._history[frame] = (packet, validity)

    def consume(self, scheduled_results, *, final=False):
        """Poll the existing bounded scheduler results; final after detector drain.

        A result may precede its Radar callback. Wait within retained history,
        then report missing on expiry/final drain rather than claim empty Radar.
        """
        for scheduled in scheduled_results:
            detection = scheduled.detection
            if detection.origin is None:
                raise ValueError('DETECTOR_ORIGIN_MISSING')
            frame = detection.origin.stamp.frame
            if frame <= self._last_result:
                continue
            pair = self._history.get(frame)
            if pair is None and not final and frame >= self._high-self.history_frames+1:
                break
            if len(self._rows) >= self.record_capacity:
                raise RuntimeError('ASSOCIATION_RECORD_BUDGET_EXCEEDED')
            row = self._associate(detection, pair)
            row['detector_age_frames_at_publication'] = scheduled.age_frames_at_publication
            row['detector_age_simulation_s_at_publication'] = scheduled.age_simulation_s_at_publication
            self._rows.append(row)
            self._last_result = frame

    def _associate(self, detection, pair):
        origin = detection.origin
        row = dict(camera_frame=origin.stamp.frame, camera_timestamp_s=origin.stamp.timestamp_s,
                   camera_sensor_id=origin.sensor_id, camera_config_reference=origin.config_reference,
                   status='SUCCESS', reason=None, input_confidence_threshold=ASSOCIATION_CONFIDENCE,
                   candidates=[], points=[])
        def failed(reason):
            row.update(status='UNAVAILABLE', reason=reason)
            return row
        if detection.status != 'SUCCESS':
            return failed('DETECTOR_FAILURE:'+str(detection.failure_reason))
        if (origin.sensor_id != self.camera.sensor_id or origin.config_reference != self.camera.reference
                or (origin.width,origin.height,origin.horizontal_fov_deg) !=
                   (self.camera.spec.width,self.camera.spec.height,self.camera.spec.horizontal_fov_deg)):
            return failed('CAMERA_CONFIGURATION_MISMATCH')
        if pair is None:
            return failed('SAME_FRAME_RADAR_MISSING_OR_EVICTED')
        packet, validity = pair
        row.update(radar_frame=packet.stamp.frame, radar_timestamp_s=packet.stamp.timestamp_s,
                   radar_sensor_id=packet.sensor_id, radar_config_reference=packet.config_reference,
                   radar_velocity_validity=asdict(validity))
        if (packet.stamp.frame != origin.stamp.frame or not isclose(packet.stamp.timestamp_s,
                origin.stamp.timestamp_s, rel_tol=0, abs_tol=TIMESTAMP_ABS_TOL_S)):
            return failed('MEASUREMENT_TIME_MISMATCH')
        if any(c.origin != origin or c.backend != detection.backend for c in detection.candidates):
            return failed('CANDIDATE_PROVENANCE_MISMATCH')
        candidates = []
        filter_trace=[]
        for c in detection.candidates:
            passed=c.valid and c.confidence >= ASSOCIATION_CONFIDENCE
            if self.candidate_trace_sink is not None:
                filter_trace.append(dict(raw_detection_index=c.raw_detection_index,category=c.category,
                    raw_label=c.raw_label,confidence=c.confidence,bbox=c.bbox_xyxy_px,valid=c.valid,
                    threshold=ASSOCIATION_CONFIDENCE,stage='ASSOCIATION_INPUT' if passed else 'CONFIDENCE_FILTERED' if c.valid else 'INVALID_CANDIDATE'))
            if passed:candidates.append(c)
        if self.candidate_trace_sink is not None:
            try:self.candidate_trace_sink(origin.stamp.frame,filter_trace)
            except Exception as exc:self.candidate_trace_errors.append(type(exc).__name__+': '+str(exc))
        row['candidates'] = [dict(raw_detection_index=c.raw_detection_index,
            bbox_xyxy_px=c.bbox_xyxy_px, confidence=c.confidence) for c in candidates]
        for index, point in enumerate(packet.detections):
            local = polar_to_local(point)
            camera = radar_to_camera(local, self.radar.mounting, self.camera.mounting)
            pixel = project_camera(camera, self.camera.spec)
            matches = ()
            if pixel is None:
                status = 'BEHIND_CAMERA'
            elif not (0 <= pixel[0] < origin.width and 0 <= pixel[1] < origin.height):
                status = 'OUTSIDE_IMAGE'
            else:
                u, v = pixel
                matches = tuple(c.raw_detection_index for c in candidates
                    if c.bbox_xyxy_px[0] <= u <= c.bbox_xyxy_px[2]
                    and c.bbox_xyxy_px[1] <= v <= c.bbox_xyxy_px[3])
                status = 'AMBIGUOUS' if len(matches)>1 else 'UNIQUE' if matches else 'UNMATCHED'
            row['points'].append(dict(radar_detection_index=index, raw=asdict(point),
                radar_local_xyz_m=local, camera_local_xyz_m=camera, pixel_uv=pixel,
                status=status, candidate_indices=matches))
        return row

    def records(self):
        return tuple(self._rows)

    def summary(self):
        return dict(frames=len(self._rows), frame_status=dict(Counter(r['status'] for r in self._rows)),
            point_status=dict(Counter(p['status'] for r in self._rows for p in r['points'])),
            retained_radar_frames=len(self._history), evicted_radar_frames=self.evicted,
            history_frames=self.history_frames, max_detections_per_frame=256,
            record_capacity=self.record_capacity, input_confidence_threshold=ASSOCIATION_CONFIDENCE,
            generation=asdict(self.generation), camera_config=asdict(self.camera), radar_config=asdict(self.radar),
            semantics='same-frame bbox membership only; no object identity, gap or relative-speed estimate')

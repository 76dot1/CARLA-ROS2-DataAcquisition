"""B3B4 bounded Shadow orchestration/evaluation helpers. No CARLA/ML imports.

Projection follows CARLA 0.9.16 tuto_G_bounding_boxes, with explicit near-plane
edge clipping. Visibility below means geometric frustum visibility, not an
occlusion oracle. GT never enters the detector bridge or ego control.
"""
from dataclasses import asdict
import json
import math
from threading import RLock

from .m3_raw import FrontRgbPacket
from .sensor_contract import SimulationClock


def validate_environment(versions, cuda_available):
    expected = {'python': '3.10.12', 'carla': '0.9.16', 'rfdetr': '1.10.1',
                'torch': '2.10.0+cu128', 'torchvision': '0.25.0+cu128'}
    checks = {k: versions.get(k) == v for k, v in expected.items()}
    checks['cuda'] = cuda_available is True
    return dict(passed=all(checks.values()), checks=checks, actual=versions)


def unexpected_actors(vehicle_ids, walker_ids, lead_id):
    if type(lead_id) is not int or lead_id <= 0:
        raise ValueError('Exactly one explicit owned lead ID required')
    return sorted(set(vehicle_ids) - {lead_id}), list(walker_ids)


class ObservationWindow:
    duration_s = 8.0

    def __init__(self, start, duration_s=8.):
        if type(start) is not SimulationClock or not start.valid():
            raise ValueError('Invalid observation start')
        if duration_s not in (8.,10.,18.):raise ValueError("Only approved 8s/10s/18s windows")
        self.duration_s = duration_s
        self.start = start
        # Fixed eligible timeline frames, NOT selected on inference success.
        self.overlay_frames = tuple(start.frame + n for n in ((2,42,82,122,158) if duration_s==8 else (2,52,102,152,198) if duration_s==10 else (2,142,222,302,358)))

    def ended(self, clock):
        elapsed = clock.timestamp_s - self.start.timestamp_s
        return elapsed >= self.duration_s or math.isclose(elapsed, self.duration_s, rel_tol=0, abs_tol=1e-8)

    def admits(self, stamp):
        return stamp.frame > self.start.frame and self.start.timestamp_s < stamp.timestamp_s < self.start.timestamp_s + self.duration_s


class DetectorBridge:
    """One validated consumer handoff. Only one latest static payload retained.

    At most five predetermined overlay packets retained (~18 MiB at 720p).
    Scheduling owns its own single pending/active images. No GT argument.
    """
    def __init__(self):
        self.lock = RLock()
        self.latest = self.clock = self.scheduler = self.window = None
        self.overlays = {}
        self.closed = False
        self.received_in_window = 0

    def publish_clock(self, clock):
        with self.lock:
            self.clock = clock

    def start(self, scheduler, clock, duration_s=8.):
        with self.lock:
            if self.window is not None or self.closed:
                raise RuntimeError('No repeated observation')
            self.window = ObservationWindow(clock,duration_s)
            # Anchor to an ACTUALLY measured frame/time, never predicted time.
            scheduler.arm(clock)
            self.scheduler = scheduler
            self.latest = None
            return self.window

    def consume(self, packet):
        if type(packet) is not FrontRgbPacket:
            return None
        with self.lock:
            if self.window is None:
                self.latest = packet
                return None
            if self.closed or not self.window.admits(packet.stamp):
                return None
            self.received_in_window += 1
            if packet.stamp.frame in self.window.overlay_frames:
                self.overlays[packet.stamp.frame] = packet
            return self.scheduler.submit(packet, clock=self.clock)

    def stop(self):
        with self.lock:
            self.closed = True
            if self.scheduler is not None:
                self.scheduler.request_stop()


EDGES = ((0,1),(1,3),(3,2),(2,0),(0,4),(4,5),(5,1),(5,7),(7,6),(6,4),(6,2),(7,3))


def project_bbox(vertices, world_to_camera, width, height, fov_deg, near=.05):
    if (len(vertices) != 8 or len(world_to_camera) != 4 or
        any(len(p) != 3 for p in vertices) or any(len(row) != 4 for row in world_to_camera)
        or not all(math.isfinite(v) for p in vertices for v in p)
        or not all(math.isfinite(v) for row in world_to_camera for v in row)
        or not 0 < fov_deg < 180 or width <= 0 or height <= 0 or not math.isfinite(near) or near <= 0):
        raise ValueError('Invalid projection geometry')
    points = [tuple(sum(world_to_camera[i][j]*(*v,1)[j] for j in range(4)) for i in range(3)) for v in vertices]
    clipped = [p for p in points if p[0] >= near]
    for a,b in EDGES:
        p,q = points[a], points[b]
        if (p[0] < near) != (q[0] < near):
            t = (near-p[0])/(q[0]-p[0])
            clipped.append(tuple(p[i]+t*(q[i]-p[i]) for i in range(3)))
    if not clipped:
        return dict(visibility='NOT_VISIBLE', bbox=None, reason='BEHIND_NEAR_PLANE')
    focal = width/(2*math.tan(math.radians(fov_deg)/2))
    image = [(width/2+focal*y/x, height/2-focal*z/x) for x,y,z in clipped]
    raw = (min(p[0] for p in image), min(p[1] for p in image), max(p[0] for p in image), max(p[1] for p in image))
    box = (max(0.,raw[0]), max(0.,raw[1]), min(float(width),raw[2]), min(float(height),raw[3]))
    if box[0] >= box[2] or box[1] >= box[3]:
        return dict(visibility='NOT_VISIBLE', bbox=None, reason='OUTSIDE_IMAGE')
    full = all(p[0] >= near for p in points) and box == raw
    return dict(visibility='VISIBLE' if full else 'PARTIALLY_VISIBLE', bbox=box, reason=None)


def iou(a, b):
    for box in (a,b):
        if len(box) != 4 or not all(math.isfinite(v) for v in box) or box[0] >= box[2] or box[1] >= box[3]:
            raise ValueError('Invalid box')
    intersection = max(0,min(a[2],b[2])-max(a[0],b[0])) * max(0,min(a[3],b[3])-max(a[1],b[1]))
    return intersection/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-intersection)


def evaluate_detection(scheduled, gt):
    result = scheduled.detection
    if result.origin is None or gt['frame'] != result.origin.stamp.frame or gt['timestamp_s'] != result.origin.stamp.timestamp_s:
        raise ValueError('GT/image frame or timestamp mismatch')
    values = [iou(c.bbox_xyxy_px,gt['bbox']) if gt['bbox'] is not None else None for c in result.candidates]
    return dict(camera_frame=result.origin.stamp.frame, camera_timestamp_s=result.origin.stamp.timestamp_s,
        detector_status=result.status, failure_reason=result.failure_reason,
        inference_duration_s=scheduled.processing_duration_s, diagnostics=asdict(result.diagnostics),
        candidates=[asdict(c) for c in result.candidates], candidate_gt_ious=values,
        max_iou=max((v for v in values if v is not None),default=None), gt=gt,
        positive_observed=gt['visibility']=='VISIBLE' and any(v is not None and v>0 for v in values),
        scheduling=asdict(scheduled) | {'detection': None})


def json_line(value):
    return json.dumps(value, allow_nan=False, separators=(',',':'))+'\n'

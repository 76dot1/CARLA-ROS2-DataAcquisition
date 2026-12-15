"""Bounded RED experiment policy, not a new driving/absence algorithm."""
import json
import math
from pathlib import Path
from .m3_combined import validate_lead
from .types import Signal


def load_red(path):
    cfg = json.loads(Path(path).read_text())
    if cfg.get('mode') != 'ROAD15_RED' or cfg.get('road_id') != 15 or cfg.get('lane_id') != 1:
        raise ValueError('Explicit road15 RED scenario required')
    for key in ('lead_fast_mps', 'lead_slow_mps', 'slow_duration_s', 'pre_red_budget_s',
                'lead_front_max_m', 'body_road_margin_m', 'braking_reserve_m', 'pre_red_min_s'):
        if type(cfg.get(key)) not in (int, float) or not math.isfinite(cfg[key]) or cfg[key] <= 0:
            raise ValueError('Invalid RED scenario bound: '+key)
    if cfg['ego_request_mps'] != 2 or cfg['observation_s'] != 120:
        raise ValueError('Existing ego request / observation budget required')
    if type(cfg.get('lead_rear_min_m')) not in (float, int) or not math.isfinite(cfg['lead_rear_min_m']) or cfg['lead_rear_min_m'] >= 0:
        raise ValueError('Explicit initial rear corridor bound required')
    return cfg


def require_observed_lead(selection, clock):
    error = validate_lead(selection, clock)
    if error:
        return error
    if not selection.observation.exists or not selection.observation.on_route:
        return 'RED_EXPERIMENT_LEAD_UNOBSERVED'  # never manufacture absence or GT data
    return None


def constraint_winner(row):
    caps = row['constraint_caps']
    if caps is None:
        return 'NO_NORMAL_CONSTRAINTS'
    values = {k: caps[k+'_effective_cap_mps'] for k in ('lead', 'signal', 'endpoint')}
    best = min(values.values())
    names = [k for k, v in values.items() if v == best]
    return names[0].upper() if len(names) == 1 else 'TIE'


class DecelerationWitness:
    """Evaluation only: consecutive approach samples, not standstill or a tie.

    Frozen before actual: >=3 samples, >=0.10s, lead forward speed >0.05m/s
    and displacement >0.005m; sensor/GT ego speed and target must all fall.
    These are evidence floors, not production performance thresholds.
    """
    def __init__(self):
        self.active = None
        self.segments = []

    def update(self, eligible, sample):
        if not eligible or sample['ego_gt_speed_mps'] <= .2 or sample['lead_longitudinal_mps'] <= .05:
            self.active = None
            return False
        if self.active is None:
            self.active = dict(start=sample, end=sample, samples=0, qualified=False)
            self.segments.append(self.active)
        s = self.active
        s['end'] = sample
        s['samples'] += 1
        first = s['start']
        s['duration_s'] = sample['time']-first['time']
        s['lead_forward_displacement_m'] = sample['lead_progress_m']-first['lead_progress_m']
        s['qualified'] = (s['samples'] >= 3 and s['duration_s'] >= .1-1e-8
            and s['lead_forward_displacement_m'] > .005
            and all(sample[k] < first[k] for k in ('ego_sensor_speed_mps','ego_gt_speed_mps','target_mps')))
        return s['qualified']


class RedPhases:
    """Sensor-triggered scenario clock. GT is not accepted by this interface."""
    def __init__(self, cfg):
        self.cfg = cfg
        self.phase = 'WAIT_GREEN_EDGE'
        self.seen_non_green = False
        self.last_frame = None
        self.greens = 0
        self.green_time = self.red_time = None

    def update(self, sample, clock, input_error):
        if input_error:
            if self.green_time is not None:
                raise RuntimeError(input_error)
            return None
        color = sample.observation.state
        if sample.observation.stamp.frame != self.last_frame:
            self.last_frame = sample.observation.stamp.frame
            if color in (Signal.RED, Signal.YELLOW):
                self.seen_non_green = True
            self.greens = self.greens+1 if color is Signal.GREEN else 0
        if color is Signal.UNKNOWN and self.green_time is not None:
            raise RuntimeError('RED_EXPERIMENT_SIGNAL_UNKNOWN')
        if self.phase == 'WAIT_GREEN_EDGE' and self.seen_non_green and self.greens >= 2:
            self.green_time = clock.timestamp_s
            self.phase = 'LEAD_GREEN'
            return 'FAST'
        if self.phase == 'LEAD_GREEN':
            if clock.timestamp_s-self.green_time > self.cfg['pre_red_budget_s']:
                raise RuntimeError('NATURAL_RED_WINDOW_LATE')
            if color is Signal.RED:
                if clock.timestamp_s-self.green_time < self.cfg['pre_red_min_s']:
                    raise RuntimeError('NATURAL_RED_WINDOW_EARLY')
                self.red_time = clock.timestamp_s
                self.phase = 'RED_APPROACH'
                return 'SLOW'
        if self.red_time is not None:
            if color is not Signal.RED:
                raise RuntimeError('RED_WINDOW_ENDED_BEFORE_FINALIZATION')
            if self.phase == 'RED_APPROACH' and clock.timestamp_s-self.red_time >= self.cfg['slow_duration_s']:
                self.phase = 'LEAD_BRAKE'
                return 'STOP'
        return None


def body_audit(road_map, location_factory, corners, target, cfg):
    """Owned-lead supervisor only: plain evaluator corners, never perception input."""
    if len(corners) != 8:
        raise RuntimeError('Complete lead bbox required')
    axis = target['route'][0]['yaw_rad']
    sx, sy, _ = target['stop_world']
    rows = []
    for x, y, z in corners:
        w = road_map.get_waypoint(location_factory(x=x, y=y, z=z), project_to_road=False)
        if w is None or w.is_junction or (w.road_id, w.lane_id) != (15, 1):
            raise RuntimeError('LEAD_BODY_ROAD_LANE_JUNCTION_BOUNDARY')
        t = w.transform
        yaw = math.radians(t.rotation.yaw)
        cross = abs(-(x-t.location.x)*math.sin(yaw)+(y-t.location.y)*math.cos(yaw))
        lane_margin = w.lane_width/2-cross
        if lane_margin < cfg['body_road_margin_m'] or w.s < cfg['body_road_margin_m']:
            raise RuntimeError('LEAD_BODY_MARGIN')
        front = (x-sx)*math.cos(axis)-(y-sy)*math.sin(axis)
        if not cfg['lead_rear_min_m'] <= front <= cfg['lead_front_max_m']:
            raise RuntimeError('LEAD_MAX_PROGRESS')
        rows.append(dict(s=w.s, lane_margin_m=lane_margin, signed_stop_progress_m=front))
    return dict(min_s=min(r['s'] for r in rows), min_lane_margin_m=min(r['lane_margin_m'] for r in rows),
                front_m=max(r['signed_stop_progress_m'] for r in rows),
                rear_m=min(r['signed_stop_progress_m'] for r in rows))


def validate_perception_route(road_map, location_factory, payload, ego_points, stops, target):
    from .adapters.m3_signal_control_adapter import validate_registered_approach
    points = payload['route']
    if points[:len(ego_points)] != ego_points:
        raise RuntimeError('Perception route must preserve exact control prefix')
    if len(points) <= len(ego_points) or not 0 < points[-1]['s'] <= 1.1:
        raise RuntimeError('Perception route extent mismatch')
    for p in points:
        if (p['road_id'], p['lane_id'], p['section_id'], p['is_junction']) != (15, 1, 0, False):
            raise RuntimeError('Perception road/lane/section/junction mismatch')
    gate = validate_registered_approach(road_map, points, location_factory, stops, target)
    for a, b in zip(points, points[1:]):
        wa = road_map.get_waypoint_xodr(15, 1, a['s'])
        wb = road_map.get_waypoint_xodr(15, 1, b['s'])
        following = wa.next(a['s']-b['s'])
        if len(following) != 1 or following[0].transform.location.distance(wb.transform.location) > .15:
            raise RuntimeError('Perception connectivity mismatch')
    return gate

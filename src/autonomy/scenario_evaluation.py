"""Independent stopped-lead evaluation. Never supplies a control input."""
from dataclasses import dataclass
from math import isclose

from .types import Source, Stamp, finite
from .validation_semantics import StopDuration


@dataclass(frozen=True)
class StopSample:
    stamp: Stamp  # Independent GT evaluation stamp.
    sensor_speed_mps: float
    gt_speed_mps: float
    lead_gt_speed_mps: float
    sensor_progress_m: float
    gt_progress_m: float
    gap_m: float
    lane_margin_m: float
    cross_track_m: float
    route_length_m: float
    collisions: int
    valid_sensor_follow: bool
    command_applied: bool
    command_recorded: bool
    normal_control: bool


class StationaryLeadEvaluation:
    """New progress/final-gap proposal must be approved before actual PASS.

    0.2m/s and 1s reuse M3 StopDuration; lane margin/CTE/progress guard reuse
    m3_detector_run. 1m approach and 3m final GT gap are explicit proposed
    trial criteria (3m is Behavior's existing standstill target, not a proven
    independent GT safety threshold). No threshold is inferred from a result.
    """
    def __init__(self, *, approach_m=1., final_gap_m=3., criteria_approved=False):
        if not finite(approach_m) or approach_m<=0 or not finite(final_gap_m) or final_gap_m<=0:
            raise ValueError('Explicit positive approach and final gap required')
        self.approach_m,self.final_gap_m=approach_m,final_gap_m
        self.criteria_approved=criteria_approved
        self.hold=StopDuration();self.errors=set();self.first=None;self.last=None
        self.approached=False;self.moving=False;self.samples=0

    def observe(self, sample):
        if type(sample) is not StopSample:raise TypeError('Independent StopSample required')
        if (type(sample.stamp) is not Stamp or sample.stamp.source is not Source.GROUND_TRUTH
                or sample.stamp.valid is not True or not sample.stamp.fresh(sample.stamp.timestamp_s,0,sample.stamp.frame)):
            self.errors.add('INVALID_GT_STAMP');self.hold.reset();return
        values=[sample.sensor_speed_mps,sample.gt_speed_mps,sample.lead_gt_speed_mps,
                sample.sensor_progress_m,sample.gt_progress_m,sample.gap_m,
                sample.lane_margin_m,sample.cross_track_m,sample.route_length_m]
        if (not all(finite(v) for v in values) or min(values[:3])<0 or sample.route_length_m<=0
                or type(sample.collisions) is not int or sample.collisions<0
                or any(type(v) is not bool for v in [sample.valid_sensor_follow,sample.command_applied,
                                                     sample.command_recorded,sample.normal_control])):
            self.errors.add('INVALID_SAMPLE');self.hold.reset();return
        if self.last and (sample.stamp.frame!=self.last.stamp.frame+1 or not isclose(
                sample.stamp.timestamp_s-self.last.stamp.timestamp_s,.05,rel_tol=0,abs_tol=1e-7)):
            self.errors.add('EVALUATION_CLOCK_GAP');self.hold.reset();return
        if self.first is None:self.first=sample
        self.samples+=1;self.last=sample
        if sample.collisions or sample.gap_m<=0:self.errors.add('COLLISION_OR_OVERLAP')
        if (sample.lane_margin_m<0 or abs(sample.cross_track_m)>1
                or not -.5<=sample.gt_progress_m<=sample.route_length_m+1):
            self.errors.add('BODY_OR_ROUTE_VIOLATION')
        if not sample.valid_sensor_follow:self.errors.add('SENSOR_FOLLOW_INVALID')
        if not sample.command_applied:self.errors.add('CONTROL_NOT_APPLIED')
        if not sample.command_recorded:self.errors.add('CONTROL_NOT_RECORDED')
        normal=sample.normal_control and sample.valid_sensor_follow
        self.moving |= normal and min(sample.sensor_speed_mps,sample.gt_speed_mps)>.2
        self.approached |= (normal and self.moving
            and sample.sensor_progress_m-self.first.sensor_progress_m>=self.approach_m
            and sample.gt_progress_m-self.first.gt_progress_m>=self.approach_m
            and sample.gap_m<self.first.gap_m)
        eligible=(normal and self.approached and not self.errors and sample.gap_m>=self.final_gap_m
                  and max(sample.sensor_speed_mps,sample.gt_speed_mps,sample.lead_gt_speed_mps)<=.2)
        self.hold.update(sample.stamp.timestamp_s,sample.stamp.frame,bool(eligible))

    def finish(self, *, owned_sensors_clean, scenario_actors_clean, world_restored,
               runner_exit_ok, server_exit_ok, ports_released):
        checks=dict(criteria_approved=self.criteria_approved is True,approached=self.approached,
            moving=self.moving,stop_hold=self.hold.passed(),no_errors=not self.errors,
            has_samples=self.samples>0,owned_sensors_clean=owned_sensors_clean is True,
            scenario_actors_clean=scenario_actors_clean is True,world_restored=world_restored is True,
            runner_exit_ok=runner_exit_ok is True,server_exit_ok=server_exit_ok is True,
            ports_released=ports_released is True)
        return {'status':'PASS' if all(checks.values()) else 'NOT_PASSED',
                'checks':checks,'errors':sorted(self.errors),'hold':self.hold.summary(),
                'scope':'EVALUATION_ONLY; supplied evidence must be actual to claim actual PASS'}

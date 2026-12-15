"""M4-only, passive GT preparation guard; never an input to the driving core."""
import math


class ActorPreparation:
    def __init__(self, config, ground_z_m):
        self.actors=config['actors']
        self.ground_z=ground_z_m
        self.drift_limit=config['initial_gap_tolerance_m']  # existing placement budget, per actor
        self.speed_limit=config['evaluation_contract']['normal_sensor_and_gt_stop_mps']
        self.hold_s=config['evaluation_contract']['continuous_hold_s']
        self.timeout_s=2.  # existing bounded M4 preparation window; not the 18s trial
        self.start=None;self.since=None;self.anchor=None
        self.state='ACTOR_CREATED';self.reason=None;self.ready=False

    def observe(self, clock, gap, geometry):
        if self.reason:return [self.reason]
        if self.ready:return []
        if self.start is None:self.start=clock
        self.state='PHYSICS_SETTLING'
        positions=[];stable=True
        for role,prefix in (('hero','ego'),('lead','lead')):
            position=gap[prefix+'_transform']['location_m']
            rotation=gap[prefix+'_transform']['rotation_deg']
            velocity=gap[prefix+'_gt_velocity_world_mps']
            if (len(position)!=3 or len(velocity)!=3 or len(rotation)!=3 or
                    not all(math.isfinite(v) for v in (*position,*velocity,*rotation))):
                self.reason='PREPARATION_NONFINITE_POSE_OR_VELOCITY';break
            expected=self.actors[role]
            if (math.hypot(position[0]-expected['carla_x_m'],position[1]-expected['carla_y_m'])>self.drift_limit
                    or not self.ground_z<=position[2]<=expected['carla_spawn_z_m']+.2):
                self.reason='PREPARATION_POSITION_OUT_OF_PLACEMENT';break
            if geometry.get(prefix) is not True:
                self.reason='PREPARATION_BODY_OUTSIDE_APPROVED_LANE';break
            if math.hypot(*velocity[:2])>self.speed_limit:
                self.reason='PREPARATION_HORIZONTAL_MOVEMENT';break
            stable=stable and math.sqrt(sum(v*v for v in velocity))<=self.speed_limit
            positions.append(position)
        if self.reason:
            self.state='PREPARATION_FAILED';return [self.reason]
        if clock.timestamp_s-self.start.timestamp_s>self.timeout_s+1e-7:
            self.state='PREPARATION_FAILED';self.reason='PHYSICS_SETTLING_TIMEOUT';return [self.reason]
        # Continuous low 3D speed AND bounded pose change. .2m is v_stop * hold_s.
        if stable and self.anchor is not None:
            stable=all(math.dist(p,a)<=self.speed_limit*self.hold_s for p,a in zip(positions,self.anchor))
        if not stable:self.since=None;self.anchor=None
        elif self.since is None:self.since=clock;self.anchor=positions
        elif clock.timestamp_s-self.since.timestamp_s>=self.hold_s-1e-7:
            self.ready=True;self.state='PRE_DRIVE_READY'
        return []

    def summary(self):
        return dict(state=self.state,ready=self.ready,reason=self.reason,
                    start_frame=self.start.frame if self.start else None,
                    stable_since_frame=self.since.frame if self.since else None,
                    speed_limit_mps=self.speed_limit,hold_s=self.hold_s,timeout_s=self.timeout_s,
                    scope='GT preparation veto only; no ground-contact or normal FOLLOW success claim')

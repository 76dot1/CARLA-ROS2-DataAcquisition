"""Dedicated signal-free experiment; inherited GNSS/IMU, capture, pacing and cleanup."""
from dataclasses import asdict
import math
from .m3_rgb_positive import EmptyRoadRgbAdapter
from .m1_adapter import CarlaAdapter
from .pi_straight_map import validate_geometry
from ..pi_trial_io import write_json_new


def physics_record(value, depth=0):
    """Record all public data fields, not only wheelbase; unknown values block."""
    if depth>8:raise ValueError('PHYSICS_RECURSION')
    if value is None or isinstance(value,(str,bool,int)):return value
    if isinstance(value,float):
        if not math.isfinite(value):raise ValueError('PHYSICS_NONFINITE')
        return value
    if isinstance(value,(tuple,list)):return [physics_record(v,depth+1) for v in value]
    fields={k:getattr(value,k) for k in dir(value) if not k.startswith('_')}
    fields={k:v for k,v in fields.items() if not callable(v)}
    if not fields:raise ValueError('UNSERIALIZABLE_PHYSICS_'+type(value).__name__)
    return {k:physics_record(v,depth+1) for k,v in sorted(fields.items())}


class StraightPIAdapter(EmptyRoadRgbAdapter):
    execution_scope='ACTUAL_CARLA'

    def __init__(self, folder, document):
        super().__init__(folder)
        self.output=folder;self.document=document;self.body_checks=[];self.front_bumper=None
        self.sensor_log=(folder/'sensor-states.jsonl').open('x',encoding='utf-8')

    def validate_prepared_route(self, road_map, points, location_factory, stops):
        if points!=self.document['route']:raise ValueError('STRAIGHT_ROUTE_MISMATCH')
        if any((w.road_id,w.lane_id)==(12,-1) for w in stops):
            raise ValueError('LIVE_SIGNAL_ON_TEST_LANE')
        return validate_geometry(road_map,self.document,location_factory,road_map.to_opendrive(),stops)

    def after_ego_prepare(self):
        corners=[[p.x,p.y,p.z] for p in self._vehicle.bounding_box.get_local_vertices()]
        if any(abs(a-b)>1e-5 for p,q in zip(corners,self.document['body_corners_carla']) for a,b in zip(p,q)):
            raise ValueError('LIVE_BODY_GEOMETRY_CHANGED')
        if len(corners)!=8:raise ValueError('LIVE_BODY_CORNERS')
        self.front_bumper=max(p[0] for p in corners)
        physics=self._vehicle.get_physics_control()
        self.physics=physics_record(physics)

    def prepare(self, config):
        env=super().prepare(config,0,False)
        env.update(front_bumper_m=self.front_bumper,physics=self.physics,
                   body_corners=self.document['body_corners_carla'])
        return env

    def lane_margin(self):
        self._require_vehicle()
        corners=self._vehicle.bounding_box.get_world_vertices(self._vehicle.get_transform())
        if len(corners)!=8:return -999.
        for v in corners:
            w=self._road_map.get_waypoint(v,project_to_road=True,lane_type=self._carla.LaneType.Driving)
            if w is None or (w.road_id,w.lane_id,w.section_id,w.junction_id)!=(12,-1,0,-1):return -999.
        return super().lane_margin()

    def on_tick_snapshot(self):
        if self._vehicle is None:return
        traffic=self._world.get_actors()
        if any(a.id!=self._vehicle.id for a in traffic.filter('vehicle.*')) or traffic.filter('walker.*'):
            raise RuntimeError('UNEXPECTED_DYNAMIC_TRAFFIC')
        if self._vehicle.is_at_traffic_light():raise RuntimeError('UNEXPECTED_RELEVANT_SIGNAL')
        margin=self.lane_margin()
        self.body_checks.append(dict(frame=self._snapshot.frame,margin_m=margin,scope='GT_ABORT_ONLY'))
        if not math.isfinite(margin) or margin<0:raise RuntimeError('WHOLE_BODY_CORRIDOR_ABORT')

    def _sensor_step(self, initialization=False):
        clock,g,i,raw=self.advance_sensors()
        if raw['collector_violation']:raise RuntimeError('GNSS_IMU_COLLECTOR_FAILURE')
        if self.events():raise RuntimeError('COLLISION')
        estimate=self.provider.update(g,i,clock)
        self.sensor_log.write(__import__('json').dumps(dict(clock=asdict(clock),status=estimate.status,
            ego=asdict(estimate.ego) if estimate.ego else None),allow_nan=False)+'\n')
        self.sensor_log.flush()
        if estimate.status!='READY' and not (initialization and estimate.status=='INITIALIZING'):
            raise RuntimeError('LOCALIZATION_'+estimate.status)
        return clock,estimate.ego

    def stationary_step(self):
        clock,_=self._sensor_step(initialization=True)
        self.emergency_brake()
        return clock

    def control_sensor_step(self):
        return self._sensor_step()

    def evaluation_ego(self):
        return CarlaAdapter.read_ego(self)

    def close(self):
        try:return super().close()
        finally:self.sensor_log.close()

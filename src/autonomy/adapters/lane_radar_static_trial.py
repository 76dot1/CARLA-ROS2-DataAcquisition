"""Four stationary fixtures; target GT is isolated from the sensor producer."""
import math

from .lane_change_sensor_adapter import LaneChangeSensorAdapter
from .m1_session_adapter import SessionObserver, validate_snapshot
from ..lane_change_route import extract_pair


def prepare_map(plan):
    """One empty-world map preparation, no actor spawning or tick requests."""
    observer = SessionObserver()
    initial = observer.snapshot('127.0.0.1', port=2000, rpc_timeout_s=30)
    validate_snapshot(initial, expected_map=initial['map'])
    if initial['settings']['fixed_delta_seconds'] is not None:
        raise RuntimeError('INITIAL_FIXED_DT')
    import carla
    client = carla.Client('127.0.0.1', 2000); client.set_timeout(30)
    world = client.get_world()
    if world.get_map().name.rsplit('/', 1)[-1] != 'Town06':
        if any(world.get_actors().filter(p) for p in ('vehicle.*','walker.*','sensor.*')):
            raise RuntimeError('ACTORS_BEFORE_MAP_LOAD')
        world = client.load_world('Town06')
    prepared = observer.snapshot('127.0.0.1', port=2000, rpc_timeout_s=30)
    validate_snapshot(prepared, expected_map='Town06')
    pair = extract_pair(world.get_map().to_opendrive().encode(), 40, -3, -4)
    if {k:v for k,v in pair.items() if k!='xodr_sha256'} != {k:v for k,v in plan.pair.items() if k!='xodr_sha256'}:
        raise RuntimeError('MAP_PAIR_MISMATCH')
    return dict(initial=initial, prepared=prepared, pair=pair, events=observer.events)


def actor_record(actor, snapshot):
    snap = snapshot.find(actor.id)
    if snap is None: raise RuntimeError('ACTOR_SNAPSHOT_MISSING')
    t, v = snap.get_transform(), snap.get_velocity()
    return dict(id=actor.id, position=[t.location.x,-t.location.y,t.location.z],
                yaw_rad=-math.radians(t.rotation.yaw), speed_mps=math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z),
                planar_speed_mps=math.hypot(v.x,v.y),
                vertices=[[p.x,-p.y,p.z] for p in actor.bounding_box.get_world_vertices(t)])


class StaticRadarTrialAdapter(LaneChangeSensorAdapter):
    def __init__(self, *args):
        super().__init__(*args)
        self.target = None
        self.target_ids = []
        self.target_events = []
        self.origin = None

    def prepare(self, config, offset=0, capture=False):
        env = super().prepare(config, offset, capture)
        self.origin = actor_record(self._vehicle, self._snapshot)['position']
        return env

    def follow_view(self):
        # Presentation only: GT spectator, never a perception/control input.
        if self._vehicle is None: return
        t=self._vehicle.get_transform();c=self._carla
        self._world.get_spectator().set_transform(c.Transform(
            c.Location(x=t.location.x,y=t.location.y,z=t.location.z+45.),
            c.Rotation(pitch=-90.,yaw=t.rotation.yaw)))

    def set_target(self, station):
        self.remove_target()
        if station is None: return dict(target=None)
        if station not in (80.,60.,40.): raise ValueError('UNAPPROVED_TARGET_STATION')
        c = self._carla
        w = self._road_map.get_waypoint_xodr(40, -4, station)
        if w is None or (w.road_id,w.section_id,w.lane_id)!=(40,0,-4) or w.is_junction:
            raise RuntimeError('TARGET_MAP_ADDRESS')
        # Spawn geometry / independent supervision only, never producer input.
        t = w.transform; ego = self._vehicle.get_transform()
        forward = ego.get_forward_vector(); right = ego.get_right_vector()
        dx,dy = t.location.x-ego.location.x,t.location.y-ego.location.y
        lateral = dx*right.x+dy*right.y
        longitudinal = dx*forward.x+dy*forward.y
        if not (3.4 < lateral < 3.6 and abs(longitudinal-(station-60.))<.15):
            raise RuntimeError('TARGET_NOT_RIGHT_APPROVED_GEOMETRY')
        # Same approved MKZ envelope: 3.5m spacing minus two half-widths >1.6m.
        clearance = lateral-2*max(abs(p[1]) for p in self.plan.body_corners)
        if clearance < 1.5: raise RuntimeError('TARGET_CLEARANCE')
        t.location.z += .5
        bp = self._world.get_blueprint_library().find('vehicle.lincoln.mkz_2020')
        bp.set_attribute('role_name','lane_radar_static_owned_target')
        self.target = self._world.try_spawn_actor(bp,t)
        if self.target is None: raise RuntimeError('TARGET_SPAWN_FAILED')
        self.target_ids.append(self.target.id)
        self.target.apply_control(c.VehicleControl(throttle=0.,brake=1.))
        record = dict(id=self.target.id,station=station,right_m=lateral,forward_m=longitudinal,
                      conservative_lateral_clearance_m=clearance)
        self.target_events.append(dict(action='spawn',**record))
        return record

    def remove_target(self):
        if self.target is None: return
        actor = self.target
        actor.apply_control(self._carla.VehicleControl(throttle=0.,brake=1.))
        ok = actor.destroy()
        self.target_events.append(dict(action='destroy',id=actor.id,returned=ok))
        if not ok: raise RuntimeError('TARGET_DESTROY_FAILED')
        self.target = None
        if actor.id in {a.id for a in self._world.get_actors()}:
            raise RuntimeError('TARGET_REMAINS')

    def evaluation_only(self):
        ego = actor_record(self._vehicle,self._snapshot)
        target = actor_record(self.target,self._snapshot) if self.target else None
        control = self._vehicle.get_control()
        drift = math.dist(ego['position'][:2],self.origin[:2])
        traffic = self._world.get_actors()
        expected = {self._vehicle.id} | ({self.target.id} if self.target else set())
        unexpected = [a.id for a in traffic.filter('vehicle.*') if a.id not in expected]
        unexpected += [a.id for a in traffic.filter('walker.*')]
        mounts = {}
        for actor in self._sensors:
            if actor.type_id != 'sensor.other.radar': continue
            et = self._vehicle.get_transform(); st = actor.get_transform()
            dx,dy,dz = st.location.x-et.location.x,st.location.y-et.location.y,st.location.z-et.location.z
            f,r,u = et.get_forward_vector(),et.get_right_vector(),et.get_up_vector()
            mounts[str(actor.id)] = dict(translation_m=[dx*f.x+dy*f.y+dz*f.z,dx*r.x+dy*r.y+dz*r.z,dx*u.x+dy*u.y+dz*u.z],
                yaw_deg=(st.rotation.yaw-et.rotation.yaw+180)%360-180)
        return dict(ego=ego,target=target,drift_xy_m=drift,unexpected=unexpected,
                    applied_control=dict(throttle=control.throttle,brake=control.brake),mount_readback=mounts,
                    safety_ok=not unexpected and drift<=.05 and ego['planar_speed_mps']<=.05
                    and control.throttle==0 and control.brake==1,
                    role='GT_EVALUATION_AND_INDEPENDENT_STOP_SUPERVISION_ONLY')

    def close(self):
        errors=[]
        try: self.remove_target()
        except Exception as exc: errors.append(repr(exc))
        result=super().close()
        remaining=[]
        if self._world is not None:
            remaining=[a.id for a in self._world.get_actors() if a.id in self.target_ids]
        result.update(target_events=self.target_events,target_remaining=remaining,target_errors=errors)
        result['ok']=result['ok'] and not errors and not remaining
        return result

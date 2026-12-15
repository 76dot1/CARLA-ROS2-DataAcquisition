"""Actual CARLA boundary for an inspected empty lane; public values are plain data."""
import math
import queue
import time
from ..capture_evidence import defer_capture_interrupt, validate_png
from ..final_capture import CaptureLedger
from .route_map_validation import validate_route_map
from ..types import (ControlCommand,EgoState,Point,Stamp,Source,
                     LeadVehicleObservation,TrafficSignalObservation,Signal)


def internal_pose(x,y,z,yaw_degrees):
    return Point(x,-y,z), -math.radians(yaw_degrees)


def settings_data(s):
    return {k:getattr(s,k) for k in ('synchronous_mode','no_rendering_mode',
        'fixed_delta_seconds','substepping','max_substep_delta_time','max_substeps',
        'max_culling_distance','deterministic_ragdolls','tile_stream_distance',
        'actor_active_distance','spectator_as_ego')}


def listening(sensor):
    value=sensor.is_listening
    return bool(value() if callable(value) else value)


class CarlaAdapter:
    def __init__(self):
        self._client=self._world=self._vehicle=self._original_settings=None
        self._sensors=[]
        self._events=queue.Queue()
        self._images=queue.Queue()
        self._capture_ledger=CaptureLedger()
        self._snapshot=None
        self._collisions=[]
        self.metadata={}

    def connect(self,host='localhost',port=2000,timeout_s=10):
        import carla
        self._carla=carla
        self._client=carla.Client(host,port)
        self._client.set_timeout(timeout_s)
        versions=(self._client.get_client_version(),self._client.get_server_version())
        if versions!=('0.9.16','0.9.16'):raise RuntimeError(f'Version mismatch: {versions}')
        self._world=self._client.get_world()
        self.metadata.update(client_version=versions[0],server_version=versions[1],host=host,port=port)

    def _require_vehicle(self):
        if self._vehicle is None or self._snapshot is None:raise RuntimeError('Vehicle not prepared')

    def prepare(self,config,offset=0,capture=False):
        if self._world is None:raise RuntimeError('Not connected')
        c=self._carla
        traffic=self._world.get_actors()
        if traffic.filter('vehicle.*') or traffic.filter('walker.*'):raise RuntimeError('Existing traffic')
        self._original_map=self._world.get_map().name.rsplit('/',1)[-1]
        if self._original_map!=config['map']:raise RuntimeError('Prepare the inspected map first')
        self._original_settings=self._world.get_settings()
        self._original_weather=self._world.get_weather()
        self._original_view=self._world.get_spectator().get_transform()
        self.metadata.update(map=config['map'],original_settings=settings_data(self._original_settings),
                             original_weather=str(self._original_weather),original_view=str(self._original_view))
        s=self._world.get_settings()
        s.synchronous_mode=True
        s.fixed_delta_seconds=config['dt']
        s.no_rendering_mode=False
        s.substepping=True
        s.max_substep_delta_time=.01
        s.max_substeps=10
        self._world.apply_settings(s)
        self._world.set_weather(c.WeatherParameters.ClearNoon)
        self._road_map=self._world.get_map()
        stops=[]
        for signal in traffic.filter('traffic.traffic_light*'):stops.extend(signal.get_stop_waypoints())
        self._route_lanes={(p['road_id'],p['lane_id']) for p in config['route']}
        self.metadata['route_map_validation']=self.validate_prepared_route(
            self._road_map,config['route'],c.Location,stops)
        p=config['route'][0]
        transform=c.Transform(c.Location(x=p['x_m']-math.sin(p['yaw_rad'])*offset,
            y=-(p['y_m']+math.cos(p['yaw_rad'])*offset),z=p['z_m']+.5),c.Rotation(yaw=-math.degrees(p['yaw_rad'])))
        bp=self._world.get_blueprint_library().find(config['blueprint'])
        bp.set_attribute('role_name','m1_project_vehicle')
        self._vehicle=self._world.spawn_actor(bp,transform)
        collision=self._world.spawn_actor(self._world.get_blueprint_library().find('sensor.other.collision'),c.Transform(),attach_to=self._vehicle)
        self._sensors.append(collision)
        collision.listen(lambda event:self._events.put({'frame':event.frame,'timestamp_s':event.timestamp,
            'other_actor_id':event.other_actor.id,'impulse':math.sqrt(event.normal_impulse.x**2+event.normal_impulse.y**2+event.normal_impulse.z**2)}))
        if capture:
            bp=self._world.get_blueprint_library().find('sensor.camera.rgb')
            bp.set_attribute('image_size_x','640')
            bp.set_attribute('image_size_y','360')
            bp.set_attribute('sensor_tick','0.1')
            camera=self._world.spawn_actor(bp,c.Transform(c.Location(x=-7,z=3.5),c.Rotation(pitch=-15)),attach_to=self._vehicle)
            self._sensors.append(camera)
            camera.listen(self._images.put)
        wheels=self._vehicle.get_physics_control().wheels
        wheelbase=abs((wheels[0].position.x+wheels[1].position.x-wheels[2].position.x-wheels[3].position.x)/2)/100
        self.metadata.update(vehicle_id=self._vehicle.id,spawn=str(transform),offset_m=offset,
            wheelbase_m=wheelbase,max_steer_rad=math.radians(min(w.max_steer_angle for w in wheels[:2])),
            settings=settings_data(self._world.get_settings()),weather=str(self._world.get_weather()),
            sensor_ids=[s.id for s in self._sensors],collision_listening=listening(collision))
        self._vehicle.apply_control(c.VehicleControl(brake=1))
        for _ in range(20):self.tick()
        return dict(self.metadata)

    def validate_prepared_route(self,road_map,points,location_factory,stops):
        return validate_route_map(road_map,points,location_factory,stops)

    def tick(self):
        frame=self._request_tick()
        snapshot=self._world.get_snapshot()
        if snapshot.frame!=frame or (self._snapshot is not None and frame!=self._snapshot.frame+1):raise RuntimeError('Frame discontinuity')
        if abs(snapshot.timestamp.delta_seconds-.05)>1e-5:raise RuntimeError('Timestep changed')
        self._snapshot=snapshot
        self.follow_view()
        return frame

    def _request_tick(self):
        # Default M1/M2 semantics unchanged; M3 may pace this exact RPC boundary.
        return self._world.tick(10)

    def follow_view(self):
        if self._vehicle is None:return
        c=self._carla
        t=self._vehicle.get_transform()
        f=t.get_forward_vector()
        self._world.get_spectator().set_transform(c.Transform(c.Location(x=t.location.x-8*f.x,y=t.location.y-8*f.y,z=t.location.z+4),c.Rotation(pitch=-18,yaw=t.rotation.yaw)))

    def read_ego(self):
        self._require_vehicle()
        actor=self._snapshot.find(self._vehicle.id)
        if actor is None:raise RuntimeError('Missing ego snapshot')
        t,v=actor.get_transform(),actor.get_velocity()
        p,yaw=internal_pose(t.location.x,t.location.y,t.location.z,t.rotation.yaw)
        return EgoState(p,math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z),yaw,Stamp(Source.GROUND_TRUTH,self._snapshot.timestamp.elapsed_seconds,self._snapshot.frame,True))

    def read_observations(self):
        ego=self.read_ego()
        traffic=self._world.get_actors()
        if any(a.id!=self._vehicle.id for a in traffic.filter('vehicle.*')) or traffic.filter('walker.*'):raise RuntimeError('Unexpected traffic')
        if self._vehicle.is_at_traffic_light():raise RuntimeError('Unexpected relevant signal')
        return LeadVehicleObservation(False,False,None,None,ego.stamp),TrafficSignalObservation(False,Signal.UNKNOWN,None,ego.stamp)

    def apply_control(self,command):
        self._require_vehicle()
        if not isinstance(command,ControlCommand):raise ValueError('Expected ControlCommand')
        if not command.stamp.fresh(self._snapshot.timestamp.elapsed_seconds,.1,self._snapshot.frame) or command.stamp.frame!=self._snapshot.frame:raise ValueError('Invalid command stamp')
        self._vehicle.apply_control(self._carla.VehicleControl(steer=-command.steer,throttle=command.throttle,brake=command.brake))

    def lane_margin(self):
        self._require_vehicle()
        margins=[]
        for v in self._vehicle.bounding_box.get_world_vertices(self._vehicle.get_transform()):
            wp=self._road_map.get_waypoint(v,project_to_road=True,lane_type=self._carla.LaneType.Driving)
            if wp is None or wp.is_junction or (wp.road_id,wp.lane_id) not in self._route_lanes:return -999.
            center=wp.transform.location
            yaw=math.radians(wp.transform.rotation.yaw)
            margins.append(wp.lane_width/2-abs(-math.sin(yaw)*(v.x-center.x)+math.cos(yaw)*(v.y-center.y)))
        return min(margins)

    def events(self):
        while True:
            try:self._collisions.append(self._events.get_nowait())
            except queue.Empty:break
        if self._sensors and not listening(self._sensors[0]):raise RuntimeError('Collision subscription lost')
        return list(self._collisions)

    def save_images(self,folder,inventory):
        while True:
            try:image=self._images.get_nowait()
            except queue.Empty:break
            name=f'{image.frame:08d}.png'
            path=folder/name
            item={'frame':image.frame,'simulation_seconds':image.timestamp,'file':name}
            if path.exists() or any(entry['file']==name for entry in inventory):
                raise ValueError(f'Duplicate capture frame: {name}')
            # The runner owns this list: no batch return can be lost on Ctrl+C.
            with defer_capture_interrupt():
                try:
                    image.save_to_disk(str(path))
                finally:
                    # A completed file is registered even if the writer raises
                    # KeyboardInterrupt after saving. Invalid files stay on disk
                    # as failed evidence, never as a successful inventory entry.
                    validate_png(path)
                    inventory.append(item)
                    self._capture_ledger.record_completed(path,item)

    def capture_ledger_snapshot(self):
        return self._capture_ledger.snapshot()

    def emergency_brake(self):
        if self._vehicle is not None:self._vehicle.apply_control(self._carla.VehicleControl(brake=1))

    def collision_probe(self):
        """Deliberate low-speed contact with one own stationary vehicle, diagnostic only."""
        self._require_vehicle()
        c=self._carla
        pose=self._vehicle.get_transform()
        f=pose.get_forward_vector()
        pose.location.x+=7*f.x
        pose.location.y+=7*f.y
        pose.location.z+=.3
        obstacle=None
        report={'status':'FAIL'}
        try:
            bp=self._world.get_blueprint_library().find('vehicle.lincoln.mkz_2020')
            bp.set_attribute('role_name','m1_collision_diagnostic_obstacle')
            obstacle=self._world.spawn_actor(bp,pose)
            obstacle.apply_control(c.VehicleControl(brake=1,hand_brake=True))
            for _ in range(200):
                v=self.read_ego().speed_mps
                self._vehicle.apply_control(c.VehicleControl(throttle=.3 if v<1.5 else 0,brake=.2 if v>1.7 else 0))
                self.tick()
                time.sleep(.05)
                events=self.events()
                if any(e['other_actor_id']==obstacle.id for e in events):
                    report.update(status='PASS',events=events,obstacle_id=obstacle.id)
                    break
        finally:
            self.emergency_brake()
            if obstacle is not None:
                actor_id=obstacle.id
                obstacle.destroy()
                for _ in range(10):
                    self.tick()
                    time.sleep(.02)
                    if actor_id not in {a.id for a in self._world.get_actors()}:
                        report['obstacle_absent']=True
                        break
                if not report.get('obstacle_absent'):report['status']='FAIL'
        return report

    def close(self):
        report={'errors':[], 'collision_query_ok':True}
        deadline=time.monotonic()+30
        try:
            if self._client is not None:self._client.set_timeout(2)
        except Exception as exc:report['errors'].append(f'timeout: {exc}')
        try:self.events()
        except Exception as exc:
            report['collision_query_ok']=False
            report['errors'].append(f'collision_query: {exc}')
        ids=[]
        for actor in [*reversed(self._sensors),self._vehicle]:
            if actor is None:continue
            ids.append(actor.id)
            if actor is not self._vehicle:
                try:actor.stop()
                except Exception as exc:report['errors'].append(f'stop_{actor.id}: {exc}')
            try:
                report[f'destroy_{actor.id}']=actor.destroy()
            except Exception as exc:
                report[f'error_{actor.id}']=str(exc)
                report['errors'].append(f'destroy_{actor.id}: {exc}')
        if ids:
            try:
                while time.monotonic()<deadline-8:
                    frame=self._world.tick(2)
                    time.sleep(.02)
                    snap=self._world.get_snapshot()
                    present={a.id for a in self._world.get_actors()}
                    if snap.frame>=frame and all(i not in present and snap.find(i) is None for i in ids):
                        report['actors_absent']=True
                        break
            except Exception as exc:report['cleanup_error']=str(exc)
        if self._original_settings is not None:
            for label, restore in (
                ('weather', lambda:self._world.set_weather(self._original_weather)),
                ('view', lambda:self._world.get_spectator().set_transform(self._original_view)),
                ('settings', lambda:self._world.apply_settings(self._original_settings)),
            ):
                try:restore()
                except Exception as exc:report['errors'].append(f'restore_{label}: {exc}')
            try:
                report['settings_restored']=settings_data(self._world.get_settings())==settings_data(self._original_settings)
                report['weather_restored']=str(self._world.get_weather())==str(self._original_weather)
                view=self._world.get_spectator().get_transform()
                report['view_position_error_m']=view.location.distance(self._original_view.location)
                report['view_angle_error_deg']=max(abs((getattr(view.rotation,k)-getattr(self._original_view.rotation,k)+180)%360-180) for k in ('pitch','yaw','roll'))
                report['view_restored']=report['view_position_error_m']<.001 and report['view_angle_error_deg']<.001
                report['map_unchanged']=self._world.get_map().name.rsplit('/',1)[-1]==self._original_map
            except Exception as exc:report['restore_error']=str(exc)
        # Include callbacks queued during cleanup as well as before sensor stop.
        try:
            while True:
                try:self._collisions.append(self._events.get_nowait())
                except queue.Empty:break
        except Exception as exc:
            report['collision_query_ok']=False
            report['errors'].append(f'collision_drain: {exc}')
        report['collisions']=list(self._collisions)
        report['ok']=not report['errors'] and (not ids or report.get('actors_absent',False)) and (self._original_settings is None or all(report.get(k,False) for k in ('settings_restored','weather_restored','view_restored','map_unchanged')))
        self._vehicle=None
        self._sensors=[]
        self._snapshot=None
        return report

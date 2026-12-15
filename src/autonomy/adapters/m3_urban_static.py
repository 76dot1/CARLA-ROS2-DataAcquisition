"""Stationary split-sensor study. No Behavior, inference, autopilot or TM."""
from dataclasses import asdict
import math,queue
from .m2_control_adapter import M2ControlAdapter
from .m2_shadow_adapter import write_json
from .m3_front_adapter import front_specs
from .m3_urban_route import validate_urban_route
from ..m3_raw import FrontSensorConfig,SensorMount,RgbSpec,RadarSpec
from ..m3_split_collection import PairCapture
from ..m3_tick_pacing import TickPacer


class UrbanStaticAdapter(M2ControlAdapter):
    def __init__(self,folder,document,plan,setup):
        super().__init__(folder/'sensors',profile='N0',seed=2042)
        self.output=folder;self.document=document;self.plan=plan;self.setup=setup
        self.pairs={};self.pair_actors={};self.lead=None;self.pacer=TickPacer();self.timing=[]

    def validate_prepared_route(self,road_map,points,location_factory,stops):
        result=validate_urban_route(road_map,self.document)
        if points[0]!=self.setup['ego'] or points[0] not in self.document['route']:raise ValueError('UNPLANNED_SETUP')
        return result

    def _request_tick(self):
        frame,event=self.pacer.request(lambda:self._world.tick(10));self.timing.append(dict(frame=frame,**event));return frame

    def tick(self):
        frame=super().tick()
        for pair in self.pairs.values():pair.publish(self.clock(),self.timing[-1]['request_monotonic_ns'])
        return frame

    def create_pair(self,folder,configs,clock):
        return PairCapture(folder,configs,clock)

    def prepare(self):
        cfg=dict(map='Town02',dt=.05,blueprint='vehicle.lincoln.mkz_2020',route=[self.setup['ego']])
        env=super().prepare(cfg,capture=False)
        # Bound the legacy GNSS/IMU callback queue for this short collection only.
        self.tap.queue=queue.Queue(maxsize=512)
        c=self._carla;p=self.setup['lead']
        bp=self._world.get_blueprint_library().find('vehicle.lincoln.mkz_2020');bp.set_attribute('role_name','urban_static_owned_lead')
        self.lead=self._world.spawn_actor(bp,c.Transform(c.Location(x=p['x_m'],y=-p['y_m'],z=p['z_m']+.5),c.Rotation(yaw=-math.degrees(p['yaw_rad']))))
        self.lead.apply_control(c.VehicleControl(brake=1))
        corners=[(p.x,p.y,p.z) for p in self._vehicle.bounding_box.get_local_vertices()]
        specs=front_specs(corners);records={}
        for direction,policy in self.plan['sensors'].items():
            actors=[];configs=[];self.pair_actors[direction]=actors
            for kind in ('rgb','radar'):
                xyz,old=specs[kind];attrs=dict(old)
                if direction=='left' and kind=='radar':attrs.update(horizontal_fov=str(policy['radar_fov']),points_per_second=str(policy['pps']))
                name='sensor.camera.rgb' if kind=='rgb' else 'sensor.other.radar'
                bp=self._world.get_blueprint_library().find(name)
                for k,v in attrs.items():
                    if not bp.has_attribute(k):raise RuntimeError('UNSUPPORTED_ATTRIBUTE '+k)
                    bp.set_attribute(k,v)
                mount=SensorMount(tuple(xyz),(0.,policy['yaw_deg'],0.))
                actor=self._world.spawn_actor(bp,c.Transform(c.Location(x=xyz[0],y=xyz[1],z=xyz[2]),c.Rotation(yaw=policy['yaw_deg'])),attach_to=self._vehicle)
                self._sensors.append(actor);actors.append(actor)
                for k,v in attrs.items():
                    if abs(float(actor.attributes[k])-float(v))>1e-6:raise RuntimeError('ATTRIBUTE_READBACK '+k)
                configs.append(FrontSensorConfig(f'{self.output.name}-{direction}-{kind}-{actor.id}',str(actor.id),name,str(self._vehicle.id),mount,0.,
                    RgbSpec(1280,720,90.) if kind=='rgb' else RadarSpec(policy['radar_fov'],10.,60.,policy['pps'])))
            pair=self.create_pair(self.output/direction,configs,self.clock());self.pairs[direction]=pair
            for kind,actor in zip(('rgb','radar'),actors):actor.listen(lambda data,k=kind,pair=pair:pair.callback(k,data))
            records[direction]=[asdict(v) for v in configs]
        write_json(self.output/'sensor-configs.json',records)
        write_json(self.output/'actors.json',dict(ego=self._vehicle.id,lead=self.lead.id,sensors=[s.id for s in self._sensors],ego_bbox=asdict_box(self._vehicle.bounding_box),lead_bbox=asdict_box(self.lead.bounding_box)))
        return env

    def sample(self,index):
        clock,g,i,raw=self.advance_sensors();estimate=self.provider.update(g,i,clock)
        self.emergency_brake();self.lead.apply_control(self._carla.VehicleControl(brake=1))
        if self.events():raise RuntimeError('COLLISION')
        if raw['collector_violation']:raise RuntimeError('GNSS_IMU_COLLECTOR_VIOLATION')
        # Independent evaluation only, never used to repair sensor estimates.
        def actor_record(actor):
            snap=self._snapshot.find(actor.id);t=snap.get_transform();v=snap.get_velocity()
            return dict(id=actor.id,position=[t.location.x,-t.location.y,t.location.z],yaw_rad=-math.radians(t.rotation.yaw),speed=math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z),
                vertices=[[v.x,-v.y,v.z] for v in actor.bounding_box.get_world_vertices(t)])
        return dict(index=index,phase='STARTUP' if index<30 else 'OBSERVATION',frame=clock.frame,time=clock.timestamp_s,
                    sensor_estimate=asdict(estimate),evaluation_only=dict(ego=actor_record(self._vehicle),lead=actor_record(self.lead)),tick=self.timing[-1])

    def static_bindings(self):
        result=[]
        for wanted in ('467','461'):
            matches=[]
            for actor in self._world.get_actors().filter('traffic.traffic_light*'):
                if str(actor.get_opendrive_id())!=wanted:continue
                t=actor.get_transform()
                matches.append(dict(actor_id=actor.id,group_ids=[a.id for a in actor.get_group_traffic_lights()],
                    stop_waypoints=[dict(road=w.road_id,lane=w.lane_id,s=w.s,xyz=[w.transform.location.x,-w.transform.location.y,w.transform.location.z]) for w in actor.get_stop_waypoints()],
                    lamp_boxes=[[[v.x,-v.y,v.z] for v in box.get_world_vertices(self._carla.Transform())] for box in actor.get_light_boxes()]))
            result.append(dict(xodr_id=wanted,status='BOUND' if len(matches)==1 else 'AMBIGUOUS',matches=matches))
        return result

    def close(self):
        reports={};errors=[];lead_id=None
        for name,pair in self.pairs.items():
            try:reports[name]=pair.close(self.clock(),self.pair_actors[name])
            except Exception as exc:errors.append(str(exc))
        if self.lead is not None:
            lead_id=self.lead.id
            try:
                self.lead.apply_control(self._carla.VehicleControl(brake=1));lead_destroy=self.lead.destroy()
                if not lead_destroy:errors.append('LEAD_DESTROY_FALSE')
            except Exception as exc:errors.append(str(exc))
        base=super().close()
        remaining=[a.id for a in self._world.get_actors() if a.type_id.startswith(('vehicle.','sensor.','walker.'))]
        base.update(pairs=reports,lead_id=lead_id,post_owned_or_unexpected=remaining,extra_errors=errors)
        base['ok']=base['ok'] and not errors and not remaining and all(v['ok'] for v in reports.values())
        return base


def asdict_box(box):
    return dict(location=[box.location.x,box.location.y,box.location.z],extent=[box.extent.x,box.extent.y,box.extent.z])

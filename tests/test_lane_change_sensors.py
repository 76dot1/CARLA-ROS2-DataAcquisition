"""Real callback protocol with synthetic values; never actual sensor success."""
from dataclasses import replace
import json
import math
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import test_lane_change as previous
ROOT = previous.ROOT
from autonomy.lane_change import assess_safety, ObservationState as State, Phase
from autonomy.lane_change_sensors import (sensor_configs, in_frustum, body_occluded,
    LaneRiskProducer, IDENTITY_MOUNT)
from autonomy.adapters.lane_change_sensor_adapter import LaneChangeSensorAdapter, RadarCollector
from autonomy.adapters.m2_control_adapter import M2ControlAdapter
from autonomy.m3_radar_camera import radar_to_camera
from autonomy.m3_raw import FrontRadarPacket, RadarDetection
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Source, Stamp


class Measurement:
    def __init__(self, frame, detections, timestamp=None):
        self.frame = frame; self.timestamp = frame*.05 if timestamp is None else timestamp
        self.points = [NS(depth=p.depth_m, azimuth=p.azimuth_rad, altitude=p.altitude_rad,
                          velocity=p.velocity_mps) for p in detections]
    def __len__(self): return len(self.points)
    def __iter__(self): return iter(self.points)
    @property
    def transform(self): raise AssertionError('SensorData.transform is forbidden')
    @property
    def actor_id(self): raise AssertionError('Target actor identity is forbidden')


class LaneSensorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        previous.LaneChangeTest.setUpClass()
        cls.plan = previous.LaneChangeTest.plan
        cls.policy = json.loads((ROOT/'config/m3_lane_change_sensors.json').read_text())
        cls.configs = sensor_configs(cls.policy, {'right_forward':'101','right_rear':'102'}, 'ego-owned')

    def world(self, frame=1):
        old = previous.LaneChangeTest().world(60., frame, speed=0.)
        stamp = Stamp(Source.DERIVED, frame*.05, frame, True)
        return replace(old, stamp=stamp, ego=replace(old.ego, stamp=stamp),
                       signal=replace(old.signal, stamp=stamp), route=replace(old.route, stamp=stamp))

    def detection(self, name, xyz, radial=123.):
        x, y, z = radar_to_camera(xyz, IDENTITY_MOUNT, self.configs[name].mounting)
        return RadarDetection(math.sqrt(x*x+y*y+z*z), math.atan2(y,x),
                              math.atan2(z,math.hypot(x,y)), radial)

    def packets(self, frame=1, hits=None):
        hits = hits or {}
        return {cfg.sensor_id: FrontRadarPacket(cfg.sensor_id, cfg.reference,
                Stamp(Source.SENSOR, frame*.05, frame, True), 1., tuple(hits.get(name, ())))
                for name, cfg in self.configs.items()}

    def produce(self, packets=None, frame=1, ego=None):
        return LaneRiskProducer(self.plan, self.configs, self.policy).produce(
            self.packets(frame) if packets is None else packets,
            self.world(frame).ego if ego is None else ego, SimulationClock(frame*.05,frame))

    def test_right_direction_and_static_sector_geometry(self):
        self.assertEqual(sum(self.plan.pair['to_bounds'])/2-sum(self.plan.pair['from_bounds'])/2, -3.5)
        self.assertGreater(min(cfg.mounting.translation_m[1] for cfg in self.configs.values()),
                           max(-p[1] for p in self.plan.body_corners))
        for x in (-50.,-20.,-5.,-2.,0.,2.,5.,20.,50.):
            for y in (1.75,3.5,5.25):
                self.assertTrue(any(in_frustum((x,y,.8),cfg) and not body_occluded((x,y,.8),cfg,self.plan)
                                    for cfg in self.configs.values()))
        # Once ego occupies target lane, opposite-side near space is body-occluded.
        self.assertTrue(all(body_occluded((0.,-1.,.8),cfg,self.plan) for cfg in self.configs.values()))

    def test_raw_source_identity_pose_and_risk_in_all_regions(self):
        for x, name, region in ((20.,'right_forward','FRONT'),(0.,'right_forward','SIDE'),(-20.,'right_rear','REAR')):
            with self.subTest(region=region):
                packets = self.packets(hits={name:[self.detection(name,(x,3.5,.8))]})
                report = self.produce(packets)
                entry = next(r for r in report.regions if r.region==region)
                self.assertEqual(entry.status,'RISK')
                hit=entry.returns[0]
                self.assertEqual(hit.stamp,packets[self.configs[name].sensor_id].stamp)
                self.assertEqual(hit.sensor_id,self.configs[name].sensor_id)
                self.assertAlmostEqual(hit.relative_road_s_m,x,places=6)
                self.assertAlmostEqual(hit.road_t_m,-1.75,places=6)
                self.assertIsNone(hit.longitudinal_relative_speed_mps)
                self.assertIsNone(hit.ttc_s)
                self.assertEqual(assess_safety(report.gate,self.plan,.05,1),'HAZARD')
                packet=next(p for p in report.packets if p.sensor_id==hit.sensor_id)
                self.assertEqual(packet.age_s,0.)
                self.assertIsNotNone(packet.sensor_position_project)
                self.assertEqual(packet.ego_stamp,self.world().ego.stamp)

    def test_no_return_missing_other_lane_and_boundary_never_clear(self):
        cases=[self.packets(), {}, self.packets(hits={'right_forward':[self.detection('right_forward',(20.,7.,.8))]}),
               self.packets(hits={'right_forward':[self.detection('right_forward',(20.,1.75,.8))]})]
        for packets in cases:
            report=self.produce(packets)
            self.assertTrue(all(r.status=='UNKNOWN' for r in report.regions))
            self.assertTrue(all(not r.coverage_complete and r.occlusion=='UNRESOLVED' for r in report.regions))
            self.assertEqual(assess_safety(report.gate,self.plan,.05,1),'UNKNOWN')
        other=self.produce(cases[2]);self.assertEqual(other.regions[0].returns[0].lane_relation,'OTHER_LANE_RETURN')
        boundary=self.produce(cases[3]);self.assertEqual(boundary.regions[0].returns[0].lane_relation,'BOUNDARY_AMBIGUOUS')

    def test_invalid_stale_frame_lag_and_mock_gt_rejection(self):
        for mode,expected in [('mock','INVALID'),('gt','INVALID'),('identity','INVALID'),('reference','INVALID'),
                              ('future','INVALID'),('ego_time','INVALID'),('ego_gt','INVALID'),('ego_mock','INVALID'),
                              ('stale','STALE'),('lag','UNKNOWN'),('fov','INVALID')]:
            with self.subTest(mode=mode):
                packets=self.packets(5);world=self.world(5);packet=packets['101']
                if mode in ('mock','gt'):packet=replace(packet,stamp=replace(packet.stamp,source=Source.MOCK if mode=='mock' else Source.GROUND_TRUTH))
                if mode=='identity':packet=replace(packet,sensor_id='evil')
                if mode=='reference':packet=replace(packet,config_reference='wrong')
                if mode=='future':packet=replace(packet,stamp=replace(packet.stamp,timestamp_s=.3,frame=6))
                if mode=='ego_time':world=replace(world,ego=replace(world.ego,stamp=replace(world.ego.stamp,timestamp_s=.24)))
                if mode in ('ego_gt','ego_mock'):world=replace(world,ego=replace(world.ego,stamp=replace(world.ego.stamp,source=Source.GROUND_TRUTH if mode=='ego_gt' else Source.MOCK)))
                if mode=='stale':packet=replace(packet,stamp=replace(packet.stamp,timestamp_s=.05,frame=1))
                if mode=='lag':packet=replace(packet,stamp=replace(packet.stamp,timestamp_s=.2,frame=4))
                if mode=='fov':packet=replace(packet,detections=(RadarDetection(5.,1.2,0.,0.),))
                packets['101']=packet
                report=self.produce(packets,5,world.ego)
                self.assertEqual(report.packets[0].status,expected)
                self.assertNotEqual(assess_safety(report.gate,self.plan,.25,5),'CLEAR')

    def test_fast_rear_point_diagnostic_not_vehicle_speed_or_ttc(self):
        producer=LaneRiskProducer(self.plan,self.configs,self.policy)
        for f,x in ((1,-20.),(2,-19.5),(3,-19.)):
            packet=self.packets(f,{'right_rear':[self.detection('right_rear',(x,3.5,.8),radial=-999.)]})
            report=producer.produce(packet,self.world(f).ego,SimulationClock(f*.05,f))
        hit=report.regions[2].returns[0]
        self.assertEqual(report.regions[2].status,'RISK')
        self.assertAlmostEqual(hit.point_track_rate_mps,10.)
        self.assertAlmostEqual(hit.point_closing_time_proxy_s,(19.-2.452479839324951)/10.)
        self.assertEqual(hit.radial_velocity_mps,-999.)
        self.assertIsNone(hit.longitudinal_relative_speed_mps);self.assertIsNone(hit.ttc_s)
        # Missing frame destroys the diagnostic association; radial still cannot fill it.
        report=producer.produce(self.packets(5,{'right_rear':[self.detection('right_rear',(-18.,3.5,.8))]}),self.world(5).ego,SimulationClock(.25,5))
        self.assertIsNone(report.regions[2].returns[0].point_track_rate_mps)

    def test_receding_multiple_returns_no_ttc_and_actual_clear_forbidden(self):
        producer=LaneRiskProducer(self.plan,self.configs,self.policy)
        for f,x in ((1,-20.),(2,-20.5),(3,-21.)):
            report=producer.produce(self.packets(f,{'right_rear':[self.detection('right_rear',(x,3.5,.8))]}),self.world(f).ego,SimulationClock(f*.05,f))
        self.assertAlmostEqual(report.regions[2].returns[0].point_track_rate_mps,-10.)
        self.assertIsNone(report.regions[2].returns[0].point_closing_time_proxy_s)
        forced=replace(report.gate,sectors=tuple(replace(s,state=State.CLEAR,coverage_complete=True,assessed_horizon_s=999.) for s in report.gate.sectors))
        self.assertEqual(assess_safety(forced,self.plan,3*.05,3),'NOT_READY')
        hits=[self.detection('right_rear',(x,3.5,.8)) for x in (-15.,-20.)]
        report=producer.produce(self.packets(4,{'right_rear':hits}),self.world(4).ego,SimulationClock(.2,4))
        self.assertTrue(all(r.point_track_rate_mps is None and r.ttc_s is None for r in report.regions[2].returns))

    def test_callback_adapter_judgment_controller_no_rpc(self):
        with tempfile.TemporaryDirectory() as temp:
            adapter=LaneChangeSensorAdapter(Path(temp)/'session',self.plan,self.policy)
            callbacks=adapter.bind_observation_sensors({'right_forward':'101','right_rear':'102'},'ego-owned')
            for name, callback in callbacks.items():
                detections=[self.detection(name,(-20.,3.5,.8))] if name=='right_rear' else []
                self.assertEqual(callback(Measurement(1,detections)),'ACCEPTED')
            report,out=adapter.observe_and_decide(self.world(),SimulationClock(.05,1))
            self.assertEqual(out.safety,'HAZARD');self.assertEqual(out.phase,Phase.SAFETY_CHECK)
            self.assertEqual(out.command.throttle,0.);self.assertEqual(out.command.brake,1.)
            self.assertEqual(out.command.stamp.frame,1)
            self.assertEqual(adapter.coordinator.controller.integral_policy,'baseline')
            self.assertFalse(adapter.coordinator.offline_synthetic)
            # Missing next frame blocks; it cannot reuse/retimestamp old risk as CLEAR.
            report,out=adapter.observe_and_decide(self.world(2),SimulationClock(.1,2))
            self.assertEqual(out.safety,'UNKNOWN');self.assertEqual(out.command.brake,1.)

    def test_collector_duplicate_overflow_future_and_seal(self):
        collector=RadarCollector(self.configs,512);cfg=self.configs['right_forward']
        def send(f):return collector.receive('radar',Measurement(f,[]),sensor_id=cfg.sensor_id,config_reference=cfg.reference)
        self.assertEqual(send(1),'ACCEPTED');self.assertEqual(send(1),'INVALID')
        self.assertEqual(collector.errors['101'],'DUPLICATE_OR_REGRESSED_FRAME')
        collector=RadarCollector(self.configs,512)
        for f in range(1,17):self.assertEqual(send(f),'ACCEPTED')
        self.assertEqual(send(17),'INVALID');self.assertLessEqual(len(collector.pending),16)
        collector=RadarCollector(self.configs,512);send(2);collector.take(SimulationClock(.05,1))
        self.assertEqual(collector.errors['101'],'FUTURE_CALLBACK')
        collector.seal();self.assertEqual(send(3),'SEALED')

    def test_prepare_sensor_bindings_attribute_readback_and_owned_cleanup_stub(self):
        with tempfile.TemporaryDirectory() as temp:
            adapter=LaneChangeSensorAdapter(Path(temp)/'session',self.plan,self.policy)
            class Blueprint:
                def __init__(self):self.attrs={}
                def has_attribute(self,key):return True
                def set_attribute(self,key,value):self.attrs[key]=value
            actors=[]
            def spawn(bp,transform,attach_to):
                actor=NS(id=101+len(actors),attributes=dict(bp.attrs),listen=lambda cb:callbacks.append(cb))
                actors.append(actor);return actor
            callbacks=[]
            adapter._world=NS(get_blueprint_library=lambda:NS(find=lambda name:Blueprint()),spawn_actor=spawn)
            adapter._vehicle=NS(id='ego-owned',bounding_box=NS(get_local_vertices=lambda:[NS(x=x,y=-y,z=z) for x,y,z in self.plan.body_corners]))
            factory=lambda **kw:NS(**kw)
            adapter._carla=NS(Location=factory,Rotation=factory,Transform=lambda *args:args)
            adapter.emergency_brake=lambda:None
            point=self.plan.pose(60.,source_lane=True)[0]
            config=dict(mode='LANE_SENSOR_COLLECTION_ONLY',map='Town06',dt=.05,blueprint='vehicle.lincoln.mkz_2020',
                        route=[dict(x_m=point.x_m,y_m=point.y_m)])
            with patch.object(M2ControlAdapter,'prepare',return_value={}) as parent:
                env=adapter.prepare(config)
            self.assertEqual(len(callbacks),2);self.assertEqual(env['sensor_ids'],[101,102])
            self.assertEqual(len(adapter._sensors),2);parent.assert_called_once()
            self.assertTrue((adapter.output/'lane-sensor-config.json').exists())
            with patch.object(M2ControlAdapter,'close',return_value={'ok':True}) as parent_close:
                result=adapter.close()
            parent_close.assert_called_once();self.assertTrue(result['ok'])
            self.assertEqual(callbacks[0](Measurement(1,[])),'SEALED')

    def test_body_occlusion_and_in_motion_risk_keep_braking_path(self):
        world=self.world()
        point,yaw,_=self.plan.pose(120.)
        ego=replace(world.ego,position=point,yaw_rad=yaw)
        packet=self.packets(hits={'right_forward':[self.detection('right_forward',(10.,-1.,.8))]})
        report=self.produce(packet,ego=ego)
        self.assertEqual(report.regions[0].returns[0].lane_relation,'SELF_BODY_OCCLUDED')
        self.assertEqual(report.regions[0].status,'UNKNOWN')
        with tempfile.TemporaryDirectory() as temp:
            adapter=LaneChangeSensorAdapter(Path(temp)/'session',self.plan,self.policy)
            callbacks=adapter.bind_observation_sensors({'right_forward':'101','right_rear':'102'},'ego-owned')
            point,yaw,_=self.plan.pose(85.)
            world=replace(world,ego=replace(world.ego,position=point,yaw_rad=yaw))
            adapter.coordinator.phase=Phase.EXECUTE  # Explicit already-moving test fixture only.
            # SIDE point near the target center at this intermediate nominal pose.
            _,ego_t=self.plan.coordinates(point)
            target_y=ego_t+1.75
            callbacks['right_forward'](Measurement(1,[self.detection('right_forward',(0.,target_y,.8))]))
            callbacks['right_rear'](Measurement(1,[]))
            report,out=adapter.observe_and_decide(world,SimulationClock(.05,1))
            self.assertEqual(out.phase,Phase.HAZARD_STOP)
            self.assertEqual(out.command.brake,1.);self.assertEqual(out.command.throttle,0.)
            self.assertNotEqual(out.command.steer,0.)

    def test_direct_mock_packet_rejected_by_callback_and_collector_failure_logged(self):
        collector=RadarCollector(self.configs,512);cfg=self.configs['right_forward']
        packet=replace(self.packets()['101'],stamp=Stamp(Source.MOCK,.05,1,True))
        status=collector.receive('radar',packet,sensor_id=cfg.sensor_id,config_reference=cfg.reference)
        self.assertEqual(status,'INVALID')
        self.assertEqual(collector.errors['101'],'MALFORMED_MEASUREMENT')
        collector=RadarCollector(self.configs,512)
        for _ in range(2):collector.receive('radar',Measurement(1,[]),sensor_id=cfg.sensor_id,config_reference=cfg.reference)
        event=collector.seal()['diagnostics'][0]
        self.assertEqual(event['original_frame'],1)
        self.assertEqual(event['original_timestamp_s'],.05)
        class Truncated(Measurement):
            def __len__(self):return 3
        collector=RadarCollector(self.configs,512)
        self.assertEqual(collector.receive('radar',Truncated(2,[]),sensor_id=cfg.sensor_id,config_reference=cfg.reference),'INVALID')
        self.assertEqual(collector.errors['101'],'RADAR_LENGTH_MISMATCH')

    def test_sample_collection_gnss_imu_callback_to_command_and_record(self):
        from test_m2_localization import measurements
        from autonomy.localization import SensorEgoProvider, TimingPolicy
        from autonomy.sensor_coordinates import MapGeoReference, PlanarMount, PROFILE
        with tempfile.TemporaryDirectory() as temp:
            adapter=LaneChangeSensorAdapter(Path(temp)/'session',self.plan,self.policy)
            callbacks=adapter.bind_observation_sensors({'right_forward':'101','right_rear':'102'},'ego-owned')
            adapter.provider=SensorEgoProvider(MapGeoReference(0,0,'synthetic',PROFILE),PlanarMount(),TimingPolicy(.1,.1))
            adapter.emergency_brake=lambda:None;adapter.events=lambda:[]
            point,yaw,_=self.plan.pose(60.,source_lane=True)
            for f in (1,2):
                for name,callback in callbacks.items():
                    hits=[self.detection(name,(20.,3.5,.8))] if name=='right_forward' else []
                    callback(Measurement(f,hits))
                gnss,imu=measurements(f,f*.05,point,yaw)
                with patch.object(adapter,'advance_sensors',return_value=(SimulationClock(f*.05,f),gnss,imu,{'collector_violation':False})), \
                     patch.object(M2ControlAdapter,'apply_control') as apply:
                    row=adapter.sample_collection()
                if f==1:
                    self.assertEqual(row['phase'],'INITIALIZING_OR_INVALID_EGO');apply.assert_not_called()
                else:
                    self.assertEqual(row['report']['regions'][0]['status'],'RISK')
                    self.assertEqual(row['report']['packets'][0]['stamp']['frame'],2)
                    self.assertEqual(row['decision']['safety'],'HAZARD')
                    self.assertEqual(row['decision']['command']['brake'],1.)
                    apply.assert_called_once()


if __name__=='__main__': unittest.main()

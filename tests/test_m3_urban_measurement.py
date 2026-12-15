import copy
from dataclasses import replace
import json
import math
from pathlib import Path
import tempfile
import unittest

from autonomy.m3_urban_profile import UrbanProfile
from autonomy.m3_urban_measurement import Hit,measure,unique_projection,follow_connection
from autonomy.route import Route
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Point,EgoState,Stamp,Source

ROOT=Path(__file__).resolve().parents[1]


def pose(x,y=0.,yaw=0.,frame=20):
    return EgoState(Point(x,y),2.,yaw,Stamp(Source.SENSOR,frame*.05,frame,True))


class CurvedTests(unittest.TestCase):
    def setUp(self):
        self.profile=UrbanProfile.load(ROOT/'config/m3_urban_sensor_candidate.json')
        self.route=Route([Point(0,0),Point(100,0)])
        self.ego=pose(10);self.previous=pose(9.9,frame=19)
        self.hits=(Hit((30-10-self.profile.radar_mount.translation_m[0],0.,0.),-1.,True),)*6

    def call(self,**kw):
        args=dict(route=self.route,profile=self.profile,ego=self.ego,previous_ego=self.previous,
            camera_stamp=self.ego.stamp,radar_stamp=self.ego.stamp,hits=self.hits,clock=SimulationClock(1.,20))
        args.update(kw);return measure(**args)

    def test_straight_analytic_surface_and_relative(self):
        r=self.call();self.assertTrue(r['distance_valid']);self.assertTrue(r['velocity_valid'])
        self.assertAlmostEqual(r['surface_clearance_m'],30-10-2.439901828765869)
        self.assertAlmostEqual(r['relative_path_speed_mps'],-1.)
        self.assertAlmostEqual(r['relative_ego_axis_speed_mps'],-1.)
        self.assertFalse(r['gap_valid']);self.assertIsNone(r['gap_m'])
        self.assertEqual(follow_connection(r)['action'],'SAFE_HOLD')

    def test_side_surface_bias_not_claimed_rear(self):
        shifted=tuple(replace(h,local_xyz=(h.local_xyz[0]+2.,0.,0.)) for h in self.hits)
        r=self.call(hits=shifted)
        self.assertAlmostEqual(r['surface_clearance_m']-self.call()['surface_clearance_m'],2.)
        self.assertFalse(r['gap_valid']);self.assertLess(r['bumper_gap_interval_m'][0],self.call()['surface_clearance_m'])

    def test_turn_doppler_independent_vector_examples(self):
        # Lead on vertical exit. Actor velocity=(0,u); ego=(2,0).
        # LOS=(20-12.5399, 8) normalized. No estimator inverse used to form input.
        route=Route([Point(0,0),Point(20,0),Point(20,40)])
        x=20-10-self.profile.radar_mount.translation_m[0];y=8.;norm=math.hypot(x,y)
        for u in (0.,1.,2.,3.):
            with self.subTest(target_path_speed=u):
                raw=(-2*x+u*y)/norm
                r=self.call(route=route,hits=(Hit((x,-y,0.),raw,True),)*6)
                self.assertTrue(r['velocity_valid'],r)
                self.assertAlmostEqual(r['relative_path_speed_mps'],u-2.)
                self.assertAlmostEqual(r['relative_ego_axis_speed_mps'],-2.)
        # Same path speeds do not mean equal velocity along the ego axis.

    def test_sensor_mount_rotation_is_compensated(self):
        route=Route([Point(10,-20),Point(10,40)])
        ego=pose(10,0,math.pi/2);old=pose(10,0,math.pi/2-.05,19)
        mount=self.profile.radar_mount.translation_m[0]
        sensor_v_y=mount*(1-math.cos(.05))/.05
        r=self.call(route=route,ego=ego,previous_ego=old,hits=(Hit((20-mount,0.,0.),-sensor_v_y,True),)*6)
        self.assertTrue(r['velocity_valid'],r);self.assertAlmostEqual(r['relative_path_speed_mps'],0.,places=8)
        self.assertLess(r['sensor_velocity_world_mps'][0],-2.5)

    def test_unobservable_direction_keeps_distance(self):
        route=Route([Point(0,0),Point(20,0),Point(20,40)])
        # Near junction tangent transition: admissible center includes orthogonal tangent.
        x=20-10-self.profile.radar_mount.translation_m[0]
        r=self.call(route=route,hits=(Hit((x,-.1,0.),0.,True),)*6)
        self.assertTrue(r['distance_valid']);self.assertFalse(r['velocity_valid'])
        self.assertIn('UNOBSERVABLE',r['velocity_reason']);self.assertIsNone(r['relative_path_speed_mps'])

    def test_support_missing_stale_misaligned_ambiguous(self):
        for kwargs in [dict(hits=self.hits[:5]),dict(hits=()),dict(single_candidate=False),
                       dict(clock=SimulationClock(1.3,26)),dict(radar_stamp=replace(self.ego.stamp,frame=19))]:
            with self.subTest(kwargs=kwargs):
                r=self.call(**kwargs);self.assertFalse(r['distance_valid']);self.assertFalse(r['follow_ready'])
        r=self.call(previous_ego=None);self.assertTrue(r['distance_valid']);self.assertFalse(r['velocity_valid'])
        r=self.call(hits=tuple(replace(h,velocity_eligible=False) for h in self.hits))
        self.assertTrue(r['distance_valid']);self.assertEqual(r['velocity_reason'],'VELOCITY_SUPPORT_INELIGIBLE')

    def test_frame_local_candidate_changes_do_not_reuse_old_measurement(self):
        a=self.call();new=pose(10,frame=21);old=pose(9.9,frame=20)
        b=self.call(ego=new,previous_ego=old,camera_stamp=new.stamp,radar_stamp=new.stamp,
                    clock=SimulationClock(1.05,21),hits=tuple(replace(h,radial_mps=1.) for h in self.hits))
        self.assertEqual(a['source_camera_frame'],20);self.assertEqual(b['source_camera_frame'],21)
        self.assertAlmostEqual(b['relative_path_speed_mps'],1.)
        self.assertNotIn('track_id',b)

    def test_projection_multiple_branch_endpoint_and_corridor_reject(self):
        crossing=Route([Point(-10,0),Point(10,0),Point(10,10),Point(0,10),Point(0,-10)])
        with self.assertRaisesRegex(ValueError,'AMBIGUOUS'):unique_projection(crossing,Point(0,0))
        with self.assertRaisesRegex(ValueError,'ENDPOINT'):unique_projection(self.route,Point(101,0))
        with self.assertRaisesRegex(ValueError,'CORRIDOR'):unique_projection(self.route,Point(20,3))

    def test_mixed_support_and_invalid_geometry(self):
        r=self.call(hits=self.hits[:3]+tuple(replace(h,local_xyz=(h.local_xyz[0]+10,0,0)) for h in self.hits[:3]))
        self.assertEqual(r['distance_reason'],'MIXED_SUPPORT_EXTENT')
        for point in ((float('nan'),0,0),(-1.,0,0),(1.,20.,0)):
            self.assertFalse(self.call(hits=(Hit(point,0,True),)*6)['distance_valid'])

    def test_actual_route_entry_middle_exit_projection(self):
        data=json.loads((ROOT/'config/m3_urban_town02_candidate.json').read_text())
        route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in data['route']])
        for s in (60.,70.,79.,90.):
            projected,_=unique_projection(route,route.at(s));self.assertAlmostEqual(projected,s,places=5)

    def test_selected_curve_synthetic_measurement_has_honest_validity(self):
        data=json.loads((ROOT/'config/m3_urban_town02_candidate.json').read_text())
        route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in data['route']])
        prior=self.profile.data['body_prior'];u=2.84720710649
        def yaw(s):
            a,b=route.at(s-.02),route.at(s+.02)
            return math.atan2(b.y_m-a.y_m,b.x_m-a.x_m)
        for s in (60.,70.,79.,90.):
            with self.subTest(ego_route_s=s):
                q,old=route.at(s),route.at(s-u*.05)
                ego=replace(self.ego,position=q,yaw_rad=yaw(s));previous=replace(self.previous,position=old,yaw_rad=yaw(s-u*.05))
                lead_s=s+7.3+prior['front_m']+prior['rear_m'];lead=route.at(lead_s);ly=yaw(lead_s)
                mount=self.profile.radar_mount.translation_m
                def sensor(p):return (p.position.x_m+math.cos(p.yaw_rad)*mount[0],p.position.y_m+math.sin(p.yaw_rad)*mount[0],mount[2])
                sensor_now,sensor_old=sensor(ego),sensor(previous)
                sensor_v=tuple((a-b)/.05 for a,b in zip(sensor_now,sensor_old))
                hits=[]
                for lateral in (-.4,0.,.4):
                    for z in (.5,1.):
                        x=lead.x_m-prior['rear_m']*math.cos(ly)-lateral*math.sin(ly)
                        y=lead.y_m-prior['rear_m']*math.sin(ly)+lateral*math.cos(ly)
                        dx,dy,dz=x-sensor_now[0],y-sensor_now[1],z-sensor_now[2]
                        norm=math.sqrt(dx*dx+dy*dy+dz*dz)
                        raw=((u*math.cos(ly)-sensor_v[0])*dx+(u*math.sin(ly)-sensor_v[1])*dy-sensor_v[2]*dz)/norm
                        c,sn=math.cos(ego.yaw_rad),math.sin(ego.yaw_rad)
                        hits.append(Hit((c*dx+sn*dy,sn*dx-c*dy,dz),raw,True))
                r=self.call(route=route,ego=ego,previous_ego=previous,hits=tuple(hits))
                self.assertTrue(r['distance_valid'],r);self.assertFalse(r['gap_valid'])
                if r['velocity_valid']:
                    # Independent target velocity vector vs ego finite-step velocity.
                    ev=((q.x_m-old.x_m)/.05,(q.y_m-old.y_m)/.05)
                    expected=(u*math.cos(ly)-ev[0])*math.cos(ego.yaw_rad)+(u*math.sin(ly)-ev[1])*math.sin(ego.yaw_rad)
                    lo,hi=r['relative_ego_axis_speed_interval_mps']
                    self.assertLessEqual(lo-1e-6,expected);self.assertGreaterEqual(hi+1e-6,expected)
                else:
                    self.assertIn('UNOBSERVABLE',r['velocity_reason'])
                json.dumps(r,allow_nan=False)


class ProfileTests(unittest.TestCase):
    def setUp(self):self.profile=UrbanProfile.load(ROOT/'config/m3_urban_sensor_candidate.json')
    def test_intrinsics_projection_and_signal_roi_use_same_spec(self):
        p=self.profile;self.assertAlmostEqual(p.focal_px,112.8492676534)
        # Camera x10/y10 is +45deg: u=cx+fx, not u=1280 as with old90deg.
        from autonomy.m3_radar_camera import project_camera
        self.assertAlmostEqual(project_camera((10,10,0),p.camera)[0],640+p.focal_px)
        u=p.project_radar((10,0,0));self.assertAlmostEqual(u[0],640)
        ego=pose(0)
        roi=p.signal_roi([(11.5,9.5,1.8),(11.5,10.5,2.2)],ego,20,1.)
        self.assertIsNotNone(roi);self.assertLess(roi[2],800)

    def test_json_config_to_strict_blueprint_attributes(self):
        class Blueprint:
            def __init__(self,allowed):self.allowed=allowed;self.values={}
            def set_attribute(self,key,value):
                if key not in self.allowed:raise ValueError(key)
                self.values[key]=value
        p=UrbanProfile(json.loads(json.dumps(self.profile.data)))
        rgb=Blueprint({'image_size_x','image_size_y','fov','lens_k','lens_kcube','sensor_tick'})
        radar=Blueprint({'horizontal_fov','vertical_fov','range','points_per_second','sensor_tick'})
        p.configure_blueprints(rgb,radar)
        self.assertEqual(rgb.values['fov'],'160.0');self.assertEqual(radar.values['points_per_second'],'5000')
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'metadata.json';path.write_text(json.dumps(p.attributes()))
            self.assertEqual(json.loads(path.read_text()),p.attributes())

    def test_straight_defaults_unchanged_and_budget_reject(self):
        from autonomy.adapters.m3_front_adapter import front_specs
        corners=[(x,y,z) for x in (-2.452479839,2.439901829) for y in (-.918,.918) for z in (.0037,1.494)]
        original=front_specs(corners)
        self.assertEqual(original['rgb'][1]['fov'],'90')
        self.assertEqual(original['radar'][1]['horizontal_fov'],'30')
        self.assertEqual(original['radar'][1]['points_per_second'],'1500')
        d=copy.deepcopy(self.profile.data);d['radar']['points_per_second']=6000
        with self.assertRaises(ValueError):UrbanProfile(d)

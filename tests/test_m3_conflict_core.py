from dataclasses import replace
import unittest
from autonomy.crossing_yield import ConflictZone,CrossingObservation,CrossingTrack,YieldConfig
from autonomy.m3_conflict_core import ConflictCore,ConflictFeatures,route_conflict_entry
from autonomy.adapters.conflict_observations import ConflictObservationAdapter
from autonomy.m3_urban import constrained_target
from autonomy.controller import Controller
from autonomy.route import Route
from autonomy.types import *

ZONE=ConflictZone('crosswalk','project_world_xy_m',10.,12.,-2.,2.)
ROUTE=Route([Point(0,0),Point(30,0)])
CFG=YieldConfig(.1,4.,.15,2.,2.,.2)


def world(frame=100,speed=0.,x=0.):
    stamp=Stamp(Source.SENSOR,frame*.05,frame,True)
    return WorldState(EgoState(Point(x,0),speed,0.,stamp),
        LeadVehicleObservation(False,False,None,None,stamp),
        TrafficSignalObservation(False,Signal.UNKNOWN,None,stamp),
        RouteProgress(Point(20,0),x/30,False,stamp),stamp)


def obs(w,position=(11.,0.),velocity=(0.,0.),identity='sensor-track-1',clear=False):
    tracks=() if position is None else (CrossingTrack(identity,*position,.3,.3,*velocity,.1,w.stamp),)
    return CrossingObservation(ZONE.identity,ZONE.coordinates,('rgb-track','coverage'),w.stamp,
        tracks,True,False,'offline-explicit-free-space' if clear else None,4.)


def core(kind='pedestrian',zone=ZONE):
    return ConflictCore(ROUTE,features=ConflictFeatures(**{kind:True}),config=CFG,**{kind+'_zone':zone})


def step(c,w,o,kind='pedestrian',**kw):
    return c.step(w,curve_cap_mps=kw.pop('curve_cap_mps',5.),remaining_m=kw.pop('remaining_m',30.),**{kind:o},**kw)


class ConflictTests(unittest.TestCase):
    def test_disabled_exact_existing_controller_target_state(self):
        a=ConflictCore(ROUTE);b=Controller()
        for i in range(100,108):
            w=world(i,1.);expected=constrained_target(w,3.,20.)[0]
            t,c,d=a.step(w,curve_cap_mps=3.,remaining_m=20.)
            self.assertEqual(t,expected);self.assertEqual(c,b.step(w.ego,expected,.05))
            self.assertEqual(a.controller.integral,b.integral);self.assertEqual(d,{})
    def test_route_intersection_and_offroute(self):
        self.assertEqual(route_conflict_entry(ROUTE,ZONE,1.),9.)
        z=replace(ZONE,y_min=10.,y_max=12.);self.assertIsNone(route_conflict_entry(ROUTE,z,1.))
        t,c,d=step(core(zone=z),world(),None);self.assertGreater(t.speed_mps,0);self.assertEqual(d,{})
    def test_frame_coordinate_mismatch_rejected(self):
        with self.assertRaises(ValueError):core(zone=replace(ZONE,coordinates='carla_left_handed'))
    def test_crossing_future_entry_reduces_cap(self):
        c=core('crossing');w=world(x=3.,speed=4.)
        t,cmd,d=step(c,w,obs(w,(11.,5.),(0.,-1.)),kind='crossing')
        self.assertLess(t.speed_mps,4.);self.assertEqual(d['crossing'].state,'YIELD');self.assertGreater(cmd.brake,0)
    def test_occupied_holds_with_full_brake(self):
        c=core();w=world();t,cmd,d=step(c,w,obs(w))
        self.assertTrue(t.stop_required);self.assertEqual(cmd.brake,1.);self.assertEqual(cmd.throttle,0.)
        self.assertEqual(d['pedestrian'].state,'HOLD')
    def test_missing_not_clear_even_explicit_free_after_occupancy(self):
        c=core();w=world();step(c,w,obs(w))
        for f in range(101,109):
            w=world(f);t,cmd,d=step(c,w,obs(w,None,clear=True))
            self.assertEqual(d['pedestrian'].reason,'pedestrian_exit_not_observed');self.assertEqual(cmd.throttle,0)
    def test_exit_identity_and_free_space_both_required(self):
        c=core();w=world();step(c,w,obs(w))
        w=world(101);t,cmd,d=step(c,w,obs(w,(11.,6.),identity='different',clear=True))
        self.assertEqual(cmd.throttle,0)
        w=world(102);t,cmd,d=step(c,w,obs(w,(11.,6.),clear=False))
        self.assertEqual(d['pedestrian'].state,'UNKNOWN')
    def test_fresh_exit_hold_releases_into_existing_controller(self):
        c=core();w=world();step(c,w,obs(w))
        for f in range(101,106):
            w=world(f);t,cmd,d=step(c,w,obs(w,(11.,6.),(0.,1.),clear=True))
        self.assertEqual(d['pedestrian'].state,'RELEASE');self.assertGreater(cmd.throttle,0.)
        # Passing the stop boundary after release is allowed only with fresh clearance.
        w=world(106,x=7.);t,cmd,d=step(c,w,obs(w,None,clear=True));self.assertEqual(d['pedestrian'].state,'RELEASE')
    def test_occluded_no_release(self):
        c=core();w=world();o=replace(obs(w,None,clear=True),occluded=True)
        self.assertEqual(step(c,w,o)[2]['pedestrian'].state,'UNKNOWN')
    def test_source_gt_rejected(self):
        c=core();w=world();o=replace(obs(w),stamp=replace(w.stamp,source=Source.GROUND_TRUTH))
        self.assertEqual(step(c,w,o)[2]['pedestrian'].state,'FAULT')
    def test_duplicate_and_reverse_clock_latches(self):
        for frame in (100,99):
            c=core();w=world();step(c,w,obs(w,None,clear=True))
            w=world(frame);self.assertEqual(step(c,w,obs(w,None,clear=True))[2]['pedestrian'].state,'FAULT')
            w=world(102);self.assertEqual(step(c,w,obs(w,None,clear=True))[1].throttle,0)
    def test_stale_and_missing_fail_closed(self):
        for o in (None,obs(world(98))):
            t,cmd,d=step(core(),world(),o);self.assertEqual(cmd.throttle,0);self.assertEqual(d['pedestrian'].state,'FAULT')
    def test_radial_velocity_not_cartesian(self):
        w=world();o=obs(w);o=replace(o,tracks=(replace(o.tracks[0],velocity_kind='RADIAL'),))
        self.assertEqual(step(core(),w,o)[2]['pedestrian'].state,'UNKNOWN')
    def test_second_pedestrian_scope_fails(self):
        w=world();o=obs(w);o=replace(o,tracks=o.tracks+(replace(o.tracks[0],sensor_track_id='second'),))
        self.assertEqual(step(core(),w,o)[2]['pedestrian'].state,'FAULT')
    def test_existing_lead_signal_curve_endpoint_never_relaxed(self):
        for cause in ('lead','signal','curvature','endpoint'):
            c=core();w=world();step(c,w,obs(w))
            for f in range(101,107):
                w=world(f)
                if cause=='lead':w=replace(w,lead=LeadVehicleObservation(True,True,3.,0.,w.stamp))
                if cause=='signal':w=replace(w,signal=TrafficSignalObservation(True,Signal.RED,2.,w.stamp))
                t,cmd,d=step(c,w,obs(w,(11.,6.),clear=True),curve_cap_mps=0 if cause=='curvature' else 5.,remaining_m=.1 if cause=='endpoint' else 30.)
            self.assertEqual(t.speed_mps,0);self.assertEqual(cmd.throttle,0)
    def test_independent_crossing_pedestrian_state_and_reasons(self):
        c=ConflictCore(ROUTE,features=ConflictFeatures(True,True),crossing_zone=ZONE,pedestrian_zone=ZONE,config=CFG)
        w=world();t,cmd,d=c.step(w,curve_cap_mps=5.,remaining_m=30.,crossing=obs(w),pedestrian=obs(w,None,clear=True))
        self.assertIn('crossing_yield',t.reasons);self.assertNotEqual(id(c.constraints['crossing']),id(c.constraints['pedestrian']))
        self.assertEqual(c.constraints['crossing'].awaiting_exit,{'sensor-track-1'});self.assertFalse(c.constraints['pedestrian'].awaiting_exit)
    def test_actual_producer_boundary_stays_not_ready(self):
        a=ConflictObservationAdapter();self.assertEqual(a.status,'NOT_READY');self.assertIsNone(a.collect()['pedestrian'])
        with self.assertRaises(RuntimeError):a.require_actual_ready()

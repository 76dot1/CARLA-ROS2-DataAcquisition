"""Synthetic contract/state tests only. No simulator, inference or ROS."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(Path(__file__).resolve().parent)]
from autonomy.types import Behavior,EgoState,MotionTarget,Point,Source,Stamp
from autonomy.controller import Controller
from crossing_yield import ConflictZone,CrossingTrack,CrossingObservation,CrossingYield,YieldConfig,occupancy_interval

ZONE=ConflictZone('junction-A','route-fixed-m',-2,2,-2,2)
CONFIG=YieldConfig(.1,4.,1.,2.,2.,.2)  # Synthetic parameters, not actual approval.
def inputs(i=0,speed=0.,tracks=(),clear=False):
    t=1.+i*.05;f=100+i;s=Stamp(Source.SENSOR,t,f,True)
    ego=EgoState(Point(0,-10),speed,0.,s)
    base=MotionTarget(Point(0,20),5.,False,Behavior.CRUISE,('cruise_limit',),replace(s,source=Source.DERIVED))
    obs=CrossingObservation(ZONE.identity,ZONE.coordinates,('side_rgb','side_radar'),s,
        tuple(replace(x,stamp=s) for x in tracks),clear,False,'synthetic_covered_free_space' if clear else None,4. if clear else 0.)
    return base,ego,obs
def track(**changes):
    return replace(CrossingTrack('sensor-local-1',-10.,0.,1.,.5,3.,0.,.2,Stamp(Source.SENSOR,1.,100,True)),**changes)
def go(g,i=0,gap=3.,**kw):
    base,ego,obs=inputs(i,**kw)
    return g.evaluate(base,ego,obs,gap,ego.stamp.timestamp_s,ego.stamp.frame)
class CrossingTests(unittest.TestCase):
    def gate(self):return CrossingYield(ZONE,CONFIG,offline_enabled=True)
    def test_default_disabled_preserves_original(self):
        base,ego,o=inputs();r=CrossingYield(ZONE,CONFIG).evaluate(base,ego,o,3,1,100)
        self.assertEqual(r.state,'DISABLED');self.assertIs(r.target,base)
    def test_crossing_approach_caps_speed(self):
        r=go(self.gate(),tracks=(track(),));self.assertEqual(r.state,'YIELD');self.assertEqual(r.target.speed_mps,2.)
        self.assertEqual(r.risk_track_ids,('sensor-local-1',));self.assertAlmostEqual(r.occupancy_intervals_s[0][0],6.8/3)
    def test_risk_at_stop_boundary_holds(self):
        r=go(self.gate(),gap=2.,tracks=(track(),));self.assertEqual(r.state,'HOLD');self.assertTrue(r.target.stop_required)
    def test_stationary_inside_occupies_horizon(self):
        t=track(x_m=0.,vx_mps=0.);self.assertEqual(occupancy_interval(t,ZONE,4.),(0.,4.))
    def test_parallel_other_lane_not_predicted_conflict(self):
        self.assertIsNone(occupancy_interval(track(y_m=10.),ZONE,4.))
    def test_moving_away_no_intersection(self):
        self.assertIsNone(occupancy_interval(track(vx_mps=-3.),ZONE,4.))
    def test_uncertainty_expands_risk(self):
        self.assertIsNone(occupancy_interval(track(y_m=3.),ZONE,4.))
        self.assertIsNotNone(occupancy_interval(track(y_m=3.,uncertainty_m=1.),ZONE,4.))
    def test_empty_is_unknown_not_clear(self):
        r=go(self.gate());self.assertEqual(r.state,'UNKNOWN');self.assertEqual(r.target.speed_mps,0)
    def test_radial_velocity_cannot_authorize(self):
        r=go(self.gate(),tracks=(track(velocity_kind='RAW_RADIAL'),),clear=True);self.assertEqual(r.state,'UNKNOWN')
    def test_missing_velocity_unknown(self):
        self.assertEqual(go(self.gate(),tracks=(track(vx_mps=None),)).state,'UNKNOWN')
    def test_clear_hold_then_release(self):
        g=self.gate()
        for i in range(20):self.assertEqual(go(g,i,clear=True).state,'HOLD')
        self.assertEqual(go(g,20,clear=True).state,'RELEASE')
        self.assertEqual(go(g,21,clear=True,speed=1).state,'RELEASE')
    def test_detection_loss_after_risk_not_release(self):
        g=self.gate();go(g,tracks=(track(),));self.assertEqual(go(g,1).state,'UNKNOWN')
    def test_occlusion_resets_clear_hold(self):
        g=self.gate()
        for i in range(10):go(g,i,clear=True)
        b,e,o=inputs(10,clear=True);r=g.evaluate(b,e,replace(o,occluded=True),3,e.stamp.timestamp_s,e.stamp.frame)
        self.assertEqual(r.state,'UNKNOWN');self.assertEqual(go(g,11,clear=True).state,'HOLD')
    def test_moving_ego_cannot_release_initially(self):
        self.assertEqual(go(self.gate(),clear=True,speed=1).state,'HOLD')
    def test_duplicate_clock_fault_no_auto_resume(self):
        g=self.gate();go(g,clear=True);self.assertEqual(go(g,clear=True).state,'FAULT');self.assertEqual(go(g,1,clear=True).state,'FAULT')
    def test_missing_period_cannot_count_as_clear_hold(self):
        g=self.gate();go(g,clear=True);r=go(g,40,clear=True);self.assertEqual(r.reason,'crossing_observation_gap')
    def test_stale_and_future_rejected(self):
        for delta in (-.2,.1):
            g=self.gate();b,e,o=inputs();o=replace(o,stamp=replace(o.stamp,timestamp_s=1.+delta))
            self.assertEqual(g.evaluate(b,e,o,3.,1.,100).state,'FAULT')
    def test_gt_and_mock_rejected(self):
        for source in (Source.GROUND_TRUTH,Source.MOCK):
            b,e,o=inputs(clear=True);o=replace(o,stamp=replace(o.stamp,source=source))
            self.assertEqual(self.gate().evaluate(b,e,o,3.,1.,100).state,'FAULT')
    def test_frame_and_zone_mismatch(self):
        b,e,o=inputs()
        for bad in (replace(o,zone_id='other'),replace(o,coordinates='ego-local'),replace(o,stamp=replace(o.stamp,frame=99))):
            self.assertEqual(self.gate().evaluate(b,e,bad,3.,1.,100).state,'FAULT')
    def test_bad_track_and_duplicates(self):
        for tracks in ((track(x_m=float('nan')),),(track(half_x_m=-1),),(track(),track())):
            self.assertEqual(go(self.gate(),tracks=tracks).state,'FAULT')
    def test_insufficient_clear_horizon_stops(self):
        b,e,o=inputs(clear=True);o=replace(o,assessed_horizon_s=2.)
        self.assertEqual(self.gate().evaluate(b,e,o,3.,1.,100).state,'UNKNOWN')
    def test_crossed_stop_boundary_fault(self):
        self.assertEqual(go(self.gate(),gap=-.1,clear=True).state,'FAULT')
    def test_existing_signal_stop_never_relaxed(self):
        g=self.gate()
        for i in range(21):
            b,e,o=inputs(i,clear=True);b=replace(b,speed_mps=0.,stop_required=True,behavior=Behavior.STOP_SIGNAL,reasons=('red',))
            r=g.evaluate(b,e,o,3.,e.stamp.timestamp_s,e.stamp.frame)
            self.assertEqual(r.target.speed_mps,0);self.assertTrue(r.target.stop_required);self.assertIn('red',r.target.reasons)
    def test_existing_lead_cap_preserved(self):
        b,e,o=inputs(tracks=(track(),));b=replace(b,speed_mps=1.,behavior=Behavior.FOLLOW,reasons=('lead',))
        r=self.gate().evaluate(b,e,o,3.,1.,100);self.assertEqual(r.target.speed_mps,1.);self.assertIn('lead',r.target.reasons)
    def test_baseline_controller_consumes_hold_proposal_offline(self):
        b,e,o=inputs(speed=.5,tracks=(track(),));r=self.gate().evaluate(b,e,o,2.,1.,100)
        command=Controller().step(e,r.target)
        self.assertEqual(command.throttle,0);self.assertGreater(command.brake,0)
    def test_release_loss_returns_stop(self):
        g=self.gate()
        for i in range(21):go(g,i,clear=True)
        self.assertEqual(go(g,21).state,'UNKNOWN');self.assertEqual(go(g,22,clear=True).state,'HOLD')

if __name__=='__main__':unittest.main()

"""B2D offline fixtures; no CARLA or ignored results dependency."""
from dataclasses import asdict, FrozenInstanceError, replace
import itertools
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from autonomy.m3_radar_startup import RadarStartupCollector
from autonomy.m3_raw import FrontRadarPacket, RadarDetection
from autonomy.m3_sensor_bridge import extract_packet
from autonomy.m3_shadow_collector import FrontShadowCollector, HistoryPolicy
from autonomy.m3_world import ObservationContractError, assemble_world
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Source, Stamp
from test_m3_shadow_collector import configs, radar, rgb
from test_m3_shadow_ingress import Radar
from test_m3_world import fixture as world_fixture


ACTUAL = json.loads((Path(__file__).parent/'fixtures/m3_b2b_startup_radar.json').read_text())
POLICY = HistoryPolicy(8, 8, 8, 32, 256)
CLOCK = SimulationClock(50., 1000)


def gate(session='session-a', cfg=None):
    return RadarStartupCollector(session, *(cfg or configs()), POLICY)


def actual_packets():
    return [FrontRadarPacket(p['sensor_id'], p['config_reference'], Stamp(Source(p['stamp']['source']),
        p['stamp']['timestamp_s'], p['stamp']['frame'], p['stamp']['valid']),
        p['arrival_monotonic_ns']/1e9, tuple(RadarDetection(**d) for d in p['detections']))
        for p in ACTUAL['packets']]


def actual_gate():
    c, r = configs(); first = ACTUAL['packets'][0]
    return gate(cfg=(c, replace(r, reference=first['config_reference'], sensor_id=first['sensor_id'])))


class RadarStartupTests(unittest.TestCase):
    def setUp(self):
        self.g = gate()

    def push(self, packet, *, g=None, clock=CLOCK):
        return (g or self.g).push(packet, clock=clock)

    def test_first_raw_accepted_and_geometry_usable(self):
        r = self.push(radar())
        self.assertEqual('ACCEPTED', r.collection.status)
        self.assertTrue(r.radar_velocity.raw_packet_valid)
        self.assertTrue(r.radar_velocity.geometry_usable)
        self.assertTrue(r.radar_velocity.raw_velocity_field_valid)

    def test_first_startup_reason_and_stamp(self):
        p = radar(); r = self.push(p).radar_velocity
        self.assertFalse(r.startup_eligible)
        self.assertEqual('STARTUP_NO_PREDECESSOR', r.reason)
        self.assertIsNone(r.predecessor)
        self.assertIs(r.stamp, p.stamp)

    def test_second_and_third_same_generation(self):
        self.push(radar(100))
        for frame in (101, 102):
            r = self.push(radar(frame)).radar_velocity
            self.assertTrue(r.startup_eligible)
            self.assertEqual('STARTUP_ELIGIBLE', r.reason)
            self.assertEqual(100, r.predecessor.frame)

    def test_actual_huge_first_all_40_preserved_not_dropped(self):
        g = actual_gate(); p = actual_packets()[0]; before = asdict(p)
        self.push(replace(rgb(p.stamp.frame), stamp=p.stamp), g=g,
                  clock=SimulationClock(p.stamp.timestamp_s,p.stamp.frame))
        r = self.push(p, g=g, clock=SimulationClock(p.stamp.timestamp_s,p.stamp.frame))
        self.assertEqual('PAIRED', r.collection.status)
        self.assertIs(r.collection.pair.radar, p)
        self.assertEqual(before, asdict(p))
        self.assertEqual(40, len(p.detections))
        self.assertEqual(2122.156005859375, min(d.velocity_mps for d in p.detections))
        self.assertEqual(3070.813720703125, max(d.velocity_mps for d in p.detections))
        self.assertFalse(r.pair_velocity.startup_eligible)
        self.assertTrue(r.pair_velocity.geometry_usable)
        self.assertEqual('STARTUP_NO_PREDECESSOR',r.pair_velocity.reason)
        self.assertEqual(1,g.summary()['raw']['streams']['radar']['accepted'])

    def test_actual_packet_2_to_5_eligible_values_unchanged(self):
        g=actual_gate(); ps=actual_packets()
        for i,p in enumerate(ps):
            before=asdict(p)
            r=self.push(p,g=g,clock=SimulationClock(p.stamp.timestamp_s,p.stamp.frame))
            self.assertEqual(i>0,r.radar_velocity.startup_eligible)
            self.assertEqual(before,asdict(p))
        self.assertLess(max(abs(d.velocity_mps) for p in ps[1:] for d in p.detections),.001)

    def test_actual_named_bridge_preserves_every_field(self):
        p=actual_packets()[0]
        points=[SimpleNamespace(depth=d.depth_m,azimuth=d.azimuth_rad,altitude=d.altitude_rad,velocity=d.velocity_mps)
                for d in p.detections]
        measurement=Radar(p.stamp.frame,points);measurement.timestamp=p.stamp.timestamp_s
        cfg=replace(configs()[1],sensor_id=p.sensor_id,reference=p.config_reference)
        result=extract_packet('radar',measurement,cfg,ACTUAL['packets'][0]['arrival_monotonic_ns'],
                              max_image_bytes=32,max_detections=256)
        self.assertEqual(p,result)
        self.assertEqual('STARTUP_NO_PREDECESSOR',self.push(result,g=actual_gate(),
            clock=SimulationClock(p.stamp.timestamp_s,p.stamp.frame)).radar_velocity.reason)

    def test_no_magnitude_clamp_or_secondary_threshold(self):
        self.push(radar(100))
        p=replace(radar(101),detections=(RadarDetection(20.,0.,0.,1e20),))
        r=self.push(p).radar_velocity
        self.assertTrue(r.startup_eligible)
        self.assertEqual(1e20,p.detections[0].velocity_mps)
        # Eligible only for startup, NOT proven accurate or ready for Behavior.
        self.assertIn('longitudinal speed NOT_VERIFIED',self.g.summary()['scope'])

    def test_no_derived_speed_field_or_observation_output(self):
        r=self.push(radar())
        self.assertNotIn('relative_speed_mps',asdict(r.radar_velocity))
        self.assertNotIn('observation',asdict(r))
        self.assertFalse(r.radar_velocity.startup_eligible)

    def test_recreated_sensor_has_no_predecessor(self):
        self.push(radar(100)); self.assertTrue(self.push(radar(101)).radar_velocity.startup_eligible)
        self.g.finish()
        c,r=configs(); cfg=(c,replace(r,sensor_id='new-actor',reference='new-generation-config'))
        g=gate(cfg=cfg)
        p=replace(radar(102),sensor_id=cfg[1].sensor_id,config_reference=cfg[1].reference)
        self.assertFalse(self.push(p,g=g).radar_velocity.startup_eligible)
        self.assertNotEqual(g.generation,self.g.generation)

    def test_new_session_reused_actor_ids_reset(self):
        self.push(radar(100)); self.push(radar(101))
        g=gate('new-world-run')
        self.assertFalse(self.push(radar(100),g=g).radar_velocity.startup_eligible)
        self.assertNotEqual(self.g.generation,g.generation)

    def test_new_instance_never_inherits_even_same_declared_ids(self):
        self.push(radar());self.push(radar(101))
        self.assertFalse(self.push(radar(102),g=gate()).radar_velocity.startup_eligible)

    def test_config_mismatch_cannot_unlock(self):
        r=self.push(replace(radar(),config_reference='other')).radar_velocity
        self.assertEqual('INVALID_CONFIG_REFERENCE',r.raw_rejection_reason)
        self.assertFalse(r.startup_eligible)
        self.assertFalse(self.push(radar(101)).radar_velocity.startup_eligible)

    def test_old_sensor_packet_cannot_unlock_new_generation(self):
        c,r=configs();g=gate(cfg=(c,replace(r,sensor_id='new-id')))
        self.assertEqual('INVALID_SENSOR_ID',self.push(radar(),g=g).collection.reason)
        p=replace(radar(101),sensor_id='new-id')
        self.assertFalse(self.push(p,g=g).radar_velocity.startup_eligible)

    def test_generation_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):self.g.generation.sensor_id='x'

    def test_explicit_session_required(self):
        for value in ('', ' ', None, 1):
            with self.subTest(value=value), self.assertRaises(ValueError):gate(value)

    def test_later_arrival_is_not_a_predecessor(self):
        late_first=self.push(radar(102)).radar_velocity
        earlier=self.push(radar(100,arrival=1001.)).radar_velocity
        self.assertFalse(late_first.startup_eligible)
        self.assertFalse(earlier.startup_eligible)
        self.assertTrue(self.push(radar(101,arrival=1002.)).radar_velocity.startup_eligible)
        self.assertFalse(late_first.startup_eligible)  # no retroactive correction

    def test_all_five_frame_arrival_permutations_use_lower_measurement(self):
        for frames in itertools.permutations(range(100,105)):
            g=gate();seen=[]
            for frame in frames:
                r=self.push(radar(frame,arrival=1000.+len(seen)),g=g).radar_velocity
                self.assertEqual(any(f<frame for f in seen),r.startup_eligible,frames)
                if r.predecessor:self.assertLess(r.predecessor.frame,frame)
                seen.append(frame)

    def test_late_rgb_pair_keeps_original_startup_decision(self):
        first=self.push(radar(102)).radar_velocity
        self.push(radar(100));self.push(radar(103))
        pair=self.push(rgb(102))
        self.assertIsNone(pair.radar_velocity)
        self.assertIs(first,pair.pair_velocity)
        self.assertFalse(pair.pair_velocity.startup_eligible)

    def test_late_rgb_pair_keeps_original_eligible_decision(self):
        self.push(radar(100));r=self.push(radar(101))
        self.assertIs(r.radar_velocity,self.push(rgb(101)).pair_velocity)

    def test_rgb_first_pair_carries_current_radar_decision(self):
        self.push(rgb());r=self.push(radar())
        self.assertIs(r.radar_velocity,r.pair_velocity)

    def test_rgb_alone_does_not_unlock_radar(self):
        self.push(rgb(100));self.push(rgb(101))
        self.assertFalse(self.push(radar(102)).radar_velocity.startup_eligible)

    def test_duplicate_rejected_without_advancing_state(self):
        self.push(radar());r=self.push(radar())
        self.assertEqual('DUPLICATE_FRAME',r.collection.reason)
        self.assertEqual('RAW_INVALID',r.radar_velocity.reason)
        self.assertEqual(100,self.g.summary()['earliest_accepted_stamp'].frame)
        self.assertTrue(self.push(radar(101)).radar_velocity.startup_eligible)

    def test_duplicate_does_not_overwrite_pending_first_decision(self):
        first=self.push(radar()).radar_velocity
        self.push(radar());pair=self.push(rgb())
        self.assertIs(first,pair.pair_velocity)
        self.assertFalse(pair.pair_velocity.startup_eligible)

    def test_missing_frames_do_not_add_continuity_gate(self):
        self.push(radar(100));r=self.push(radar(110))
        self.assertTrue(r.radar_velocity.startup_eligible)
        self.assertEqual(9,self.g.summary()['raw']['streams']['radar']['missing_frame_gaps'])

    def test_predecessor_survives_payload_eviction_with_constant_state(self):
        for frame in range(100,200):
            self.push(radar(frame))
            self.assertLessEqual(self.g.summary()['pending_velocity_decisions'],8)
        self.assertEqual(100,self.g.summary()['earliest_accepted_stamp'].frame)
        self.assertEqual('OUTSIDE_HISTORY',self.push(radar(100)).collection.reason)

    def test_invalid_first_does_not_unlock(self):
        bad=replace(radar(),detections=(replace(radar().detections[0],velocity_mps=float('nan')),))
        v=self.push(bad).radar_velocity
        self.assertEqual('RAW_INVALID',v.reason)
        self.assertFalse(v.raw_velocity_field_valid)
        self.assertIsNone(self.g.summary()['earliest_accepted_stamp'])
        self.assertFalse(self.push(radar(101)).radar_velocity.startup_eligible)

    def test_invalid_second_does_not_corrupt_history(self):
        self.push(radar(100))
        bad=replace(radar(101),detections=(replace(radar().detections[0],depth_m=-1.),))
        v=self.push(bad).radar_velocity
        self.assertFalse(v.raw_packet_valid)
        self.assertTrue(v.raw_velocity_field_valid)  # separate fields/packet layers
        self.assertFalse(v.startup_eligible)
        self.assertTrue(self.push(radar(102)).radar_velocity.startup_eligible)

    def test_nonfinite_velocity_never_advances(self):
        for v in (float('nan'),float('inf'),float('-inf'),True,None):
            g=gate();p=replace(radar(),detections=(replace(radar().detections[0],velocity_mps=v),))
            self.assertFalse(self.push(p,g=g).radar_velocity.raw_velocity_field_valid)
            self.assertIsNone(g.summary()['earliest_accepted_stamp'])

    def test_malformed_detections_dont_unlock(self):
        for detections in (None,[],(None,)):
            g=gate();r=self.push(replace(radar(),detections=detections),g=g)
            self.assertEqual('REJECTED',r.collection.status)
            self.assertIsNone(r.radar_velocity.raw_velocity_field_valid)
            self.assertIsNone(g.summary()['earliest_accepted_stamp'])

    def test_empty_measurement_has_no_velocity_fields_but_is_a_measurement(self):
        r=self.push(replace(radar(),detections=())).radar_velocity
        self.assertTrue(r.raw_packet_valid)
        self.assertIsNone(r.raw_velocity_field_valid)
        self.assertFalse(r.startup_eligible)
        self.assertTrue(self.push(radar(101)).radar_velocity.startup_eligible)

    def test_future_measurement_rejected(self):
        r=self.push(radar(100),clock=SimulationClock(4.95,99))
        self.assertEqual('FUTURE_MEASUREMENT',r.collection.reason)
        self.assertIsNone(self.g.summary()['earliest_accepted_stamp'])

    def test_time_order_conflict_does_not_unlock(self):
        self.push(radar(102))
        p=replace(radar(100),stamp=Stamp(Source.SENSOR,5.2,100,True))
        self.assertEqual('MEASUREMENT_TIME_ORDER',self.push(p).collection.reason)
        self.assertFalse(self.push(radar(101)).radar_velocity.startup_eligible)

    def test_invalid_stamp_preserved_as_rejection(self):
        for stamp in (None,Stamp(Source.SENSOR,5.,100,False)):
            g=gate();self.assertEqual('REJECTED',self.push(replace(radar(),stamp=stamp),g=g).collection.status)
            self.assertIsNone(g.summary()['earliest_accepted_stamp'])

    def test_gt_source_never_unlocks(self):
        p=replace(radar(),stamp=replace(radar().stamp,source=Source.GROUND_TRUTH))
        self.assertEqual('INVALID_SOURCE',self.push(p).collection.reason)
        self.assertFalse(self.push(radar(101)).radar_velocity.startup_eligible)

    def test_b1_pairing_rejection_counters_identical(self):
        base=FrontShadowCollector(*configs(),POLICY)
        packets=[radar(102),rgb(102),radar(100),radar(100),rgb(100),radar(101),rgb(101),radar(120)]
        for p in packets:
            self.assertEqual(base.push(p,clock=CLOCK),self.push(p).collection)
        self.assertEqual(base.summary(),self.g.summary()['raw'])
        self.assertEqual(base.finish(),self.g.finish())
        self.assertEqual(base.summary(),self.g.summary()['raw'])

    def test_finish_clears_pending_and_rejects_reuse(self):
        self.push(radar());self.assertEqual(1,len(self.g.finish()))
        self.assertEqual(0,self.g.summary()['pending_velocity_decisions'])
        self.assertEqual('COLLECTOR_CLOSED',self.push(radar(101)).collection.reason)
        self.assertFalse(self.push(radar(102)).radar_velocity.startup_eligible)

    def test_m3a_partial_speed_is_not_valid_lead(self):
        data=world_fixture()
        data['lead']=replace(data['lead'],exists=True,on_route=True,gap_m=20.,relative_speed_mps=None)
        with self.assertRaisesRegex(ObservationContractError,'INVALID_GAP_OR_SPEED'):
            assemble_world(**data)

    def test_m3a_startup_reason_blocks_world_even_with_fake_speed(self):
        validity=self.push(radar()).radar_velocity
        data=world_fixture()
        data['lead']=replace(data['lead'],exists=True,on_route=True,gap_m=20.,relative_speed_mps=3070.)
        data['evidence']['lead']=replace(data['evidence']['lead'],invalid_reason=validity.reason)
        with self.assertRaisesRegex(ObservationContractError,'STARTUP_NO_PREDECESSOR'):
            assemble_world(**data)

    def test_m3a_startup_failure_cannot_be_relabelled_absence(self):
        data=world_fixture()  # exists=False, but failure evidence still blocks it
        data['evidence']['lead']=replace(data['evidence']['lead'],invalid_reason='STARTUP_NO_PREDECESSOR')
        with self.assertRaisesRegex(ObservationContractError,'STARTUP_NO_PREDECESSOR'):
            assemble_world(**data)


if __name__ == '__main__':
    unittest.main()

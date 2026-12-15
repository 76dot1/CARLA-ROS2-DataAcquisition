"""Offline rejection/partial-finalization regression. No CARLA import/API."""
import json
import math
import itertools
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

from autonomy.m3_raw import RadarDetection, radar_detection_error
from autonomy.m3_sensor_bridge import extract_packet, BridgeError, diagnostic_value, FrontCallbackBridge
from autonomy.m3_shadow_ingress import IngressError
from autonomy.adapters.m3_front_adapter import M3FrontAdapter
from autonomy.adapters.m2_control_adapter import M2ControlAdapter
from autonomy.m3_raw_writer import RawWriter
from autonomy.sensor_contract import SimulationClock
from autonomy.types import finite
from test_m3_shadow_collector import configs
from test_m3_shadow_ingress import session, send, publish, close, writer, Radar, image, evidence, policy
from test_m3_front_bringup import cli
from test_m1_session import snapshot


def point(**kw):
    values=dict(depth=20.,azimuth=.1,altitude=.02,velocity=-2.)
    values.update(kw)
    return NS(**values)


class RejectionDiagnosticsTests(unittest.TestCase):
    def reject(self, name, value, reason, index=0):
        points=[point() for _ in range(index)]+[point(**{name:value}),point()]
        with self.assertRaises(BridgeError) as caught:
            extract_packet('radar',Radar(17892,points),configs()[1],100,
                           max_image_bytes=32,max_detections=8)
        e=caught.exception;d=e.diagnostic
        self.assertEqual('INVALID_RADAR_DETECTION',str(e))
        self.assertEqual(17892,d['measurement_frame'])
        self.assertEqual(17892*.05,d['simulation_timestamp_s'])
        self.assertEqual(configs()[1].sensor_id,d['sensor_id'])
        self.assertEqual(index,d['detection_index'])
        self.assertEqual(len(points),d['packet_detection_count'])
        self.assertEqual({'depth':'depth_m','azimuth':'azimuth_rad','altitude':'altitude_rad','velocity':'velocity_mps'}[name],d['failed_field'])
        self.assertEqual(reason,d['failure_reason'])
        self.assertEqual(diagnostic_value(value),d['offending_raw_value'])
        self.assertEqual(set(('depth','azimuth','altitude','velocity')),set(d['raw_detection']))
        json.dumps(d,allow_nan=False)
        return d

    def test_negative_depth(self):self.reject('depth',-1.,'OUT_OF_RANGE')
    def test_range_exceeded(self):
        # Default fixture points off-axis; use its ray endpoint, not radial 60 m.
        endpoint=configs()[1].spec.range_m/(math.cos(.1)*math.cos(.02))
        self.reject('depth',endpoint+.001,'OUT_OF_RANGE')
    def test_azimuth_outside_pi(self):self.reject('azimuth',math.pi+.001,'OUT_OF_RANGE')
    def test_altitude_outside_half_pi(self):self.reject('altitude',math.pi/2+.001,'OUT_OF_RANGE')
    def test_invalid_velocity_type(self):self.reject('velocity','bad','INVALID_NUMERIC_TYPE')
    def test_nan(self):self.reject('velocity',float('nan'),'NONFINITE')
    def test_positive_inf(self):self.reject('depth',float('inf'),'NONFINITE')
    def test_negative_inf(self):self.reject('altitude',float('-inf'),'NONFINITE')
    def test_bad_detection_between_good_points(self):self.reject('azimuth',4.,'OUT_OF_RANGE',index=2)
    def test_bool_is_not_numeric(self):self.reject('velocity',True,'INVALID_NUMERIC_TYPE')
    def test_missing_attribute(self):
        p=point();del p.depth
        with self.assertRaises(BridgeError) as c:
            extract_packet('radar',Radar(detections=[p]),configs()[1],100,max_image_bytes=32,max_detections=8)
        self.assertEqual('depth_m',c.exception.diagnostic['failed_field'])
    def test_inclusive_depth_edges_and_signed_speed_unchanged(self):
        for depth in (0.,configs()[1].spec.range_m):
            for az in (-.1,0.,.1):
                for alt in (-.02,0.,.02):
                    self.assertIsNone(radar_detection_error(RadarDetection(depth,az,alt,-1000.),configs()[1].spec.range_m))
    def test_no_arbitrary_repr(self):
        class Bad:
            def __repr__(self):raise RuntimeError('must not run')
        self.reject('velocity',Bad(),'INVALID_NUMERIC_TYPE')
    def test_bounded_long_string(self):self.assertLess(len(json.dumps(self.reject('velocity','x'*10000,'INVALID_NUMERIC_TYPE'))),1500)
    def test_identity_still_packet_failure(self):
        s=session();r=send(s,'radar',measurement=Radar(),sensor_id='wrong')
        self.assertEqual('INVALID_SENSOR_IDENTITY',r.reason)
        self.assertEqual(0,s.collector.summary()['received'])
    def test_one_invalid_rejects_whole_packet(self):
        s=session();r=send(s,'radar',measurement=Radar(detections=[point(),point(depth=-1),point()]))
        self.assertEqual('REJECTED',r.status)
        self.assertEqual(0,s.summary()['queued_packets'])
        self.assertEqual(1,r.diagnostic['detection_index'])
        self.assertEqual('SESSION_FAILED',send(s).reason)
        self.assertEqual(1,s.summary()['failure_context']['diagnostic']['detection_index'])
    def test_primary_detail_survives_event_eviction(self):
        s=session(ip=policy(event_samples=1));send(s,'radar',measurement=Radar(detections=[point(depth=-1)]))
        for _ in range(5):send(s)
        self.assertEqual('depth_m',s.summary()['failure_context']['diagnostic']['failed_field'])
    def test_original_validator_grid_changes_only_for_geometry(self):
        values=(None,True,'x',float('nan'),float('inf'),-100.,-math.pi,-math.pi/2,0.,math.pi/2,math.pi,60.,60.001)
        for d,a,h,v in itertools.product(values,repeat=4):
            old=(not all(map(finite,(d,a,h,v))) or not 0<=d<=60 or not -math.pi<=a<=math.pi or not -math.pi/2<=h<=math.pi/2)
            new=radar_detection_error(RadarDetection(d,a,h,v),60) is not None
            if old != new:
                # Original 13**4 grid has no valid oblique angles: its only
                # changes are rejection of formerly accepted non-forward rays.
                self.assertFalse(old)
                self.assertTrue(new)
                self.assertTrue(abs(a)>=math.pi/2 or abs(h)>=math.pi/2)


class PartialFinalizationTests(unittest.TestCase):
    def fail(self,s):return send(s,'radar',measurement=Radar(detections=[point(depth=-1)]))
    def test_queue_zero_active_zero_partial(self):
        s=session();publish(s);self.fail(s);close(s)
        p=s.finalize_failure()
        self.assertEqual('PARTIAL',p['summary_kind']);self.assertFalse(p['successful_finalization'])
        self.assertEqual(0,p['ingress']['queued_packets']);self.assertEqual(0,p['ingress']['active_callbacks'])
        self.assertFalse(p['collector']['closed'])
    def test_pending_payload_discard_explicit_not_accepted(self):
        s=session();publish(s);send(s);self.fail(s);close(s)
        p=s.finalize_failure()
        self.assertEqual(1,p['ingress']['counts']['discarded_on_failure'])
        self.assertEqual(0,p['ingress']['reserved_payload_bytes']);self.assertEqual(0,p['collector']['received'])
    def test_accepted_pair_and_written_evidence_preserved(self):
        s=session();publish(s);send(s);send(s,'radar');s.consume_one();s.consume_one();s.drain_evidence(writer)
        self.fail(s);close(s);p=s.finalize_failure()
        self.assertEqual(1,p['collector']['paired_frames']);self.assertEqual(2,p['collector']['received'])
        self.assertEqual(32,p['evidence']['written_raw_bytes']);self.assertFalse(p['evidence']['finished'])
    def test_pending_evidence_not_faked_as_written(self):
        s=session();publish(s);send(s);s.consume_one();self.fail(s);close(s);p=s.finalize_failure()
        self.assertEqual(1,p['evidence']['pending_images']);self.assertEqual(0,p['evidence']['written_image_count'])
    def test_writer_failure_not_retried(self):
        s=session();publish(s);send(s);s.consume_one();w=Mock(side_effect=OSError('disk'))
        with self.assertRaises(Exception):s.drain_evidence(w)
        close(s);p=s.finalize_failure();w.assert_called_once()
        self.assertEqual('WRITER_FAILURE',p['primary_failure'])
    def test_collector_failure_primary(self):
        s=session();publish(s);send(s)
        with patch.object(s.collector,'push',side_effect=ValueError('bad')):
            with self.assertRaises(ValueError):s.consume_one()
        close(s);p=s.finalize_failure()
        self.assertEqual('CONSUMER_FAILURE',p['primary_failure']);self.assertEqual(100,p['failure_context']['frame'])
    def test_seal_required(self):
        s=session();self.fail(s)
        with self.assertRaises(IngressError):s.finalize_failure()
    def test_normal_finish_unchanged(self):
        s=session(ep=evidence(windows=((100,100),)));publish(s);send(s);s.consume_one();close(s)
        result=s.finish(writer)
        self.assertTrue(result['evidence']['accounting_match']);self.assertEqual('FINISHED',s.summary()['state'])


class AdapterRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def adapter(self):
        a=M3FrontAdapter(self.root/'sensors',self.root/'front');a.front=session();publish(a.front)
        a.writer=RawWriter(a.front_folder/'images');a.clock=lambda:SimulationClock(5.,100)
        return a
    def close_adapter(self,a):
        with patch.object(M2ControlAdapter,'close',return_value=dict(ok=True,actors_absent=True,settings_restored=True,
                    weather_restored=True,view_restored=True,map_unchanged=True)),patch('autonomy.adapters.m3_front_adapter.time.sleep'):
            return a.close()
    def test_callback_conversion_worker_exit_partial_callback_drain(self):
        a=self.adapter()
        a._callback('radar',FrontCallbackBridge(a.front,'radar',configs()[1]),Radar(detections=[point(depth=-1)]))
        a.worker=threading.Thread(target=a._consumer);a.worker.start();a.worker.join(2)
        a._callback('rgb',FrontCallbackBridge(a.front,'rgb',configs()[0]),image())
        r=self.close_adapter(a);s=json.loads((a.front_folder/'shutdown.json').read_text())
        self.assertIsNone(s['final']);self.assertEqual('PARTIAL',s['partial']['summary_kind'])
        self.assertEqual(0,s['remaining_callback_events']);self.assertEqual(2,len((a.front_folder/'callbacks.jsonl').read_text().splitlines()))
        self.assertTrue(r['carla_cleanup_ok']);self.assertTrue(r['world_restoration_ok']);self.assertFalse(r['sensor_pipeline_finalization_ok'])
    def test_partial_only_assessment(self):
        a=self.adapter();send(a.front,'radar',measurement=Radar(detections=[point(depth=-1)]));self.close_adapter(a)
        r=cli.front_assessment(a)
        self.assertFalse(r['passed']);self.assertEqual('INVALID_RADAR_DETECTION',r['primary_failure'])
        self.assertEqual(0,r['evidence_written_so_far']['bytes'])
    def test_missing_final_and_partial_assessment(self):
        a=self.adapter();(a.front_folder/'shutdown.json').write_text('{}')
        r=cli.front_assessment(a);self.assertFalse(r['passed']);self.assertEqual('PARTIAL',r['summary_kind'])
    def test_normal_final_assessment_branch(self):
        a=self.adapter();send(a.front);send(a.front,'radar');a.front.consume_one();a.front.consume_one();close(a.front)
        final=a.front.finish(a.writer)
        (a.front_folder/'shutdown.json').write_text(json.dumps(dict(final=final,collector=a.front.collector.summary(),summary=a.front.summary(),callbacks={'rgb':1,'radar':1},callback_active=0,errors=[],in_flight_peak=1)))
        (a.front_folder/'packets.jsonl').write_text('');(a.front_folder/'callbacks.jsonl').write_text('')
        (a.front_folder/'mount-review.json').write_text('{"passed":true}');a.arm_frame=99
        r=cli.front_assessment(a);self.assertEqual('FINAL',r['summary_kind']);self.assertFalse(r['passed'])
    def test_primary_not_overwritten_by_secondary(self):
        r=dict(front=dict(primary_failure='INVALID_RADAR_DETECTION',failure_context=dict(stage='callback_conversion',frame=17892)),errors=[dict(stage='assessment',message='secondary')])
        cli.classify_failures(r,dict(errors=[dict(stage='prepare',message='INVALID_RADAR_DETECTION')]))
        self.assertEqual(17892,r['primary_failure']['frame']);self.assertEqual('secondary',r['secondary_failures'][0]['message'])
    def test_runner_persists_failed_prepare_without_assessment_exception(self):
        a=self.adapter();send(a.front,'radar',measurement=Radar(detections=[point(depth=-1)]))
        a.connect=Mock();a.emergency_brake=Mock()
        s=snapshot();s['settings']['fixed_delta_seconds']=None
        obs=Mock(events=[]);obs.snapshot.return_value=s
        result=dict(status='FAIL',errors=[dict(stage='prepare',message='INVALID_RADAR_DETECTION')],collisions=[])
        with patch.object(cli,'SessionObserver',return_value=obs),patch.object(cli,'M3FrontAdapter',return_value=a),patch.object(cli,'drive',return_value=(result,[])),patch.object(M2ControlAdapter,'close',return_value=dict(ok=True,actors_absent=True)),patch('autonomy.adapters.m3_front_adapter.time.sleep'):
            r=cli.execute('offline.invalid',self.root/'run')
        self.assertEqual('BLOCKED',r['status']);self.assertEqual([],r['errors'])
        self.assertEqual('INVALID_RADAR_DETECTION',r['primary_failure']['reason'])
        saved=json.loads((self.root/'run/result.json').read_text());self.assertEqual('PARTIAL',saved['front']['summary_kind'])
        json.dumps(saved,allow_nan=False)
    def test_carla_cleanup_exception_does_not_erase_partial(self):
        a=self.adapter();send(a.front,'radar',measurement=Radar(detections=[point(depth=-1)]))
        with patch.object(M2ControlAdapter,'close',side_effect=RuntimeError('RPC unavailable')),patch('autonomy.adapters.m3_front_adapter.time.sleep'):
            result=a.close()
        self.assertFalse(result['carla_cleanup_ok'])
        stored=json.loads((a.front_folder/'shutdown.json').read_text())
        self.assertEqual('INVALID_RADAR_DETECTION',stored['partial']['primary_failure'])


if __name__=='__main__':unittest.main()

"""Shadow isolation/collection/evaluation tests; no CARLA server is imported."""
import copy
from dataclasses import asdict
import json
import math
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.adapters.m2_shadow_adapter import M2ShadowAdapter, SensorTap
from autonomy.adapters.m2_map_adapter import static_map_crosscheck
from autonomy.localization import SensorEgoProvider, TimingPolicy
from autonomy.sensor_coordinates import MapGeoReference, PlanarMount, PROFILE
from autonomy.sensor_contract import SimulationClock
from autonomy.shadow_metrics import summarize
from autonomy.route import Route
from autonomy.types import EgoState, Point, Source, Stamp


def truth(frame, x=0):
    return EgoState(Point(x,0,0),0.,0.,Stamp(Source.GROUND_TRUTH,frame*.05,frame,True))


def measurement(kind,frame):
    data=NS(frame=frame,timestamp=frame*.05)
    if kind=='gnss':data.__dict__.update(latitude=0.,longitude=0.,altitude=0.)
    else:data.__dict__.update(compass=math.pi/2,accelerometer=NS(x=0,y=0,z=9.81),gyroscope=NS(x=0,y=0,z=0))
    return data


class TapTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name)/'sensors'
        geo=MapGeoReference.from_opendrive('<OpenDRIVE><header><geoReference>+lat_0=0 +lon_0=0</geoReference></header></OpenDRIVE>',map_id='Town02',projection=PROFILE)
        self.tap=SensorTap(self.folder,SensorEgoProvider(geo,PlanarMount(),TimingPolicy(.1,.1)),wait_s=.001)
        self.addCleanup(self.tap.close)

    def feed(self,frame):
        for kind in ('imu','gnss'):self.tap.push(kind,kind,measurement(kind,frame))

    def observe(self,frame,x=0):
        return self.tap.observe(SimulationClock(frame*.05,frame),truth(frame,x),time.monotonic())

    def rows(self):
        return [json.loads(s) for s in (self.folder/'shadow.jsonl').read_text().splitlines()]

    def test_raw_original_frame_time_and_order(self):
        self.feed(10);self.observe(10)
        row=self.rows()[0]
        self.assertEqual(row['gnss']['sensor_frame'],10)
        self.assertEqual(row['gnss']['sensor_timestamp_s'],.5)
        self.assertLess(row['imu']['arrival_sequence'],row['gnss']['arrival_sequence'])
        self.assertEqual(row['localization']['status'],'INITIALIZING')
        self.feed(11);self.observe(11)
        self.assertEqual(self.rows()[-1]['localization']['status'],'READY')

    def test_truth_changes_never_change_sensor_estimate(self):
        estimates=[]
        for frame,x in ((10,0),(11,999),(12,-999)):
            self.feed(frame);self.observe(frame,x)
            estimates.append(self.rows()[-1]['localization']['ego'])
        self.assertEqual(estimates[1]['position'],estimates[2]['position'])
        self.assertEqual(estimates[1]['speed_mps'],0.)
        self.assertEqual(estimates[2]['speed_mps'],0.)

    def test_missing_not_synthesized(self):
        self.tap.push('gnss',1,measurement('gnss',10));self.observe(10)
        row=self.rows()[0]
        self.assertIsNone(row['imu']);self.assertIsNone(row['localization']['ego'])
        self.assertEqual(self.tap.counts['missing'],1)

    def test_duplicate_is_logged_and_counted(self):
        self.feed(10);self.tap.push('gnss',1,measurement('gnss',10));self.observe(10)
        self.assertEqual(self.tap.counts['duplicate'],1)
        self.assertEqual(len((self.folder/'raw-sensors.jsonl').read_text().splitlines()),3)

    def test_out_of_order_is_not_relabelled(self):
        self.feed(10);self.observe(10)
        self.tap.push('gnss',1,measurement('gnss',9));self.feed(11);self.observe(11)
        self.assertEqual(self.tap.counts['out_of_order'],1)
        raw=[json.loads(s) for s in (self.folder/'raw-sensors.jsonl').read_text().splitlines()]
        self.assertIn(9,[r['sensor_frame'] for r in raw])

    def test_callback_error_preserved(self):
        self.tap.push('gnss',1,object());self.observe(10)
        self.assertEqual(self.tap.counts['callback_error'],1)
        self.assertEqual(self.tap.counts['missing'],2)

    def test_future_frame_not_used_early(self):
        self.feed(11);self.observe(10)
        self.assertIsNone(self.rows()[0]['localization']['ego'])
        self.assertIsNone(self.rows()[0]['gnss'])
        self.observe(11)
        self.assertEqual(self.rows()[1]['gnss']['sensor_frame'],11)

    def test_close_idempotent_preserves_partial_logs(self):
        self.feed(10);self.observe(10);self.tap.close();self.tap.close()
        self.assertEqual(len(self.rows()),1)
        self.assertEqual(json.loads((self.folder/'collector.json').read_text())['callback_count'],2)


class AdapterIsolationTests(unittest.TestCase):
    def test_static_check_exports_only_plain_data(self):
        road_map=NS(name='Town02',to_opendrive=lambda:'<OpenDRIVE><header><geoReference>+lat_0=0 +lon_0=0</geoReference></header></OpenDRIVE>',
                    transform_to_geolocation=lambda p:NS(latitude=0.,longitude=0.,altitude=p.z))
        client=Mock();client.get_world.return_value.get_map.return_value=road_map
        result,xodr=static_map_crosscheck('fake',[(0.,0.,4.)],client_factory=lambda *args:client,location_factory=NS)
        self.assertEqual(result['points'][0]['project_estimate'],[0.,0.,4.])
        self.assertIsInstance(json.dumps(result),str)
        self.assertIn('geoReference',xodr)

    def test_partial_listen_failure_keeps_sensor_owned(self):
        with tempfile.TemporaryDirectory() as temp:
            adapter=M2ShadowAdapter(Path(temp)/'sensors')
            adapter._road_map=Mock(name='map')
            adapter._road_map.name='Town02'
            adapter._road_map.to_opendrive.return_value='<OpenDRIVE><header><geoReference>+lat_0=0 +lon_0=0</geoReference></header></OpenDRIVE>'
            adapter._carla=Mock();adapter._vehicle=Mock();adapter._world=Mock()
            bp=Mock();bp.__iter__=Mock(return_value=iter([]))
            adapter._world.get_blueprint_library.return_value.find.return_value=bp
            sensor=Mock(id=5);sensor.listen.side_effect=RuntimeError('subscription')
            adapter._world.spawn_actor.return_value=sensor
            with patch.object(CarlaAdapter,'prepare',return_value={}):
                with self.assertRaisesRegex(RuntimeError,'subscription'):adapter.prepare({})
            self.assertIn(sensor,adapter._sensors)
            bp.set_attribute.assert_any_call('sensor_tick','0.0')
            adapter.tap.close()

    def test_gt_control_methods_are_inherited(self):
        for name in ('read_ego','read_observations','apply_control','lane_margin'):
            self.assertIs(getattr(M2ShadowAdapter,name),getattr(CarlaAdapter,name))

    def test_shadow_exception_does_not_replace_gt_tick(self):
        adapter=M2ShadowAdapter(Path('unused'))
        adapter.tap=Mock(closed=False)
        adapter.tap.observe.side_effect=RuntimeError('shadow only')
        adapter._snapshot=NS(timestamp=NS(elapsed_seconds=.5))
        with patch.object(CarlaAdapter,'tick',return_value=10),patch.object(CarlaAdapter,'read_ego',return_value=truth(10)):
            self.assertEqual(adapter.tick(),10)
        self.assertEqual(adapter.shadow_errors[0]['message'],'shadow only')

    def test_sensor_cleanup_uses_existing_ownership_list(self):
        adapter=M2ShadowAdapter(Path('unused'))
        adapter.tap=Mock();adapter.shadow_sensor_ids=[2,3]
        sensors=[Mock(id=i) for i in (2,3)]
        for sensor in sensors:sensor.is_listening=True
        adapter._sensors=sensors
        adapter._world=Mock()
        adapter._world.get_snapshot.return_value=NS(frame=2,find=lambda _:None)
        adapter._world.get_actors.return_value=[]
        with patch('autonomy.adapters.m1_adapter.time.sleep'):
            report=adapter.close()
        for sensor in sensors:
            sensor.stop.assert_called_once();sensor.destroy.assert_called_once()
        adapter.tap.close.assert_called_once()
        self.assertEqual(report['shadow_sensor_ids'],[2,3])

    def test_collector_closes_even_if_cleanup_raises(self):
        adapter=M2ShadowAdapter(Path('unused'));adapter.tap=Mock()
        with patch.object(CarlaAdapter,'close',side_effect=RuntimeError('cleanup')):
            with self.assertRaises(RuntimeError):adapter.close()
        adapter.tap.close.assert_called_once()


class RunnerInjectionTests(unittest.TestCase):
    def test_factory_preserves_default_control_and_result(self):
        import test_m1_runner as fixtures
        from autonomy import runner
        fixture=fixtures.RunnerTests('test_normal_flow')
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        default=fixture.run_case()
        commands=fixture.adapter.apply_control.call_args_list
        injected=fixtures.FakeAdapter()
        # An irrelevant shadow field cannot enter the controller through this API.
        injected.shadow_ego=truth(999,9999)
        result=runner.run(copy.deepcopy(fixtures.CONFIG),fixture.root/'injected','never-connect',adapter_factory=lambda:injected)
        self.assertEqual(result['status'],default['status'])
        self.assertEqual(injected.apply_control.call_args_list,commands)
        samples=[]
        for folder in ('out','injected'):
            rows=[json.loads(s) for s in (fixture.root/folder/'samples.jsonl').read_text().splitlines()]
            samples.append(rows)
        # Wall runtime is not a simulation/control value; compare all other fields.
        for rows in samples:
            for row in rows:row.pop('wall_seconds')
        self.assertEqual(*samples)


class MetricsTests(unittest.TestCase):
    def rows(self):
        rows=[]
        for f in range(1,5):
            gt=truth(f,(f-1)*.05)
            ego=asdict(gt);ego['speed_mps']=1.;ego['position']['z_m']=(f-1)*.05
            rows.append(dict(simulation_frame=f,simulation_time_s=f*.05,gt=asdict(gt),
                localization=dict(status='INITIALIZING' if f==1 else 'READY',ego=None if f==1 else ego),
                gnss=dict(latitude=0,longitude=0,altitude=0,sensor_frame=f,arrival_sequence=f*2),
                imu=dict(sensor_frame=f,arrival_sequence=f*2+1,compass=0)))
        return rows

    def summary(self,rows,counts=None):
        return summarize(rows,[],Route([Point(0,0),Point(10,0)]),dict(counts=counts or dict(missing=0)))

    def test_2d_3d_same_pairs_different_altitude(self):
        summary,speeds=self.summary(self.rows())
        self.assertEqual(len(speeds),2)
        self.assertAlmostEqual(speeds[0]['speed_2d'],1.)
        self.assertAlmostEqual(speeds[0]['speed_3d'],math.sqrt(2))
        self.assertEqual(summary['performance_gate'],'NOT_SET')

    def test_metrics_do_not_mutate_evidence(self):
        rows=self.rows();original=copy.deepcopy(rows)
        summary,_=self.summary(rows)
        self.assertEqual(rows,original)
        self.assertEqual(summary['contract_status'],'PASS')
        self.assertAlmostEqual(summary['valid_state_ratio'],.75)

    def test_empty_not_success(self):
        self.assertEqual(self.summary([])[0]['contract_status'],'FAIL')

    def test_missing_not_hidden_by_valid_rows(self):
        self.assertEqual(self.summary(self.rows(),dict(missing=1))[0]['contract_status'],'FAIL')

    def test_heading_wrap(self):
        rows=self.rows();rows[-1]['gt']['yaw_rad']=math.pi-.01
        rows[-1]['localization']['ego']['yaw_rad']=-math.pi+.01
        summary,_=self.summary(rows)
        self.assertAlmostEqual(summary['heading_absolute_error_rad']['max'],.02)


if __name__=='__main__':unittest.main()

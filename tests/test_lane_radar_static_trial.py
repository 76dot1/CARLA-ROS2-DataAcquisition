"""Stationary entry point integration with explicit non-CARLA fixtures."""
import copy
import json
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

import test_lane_change_sensors as sensors
import test_m3_pi_session as sessions
from autonomy.adapters.lane_radar_static_trial import StaticRadarTrialAdapter
from autonomy.adapters.lane_change_sensor_adapter import LaneChangeSensorAdapter

entry=runpy.run_path(str(sensors.ROOT/'scripts/run_m3_lane_radar_static.py'))


def row_fixture():
    regions=[dict(region=k,status='UNKNOWN',returns=[]) for k in ('FRONT','SIDE','REAR')]
    return dict(sample=dict(clock=dict(frame=1,timestamp_s=.05),estimate=dict(ego=dict(speed_mps=0.)),
        raw_radar={'101':dict(stamp=dict(frame=1,timestamp_s=.05),detections=[])},
        report=dict(regions=regions,packets=[dict(status='VALID',reasons=[])])),
        evaluation_only=dict(safety_ok=True,ego=dict(planar_speed_mps=0.),target=None,
                             mount_readback={'101':{}},drift_xy_m=0.))


class StationaryTrialTests(unittest.TestCase):
    def test_assessment_empty_unknown_missing_and_target_correspondence(self):
        row=row_fixture();s=entry['summarize']([row],None)
        self.assertEqual(s['result'],'UNKNOWN_CONFIRMED');self.assertFalse(s['clearance_ready'])
        self.assertEqual(entry['summarize']([row],'REAR')['result'],'NOT_DETECTED')
        row['sample']['raw_radar']['101']['stamp']['frame']=0
        self.assertFalse(entry['summarize']([row],None)['data_valid'])
        row=row_fixture();point=dict(lane_relation='TARGET_RETURN',position_project=dict(x_m=0.,y_m=0.,z_m=0.))
        row['sample']['report']['regions'][2].update(status='RISK',returns=[point])
        row['evaluation_only']['target']=dict(vertices=[[-1,-1,-1],[1,1,1]])
        self.assertEqual(entry['summarize']([row],'REAR')['result'],'OBSERVED')
        point['position_project']['x_m']=10.
        self.assertEqual(entry['summarize']([row],'REAR')['result'],'NOT_DETECTED')

    def test_stationary_session_scope_path_and_single_attempt_budget(self):
        fixture=sessions.WiringTests();fixture.setUp()
        try:
            s=fixture.s;s.update(Scope='AUTHORIZED_LANE_RADAR_STATIC',Policy='lane_radar_static',RunId='m3lane-test-static-01')
            for key,suffix in [('Raw',''),('Checks','-checks'),('Server','-server')]:
                s[key]=str(fixture.root/'results/m3'/(s['RunId']+suffix))
            Path(s['Checks']).mkdir();sessions.dump(fixture.file,s)
            self.assertEqual(sessions.session.load_session(fixture.file),s)
            self.assertIn('run_m3_lane_radar_static.py',sessions.session.runner_arguments(s)[0])
            fixture.ready();sessions.session.admit_run(s)
            sessions.session.claim_budget(s,'runner')
            with self.assertRaisesRegex(ValueError,'BUDGET'):sessions.session.claim_budget(s,'runner')
            # Same proof as PI gate, real PS -File dispatch with only OS fixtures.
            self.assertEqual(fixture.ps('Close').returncode,0)
            s['UserReady']=False;sessions.dump(fixture.file,s)
            self.assertNotEqual(fixture.ps('Run').returncode,0)
            with self.assertRaisesRegex(ValueError,'AUTHORIZATION'):sessions.session.load_session(fixture.file)
        finally: fixture.doCleanups()

    def run_fixture(self,fail=False):
        called=[];plan,_,policy=entry['load_inputs']()
        configs=sensors.sensor_configs(policy,{'right_forward':'101','right_rear':'102'},'ego')
        class Adapter:
            def __init__(self,*args):self.configs=configs
            def connect(self,*args):called.append(('connect',args))
            def prepare(self,*args):return {}
            def set_target(self,s):called.append(('target',s));return {'station':s}
            def sample_collection(self):
                called.append(('sample',))
                if fail: raise RuntimeError('TEST_SENSOR_FAILURE')
                r=row_fixture()['sample']
                r['raw_radar']['102']=copy.deepcopy(r['raw_radar']['101'])
                r['report']['packets']*=2
                return r
            def evaluation_only(self):
                r=row_fixture()['evaluation_only']
                r['mount_readback']={v.sensor_id:dict(translation_m=v.mounting.translation_m,yaw_deg=v.mounting.rotation_deg[1]) for v in configs.values()}
                return r
            def emergency_brake(self):called.append(('brake',))
            def close(self):called.append(('close',));return {'ok':True}
        class Observer:
            def snapshot(self,*args,**kwargs):return {'fixture':True}
        namespace=entry['execute'].__globals__
        with tempfile.TemporaryDirectory() as tmp, patch.dict(namespace,validate_snapshot=lambda *a,**k:None,
                compare_snapshots=lambda *a,**k:{'ok':True}):
            out=Path(tmp)/'new'
            result=entry['execute'](out,Adapter,Observer)
            self.assertTrue((out/'result.json').exists())
            with self.assertRaises(FileExistsError):entry['execute'](out,Adapter,Observer)
        return called,result

    def test_four_scenes_one_adapter_no_drive_and_no_retry(self):
        calls,r=self.run_fixture()
        self.assertEqual([x[1] for x in calls if x[0]=='target'],[None,80.,60.,40.])
        self.assertEqual(calls.count(('sample',)),320)
        self.assertEqual(calls.count(('close',)),1)
        self.assertEqual(r['scenes'][0]['assessment']['result'],'UNKNOWN_CONFIRMED')
        self.assertTrue(all(s['assessment']['result']=='NOT_DETECTED' for s in r['scenes'][1:]))
        self.assertEqual(r['driving'],'NOT_RUN')

    def test_exception_brakes_closes_and_preserves_failure(self):
        calls,r=self.run_fixture(True)
        self.assertEqual(r['status'],'FAIL');self.assertIn('TEST_SENSOR_FAILURE',r['errors'][0])
        self.assertEqual(calls[-2:],[('brake',),('close',)])
        self.assertEqual(calls.count(('sample',)),1)

    def test_static_target_clearance_brake_and_owned_cleanup(self):
        plan,_,policy=entry['load_inputs']()
        a=StaticRadarTrialAdapter(Path('unused'),plan,policy)
        controls=[];destroyed=[];actors=[]
        def spawn(bp,t):
            actor=NS(id=123,apply_control=lambda c:controls.append(c),destroy=lambda:destroyed.append(123) or actors.clear() or True)
            actors.append(actor);return actor
        a._carla=NS(VehicleControl=lambda **kw:kw)
        a._vehicle=NS(get_transform=lambda:NS(location=NS(x=0.,y=0.),get_forward_vector=lambda:NS(x=1.,y=0.),get_right_vector=lambda:NS(x=0.,y=1.)))
        a._road_map=NS(get_waypoint_xodr=lambda road,lane,s:NS(road_id=road,lane_id=lane,section_id=0,is_junction=False,
            transform=NS(location=NS(x=s-60.,y=3.5,z=0.))))
        a._world=NS(get_blueprint_library=lambda:NS(find=lambda _:NS(set_attribute=lambda *args:None)),
                    try_spawn_actor=spawn,get_actors=lambda:actors)
        for station in (80.,60.,40.):
            record=a.set_target(station);self.assertGreater(record['conservative_lateral_clearance_m'],1.5)
        with patch.object(LaneChangeSensorAdapter,'close',return_value={'ok':True}):result=a.close()
        self.assertEqual(len(destroyed),3);self.assertTrue(result['ok'])
        self.assertTrue(all(c['throttle']==0 and c['brake']==1 for c in controls))
        a._world.try_spawn_actor=lambda *args:None
        with self.assertRaisesRegex(RuntimeError,'SPAWN_FAILED'):a.set_target(80.)


if __name__=='__main__':unittest.main()

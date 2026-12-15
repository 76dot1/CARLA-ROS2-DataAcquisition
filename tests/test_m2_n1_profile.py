"""C4 profile plumbing only; no simulator, tuning or new noise definition."""
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import run_m2_closed_loop as cli
from autonomy.adapters.m2_control_adapter import M2ControlAdapter
from autonomy.controller import Controller
from autonomy.m2_closed_loop import localization_metrics
from autonomy.m2_readiness import SensorControlDryRun
from autonomy.route import Route
from autonomy.sensor_coordinates import MapGeoReference,PROFILE
from autonomy.sensor_contract import SimulationClock
from autonomy.shadow_profiles import attributes,specification
from autonomy.types import Point
from test_m1_session import snapshot
from test_m2_readiness import assessment,provider,feed,FROZEN


def n1_metric():
    data=json.loads((ROOT/'docs/M2_B2_EVIDENCE_2026-09-17.json').read_text(encoding='utf-8'))
    return next(r['metrics'] for r in data['records'] if r['dataset']=='holdout' and r['profile']=='N1')


class N1ProfileTests(unittest.TestCase):
    def test_b2_canonical_noise_and_unchanged_seed_selection(self):
        metric=n1_metric()
        self.assertEqual(metric['noise'],specification('N1',1042))
        for kind in ('gnss','imu'):
            selected=attributes('N1',kind,2042)
            self.assertEqual(selected,{**metric['noise']['raw'][kind],'noise_seed':'2042'})
        self.assertEqual(specification('N1',2042)['compass_noise'],metric['noise']['compass_noise'])

    def test_matching_n1_holdout_required_and_frozen_limits_unchanged(self):
        metric=n1_metric()
        self.assertTrue(assessment(metric,profile='N1').passed)
        self.assertFalse(assessment(metric,profile='N0').passed)
        self.assertFalse(assessment(metric,profile='N2').passed)
        metric['speed']['2D']['all']['mae']=.15001
        self.assertFalse(assessment(metric,profile='N1').passed)

    def test_n1_ready_and_first_missing_still_aborts(self):
        h=SensorControlDryRun(provider(),Route([Point(0,0),Point(90,0)]),Controller(),
            assessment(n1_metric(),profile='N1'),FROZEN,SimulationClock(0.,0))
        self.assertEqual(feed(h,1).decision.state,'INITIALIZING')
        self.assertEqual(feed(h,2).decision.state,'READY')
        result=h.step(None,None,SimulationClock(.15,3))
        self.assertEqual(result.decision.state,'ABORT');self.assertIsNone(result.cruise_command)
        self.assertEqual(result.protective_command.brake,1)
        with self.assertRaises(ValueError):
            SensorControlDryRun(provider(),Route([Point(0,0),Point(90,0)]),Controller(),
                replace(assessment(),profile='N2'),FROZEN,SimulationClock(0.,0))

    def test_actual_prepare_passes_attributes_and_records_inventory(self):
        for profile, seed in (('N0',2042),('N1',2042),('N1',3042),('N1',4042)):
            with self.subTest(profile=profile),tempfile.TemporaryDirectory() as tmp:
                a=M2ControlAdapter(Path(tmp)/'sensors',profile=profile,seed=seed)
                blueprints={};sensors=[]
                def find(name):
                    bp=Mock();bp.values={};bp.has_attribute.return_value=True
                    bp.set_attribute.side_effect=lambda k,v:bp.values.update({k:v})
                    blueprints[name]=bp;return bp
                def spawn(bp,*args,**kwargs):
                    actor=Mock(id=len(sensors)+1,attributes=dict(bp.values));sensors.append(actor);return actor
                a._world=Mock();a._world.get_blueprint_library.return_value.find.side_effect=find
                a._world.spawn_actor.side_effect=spawn;a._road_map=Mock(name='road')
                a._road_map.name='Town02';a._carla=Mock();a._vehicle=Mock()
                geo=MapGeoReference(0,0,'Town02',PROFILE)
                with patch('autonomy.adapters.m1_adapter.CarlaAdapter.prepare',return_value={}),patch(
                    'autonomy.adapters.m2_control_adapter.MapGeoReference.from_opendrive',return_value=geo):
                    try:a.prepare({},0,True)
                    finally:
                        if a.tap:a.tap.close()
                saved=json.loads((Path(tmp)/'sensors/sensor-settings.json').read_text())
                self.assertEqual(saved['noise_spec'],specification(profile,seed))
                for kind,actor in zip(('gnss','imu'),sensors):
                    self.assertEqual(actor.attributes,attributes(profile,kind,seed))
                    actor.listen.assert_called_once()
                with self.assertRaises(ValueError):M2ControlAdapter(Path(tmp)/'blocked',profile='N2')

    def test_entry_factory_and_metadata_receive_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            observer=Mock(events=[]);before=snapshot();before['settings']['fixed_delta_seconds']=None
            observer.snapshot.side_effect=[before,before];adapter=Mock();adapter.close.return_value={'ok':True}
            with patch.object(cli,'assess_entry',return_value=assessment(n1_metric(),profile='N1')) as entry,patch.object(
                cli,'M2ControlAdapter',return_value=adapter) as factory,patch.object(cli,'drive',side_effect=RuntimeError('offline stop')):
                out=Path(tmp)/'trial';result=cli.execute('offline',out,profile='N1',observer=observer)
            self.assertEqual(entry.call_args.kwargs,{'profile':'N1'})
            self.assertEqual(entry.call_args.args[1],ROOT/'results/m2/m2b2-holdout-N1-analysis/metrics.json')
            factory.assert_called_once_with(out/'sensors',profile='N1',seed=2042)
            self.assertEqual(result['noise_spec'],specification('N1',2042))
            self.assertEqual(result['condition']['profile'],'N1')
            self.assertEqual(result['status'],'FAIL');self.assertEqual(result['errors'][0]['message'],'offline stop')

    def test_metadata_only_metrics_change_and_cli_profile(self):
        args=([],{'counts':{},'unconsumed_callback_count':0},{},{},False)
        n0=localization_metrics(*args);n1=localization_metrics(*args,profile='N1')
        self.assertEqual({**n0,'noise':{'profile':'N1','seed':2042}},n1)
        with patch.object(sys,'argv',['run','--host','offline','--output','unused','--profile','N1']),patch.object(
            cli,'execute',return_value={'status':'FIRST_RUN_PASS'}) as run:
            self.assertEqual(cli.main(),0)
            run.assert_called_once_with('offline',Path('unused'),offset=0,profile='N1',seed=2042)

    def test_seed_cli_metadata_and_factory_propagation(self):
        for seed in (3042,4042):
            with self.subTest(seed=seed),tempfile.TemporaryDirectory() as tmp:
                observer=Mock(events=[]);before=snapshot();before['settings']['fixed_delta_seconds']=None
                observer.snapshot.side_effect=[before,before];adapter=Mock();adapter.close.return_value={'ok':True}
                with patch.object(cli,'assess_entry',return_value=assessment(n1_metric(),profile='N1')),patch.object(
                    cli,'M2ControlAdapter',return_value=adapter) as factory,patch.object(cli,'drive',side_effect=RuntimeError('offline stop')):
                    out=Path(tmp)/'trial';result=cli.execute('offline',out,profile='N1',seed=seed,observer=observer)
                factory.assert_called_once_with(out/'sensors',profile='N1',seed=seed)
                self.assertEqual(result['condition']['seed'],seed)
                self.assertEqual(result['noise_spec'],specification('N1',seed))
                for kind in ('gnss','imu'):
                    self.assertEqual(attributes('N1',kind,seed),{**attributes('N1',kind,2042),'noise_seed':str(seed)})
                args=([],{'counts':{},'unconsumed_callback_count':0},{},{},False)
                self.assertEqual(localization_metrics(*args,profile='N1',seed=seed)['noise'],{'profile':'N1','seed':seed})
                with patch.object(sys,'argv',['run','--host','offline','--output','unused','--profile','N1','--seed',str(seed)]),patch.object(
                    cli,'execute',return_value={'status':'FIRST_RUN_PASS'}) as run:
                    self.assertEqual(cli.main(),0)
                    run.assert_called_once_with('offline',Path('unused'),offset=0,profile='N1',seed=seed)

    def test_invalid_seed_rejected_before_api(self):
        for seed in (-1,2147483648,True,1.5,'3042'):
            with self.subTest(seed=seed),tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp)/'blocked';observer=Mock()
                with self.assertRaises(ValueError):cli.execute('offline',out,seed=seed,observer=observer)
                with self.assertRaises(ValueError):M2ControlAdapter(out,seed=seed)
                self.assertFalse(out.exists());observer.snapshot.assert_not_called()

    def test_n1_offsets_and_n2_rejected_before_api_or_output(self):
        for profile,offset in [('N1',.5),('N1',-.5),('N2',0),('unknown',0)]:
            with self.subTest(profile=profile,offset=offset),tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp)/'no';observer=Mock()
                with self.assertRaises(ValueError):cli.execute('offline',out,profile=profile,offset=offset,observer=observer)
                self.assertFalse(out.exists());observer.snapshot.assert_not_called()


if __name__=='__main__':unittest.main()

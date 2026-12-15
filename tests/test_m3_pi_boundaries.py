"""Additional real-module boundaries; all external measurements are synthetic."""
from dataclasses import asdict,replace
import copy,io,json,math,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from autonomy.adapters.pi_straight_adapter import StraightPIAdapter,physics_record
from autonomy.adapters.m3_rgb_positive import EmptyRoadRgbAdapter
from autonomy.controller import Controller
from autonomy.localization import SensorEgoProvider,TimingPolicy
from autonomy.sensor_coordinates import MapGeoReference,PlanarMount,PROFILE
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Point,Source,Stamp,EgoState,Behavior,MotionTarget
from autonomy.m3_pi_straight import make_control,digest
from autonomy.m3_pi_metrics import evaluate_rows,compare_runs
from pi_straight_support import ROOT,load,metric_rows,metric_result,Adapter,Observer,runner
from test_m2_localization import measurements

class BoundaryTests(unittest.TestCase):
    def test_full_physics_record_and_nonfinite_block(self):
        p=SimpleNamespace(mass=1600.,torque_curve=[SimpleNamespace(x=1000.,y=500.)],
                          wheels=[SimpleNamespace(radius=35.,damping_rate=.25)],use_sweep_wheel_collision=False)
        r=physics_record(p)
        self.assertEqual(r['torque_curve'],[dict(x=1000.,y=500.)])
        self.assertEqual(r['wheels'][0]['damping_rate'],.25)
        p.mass=float('nan')
        with self.assertRaises(ValueError):physics_record(p)

    def test_actual_adapter_localization_to_real_controller_without_gt(self):
        class SensorBoundary(StraightPIAdapter):
            def __init__(self):
                self.provider=SensorEgoProvider(MapGeoReference(0,0,'synthetic',PROFILE),PlanarMount(),TimingPolicy(.1,.1))
                self.sensor_log=io.StringIO();self.frame=0
            def advance_sensors(self):
                self.frame+=1;clock=SimulationClock(self.frame*.05,self.frame)
                p=doc['route'][0];yaw=p['yaw_rad'];d=(self.frame-1)*.25
                g,i=measurements(self.frame,clock.timestamp_s,Point(p['x_m']+d*math.cos(yaw),p['y_m']+d*math.sin(yaw)),yaw)
                return clock,g,i,dict(collector_violation=False)
            def events(self):return []
            def evaluation_ego(self):raise AssertionError('GT_NOT_A_LOCALIZATION_INPUT')
        doc=load('config/m3_pi_straight_route.json');a=SensorBoundary()
        _,ego=a._sensor_step(initialization=True);self.assertIsNone(ego)
        clock,ego=a.control_sensor_step();self.assertAlmostEqual(ego.speed_mps,5.,places=5)
        self.assertEqual(ego.stamp.source,Source.DERIVED)
        control=make_control(doc,dict(wheelbase_m=2.86,max_steer_rad=.7,front_bumper_m=2.44),load('config/m3_pi_straight_baseline.json'))
        command,row=control.step(ego,{},clock)
        self.assertEqual(row['sensor_speed_mps'],ego.speed_mps)
        self.assertGreater(command.throttle,0.)
        self.assertIs(StraightPIAdapter._request_tick,EmptyRoadRgbAdapter._request_tick)

    def test_real_adapter_supervision_cannot_ignore_signal_or_traffic(self):
        class Actors:
            def __init__(self,extra=False):self.extra=extra
            def filter(self,name):
                if name=='vehicle.*':return [SimpleNamespace(id=1)]+([SimpleNamespace(id=2)] if self.extra else [])
                if name=='walker.*':return []
                raise AssertionError(name)
        class Vehicle:
            id=1
            def is_at_traffic_light(self):return signal
        for signal,extra in ((True,False),(False,True)):
            a=object.__new__(StraightPIAdapter);a._vehicle=Vehicle();actors=Actors(extra)
            a._world=SimpleNamespace(get_actors=lambda:actors)
            with self.assertRaises(RuntimeError):a.on_tick_snapshot()

    def test_saved_baseline_first_171_rows_keep_167_commands(self):
        folder=ROOT/'results/m3/m3urban-20261010-endpoint-01'
        env=json.loads((folder/'result.json').read_text())['environment']
        controller=Controller(env['wheelbase_m'],env['max_steer_rad'])
        inputs={r['frame']:r['ego'] for r in (json.loads(line) for line in (folder/'signal-ticks.jsonl').read_text().splitlines())}
        def stamp(x):return Stamp(Source(x['source']),x['timestamp_s'],x['frame'],x['valid'])
        count=0
        rows=[json.loads(line) for line in (folder/'control.jsonl').read_text().splitlines()][:171]
        for row in rows:
            if row['mode']=='STARTUP':continue
            e=inputs[row['frame']];t=row['target']
            ego=EgoState(Point(**e['position']),e['speed_mps'],e['yaw_rad'],stamp(e['stamp']))
            target=MotionTarget(Point(**t['target']) if t['target'] else None,t['speed_mps'],t['stop_required'],Behavior(t['behavior']),tuple(t['reasons']),stamp(t['stamp']))
            cmd=asdict(controller.step(ego,target,.05))
            for key in ('steer','throttle','brake'):self.assertAlmostEqual(cmd[key],row['command'][key],delta=1e-12)
            self.assertEqual(cmd['stamp'],row['command']['stamp']);count+=1
        self.assertEqual(count,167)

    def test_pair_compare_new_matching_manifest_and_mismatch(self):
        c=load('config/m3_pi_straight_criteria.json');rows=metric_rows([0.]+[20.]*301)
        br=metric_result('baseline');cr=metric_result()
        state=rows[0]['sensor_ego'];truth=rows[0]['evaluation_only']['ego']
        for r in (br,cr):
            r.update(route_sha256='same',criteria_sha256=digest(c),source_manifest={'same':'hash'},
                environment={k:1 for k in ('wheelbase_m','max_steer_rad','physics','body_corners','settings','weather','client_version','server_version')},
                initial_state=dict(sensor=state,gt=truth),controller_initial=dict(integral=0.,previous_target=None))
        a=evaluate_rows(rows,br,c);b=evaluate_rows(rows,cr,c)
        self.assertEqual(compare_runs(a,b,br,cr,c)['status'],'OFFLINE_SYNTHETIC_PASS')
        for key in ('route_sha256','criteria_sha256','source_manifest'):
            bad=copy.deepcopy(cr);bad[key]='wrong'
            self.assertEqual(compare_runs(a,b,br,bad,c)['status'],'NOT_COMPARABLE')
        bad=copy.deepcopy(cr);bad['controller_initial']['integral']=1.
        self.assertIn('CONTROLLER_NOT_RESET',compare_runs(a,b,br,bad,c)['reasons'])

    def test_gt_speed_difference_cannot_change_applied_sensor_commands(self):
        class ChangedGT(Adapter):
            def evaluation_ego(self):
                gt=super().evaluation_ego()
                return replace(gt,speed_mps=gt.speed_mps+1.) if 120<=self.frame<=130 else gt
        histories=[]
        for factory in (Adapter,ChangedGT):
            with tempfile.TemporaryDirectory() as td:
                out=Path(td)/'trial';r=runner.execute(out,ROOT/'config/m3_pi_straight_baseline.json',adapter_factory=factory,observer_factory=Observer,display=None)
                self.assertEqual(r['status'],'OFFLINE_SYNTHETIC_COMPLETE')
                histories.append([json.loads(x)['command'] for x in (out/'control.jsonl').read_text().splitlines()])
        self.assertEqual(histories[0],histories[1])

if __name__=='__main__':unittest.main()

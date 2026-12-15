"""Source-frame diagnosis, with real selection/association/writers and no model."""
import json, tempfile, unittest
from pathlib import Path
from dataclasses import asdict, replace
from types import SimpleNamespace as NS
from unittest.mock import patch

from autonomy.m3_sensor_lead import select_lead,route_identity,LeadCandidate,LeadPoint
from autonomy.m3_lead_loss_evidence import LeadLossEvidence
from autonomy.m3_detector_scheduler import ScheduledResult
from autonomy.m3_raw_writer import RawWriter,RAW_BYTES
from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
from autonomy.adapters.m3_combined_red_adapter import RedCombinedAdapter
from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.m3_vehicle_detection import RawDetection
from autonomy.route import Route
from autonomy.types import Point,Stamp,Source
from autonomy.sensor_contract import SimulationClock
import test_m3_sensor_lead as leadtests
import test_m3_combined_red as redtests
import test_m3_radar_camera as associationtests
import test_m3_detector_scheduler as schedulingtests
from test_m3_shadow_collector import configs,rgb
from test_m3_radar_startup import gate
from test_m1_session import snapshot

ROOT=Path(__file__).resolve().parents[1]

def scheduled(frame):
    d=associationtests.detection(frame).detection
    d=replace(d,raw_detections=(RawDetection((1.,.5,3.,1.5),'car',.9,2),))
    return ScheduledResult(d,1.,2.,3.,1.,SimulationClock(frame*.05,frame),0,0.,3.)


class TracingTests(unittest.TestCase):
    def setUp(self):
        self.f=leadtests.SensorLeadTests();self.f.setUp()

    def test_identical_selection_all_actual_branches(self):
        f=self.f;frame=replace(f.frame,points=f.frame.points*3)
        cases=[frame,replace(frame,candidates=()),replace(frame,points=()),
            replace(frame,points=frame.points[:5]),replace(frame,velocity_eligible=False),
            replace(frame,radar=None),replace(frame,failure='DETECTOR_FAILURE'),
            replace(frame,candidates=(replace(frame.candidates[0],confidence=.09),)),
            replace(frame,candidates=(replace(frame.candidates[0],confidence=float('nan')),)),
            replace(frame,points=(LeadPoint((20.,4.,0.),0.,(0,),False),)*6),
            replace(frame,points=(LeadPoint((float('nan'),0.,0.),0.,(0,),False),)*6)]
        for case in cases:
            with self.subTest(case=case):
                trace={};off=f.choose(case,minimum_support=6);on=f.choose(case,minimum_support=6,trace=trace)
                self.assertEqual(off,on)
                json.loads(json.dumps(trace,allow_nan=False))
        for trace in (None,{}):
            with self.assertRaises(ValueError):f.choose(frame,minimum_support=0,trace=trace)

    def test_nonempty_rejection_support_boundary_and_not_evaluated(self):
        f=self.f
        for n in (5,6):
            t={};r=f.choose(replace(f.frame,points=(f.frame.points[0],)*n),minimum_support=6,trace=t)
            c=t['candidates'][0]
            self.assertEqual(n,c['support']['count']);self.assertEqual(6,c['support']['minimum'])
            self.assertEqual(n>=6,r.observation.exists)
            self.assertEqual('SELECTED' if n==6 else 'INSUFFICIENT_SUPPORT',c['stage'])
            if n==5:self.assertEqual('NOT_EVALUATED',c['route_projection'])
        t={};f.choose(replace(f.frame,points=()),trace=t)
        self.assertEqual('NO_RADAR',t['candidates'][0]['stage'])
        t={};f.choose(replace(f.frame,points=(LeadPoint((20,4,0),0,(0,),False),)*6),trace=t,minimum_support=6)
        self.assertEqual('ROUTE_REJECTED',t['candidates'][0]['stage'])
        self.assertGreater(t['candidates'][0]['route_projection']['projection']['distance'],1.75)
        self.assertEqual('NOT_EVALUATED',t['candidates'][0]['route_projection']['distance_within'])

    def test_trace_does_not_repeat_projection_or_selection(self):
        f=self.f
        frame=replace(f.frame,points=f.frame.points*3)
        counts=[]
        for trace in (None,{}):
            with patch.object(f.route,'project',wraps=f.route.project) as calls:
                f.choose(frame,minimum_support=6,trace=trace)
                counts.append(calls.call_count)
        self.assertEqual(counts[0],counts[1])

    def test_eligible_not_selected_and_tie_order_identical(self):
        f=self.f
        frame=replace(f.frame,candidates=(LeadCandidate(3,'VEHICLE',.9,(0,0,10,10)),LeadCandidate(1,'VEHICLE',.9,(0,0,10,10))),
            points=(LeadPoint((22,0,0),-1,(1,3),True),)*6)
        t={};r=f.choose(frame,minimum_support=6,trace=t)
        self.assertEqual(r,f.choose(frame,minimum_support=6));self.assertEqual(1,r.candidate_index)
        self.assertEqual('TIE_BREAK',t['candidates'][0]['selection_reason'])

    def test_association_filters_are_the_real_branch_and_optional(self):
        from autonomy.m3_radar_camera import RadarCameraShadow
        d=associationtests.detection(100,boxes=((1.,.5,3.,1.5),(1.,.5,3.,1.5)),confidences=(.09,.10))
        g=gate();p=associationtests.packet(100);v=g.push(p,clock=SimulationClock(5.,100)).radar_velocity
        a=RadarCameraShadow('session-a',*configs());saved=[]
        off=a._associate(d.detection,(p,v))
        a.candidate_trace_sink=lambda f,rows:saved.extend(rows)
        on=a._associate(d.detection,(p,v));self.assertEqual(off,on)
        self.assertEqual(['CONFIDENCE_FILTERED','ASSOCIATION_INPUT'],[r['stage'] for r in saved])
        def broken(*args):raise OSError('DIAGNOSTIC_ONLY')
        a.candidate_trace_sink=broken;self.assertEqual(off,a._associate(d.detection,(p,v)))
        self.assertEqual(1,len(a.candidate_trace_errors))


class DiagnosticAdapter(redtests.RedScriptedAdapter):
    """External server/model replaced; production association/select/apply/writer."""
    def prepare(self,cfg):
        result=super().prepare(cfg)
        self._carla.Location=lambda **kw:NS(**kw)
        self._road_map=NS(get_waypoint=lambda loc:NS(lane_width=4.,road_id=15,lane_id=1))
        self.perception_payload=json.loads((ROOT/self.scenario['perception_route_file']).read_text())
        self.corners=[(x,y,z) for x in (-2.,2.) for y in (-1.,1.) for z in (0.,1.)]
        (self.front_folder/'config.json').write_text(json.dumps({'bounding_box_corners':self.corners}))
        self.on_front_configs(configs());self.test_gate=gate(self.output.name,configs())
        self.results=[];self.scheduler=NS(results=lambda:tuple(self.results),completion_observer_errors=[])
        return result

    def configure_sensor_lead(self,route):
        self.test_route=route
        RedCombinedAdapter.configure_sensor_lead(self,route)

    def control_sensor_step(self):
        clock,ego=super().control_sensor_step();f=clock.frame-1
        e=replace(ego,stamp=Stamp(Source.DERIVED,f*.05,f,True))
        p=rgb(f);result=scheduled(f)
        self.lead_loss_evidence.completed(p,result)
        count=5 if self.cycle==6 else 6
        radar=associationtests.packet(f,points=(associationtests.packet(f).detections[0],)*count)
        valid=self.test_gate.push(radar,clock=clock).radar_velocity
        self.association.retain(radar,valid,clock=clock);self.results.append(result)
        M3DetectorAdapter.consume_sensor_lead(self,e,clock)
        return clock,ego


class BundleTests(unittest.TestCase):
    def test_real_runner_loss_source_not_control_and_cleanup_before_write(self):
        self.run_case()

    def test_rgb_write_error_secondary_primary_survives(self):
        self.run_case(fail='rgb')

    def test_trace_write_error_secondary_primary_survives(self):
        self.run_case(fail='trace')

    def run_case(self,fail=None):
        m=redtests.RedTests().module();instances=[]
        def factory(*args,**kwargs):
            a=DiagnosticAdapter(*args,**kwargs);instances.append(a);return a
        s=snapshot();s['settings']['fixed_delta_seconds']=None
        class Observer:
            def snapshot(self,host):return s
        original=RawWriter.__call__;open_original=Path.open
        def writer(w,p):
            self.assertTrue(instances[0].closed)
            self.assertGreaterEqual(instances[0].safety_count,2)
            if fail=='rgb':raise OSError('INJECTED_RGB_WRITE')
            return original(w,p)
        def open_file(p,*args,**kwargs):
            if fail=='trace' and p.parent.name=='lead-loss' and p.suffix=='.json':raise OSError('INJECTED_TRACE_WRITE')
            return open_original(p,*args,**kwargs)
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'run'
            with patch.object(m,'CombinedAdapter',factory),patch.object(m,'SessionObserver',Observer),patch.object(RawWriter,'__call__',writer),patch.object(Path,'open',open_file),patch('autonomy.adapters.m3_detector_adapter.select_lead',wraps=select_lead) as selector:
                r=m.execute(out,'offline','NO_MODEL',ROOT/'config/m3_combined_red_scenario.json')
            self.assertEqual(7,selector.call_count)
            self.assertEqual('FAIL',r['status']);self.assertIn('RED_EXPERIMENT_LEAD_UNOBSERVED',r['errors'][0])
            self.assertIs(DiagnosticAdapter.apply_control,CarlaAdapter.apply_control)
            self.assertEqual(6,r['completed_control_cycles']);self.assertEqual(r,json.loads((out/'result.json').read_text()))
            bundle=r['lead_loss_evidence'];self.assertEqual(2006,bundle['loss']['source_frame']);self.assertEqual(2007,bundle['loss']['control_frame'])
            self.assertEqual(2005,bundle['loss']['last_valid_source'])
            self.assertFalse((out/'lead-loss/00002007.bgra').exists())
            if fail:self.assertTrue(bundle['secondary_errors']);return
            for f in (2005,2006):
                self.assertEqual(rgb(f).payload,(out/f'lead-loss/{f:08d}.bgra').read_bytes())
                data=json.loads((out/f'lead-loss/{f:08d}.json').read_text())
                self.assertEqual(f,data['detector']['detection']['origin']['stamp']['frame'])
                self.assertEqual(f,data['association']['radar_frame'])
                self.assertEqual(f,data['sensor_ego']['stamp']['frame'])
                self.assertEqual(data['selector_trace']['route']['sha256'],data['context']['actual_selector_route']['sha256'])
                self.assertGreater(data['selector_trace']['route']['length_m'],data['context']['control_route']['length_m']+10)
                c=data['selector_trace']['candidates'][0]
                self.assertEqual('INSUFFICIENT_SUPPORT' if f==2006 else 'SELECTED',c['stage'])
            control=json.loads((ROOT/'config/m3_combined_road15_route.json').read_text())['route']
            expected=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in control])
            self.assertEqual(expected.length,instances[0].test_route.length)
            self.assertLessEqual(sum(p.stat().st_size for p in (out/'lead-loss').iterdir()),LeadLossEvidence.disk_reserve)

    def test_bounded_history_pins_previous_valid_and_no_io_until_finalize(self):
        d=LeadLossEvidence('session')
        for f in range(100,120):
            packet=rgb(f);d.completed(packet,scheduled(f))
            if f==100:d.last_valid=f
            self.assertIs(d.frames[f]['packet'].payload,packet.payload)
            self.assertLessEqual(len(d.frames),4)
        d.pin_loss(119,120,'LOSS');kept=tuple(d.frames)
        d.completed(rgb(121),scheduled(121));self.assertEqual(kept,tuple(d.frames))
        self.assertEqual((119,100),d.pinned[:2]);self.assertLessEqual(d.peak_rgb_bytes,4*RAW_BYTES)
        self.assertLessEqual(d.disk_reserve,5*RAW_BYTES)

    def test_scheduler_real_publication_retains_original_packet_without_reinference(self):
        fixture=schedulingtests.DetectorSchedulerTests();self.addCleanup(fixture.doCleanups)
        s,b=fixture.make();d=LeadLossEvidence('session');s.completion_observer=d.completed
        packet=rgb(101);fixture.submit(s,101,packet=packet);self.assertTrue(s.wait_idle(3))
        self.assertIs(packet,d.frames[101]['packet']);self.assertEqual([10,10,101],b.calls)
        self.assertEqual(1,len(s.results()))

    def test_metadata_budget_and_method_are_explicit_errors_not_stringified(self):
        f=leadtests.SensorLeadTests();f.setUp();trace={};chosen=f.choose(trace=trace)
        for bad,reason in [({'callable':self.run_case},'TypeError'),({'large':'x'*(512*1024)},'BUDGET')]:
            d=LeadLossEvidence('session');d.context=bad
            d.completed(rgb(20),scheduled(20));d.selected(f.frame,f.ego,{},trace,chosen)
            self.assertIsNone(d.frames[20]['metadata']);self.assertTrue(any(reason in e for e in d.errors))
            d.pin_loss(20,21,'PRIMARY')
            with tempfile.TemporaryDirectory() as folder:
                report=d.finalize(Path(folder)/'bundle')
                self.assertEqual('PRIMARY',report['loss']['primary_reason'])
                self.assertEqual('METADATA_NOT_CAPTURED',report['missing'][0]['reason'])
                self.assertTrue(report['saved']);self.assertFalse(report['saved'][0]['metadata_saved'])

    def test_failure_source_evicted_is_missing_not_replaced(self):
        d=LeadLossEvidence('session')
        for f in range(10,20):d.completed(rgb(f),scheduled(f))
        d.pin_loss(10,20,'LOSS')
        with tempfile.TemporaryDirectory() as folder:
            report=d.finalize(Path(folder)/'bundle')
            self.assertIn(dict(frame=10,reason='SOURCE_NOT_RETAINED'),report['missing'])
            self.assertFalse((Path(folder)/'bundle/00000010.bgra').exists())

    def test_actual_red_load_seam_only_attaches_observer_after_existing_warmup(self):
        from autonomy.adapters.m3_combined_adapter import CombinedAdapter
        with tempfile.TemporaryDirectory() as folder:
            a=RedCombinedAdapter(Path(folder),{},{},{})
            def external(owner,weights,*,inference_resolution=384):
                self.assertEqual(384,inference_resolution)
                owner.scheduler=NS(completion_observer=None)
            try:
                with patch.object(CombinedAdapter,'load_and_warm',external):a.load_and_warm('NO_MODEL')
                self.assertEqual(a.lead_loss_evidence.completed,a.scheduler.completion_observer)
            finally:a.finish_observer()

if __name__=='__main__':unittest.main()

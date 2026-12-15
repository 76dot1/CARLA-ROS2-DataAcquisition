"""Offline real-thread scheduling tests; no ML packages, simulator or models."""
import ast
from dataclasses import replace
from pathlib import Path
from threading import Event, Lock, Thread, get_ident
from time import monotonic
import unittest

from autonomy.m3_detector_scheduler import DetectorScheduler, SchedulingPolicy, FrameStatus
from autonomy.m3_vehicle_detection import CandidatePolicy, DetectionBatch, DetectorMetadata, RawDetection
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Source
from test_m3_shadow_collector import collector, configs, radar, rgb


META = DetectorMetadata('fake', 'scheduler-test', 'cpu', '1', 'no-weight')
CANDIDATE = CandidatePolicy('test-collection', (('car','VEHICLE'),), .05, 'RGB', 32, 4)
POLICY = SchedulingPolicy(2, .05, 32, 8, 8)


def clock(frame):
    return SimulationClock(frame * .05, frame)


class Backend:
    metadata = META

    def __init__(self, block_frame=None, handler=None):
        self.block_frame, self.handler = block_frame, handler
        self.started, self.release = Event(), Event()
        self.calls, self.threads = [], []
        self.lock = Lock()
        self.active = self.peak = 0

    def detect(self, image):
        with self.lock:
            self.active += 1
            self.peak = max(self.peak, self.active)
            self.calls.append(image.origin.stamp.frame)
            self.threads.append(get_ident())
        try:
            if image.origin.stamp.frame == self.block_frame:
                self.started.set()
                if not self.release.wait(3):
                    raise TimeoutError('Test latch was not released')
            if self.handler and image.origin.stamp.frame >= 100:
                return self.handler(image)
            return DetectionBatch('SUCCESS', image.origin, META, (), True)
        finally:
            with self.lock:
                self.active -= 1


class DetectorSchedulerTests(unittest.TestCase):
    def make(self, backend=None, *, anchor=101, policy=POLICY, candidate=CANDIDATE, armed=True):
        b = backend or Backend()
        s = DetectorScheduler(configs()[0], b, candidate, policy)
        self.addCleanup(lambda: (b.release.set(), s.finish(3)))
        if armed:
            s.start_warmup(rgb(10), clock=clock(10), iterations=2)
            self.assertTrue(s.wait_warmed(3))
            s.arm(clock(anchor))
        return s, b

    def submit(self, s, frame, *, packet=None, current=None):
        return s.submit(packet or rgb(frame), clock=clock(current or frame))

    def complete(self, s, frame):
        self.assertEqual(FrameStatus.QUEUED, self.submit(s,frame).status)
        self.assertTrue(s.wait_idle(3))

    def blocked(self, *, policy=POLICY):
        s,b = self.make(Backend(block_frame=101), policy=policy)
        self.submit(s,101)
        self.assertTrue(b.started.wait(3))
        return s,b

    def test_nominal_camera20_detector10(self):
        s,b=self.make()
        for f in range(101,121):
            event=self.submit(s,f)
            self.assertEqual(FrameStatus.QUEUED if (f-101)%2==0 else FrameStatus.NOT_SCHEDULED,event.status)
            self.assertTrue(s.wait_idle(3))
        summary=s.finish(3)
        self.assertEqual((20.,10.),(summary['camera_hz'],summary['nominal_detector_hz']))
        self.assertEqual((20,10,10),(summary['counts']['camera_frames'],summary['counts']['eligible'],summary['counts']['processed']))
        self.assertEqual(list(range(101,121,2)),b.calls[2:])

    def test_result_production_monotonic_after_inference(self):
        s,_=self.make()
        self.complete(s,101)
        r=s.results()[0]
        self.assertLessEqual(r.enqueued_monotonic_s,r.inference_start_monotonic_s)
        self.assertLessEqual(r.inference_end_monotonic_s,r.produced_monotonic_s)
        self.assertLessEqual(r.produced_monotonic_s,monotonic())
        self.assertEqual(101,r.detection.origin.stamp.frame)

    def test_even_arm_anchor_not_global_odd(self):
        s,b=self.make(anchor=200)
        for f in range(200,206):
            self.submit(s,f);self.assertTrue(s.wait_idle(3))
        self.assertEqual([200,202,204],b.calls[2:])

    def test_gap_does_not_shift_cadence(self):
        s,b=self.make()
        self.complete(s,101)
        self.assertEqual(FrameStatus.NOT_SCHEDULED,self.submit(s,104).status)
        self.complete(s,107)
        self.assertEqual([101,107],b.calls[2:])

    def test_callback_arrival_count_does_not_define_eligibility(self):
        s,b=self.make()
        self.assertEqual(FrameStatus.NOT_SCHEDULED,self.submit(s,102).status)
        self.complete(s,103)
        self.assertEqual([103],b.calls[2:])

    def test_pre_arm_measurement_not_scheduled(self):
        s,b=self.make()
        e=self.submit(s,99,current=101)
        self.assertEqual((FrameStatus.NOT_SCHEDULED,'BEFORE_ARM_FRAME'),(e.status,e.reason))
        self.assertEqual(2,len(b.calls))

    def test_idle_worker_executes_off_submit_thread(self):
        caller=get_ident();s,b=self.make();self.complete(s,101)
        self.assertEqual(1,len(set(b.threads)))
        self.assertNotIn(caller,b.threads)
        self.assertEqual(1,b.peak)

    def test_source_frame_timestamp_config_are_unchanged(self):
        s,_=self.make();p=rgb(101);self.complete(s,101)
        result=s.results()[0]
        self.assertEqual(p.stamp,result.detection.origin.stamp)
        self.assertEqual(p.config_reference,result.detection.origin.config_reference)
        self.assertEqual(META,result.detection.backend)

    def test_empty_is_success_empty_not_not_scheduled(self):
        s,_=self.make();self.complete(s,101);self.submit(s,102)
        self.assertIn(FrameStatus.SUCCESS_EMPTY,[e.status for e in s.events()])
        c=s.summary()['counts'];self.assertEqual((1,1,0),(c['success_empty'],c['not_scheduled'],c['failure']))

    def test_detected_candidates(self):
        def detect(im):
            return DetectionBatch('SUCCESS',im.origin,META,(RawDetection((0.,0.,3.,2.),'car',.7,3),),True)
        s,_=self.make(Backend(handler=detect));self.complete(s,101)
        self.assertEqual(1,s.summary()['counts']['success_detected'])
        self.assertEqual(1,s.summary()['counts']['candidate_count'])

    def test_failure_is_not_empty(self):
        def detect(im):raise RuntimeError('fake failure')
        s,_=self.make(Backend(handler=detect));self.complete(s,101)
        self.assertEqual('BACKEND_EXCEPTION:RuntimeError',s.results()[0].detection.failure_reason)
        self.assertEqual((1,0),(s.summary()['counts']['failure'],s.summary()['counts']['success_empty']))

    def test_b3a_malformed_output_remains_failure(self):
        def detect(im):return DetectionBatch('SUCCESS',im.origin,META,(RawDetection((-1.,0.,3.,2.),'car',.7,3),),True)
        s,_=self.make(Backend(handler=detect));self.complete(s,101)
        self.assertEqual('MALFORMED_DETECTOR_OUTPUT',s.results()[0].detection.failure_reason)

    def test_backend_timeout_normalized(self):
        def detect(im):raise TimeoutError()
        s,_=self.make(Backend(handler=detect));self.complete(s,101)
        self.assertEqual('BACKEND_TIMEOUT',s.results()[0].detection.failure_reason)

    def test_pending_is_one_while_busy(self):
        s,b=self.blocked();self.submit(s,103)
        self.assertEqual((1,101),(s.summary()['pending_count'],s.summary()['active_frame']))
        self.assertEqual([10,10,101],b.calls)

    def test_newer_eligible_replaces_pending_and_reports_supersession(self):
        s,b=self.blocked();self.submit(s,103);self.submit(s,105)
        superseded=[e for e in s.events() if e.status is FrameStatus.SUPERSEDED]
        self.assertEqual([103],[e.frame for e in superseded])
        b.release.set();self.assertTrue(s.wait_idle(3))
        self.assertEqual([101,105],b.calls[2:])

    def test_noneligible_does_not_replace_pending(self):
        s,b=self.blocked();self.submit(s,103);self.submit(s,104)
        b.release.set();self.assertTrue(s.wait_idle(3))
        self.assertEqual([101,103],b.calls[2:])

    def test_slow_over100ms_has_bounded_backlog_and_latest_eventually_processed(self):
        s,b=self.blocked()
        # Measured delay deliberately exceeds the nominal 100ms detector period.
        start=monotonic();Event().wait(.12)
        for f in range(102,202):
            self.submit(s,f)
            self.assertLessEqual(s.summary()['pending_count'],1)
        self.assertGreater(monotonic()-start,.1)
        b.release.set();self.assertTrue(s.wait_idle(3))
        self.assertEqual([101,201],b.calls[2:])
        self.assertEqual(49,s.summary()['counts']['superseded'])
        self.assertGreater(s.results()[0].processing_duration_s,.1)
        self.assertEqual(1,b.peak)

    def test_delayed_result_uses_original_frame_not_completion_frame(self):
        s,b=self.blocked();s.publish_clock(clock(140));b.release.set()
        self.assertTrue(s.wait_idle(3));r=s.results()[0]
        self.assertEqual(101,r.detection.origin.stamp.frame)
        self.assertEqual(140,r.completion_reference.frame)
        self.assertEqual(39,r.age_frames_at_publication)
        self.assertAlmostEqual(39*.05,r.age_simulation_s_at_publication)

    def test_monotonic_timings_are_separate_from_simulation(self):
        s,_=self.make();self.complete(s,101);r=s.results()[0]
        self.assertLessEqual(r.enqueued_monotonic_s,r.inference_start_monotonic_s)
        self.assertLessEqual(r.inference_start_monotonic_s,r.inference_end_monotonic_s)
        self.assertAlmostEqual(r.inference_end_monotonic_s-r.inference_start_monotonic_s,r.processing_duration_s)
        self.assertEqual(0,r.age_simulation_s_at_publication)

    def test_loading_warming_armed_running_lifecycle(self):
        s,b=self.make(Backend(block_frame=10),armed=False)
        self.assertEqual('DETECTOR_LOADING',s.summary()['phase'])
        self.assertEqual(FrameStatus.NOT_SCHEDULED,self.submit(s,101).status)
        with self.assertRaises(RuntimeError):s.arm(clock(101))
        s.start_warmup(rgb(10),clock=clock(10),iterations=1)
        self.assertTrue(b.started.wait(3));self.assertEqual('DETECTOR_WARMING',s.summary()['phase'])
        self.assertFalse(s.wait_warmed(0));self.assertEqual(FrameStatus.NOT_SCHEDULED,self.submit(s,101).status)
        b.release.set();self.assertTrue(s.wait_warmed(3));s.arm(clock(101))
        self.assertEqual('DETECTOR_ARMED',s.summary()['phase'])
        self.complete(s,101);self.assertEqual('DETECTOR_RUNNING',s.summary()['phase'])

    def test_warmup_excluded_from_shadow_counters_results(self):
        s,b=self.make();x=s.summary()
        self.assertEqual(2,x['warmup_completed']);self.assertEqual(2,len(b.calls))
        self.assertEqual(0,x['counts']['processed']);self.assertEqual((),s.results())
        self.assertEqual(0,x['durations']['completed'])
        self.assertIsNone(s._warmup_job)

    def test_failed_warmup_cannot_arm(self):
        s,b=self.make(armed=False)
        s.start_warmup(rgb(101),clock=clock(101),iterations=1)
        # Separate failed instance; backend exception becomes a warm-up failure.
        self.assertTrue(s.wait_warmed(3))
        def bad(im):raise RuntimeError()
        f,_=self.make(Backend(handler=bad),armed=False)
        f.start_warmup(rgb(101),clock=clock(101),iterations=1)
        self.assertFalse(f.wait_warmed(3))
        with self.assertRaises(RuntimeError):f.arm(clock(101))
        self.assertEqual('DETECTOR_FAILED',f.summary()['phase'])
        self.assertEqual(0,f.summary()['counts']['processed'])

    def test_rearm_and_rewarm_forbidden(self):
        s,_=self.make()
        with self.assertRaises(RuntimeError):s.arm(clock(200))
        with self.assertRaises(RuntimeError):s.start_warmup(rgb(10),clock=clock(10),iterations=1)

    def test_shutdown_cancels_pending_and_allows_active_finish(self):
        s,b=self.blocked();self.submit(s,103)
        finished=Event();holder=[]
        t=Thread(target=lambda:(holder.append(s.finish(2)),finished.set()))
        t.start()
        # Use a returned cancellation event as the shutdown boundary witness.
        deadline=monotonic()+2
        while monotonic()<deadline and not any(e.status is FrameStatus.CANCELLED for e in s.events()):
            finished.wait(.001)
        self.assertTrue(any(e.status is FrameStatus.CANCELLED for e in s.events()))
        self.assertEqual(FrameStatus.NOT_SCHEDULED,self.submit(s,105).status)
        b.release.set();t.join(3);self.assertFalse(t.is_alive())
        self.assertEqual([101],b.calls[2:])
        x=holder[0];self.assertEqual('DETECTOR_FINISHED',x['phase'])
        self.assertEqual((1,1),(x['counts']['success_empty'],x['counts']['cancelled_pending']))
        self.assertFalse(x['worker_alive'])

    def test_shutdown_timeout_explicit_no_late_result_publication(self):
        s,b=self.blocked();self.submit(s,103)
        x=s.finish(0)
        self.assertEqual('DRAIN_TIMEOUT',x['failure']);self.assertTrue(x['worker_alive'])
        self.assertEqual('DETECTOR_FAILED',x['phase']);before=s.events()
        self.assertEqual(101,x['unfinished_frame_at_seal'])
        self.assertEqual(1,x['failed_frames_total'])
        self.assertTrue(any(e.status is FrameStatus.ABANDONED for e in before))
        b.release.set();after=s.finish(3)
        self.assertFalse(after['worker_alive']);self.assertEqual('DRAIN_TIMEOUT',after['failure'])
        self.assertEqual(101,after['unfinished_frame_at_seal'])
        self.assertEqual(before,s.events());self.assertEqual((),s.results())
        self.assertEqual(0,after['counts']['success_empty'])

    def test_finished_results_and_counts_sealed(self):
        s,_=self.make();self.complete(s,101);a=s.finish(3)
        self.submit(s,103);b=s.finish(0)
        self.assertEqual(a,b)
        with self.assertRaises(RuntimeError):s.publish_clock(clock(104))

    def test_finish_loading_without_thread(self):
        s,_=self.make(armed=False)
        x=s.finish(0);self.assertEqual('DETECTOR_FINISHED',x['phase']);self.assertFalse(x['worker_alive'])

    def test_finish_during_warmup_does_not_start_remaining_iterations(self):
        s,b=self.make(Backend(block_frame=10),armed=False)
        s.start_warmup(rgb(10),clock=clock(10),iterations=10)
        self.assertTrue(b.started.wait(3));s.finish(0);b.release.set();x=s.finish(3)
        self.assertEqual([10],b.calls);self.assertEqual('DRAIN_TIMEOUT',x['failure'])
        self.assertEqual(0,x['counts']['camera_frames'])

    def test_result_event_duration_storage_bounded(self):
        s,_=self.make(policy=SchedulingPolicy(2,.05,5,2,3))
        for f in range(101,121,2):self.complete(s,f)
        x=s.finish(3)
        self.assertEqual(2,len(s.results()));self.assertEqual(5,len(s.events()))
        self.assertEqual(8,x['counts']['results_evicted'])
        self.assertEqual((10,3,7),(x['durations']['completed'],x['durations']['retained'],x['durations']['discarded']))
        self.assertIsNotNone(x['durations']['recent_p95_s'])

    def test_summary_accounting_identity(self):
        s,b=self.blocked();self.submit(s,103);self.submit(s,105);s.finish(0);b.release.set();x=s.finish(3)
        c=x['counts']
        self.assertEqual(c['scheduled'],c['processed']+c['superseded']+c['cancelled_pending'])
        self.assertEqual(0,c['skipped_busy'])

    def test_duplicate_and_out_of_order_cannot_replace_latest(self):
        s,b=self.blocked();self.submit(s,105)
        for f in (105,103):
            self.assertEqual(FrameStatus.REJECTED_INPUT,self.submit(s,f,current=105).status)
        b.release.set();self.assertTrue(s.wait_idle(3));self.assertEqual([101,105],b.calls[2:])

    def test_gt_and_invalid_numeric_source_rejected(self):
        s,_=self.make()
        for stamp in (replace(rgb(101).stamp,source=Source.GROUND_TRUTH),
                      replace(rgb(101).stamp,timestamp_s=float('nan'))):
            self.assertEqual(FrameStatus.REJECTED_INPUT,self.submit(s,101,packet=replace(rgb(101),stamp=stamp)).status)
        self.assertEqual(0,s.summary()['counts']['processed'])

    def test_future_measurement_rejected(self):
        s,_=self.make()
        self.assertEqual(FrameStatus.REJECTED_INPUT,self.submit(s,103,current=101).status)

    def test_invalid_input_storage_and_config_rejected(self):
        s,_=self.make()
        for p in (replace(rgb(101),payload=bytes(31)),replace(rgb(101),config_reference='wrong')):
            self.assertEqual(FrameStatus.REJECTED_INPUT,self.submit(s,101,packet=p).status)

    def test_clock_regression_and_same_frame_conflict(self):
        s,_=self.make();s.publish_clock(clock(105))
        with self.assertRaises(ValueError):s.publish_clock(clock(104))
        with self.assertRaises(ValueError):s.publish_clock(SimulationClock(5.3,105))

    def test_zero_result_statistics_are_not_fake_success(self):
        s,_=self.make();x=s.finish(3)
        self.assertIsNone(x['durations']['lifetime_mean_s']);self.assertIsNone(x['durations']['recent_p95_s'])
        self.assertEqual(0,x['counts']['success_empty'])

    def test_no_threshold_hardcode_scheduler_respects_b3a_policy(self):
        def detect(im):return DetectionBatch('SUCCESS',im.origin,META,(RawDetection((0.,0.,3.,2.),'car',.2,3),),True)
        s,_=self.make(Backend(handler=detect),candidate=replace(CANDIDATE,confidence_threshold=.3))
        self.complete(s,101);self.assertEqual(1,s.summary()['counts']['success_empty'])
        self.assertEqual(1,s.results()[0].detection.diagnostics.rejected_by_confidence)

    def test_collector_handoff_preserves_raw20hz_and_frame_pair_identity(self):
        s,_=self.make();c=collector()
        for f in range(101,121):
            c.push(rgb(f),clock=clock(f))
            pair=c.push(radar(f),clock=clock(f)).pair
            self.assertEqual(f,pair.radar.stamp.frame)
            s.submit(pair.rgb,clock=clock(f));self.assertTrue(s.wait_idle(3))
        self.assertEqual(20,c.summary()['streams']['rgb']['accepted'])
        self.assertEqual(20,c.summary()['streams']['radar']['accepted'])
        self.assertEqual(10,s.summary()['counts']['processed'])
        self.assertEqual(0,c.summary()['streams']['radar']['pending_unpaired'])

    def test_invalid_policies_timeout_and_non_every_frame_camera(self):
        for bad in (0,-1,True):
            with self.assertRaises(ValueError):SchedulingPolicy(bad,.05,2,2,2)
        with self.assertRaises(ValueError):SchedulingPolicy(2,float('nan'),2,2,2)
        with self.assertRaises(ValueError):
            DetectorScheduler(replace(configs()[0],requested_sensor_tick_s=.05),Backend(),CANDIDATE,POLICY)
        s,_=self.make()
        for timeout in (-1,float('inf'),True):
            with self.assertRaises(ValueError):s.finish(timeout)

    def test_worker_base_exception_seals_failure(self):
        def detect(im):raise SystemExit('fake worker termination')
        s,_=self.make(Backend(handler=detect));self.submit(s,101)
        self.assertTrue(s.wait_idle(3));x=s.finish(3)
        self.assertEqual('WORKER_EXCEPTION:SystemExit',x['failure'])

    def test_backend_provenance_mismatch_is_not_accepted(self):
        def detect(im):
            wrong=replace(im.origin,stamp=replace(im.origin.stamp,frame=200,timestamp_s=10.))
            return DetectionBatch('SUCCESS',wrong,META,(),True)
        s,_=self.make(Backend(handler=detect));self.complete(s,101)
        self.assertEqual('BATCH_PROVENANCE_MISMATCH',s.results()[0].detection.failure_reason)

    def test_core_dependency_boundary(self):
        import autonomy.m3_detector_scheduler as module
        tree=ast.parse(Path(module.__file__).read_text())
        imports={n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)}
        self.assertFalse(imports & {'rfdetr','torch','numpy','carla','autonomy.ground_truth'})


if __name__=='__main__':unittest.main()

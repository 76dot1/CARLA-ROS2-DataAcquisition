"""Resume37: fake monotonic + existing core/ROS API doubles, no live DDS.

Two separately selected requirement tests intentionally expose the unfixed
deadline-before-step defect; they must remain FAIL, never expectedFailure.
"""
import copy,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from test_scenario_dds_smoke import smoke,ROOT
from test_scenario_dds import system
from test_ros2_scenario_contract import request
from autonomy.adapters import scenario_backend as backend
from autonomy.adapters.scenario_dds import SteadyGuard

EVIDENCE=[]


class BReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan=smoke.original_timing_plan()
        cls.samples,cls.identity=smoke.load_samples(163,profile=smoke.B_PROFILE)
        cls.expected=smoke.direct_expected(cls.samples)

    def test_exact_original_schedule_and_evidence_locations(self):
        p=self.plan;self.assertEqual((163,162,9),(len(p['rows']),len(p['intervals']),len(p['over_02'])))
        first=p['first_over_02'];self.assertEqual((56,112782,112783),(first['gap_ordinal'],first['from_frame'],first['to_frame']))
        self.assertAlmostEqual(.202501455,first['interval_s'],12)
        self.assertAlmostEqual(.234596751,p['max_interval_s'],12);self.assertAlmostEqual(21.335612213,p['interval_sum_s'],12)
        old=json.loads((ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-29/timing-evidence.json').read_bytes())
        self.assertEqual([g['interval_s'] for g in p['intervals']],[g['delta_s'] for g in old['core_validation_gaps']])
        for i,row in enumerate(p['rows']):
            self.assertEqual(112727+i,row['clock']['frame']);self.assertEqual(4,len(row['ego_origins']))
            self.assertGreater(row['command_line'],0);self.assertGreater(row['front_line'],0)
            self.assertEqual(64,len(row['command_line_sha256']));self.assertEqual(64,len(row['front_line_sha256']))

    def test_missing_nonfinite_or_reversed_original_times_rejected(self):
        path=smoke.RAW/'sensors/commands.jsonl';text=path.read_text(encoding='utf8');read=Path.read_text
        raw=[json.loads(l) for l in text.splitlines()];normal=[i for i,r in enumerate(raw) if r.get('detail',{}).get('state')=='RUNNING']
        for bad in ('missing',float('nan'),-1.):
            rows=copy.deepcopy(raw)
            if bad=='missing':del rows[normal[1]]['detail']['observation_validation_started_monotonic_s']
            else:rows[normal[1]]['detail']['observation_validation_started_monotonic_s']=bad
            changed='\n'.join(json.dumps(r) for r in rows)
            with patch.object(Path,'read_text',lambda obj,*a,**k:changed if obj==path else read(obj,*a,**k)):
                with self.assertRaises((KeyError,ValueError)):smoke.original_timing_plan()

    def test_B_is_explicit_and_actual_dispatch_is_blocked_before_spawn(self):
        self.assertEqual(10,smoke.scope_for()['samples_max']);self.assertEqual(163,smoke.scope_for('a163')['samples_max'])
        self.assertEqual(163,smoke.scope_for(smoke.B_PROFILE)['samples_max'])
        with patch.object(smoke.subprocess,'Popen') as spawn:
            with self.assertRaisesRegex(ValueError,smoke.B_BLOCKER):smoke.validate_approval(dict(test_profile=smoke.B_PROFILE))
            with tempfile.TemporaryDirectory() as d:
                folder=Path(d);smoke.write_new(folder/'manifest.json',dict(test_profile=smoke.B_PROFILE))
                with self.assertRaisesRegex(RuntimeError,smoke.B_BLOCKER):smoke.run_child(folder,'core','TEST_ONLY')
            spawn.assert_not_called()

    def build(self):
        binding=smoke.codec.ScenarioBinding('OFFLINE-B37','OFFLINE-B37-SESSION',**self.identity)
        s=system(binding,smoke.load_stationary_lead_bridge(ROOT,requested_speed_mps=smoke.SPEED))
        s.pio.trace=s.cio.trace=True;s.peer.start();return s

    def replay(self,s,plan=None,extra_delay=0.):
        def wait(seconds):s.steady.advance(seconds+extra_delay)
        return smoke.replay_b_offline(s.peer,self.samples,plan or self.plan,self.expected,clock=s.steady,wait=wait,
                                     core_state=lambda:smoke.controller_state(s.endpoint.core))

    def test_original_replay_stops_and_preserves_prefix_no_retry(self):
        s=self.build()
        try:
            r=self.replay(s);self.assertEqual('STREAM_TIMEOUT',r['reason']);self.assertEqual('ABORTED',r['state'])
            self.assertFalse(r['ready']);self.assertEqual('PASS',r['fidelity'])
            self.assertEqual(56,r['normal_completed']);self.assertEqual(56,r['attempted_index'])
            self.assertEqual(56,len(s.endpoint.step_counts));self.assertEqual(56,len(s.peer.tracker.consumed))
            oldcounts=dict(s.endpoint.step_counts);oldconsumed=dict(s.peer.tracker.consumed)
            with self.assertRaisesRegex(RuntimeError,'B_NO_RETRY'):self.replay(s)
            # Old wire cannot be accepted after latch; no synthetic valid command is reused.
            oldreply=next(w for t,w in s.bus.sent if t.endswith('/reply'))
            s.pio.receive(NS(data=oldreply))
            with self.assertRaises(RuntimeError):s.peer.observe(*smoke.values(self.samples[56]))
            self.assertEqual(oldcounts,s.endpoint.step_counts);self.assertEqual(oldconsumed,s.peer.tracker.consumed)
            r['post_abort_steps']=0;r['post_abort_consumes']=0;r['cleanup_start_s']=s.steady.value;r['cleanup']=s.close();r['cleanup_end_s']=s.steady.value
            self.assertEqual([],r['cleanup']['errors']);self.assertIs(r['cleanup'],s.close())
            self.assertEqual((1,1,1),(s.process.creations,s.process.stops,s.process.waits))
            EVIDENCE.append(dict(case='original_schedule_zero_compute_fake_clock',**r))
        finally:s.close()

    def test_fidelity_does_not_pass_by_timeout_alone(self):
        s=self.build()
        try:
            r=self.replay(s,extra_delay=.02)
            self.assertEqual('STREAM_TIMEOUT',r['reason']);self.assertEqual('FAIL',r['fidelity'])
            EVIDENCE.append(dict(case='explicit_OS_delay_double_not_original_exact_reproduction',**r))
        finally:s.close()

    def test_missing_reply_is_distinct_and_no_consume(self):
        s=self.build();s.bus.filter=lambda topic,wire:[] if topic=='reply' else [wire]
        try:
            r=self.replay(s);self.assertEqual('REPLY_TIMEOUT',r['reason']);self.assertEqual(0,r['normal_completed'])
            self.assertEqual('NOT_EVALUATED',r['fidelity'])
            self.assertEqual({},s.peer.tracker.consumed);self.assertEqual(1,len(s.endpoint.step_counts))
            EVIDENCE.append(dict(case='missing_reply',**r))
        finally:s.close()

    def test_real_transport_and_partial_schedule_cannot_be_used(self):
        s=self.build()
        try:
            s.peer.offline_only=False
            with self.assertRaisesRegex(RuntimeError,smoke.B_BLOCKER):self.replay(s)
            s.peer.offline_only=True
            with self.assertRaisesRegex(ValueError,'FULL_SCHEDULE'):self.replay(s,{**self.plan,'intervals':self.plan['intervals'][:1]})
            self.assertEqual({},s.endpoint.step_counts)
        finally:s.close()

    def test_publish_gap_is_not_completion_anchor_age(self):
        now=[0.];g=SteadyGuard(lambda:now[0]);g.arm();g.begin()
        now[0]=.015;g.complete();now[0]=self.plan['first_over_02']['interval_s']
        g.check();self.assertFalse(g.fault.is_set())
        EVIDENCE.append(dict(case='anchor_semantics',publish_interval_s=now[0],completion_anchor_s=g.anchor,
                             stream_idle_s=now[0]-g.anchor,status='NOT_EXPIRED_BY_EXISTING_CONTRACT'))
        g.close()


class IngressTests(unittest.TestCase):
    def setUp(self):
        self.s=system();self.s.peer.start();r=request();self.s.peer.observe(r.estimate,r.selection,r.clock)
    def tearDown(self):self.s.close()

    def test_below_limit_request_without_periodic_callback(self):
        s=self.s;s.steady.value=min(s.peer.guard.anchor,s.service.guard.anchor)+.19
        r=request(21);s.peer.observe(r.estimate,r.selection,r.clock)
        self.assertEqual(2,len(s.endpoint.step_counts));self.assertEqual(2,len(s.peer.tracker.consumed))
        self.assertIsNone(s.peer.guard.thread);self.assertIsNone(s.service.guard.thread)

    def test_late_callback_without_monitor_is_rejected(self):
        s=self.s;g=s.service.guard;s.steady.value=g.anchor+.201
        s.cio.receive(NS(data=smoke.codec.encode_scenario_request(request(21))))
        self.assertEqual('STREAM_TIMEOUT',g.reason);self.assertEqual(0,s.cio.rx.qsize())
        with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT'):s.service.process_once()
        self.assertEqual(1,len(s.endpoint.step_counts));self.assertIsNone(g.thread)

    def test_queued_request_owner_after_deadline_is_rejected(self):
        s=self.s;g=s.service.guard;s.steady.value=g.anchor+.199
        s.cio.receive(NS(data=smoke.codec.encode_scenario_request(request(21))))
        s.steady.value=g.anchor+.201
        with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT'):s.service.process_once()
        self.assertEqual(1,len(s.endpoint.step_counts));self.assertEqual(0,s.cio.tx.qsize())

    def test_peer_ingress_deadline_and_periodic_detection_are_independent(self):
        s=self.s;g=s.peer.guard;s.steady.value=g.anchor+.201;r=request(21)
        with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT'):s.peer.observe(r.estimate,r.selection,r.clock)
        self.assertEqual(1,len(s.endpoint.step_counts));self.assertEqual(1,len(s.peer.tracker.consumed))
        self.assertFalse(s.peer.ready);self.assertEqual('ABORTED',s.peer.state)
        with self.assertRaises(RuntimeError):s.peer.start()
        clock=[1.];guard=SteadyGuard(lambda:clock[0]);guard.arm();clock[0]=1.25
        with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT'):guard.check()
        self.assertAlmostEqual(1.2,guard.fault_deadline);self.assertAlmostEqual(.05,guard.fault_wall-guard.fault_deadline)
        guard.close()


class RequiredNoStepAfterDeadline(unittest.TestCase):
    def check_interleaving(self,periodic_check):
        s=system();s.peer.start();r=request();s.peer.observe(r.estimate,r.selection,r.clock)
        g=s.service.guard;deadline=g.anchor+.2;s.steady.value=deadline-.001
        s.cio.receive(NS(data=smoke.codec.encode_scenario_request(request(21))))
        original=backend.decode_scenario_request;step=s.endpoint.core.follow.controller.step;calls=[]
        def delayed(*a,**kw):
            result=original(*a,**kw);s.steady.value=deadline+.001
            if periodic_check:
                try:g.check()
                except RuntimeError:pass
            return result
        def counted(*a,**kw):
            calls.append(dict(wall=s.steady.value,deadline=deadline,fault=g.fault.is_set(),reason=g.reason))
            return step(*a,**kw)
        try:
            with patch.object(backend,'decode_scenario_request',side_effect=delayed),patch.object(s.endpoint.core.follow.controller,'step',side_effect=counted):
                with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT'):s.service.process_once()
            self.assertEqual(0,s.cio.tx.qsize());self.assertEqual(1,len(s.peer.tracker.consumed))
            before=len(s.endpoint.step_counts)
            with self.assertRaises(RuntimeError):s.service.process_once()
            self.assertEqual(before,len(s.endpoint.step_counts))
            EVIDENCE.append(dict(case='expired_during_decode_before_step',periodic_check=periodic_check,
                safety_requirement='zero Controller.step after expired deadline',actual_calls=calls,
                requirement_status='FAIL' if calls else 'PASS',reply_published=0,consumed_after_fault=0,additional_steps_after_process_return=0))
            self.assertEqual([],calls,'Deadline expired during request decode: Controller.step must not start')
        finally:s.close()
    def test_guard_already_latched_before_step(self):self.check_interleaving(True)
    def test_monitor_not_yet_called_before_step(self):self.check_interleaving(False)


if __name__=='__main__':unittest.main()

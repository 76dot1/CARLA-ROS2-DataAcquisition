"""Resume48 connected assembly; external ROS/World/clock doubles, no processes."""
from dataclasses import asdict,replace
import json
from threading import Event,Thread
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from test_scenario_phase import Harness,ROOT,d
from autonomy.adapters.scenario_phase import CONTRACT,PhaseRecord,phase_wire
from autonomy.adapters import scenario_phase_dds as transport

EVIDENCE=[]


class LocalClock:
    def __init__(self,value):self.value=value
    def __call__(self):return self.value
    def advance(self,seconds):self.value+=seconds


def assemble(h,role,api,worker):
    if role=='core':
        h.remote_clock=LocalClock(1000.)
        advance=h.clock.advance
        def elapse(seconds):
            # External timeline explicitly advances two independent stores.
            # A direct SR clock jump does not update or query the remote clock.
            before=h.clock();advance(seconds);h.remote_clock.advance(h.clock()-before)
        h.clock.advance=elapse
    clock=h.remote_clock if role=='core' else h.clock
    m=dict(time_contract=CONTRACT,binding=asdict(h.binding))
    child=d.prepare_phase_child(h.out,m,role,worker=worker,monotonic=clock,_test_api=api)
    if role=='core':h.cg,h.cio,h.core,h.remote=child.guard,child.io,child.service,child.phase
    else:
        h.pg,h.pio,h.peer,h.phase=child.guard,child.io,child.service,child.phase
        h.link=h.phase.link
    setattr(h,role+'_child',child)


class PhaseDdsTests(unittest.TestCase):
    def setUp(self):
        self.h=Harness(assembly=assemble);h=self.h;h.response_s=.002
        # Explicit nonzero costs. Clock offsets are not subtracted for RTT.
        original=transport.encode
        def encode(*a,**kw):h.clock.advance(.0001);return original(*a,**kw)
        self.codec_patch=patch.object(transport,'encode',side_effect=encode);self.codec_patch.start()
        handler=h.remote.receive
        def receive(wire):h.clock.advance(.0005);return handler(wire)
        h.remote.receive=receive
        def transit(topic,wire):
            if topic.startswith('phase_'):h.clock.advance(.001)
            return [wire]
        h.bus.filter=transit

    def tearDown(self):
        self.codec_patch.stop();self.h.close()

    def drop(self,stage):
        prior=self.h.bus.filter
        def filt(topic,wire):
            rows=prior(topic,wire)
            if topic=='phase_ack' and json.loads(wire)['record']['stage']=='ACK_'+stage:return []
            return rows
        self.h.bus.filter=filt

    def finish_brake(self):
        h=self.h
        if h.phase.confirmation()['status']=='WAIT_BRAKE':h.loop.step()
        self.assertEqual('BRAKE_APPLIED',h.phase.confirmation()['status'])
        h.world.tick();h.loop.step()
        self.assertTrue(h.loop.termination.result['brake_confirmed'])
        EVIDENCE.append(dict(case=self.id(),brake=h.phase.confirmation(),actual_brake='NOT_RUN'))

    def test_connected_163_original_gaps_state_apply_readback_end(self):
        h=self.h;rows=[]
        for i,s in enumerate(h.samples):
            command=h.loop.step()
            self.assertIsNone(h.loop.termination.request,str(h.loop.termination.request))
            self.assertEqual(s['command'],d.codec._scenario_plain(command))
            reply=next(json.loads(w) for t,w in reversed(h.bus.sent) if t.endswith('/reply'))
            self.assertEqual(s['target'],reply['payload']['detail']['target'])
            self.assertEqual(h.expected[i]['state'],d.controller_state(h.core.endpoint.core))
            deadline=h.pg.deadline;h.world.tick();h.boundary.confirm_previous(h.current())
            self.assertEqual('COMPLETE',h.phase.stage);self.assertEqual(deadline,h.pg.deadline)
            self.assertLessEqual(h.clock(),deadline)
            rows.append(dict(frame=s['clock']['frame'],command_match=True,target_match=True,direct_state_match=True,
                sr_end_s=h.clock(),sr_deadline=deadline,remote_clock_s=h.cg.monotonic(),
                selection_frame=s['selection']['observation']['stamp']['frame']))
        counts={f'request-{i}':1 for i in range(1,164)}
        self.assertEqual(counts,h.peer.tracker.consumed);self.assertEqual(counts,h.core.endpoint.step_counts)
        self.assertEqual(163,h.boundary.normal_confirmations);self.assertEqual(489,len(h.link.records))
        self.assertEqual(81,sum(r['frame']!=r['selection_frame'] for r in rows))
        self.assertEqual(162,len(h.offsets)-1);self.assertIsNot(h.pg.monotonic,h.cg.monotonic)
        self.assertAlmostEqual(1000.,h.cg.monotonic()-h.pg.monotonic(),places=8)
        EVIDENCE.append(dict(case='CONNECTED_163_OFFLINE',rows=rows,original_offsets=h.offsets,
            phase_wire_count=2*len(h.link.records),peer_events=h.pio.phase.events,core_events=h.cio.phase.events,
            phase_events=h.phase.events,counts=counts,actual='NOT_RUN',
            synthetic_costs=dict(encode_s=.0001,phase_transport_each_s=.001,remote_handler_s=.0005,
                pump_s=.002,apply_s=.001,tick_s=.005),core_clock_offset_s=1000.))

    def test_topics_queues_and_remote_only_ack_semantics(self):
        h=self.h;h.prepare_only()
        self.assertEqual('PREPARE',h.remote.stage);self.assertEqual(0,h.boundary.normal_requests)
        self.assertEqual({'request','reply','phase_request','phase_ack'},
            {t.rsplit('/',1)[-1] for n in h.bus.nodes for t in n.pubs})
        for io in (h.pio,h.cio):
            self.assertEqual(1,io.rx.maxsize);self.assertEqual(1,io.phase.rx.maxsize)
            self.assertEqual(1,io.phase.tx.maxsize)
        self.assertFalse(h.pg.lock.locked());self.assertFalse(h.cg.lock.locked())

    def test_park_ack_missing_prepare_timeout_local_brake(self):
        h=self.h;self.drop('PARK');h.loop.step()
        self.assertEqual('PREPARE_DEADLINE',h.pg.reason);self.finish_brake()

    def test_begin_ack_missing_cycle_timeout(self):
        h=self.h;self.drop('BEGIN');h.loop.step()
        self.assertEqual('CYCLE_DEADLINE',h.pg.reason)
        self.assertEqual({},h.core.endpoint.step_counts);self.finish_brake()

    def test_end_ack_missing_no_next_cycle(self):
        h=self.h;h.first_request();self.drop('END');h.world.tick();h.loop.step()
        self.assertEqual('CYCLE_DEADLINE',h.pg.reason)
        self.assertEqual({'request-1':1},h.core.endpoint.step_counts);self.finish_brake()

    def mutate_ack(self,fn):
        old=self.h.bus.filter
        def filt(t,w):
            rows=old(t,w)
            if t=='phase_ack':return fn(w)
            return rows
        self.h.bus.filter=filt

    def test_begin_ack_late_does_not_extend_sr_budget(self):
        h=self.h
        def late(w):
            if json.loads(w)['record']['stage']=='ACK_BEGIN':h.clock.advance(.201)
            return [w]
        self.mutate_ack(late);h.loop.step()
        self.assertEqual('CYCLE_DEADLINE',h.pg.reason);self.assertEqual({},h.core.endpoint.step_counts)

    def test_ack_abort_race_final_commit_rejects(self):
        h=self.h
        def race(w):h.pg.abort('RACE_ABORT');return [w]
        self.mutate_ack(race);h.loop.step()
        self.assertEqual('RACE_ABORT',h.pg.reason);self.assertEqual(set(),h.phase.ack_used)
        self.finish_brake()

    def test_duplicate_ack_overflow_or_unsolicited_is_latched(self):
        h=self.h;self.mutate_ack(lambda w:[w,w]);h.loop.step()
        # A second callback may be deferred until the next pump; cannot authorize BEGIN.
        h.pio.pump_once()
        self.assertTrue(h.pg.fault.is_set());self.assertLessEqual(len(h.phase.ack_used),1)

    def test_wrong_ack_phase_correlation(self):
        h=self.h
        def wrong(w):
            v,r=transport.decode(w,h.binding)
            return [transport.encode(replace(r,stage='ACK_BEGIN',request_id='other'),accepted=True,reason='x')]
        self.mutate_ack(wrong);h.loop.step()
        self.assertEqual('PHASE_UNSOLICITED_ACK',h.pg.reason)

    def test_negative_ack_is_not_success(self):
        h=self.h
        def reject(w):
            _,r=transport.decode(w,h.binding)
            return [transport.encode(r,accepted=False,reason='remote_failure')]
        self.mutate_ack(reject);h.loop.step()
        self.assertIn('PHASE_REJECTED',h.pg.reason);self.assertEqual(set(),h.phase.ack_used)

    def test_malformed_ack_latches(self):
        self.mutate_ack(lambda w:['{bad']);self.h.loop.step()
        self.assertTrue(self.h.pg.fault.is_set());self.assertEqual({},self.h.core.endpoint.step_counts)

    def test_unsolicited_ack_callback_cannot_transition(self):
        h=self.h;r=PhaseRecord(CONTRACT,asdict(h.binding),1,h.first,'','ACK_PARK','core')
        h.pio.phase.receive(NS(data=transport.encode(r,accepted=True,reason='x')))
        self.assertEqual('PHASE_UNSOLICITED_ACK',h.pg.reason);self.assertEqual('STARTUP',h.phase.stage)

    def test_close_then_late_callback_and_cleanup_idempotent(self):
        h=self.h;h.first_request();channel=h.pio.phase
        wire=next(w for t,w in h.bus.sent if t.endswith('/phase_ack'))
        first=h.loop.close();stage=h.phase.stage
        channel.receive(NS(data=wire));self.assertTrue(channel.rx.empty())
        self.assertEqual(stage,h.phase.stage);self.assertEqual(first,h.loop.close())
        self.assertTrue(all(n.destroyed for n in h.bus.nodes))

    def test_phase_tx_overflow_latches_no_silent_overwrite(self):
        h=self.h;r=PhaseRecord(CONTRACT,asdict(h.binding),1,h.first,'','PARK','sr_owner')
        w=transport.encode(r);h.pio.phase.send(w)
        with self.assertRaisesRegex(RuntimeError,'PHASE_TX_OVERFLOW'):h.pio.phase.send(w)
        self.assertEqual(1,h.pio.phase.tx.qsize())

    def test_phase_rx_overflow_latches(self):
        h=self.h;r=PhaseRecord(CONTRACT,asdict(h.binding),1,h.first,'','PARK','sr_owner')
        msg=NS(data=transport.encode(r));h.cio.phase.receive(msg);h.cio.phase.receive(msg)
        self.assertEqual('PHASE_RX_OVERFLOW',h.cg.reason)

    def test_publish_exception_latches_and_local_brake(self):
        h=self.h
        h.pio.phase.publisher.publish=lambda msg:(_ for _ in ()).throw(RuntimeError('publish_broken'))
        h.loop.step();self.assertIn('publish_broken',h.pg.reason);self.finish_brake()

    def test_link_occupied_rejects(self):
        h=self.h;h.link.busy.acquire()
        try:h.loop.step()
        finally:h.link.busy.release()
        self.assertEqual('PHASE_REQUEST_IN_PROGRESS',h.pg.reason)

    def test_control_before_begin_is_rejected_independent_of_topic_order(self):
        h=self.h;h.prepare_only()
        e,s,c=d.values(h.samples[0]);r=d.codec.ScenarioRequest(h.binding,'request-1',c,e,s)
        h.pio.send(d.codec.encode_scenario_request(r));h.pio.pump_once();h.cio.pump_once()
        with self.assertRaises(Exception):h.core.process_once()
        self.assertEqual({},h.core.endpoint.step_counts)

    def test_end_before_control_is_rejected(self):
        h=self.h;h.prepare_only();h.phase.begin_request('request-1',h.current())
        r=h.phase._message('END');h.pio.phase.send(transport.encode(r))
        h.pio.pump_once();h.cio.pump_once()
        with self.assertRaisesRegex(RuntimeError,'END_BEFORE_CORE'):h.core.process_once()
        h.cio.pump_once()
        ack=json.loads(next(w for t,w in reversed(h.bus.sent) if t.endswith('/phase_ack')))
        self.assertFalse(ack['accepted']);self.assertEqual({},h.core.endpoint.step_counts)

    def test_reply_present_but_sr_cycle_expired_cannot_apply(self):
        h=self.h;old=h.bus.filter
        def filt(t,w):
            if t=='reply':h.clock.value=h.pg.deadline+.000001
            return old(t,w)
        h.bus.filter=filt;h.loop.step()
        self.assertEqual('CYCLE_DEADLINE',h.pg.reason);self.assertEqual(0,h.boundary.normal_requests)

    def test_dead_remote_no_ack_and_ros_clock_unused_local_brake(self):
        h=self.h
        # Keep graph alive but do not process the endpoint; ROS time is never sampled.
        h.core.process_once=lambda:False
        h.loop.step();self.assertEqual('PREPARE_DEADLINE',h.pg.reason);self.finish_brake()

    def test_blocked_remote_publish_does_not_block_local_brake(self):
        h=self.h;h.first_request();entered=Event();release=Event()
        pub=h.cio.phase.publisher.publish
        def blocked(msg):entered.set();release.wait(2);pub(msg)
        h.cio.phase.publisher.publish=blocked
        r=PhaseRecord(CONTRACT,asdict(h.binding),h.phase.epoch,h.phase.frame,'request-1','ACK_BEGIN','core')
        h.cio.phase.send(transport.encode(r,accepted=True,reason='test_block'))
        thread=Thread(target=h.cio.pump_once);thread.start()
        try:
            self.assertTrue(entered.wait(1));h.pg.abort('BLOCKED_REMOTE');h.loop.step();self.finish_brake()
            self.assertTrue(thread.is_alive())
            self.assertFalse(h.cg.fault.is_set())  # remote has not heard local abort
        finally:release.set();thread.join(2)
        self.assertFalse(thread.is_alive())

    def test_callback_does_not_handle_or_publish(self):
        h=self.h;r=PhaseRecord(CONTRACT,asdict(h.binding),1,h.first,'','PARK','sr_owner')
        with patch.object(h.remote,'receive',side_effect=AssertionError('callback transitioned')),\
             patch.object(h.cio.phase.publisher,'publish',side_effect=AssertionError('callback published')):
            h.cio.phase.receive(NS(data=transport.encode(r)))
        self.assertEqual('STARTUP',h.remote.stage);self.assertEqual(1,h.cio.phase.rx.qsize())

    def test_old_epoch_request_rejected_without_renewal(self):
        h=self.h;h.prepare_only();deadline=h.cg.deadline
        old=transport.encode(h.phase._message('PARK'))
        h.cio.phase.receive(NS(data=old))
        with self.assertRaisesRegex(RuntimeError,'PARK_ORDER'):h.core.process_once()
        self.assertEqual(deadline,h.cg.deadline)

    def test_reverse_phase_request_rejected(self):
        h=self.h;h.prepare_only()
        r=replace(h.phase._message('BEGIN'),epoch=2,request_id='request-1')
        h.cio.phase.receive(NS(data=transport.encode(r)))
        with self.assertRaisesRegex(RuntimeError,'BEGIN_ORDER'):h.core.process_once()
        self.assertEqual('PREPARE',h.remote.stage)

    def test_control_and_begin_both_queued_do_not_reorder_into_success(self):
        h=self.h;h.prepare_only()
        e,s,c=d.values(h.samples[0]);r=d.codec.ScenarioRequest(h.binding,'request-1',c,e,s)
        h.cio.receive(NS(data=d.codec.encode_scenario_request(r)))
        phase=replace(h.phase._message('BEGIN'),request_id='request-1')
        h.cio.phase.receive(NS(data=transport.encode(phase)))
        with self.assertRaisesRegex(RuntimeError,'CONTROL_BEFORE_BEGIN'):h.core.process_once()
        self.assertEqual({},h.core.endpoint.step_counts);self.assertEqual('PREPARE',h.remote.stage)

    def test_encode_delay_inside_prepare_budget(self):
        h=self.h;old=transport.encode
        def slow(*a,**kw):h.clock.advance(2.001);return old(*a,**kw)
        with patch.object(transport,'encode',side_effect=slow):h.loop.step()
        self.assertEqual('PREPARE_DEADLINE',h.pg.reason)
        self.assertFalse(any(t.endswith('/phase_request') for t,_ in h.bus.sent))

    def test_end_encode_delay_inside_cycle_not_new_budget(self):
        h=self.h;h.first_request();deadline=h.pg.deadline;h.world.tick();old=transport.encode
        def slow(*a,**kw):h.clock.advance(.201);return old(*a,**kw)
        with patch.object(transport,'encode',side_effect=slow):h.loop.step()
        self.assertEqual('CYCLE_DEADLINE',h.pg.reason);self.assertEqual(deadline,h.pg.deadline)
        self.assertNotEqual('COMPLETE',h.phase.stage)

    def test_abort_during_decode_cannot_enqueue_ack(self):
        h=self.h;h.prepare_only();w=next(w for t,w in h.bus.sent if t.endswith('/phase_ack'))
        old=transport.decode
        def abort(*a):v=old(*a);h.pg.abort('DURING_DECODE');return v
        with patch.object(transport,'decode',side_effect=abort):h.pio.phase.receive(NS(data=w))
        self.assertTrue(h.pio.phase.rx.empty());self.assertEqual('DURING_DECODE',h.pg.reason)

    def test_close_during_decode_cannot_enqueue_or_transition(self):
        h=self.h;old=transport.decode
        r=h.phase._message('PARK')
        r=replace(r,epoch=1,frame=h.first)
        w=transport.encode(r)
        def close(*a):v=old(*a);h.cio.phase.close();return v
        with patch.object(transport,'decode',side_effect=close):h.cio.phase.receive(NS(data=w))
        self.assertTrue(h.cio.phase.rx.empty());self.assertEqual('STARTUP',h.remote.stage)

    def test_no_guard_lock_during_publish_handler_or_ack_wait(self):
        h=self.h
        for io in (h.pio,h.cio):
            old=io.phase.publisher.publish
            def publish(msg,io=io,old=old):
                self.assertFalse(io.guard.lock.locked());return old(msg)
            io.phase.publisher.publish=publish
        old=h.remote.receive
        def handle(w):self.assertFalse(h.cg.lock.locked());return old(w)
        h.remote.receive=handle
        oldwait=h.pio.wait
        def wait(s):self.assertFalse(h.pg.lock.locked());return oldwait(s)
        h.pio.wait=wait
        h.first_request();h.world.tick();h.boundary.confirm_previous(h.current())
        self.assertEqual('COMPLETE',h.phase.stage)

    def test_blocked_io_close_preserves_not_closed_node(self):
        h=self.h;h.first_request();entered=Event();release=Event()
        def blocked(msg):entered.set();release.wait(4.)
        h.cio.phase.publisher.publish=blocked
        r=PhaseRecord(CONTRACT,asdict(h.binding),h.phase.epoch,h.phase.frame,'request-1','ACK_BEGIN','core')
        h.cio.phase.send(transport.encode(r,accepted=True,reason='blocked'))
        thread=Thread(target=h.cio.pump_once);h.cio.thread=thread;thread.start()
        try:
            self.assertTrue(entered.wait(1));result=h.cio.close()
            self.assertEqual('FAIL',result['status']);self.assertFalse(h.cio.node.destroyed)
            self.assertIn('IO_THREAD_NOT_EXITED_NODE_NOT_DESTROYED',result['errors'])
        finally:release.set();thread.join(2)
        # Test-only disposal after known join, never pretend the earlier close passed.
        h.cio.executor.shutdown(timeout_sec=.2);h.cio.executor.remove_node(h.cio.node);h.cio.node.destroy_node()

    def test_actual_child_dispatch_routes_to_gated_factory(self):
        h=self.h
        m=dict(time_contract=CONTRACT,binding=asdict(h.binding),owner='offline-owner',
               supervisor_pid=d.os.getppid(),source_manifest={'offline':'only'})
        with patch.object(d,'read',return_value=m),patch.object(d,'source_manifest',return_value=m['source_manifest']),\
             patch.dict('sys.modules',{'rclpy':None}):
            with self.assertRaisesRegex(ValueError,'ACTUAL_PHASE_PROTOCOL_DISABLED'):
                d.run_child(h.out,'core','offline-owner')

    def test_child_result_and_owned_cleanup_hooks(self):
        h=self.h;h.first_request();h.world.tick();h.boundary.confirm_previous(h.current())
        h.loop.close()
        result=d.finalize_phase_child(h.peer_child)
        core=d.finalize_phase_child(h.core_child)
        self.assertEqual(result,d.finalize_phase_child(h.peer_child))
        self.assertEqual('NOT_RUN',result['actual_phase_dds'])
        self.assertEqual({'request-1':1},result['consumed']);self.assertEqual(result['consumed'],core['steps'])
        self.assertEqual('PASS',result['cleanup']['io']['status']);self.assertEqual('CLOSED',core['cleanup']['core']['state'])
        self.assertTrue(h.peer_child.result_path.is_file());self.assertEqual(1,h.process.stops)

    def test_endpoint_clocks_have_independent_storage(self):
        h=self.h;remote=h.cg.monotonic()
        h.clock.value+=.01
        self.assertEqual(remote,h.cg.monotonic())
        h.prepare_only();before=h.pg.deadline
        h.remote_clock.advance(.1)
        self.assertEqual(before,h.pg.deadline)
        self.assertNotEqual(h.pg.monotonic(),h.cg.monotonic())

    def test_old_epoch_ack_not_current_success(self):
        h=self.h
        # Future/old epoch is rejected by correlation, before PhaseContract commit.
        def wrong(w):
            _,r=transport.decode(w,h.binding)
            return [transport.encode(replace(r,epoch=r.epoch+1),accepted=True,reason='wrong_epoch')]
        self.mutate_ack(wrong);h.loop.step()
        self.assertEqual('PHASE_UNSOLICITED_ACK',h.pg.reason);self.assertEqual(set(),h.phase.ack_used)


class PhaseWireTests(unittest.TestCase):
    def setUp(self):
        _,ident=d.load_samples(1)
        self.binding=d.codec.ScenarioBinding('offline48','offline48',**ident)
        self.record=PhaseRecord(CONTRACT,asdict(self.binding),1,10,'','PARK','sr_owner')

    def test_strict_roundtrip_and_invalid_fields(self):
        wire=transport.encode(self.record);v,r=transport.decode(wire,self.binding)
        self.assertEqual(self.record,r)
        for key,value in [('wire_version','v0'),('time_policy','legacy'),('phase_id','other'),
                          ('ack_for','other'),('kind','ACK'),('accepted',True)]:
            with self.subTest(field=key),self.assertRaises(Exception):
                transport.decode(json.dumps({**v,key:value}),self.binding)
        for field in v:
            bad=dict(v);del bad[field]
            with self.subTest(missing=field),self.assertRaises(Exception):transport.decode(json.dumps(bad),self.binding)
        for field,value in [('epoch',True),('epoch',0),('frame',float('nan')),('frame',-1),('sender','other')]:
            bad={**v,'record':{**v['record'],field:value}}
            with self.subTest(record=field,value=value),self.assertRaises(Exception):transport.decode(json.dumps(bad),self.binding)

    def test_foreign_session_world_ego_binding(self):
        for field,value in [('run_id','other'),('session_id','other'),('world_id',777),('ego_id',888)]:
            r=replace(self.record,binding={**self.record.binding,field:value})
            with self.subTest(field=field),self.assertRaises(ValueError):transport.decode(transport.encode(r),self.binding)
            ack=replace(r,stage='ACK_PARK',sender='core')
            with self.subTest(ack=field),self.assertRaises(ValueError):
                transport.decode(transport.encode(ack,accepted=True,reason='foreign'),self.binding)

    def test_duplicate_keys_and_size_rejected(self):
        wire=transport.encode(self.record)
        with self.assertRaises(ValueError):transport.decode(wire[:-1]+',"kind":"REQUEST"}',self.binding)
        with self.assertRaises(ValueError):transport.decode(' '*8193,self.binding)

    def test_actual_factory_and_approval_gate_before_ros_import(self):
        with patch.dict('sys.modules',{'rclpy':None}):
            with self.assertRaisesRegex(ValueError,'ACTUAL_PHASE_PROTOCOL_DISABLED'):
                d.prepare_phase_child(ROOT,dict(time_contract=CONTRACT,binding=asdict(self.binding)),'core')
            with self.assertRaisesRegex(ValueError,'ACTUAL_PHASE_PROTOCOL_DISABLED'):
                d.validate_approval(dict(time_contract=CONTRACT))

    def test_explicit_selection_no_legacy_fallback(self):
        with self.assertRaisesRegex(ValueError,'EXPLICIT_PHASE_SELECTION_REQUIRED'):
            d.prepare_phase_child(ROOT,dict(binding=asdict(self.binding)),'core')

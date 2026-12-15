"""Explicit ROS API doubles; production factory/codec/core, no actual rclpy/DDS."""
from dataclasses import replace
import json
from pathlib import Path
from threading import Event, Thread
from types import SimpleNamespace as NS
import time
import unittest
from unittest.mock import patch

from autonomy.adapters.scenario_dds import SteadyGuard, ScenarioDdsPeer, ScenarioDdsCore, scenario_namespace
from autonomy.adapters.scenario_ros2_node import create_scenario_io, load_scenario_dds_core
from autonomy.adapters.scenario_worker import OwnedScenarioWorker, WorkerHandle
from autonomy.ros2_contract import encode_scenario_request
from test_ros2_scenario_contract import request
import test_scenario_backend as previous

EVIDENCE=[]
ROOT=Path(__file__).resolve().parents[1]


class Bus:
    def __init__(self):self.nodes=[];self.sent=[];self.filter=lambda topic,wire:[wire]
    def api(self):
        bus=self
        class Node:
            def __init__(self,name,**kwargs):
                self.name=name;self.kwargs=kwargs;self.namespace=kwargs['namespace']
                self.pubs={};self.subs={};self.pending=[];self.destroyed=False
                bus.nodes.append(self)
            def topic(self,name):return self.namespace+'/'+name
            def create_publisher(self,cls,topic,qos):
                assert qos.depth==1 and qos.reliability=='RELIABLE' and qos.durability=='VOLATILE'
                owner=self
                class Pub:
                    def publish(pub,msg):
                        bus.sent.append((owner.topic(topic),msg.data))
                        for text in bus.filter(topic,msg.data):
                            for node in bus.nodes:
                                if not node.destroyed and owner.topic(topic) in node.subs:
                                    node.pending.append((node.subs[owner.topic(topic)],NS(data=text)))
                    def get_subscription_count(pub):
                        return sum(not n.destroyed and owner.topic(topic) in n.subs for n in bus.nodes)
                pub=Pub();self.pubs[self.topic(topic)]=pub;return pub
            def create_subscription(self,cls,topic,callback,qos):
                self.subs[self.topic(topic)]=callback;return callback
            def count_publishers(self,topic):
                return sum(not n.destroyed and self.topic(topic) in n.pubs for n in bus.nodes)
            def destroy_node(self):self.destroyed=True;return True
        class Executor:
            def __init__(self,**kw):self.node=None;self.before_callback=lambda:None
            def add_node(self,node):self.node=node
            def spin_once(self,timeout_sec):
                if self.node.pending:
                    callback,msg=self.node.pending.pop(0);self.before_callback();callback(msg)
                else:Event().wait(min(timeout_sec,.001))
            def shutdown(self,timeout_sec):return True
            def remove_node(self,node):self.node=None
        return NS(Node=Node,SingleThreadedExecutor=Executor,String=lambda **kw:NS(**kw),
            Parameter=lambda name,**kw:NS(name=name,**kw),QoSProfile=lambda **kw:NS(**kw),
            ReliabilityPolicy=NS(RELIABLE='RELIABLE'),DurabilityPolicy=NS(VOLATILE='VOLATILE'),
            HistoryPolicy=NS(KEEP_LAST='KEEP_LAST'))


def manual_start(obj):
    def start():
        if obj.started or obj.closed:raise RuntimeError('DOUBLE_START')
        obj.started=True
    obj.start=start


def system(binding=None,core=None):
    binding=binding or request().binding
    bus=Bus();api=bus.api();steady=previous.SteadyDouble()
    pg,cg=SteadyGuard(steady),SteadyGuard(steady)
    pio=create_scenario_io(binding,'peer',pg,_test_api=api,use_sim_time=True)
    cio=create_scenario_io(binding,'core',cg,_test_api=api,use_sim_time=True)
    for obj in (pg,cg,pio,cio):manual_start(obj)
    service=ScenarioDdsCore(binding,core or previous.new_core(),cio)
    process=NS(exit_code=None,close_code=0,creations=0,stops=0,waits=0)
    def stop():process.stops+=1;service.close()
    def wait(t):process.waits+=1;process.exit_code=process.close_code;return process.exit_code
    def factory(session,worker,token):
        process.creations+=1;service.start()
        return WorkerHandle(session,worker,token,lambda:True,lambda:process.exit_code,stop,wait)
    worker=OwnedScenarioWorker(binding.session_id,'explicit-ros-api-double',factory,close_timeout_s=.2)
    peer=ScenarioDdsPeer(binding,pio,worker)
    def pump(seconds):
        pio.pump_once();cio.pump_once()
        if not cg.fault.is_set():service.process_once()
        cio.pump_once();pio.pump_once()
        # Flush a second callback to exercise duplicate-before-consume detection.
        if pio.node.pending:pio.pump_once()
        steady.advance(.001)
    pio.wait=pump
    def close():return peer.close()
    return NS(backend=peer,peer=peer,wire=pio,worker=worker,process=process,endpoint=service.endpoint,
        service=service,steady=steady,pio=pio,cio=cio,bus=bus,pump=pump,close=close)


class DdsTests(unittest.TestCase):
    def setUp(self):self.s=system();self.s.peer.start()
    def tearDown(self):self.s.close()
    def observe(self,frame=20):
        r=request(frame);return self.s.peer.observe(r.estimate,r.selection,r.clock)
    def test_factory_qos_topics_and_no_ros_timer(self):
        self.assertTrue(self.s.pio.ready());self.assertTrue(self.s.cio.ready())
        self.assertEqual('use_sim_time',self.s.pio.node.kwargs['parameter_overrides'][0].name)
        self.assertTrue(self.s.pio.node.kwargs['parameter_overrides'][0].value)
        self.assertNotEqual(scenario_namespace(request().binding),scenario_namespace(replace(request().binding,session_id='new')))
        self.assertEqual({'request','reply'},{x.rsplit('/',1)[-1] for n in self.s.bus.nodes for x in n.pubs})
    def test_real_factory_mock_pubsub_one_core_and_consume(self):
        c=self.s.endpoint.core.follow.controller
        with patch.object(c,'step',wraps=c.step) as step:
            self.observe();self.s.steady.advance(.049);self.observe(21)
            self.assertEqual(2,step.call_count)
        self.assertEqual({'request-1':1,'request-2':1},self.s.endpoint.step_counts)
        self.assertEqual(self.s.endpoint.step_counts,self.s.peer.tracker.consumed)
        self.assertEqual(4,len(self.s.bus.sent))
        self.assertFalse(self.s.peer.roundtrips[0]['request_to_consume_s']<0)
    def test_reply_identity_and_malformed_faults(self):
        for key in ('run_id','session_id','world_id','ego_id','request_id','schema','malformed'):
            with self.subTest(key=key):
                s=system();s.peer.start()
                def change(topic,wire):
                    if topic!='reply':return [wire]
                    if key=='malformed':return ['{']
                    d=json.loads(wire)
                    if key=='schema':d['schema']='wrong'
                    elif key=='request_id':d['payload'][key]='wrong'
                    else:
                        v=d['payload']['binding'][key]
                        d['payload']['binding'][key]=v+1 if isinstance(v,int) else v+'wrong'
                    return [json.dumps(d)]
                s.bus.filter=change;r=request()
                with self.assertRaises((RuntimeError,ValueError)):s.peer.observe(r.estimate,r.selection,r.clock)
                self.assertEqual({},s.peer.tracker.consumed)
                EVIDENCE.append(dict(case=key,reason=s.peer.tracker.reason,state=s.peer.state))
                s.bus.filter=lambda t,w:[w]
                with self.assertRaises(RuntimeError):s.peer.observe(r.estimate,r.selection,r.clock)
                s.close()
    def test_duplicate_reply_and_queue_bounded(self):
        self.s.bus.filter=lambda topic,wire:[wire,wire] if topic=='reply' else [wire]
        with self.assertRaisesRegex(RuntimeError,'OVERFLOW'):self.observe()
        self.assertEqual(1,self.s.pio.rx.qsize());self.assertEqual(1,len(self.s.endpoint.step_counts))
        self.assertEqual({},self.s.peer.tracker.consumed)
    def test_duplicate_and_reverse_request_no_second_step(self):
        self.observe();wire=next(w for t,w in self.s.bus.sent if t.endswith('/request'))
        self.s.cio.receive(NS(data=wire))
        with self.assertRaisesRegex(RuntimeError,'DUPLICATE_REQUEST'):self.s.service.process_once()
        self.assertEqual(1,len(self.s.endpoint.step_counts))
        with self.assertRaises(RuntimeError):self.observe(19)
    def test_reordered_fresh_id_rejected(self):
        self.observe()
        with self.assertRaisesRegex(RuntimeError,'OUT_OF_ORDER'):self.observe(19)
        self.assertEqual(1,len(self.s.endpoint.step_counts))
    def test_missing_reply_frozen_ros_clock_wall_timeout(self):
        self.s.bus.filter=lambda t,w:[] if t=='reply' else [w]
        with self.assertRaisesRegex(RuntimeError,'TIMEOUT'):self.observe()
        self.assertEqual(20,self.s.peer.tracker.pending.clock.frame)
        self.assertLessEqual(self.s.steady.value-100.,.206)
        self.assertEqual({},self.s.peer.tracker.consumed)
        EVIDENCE.append(dict(case='frozen_clock_drop',elapsed_wall_s=self.s.steady.value-100.,reason=self.s.peer.guard.reason))
    def test_stale_response_after_next_request(self):
        self.observe();old=next(w for t,w in self.s.bus.sent if t.endswith('/reply'))
        self.s.bus.filter=lambda t,w:[old] if t=='reply' else [w]
        with self.assertRaisesRegex(ValueError,'correlation'):self.observe(21)
    def test_delayed_response_after_timeout(self):
        self.observe();old=next(w for t,w in self.s.bus.sent if t.endswith('/reply'))
        self.s.steady.advance(.201)
        with self.assertRaisesRegex(RuntimeError,'STREAM_TIMEOUT'):self.s.peer.poll()
        self.s.pio.receive(NS(data=old))
        with self.assertRaises(RuntimeError):self.observe(21)
        self.assertEqual(1,len(self.s.peer.tracker.consumed))
    def test_worker_exit_latched_and_cleanup_once(self):
        self.observe();self.s.process.exit_code=7
        with self.assertRaisesRegex(RuntimeError,'WORKER_EXIT:7'):self.observe(21)
        result=self.s.close();self.assertEqual('EXIT_FAILED',result['worker']['status'])
        self.assertIs(result,self.s.close())
    def test_graph_duplicate_endpoint_blocks(self):
        api=self.s.bus.api()
        stray=create_scenario_io(request().binding,'core',SteadyGuard(self.s.steady),_test_api=api)
        try:
            self.s.pio.pump_once()
            with self.assertRaisesRegex(RuntimeError,'GRAPH_CHANGED'):self.observe()
        finally:stray.close()
    def test_stalled_callback_returns_no_late_normal_command(self):
        original=self.s.pio.executor.before_callback
        self.s.pio.executor.before_callback=lambda:self.s.steady.advance(.201)
        with self.assertRaisesRegex(RuntimeError,'TIMEOUT'):self.observe()
        self.assertEqual({},self.s.peer.tracker.consumed)
        self.s.pio.executor.before_callback=original
    def test_shutdown_and_no_foreign_nodes_destroyed(self):
        api=self.s.bus.api();foreign=create_scenario_io(replace(request().binding,session_id='other'),
            'core',SteadyGuard(self.s.steady),_test_api=api)
        try:
            self.observe();result=self.s.close()
            self.assertEqual([],result['errors']);self.assertFalse(foreign.node.destroyed)
            self.assertEqual((1,1,1),(self.s.process.creations,self.s.process.stops,self.s.process.waits))
        finally:foreign.close()
    def test_config_fingerprint_mismatch_before_core_creation(self):
        with self.assertRaisesRegex(ValueError,'HASH_MISMATCH'):
            load_scenario_dds_core(ROOT,request().binding,self.s.cio,requested_speed_mps=10/3.6)
    def test_existing_config_factory_matches_binding_and_geometry(self):
        saved=json.loads((ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-31/saved-evidence-03.json').read_bytes())
        binding=replace(request().binding,core_config_sha256=saved['core_config_sha256'])
        io=create_scenario_io(binding,'core',SteadyGuard(self.s.steady),_test_api=self.s.bus.api())
        service=load_scenario_dds_core(ROOT,binding,io,requested_speed_mps=10/3.6)
        try:
            c=service.endpoint.core.follow.controller
            self.assertEqual('baseline',c.integral_policy)
            self.assertEqual((2.86046875,1.2217303432379762),(c.wheelbase,c.max_steer))
        finally:service.close()
    def test_stuck_io_cleanup_not_success_or_concurrent_destroy(self):
        self.s.pio.thread=NS(is_alive=lambda:True,join=lambda timeout:None)
        result=self.s.close()
        self.assertEqual('FAIL',result['io']['status'])
        self.assertFalse(self.s.pio.node.destroyed)
    def test_normal_worker_stop_precedes_peer_node_destruction(self):
        old=self.s.worker.handle.request_stop
        def stop():
            self.assertFalse(self.s.pio.node.destroyed)
            old()
        self.s.worker.handle=replace(self.s.worker.handle,request_stop=stop)
        self.assertEqual([],self.s.close()['errors'])


class IndependentGuardTests(unittest.TestCase):
    def blocked_test(self,kind):
        bus=Bus();api=bus.api();guard=SteadyGuard()
        peer=create_scenario_io(request().binding,'peer',guard,_test_api=api,use_sim_time=True)
        core=create_scenario_io(request().binding,'core',SteadyGuard(),_test_api=api)
        entered,release=Event(),Event()
        def blocked(*args):entered.set();release.wait(1.5)
        guard.arm();guard.begin();guard.start()
        if kind=='publish':
            peer.publisher.publish=blocked;peer.send('explicit-test')
        else:
            peer.executor.before_callback=blocked
            peer.node.pending.append((peer.receive,NS(data='explicit-test')))
        peer.start()
        try:
            self.assertTrue(entered.wait(.2))
            self.assertTrue(guard.fault.wait(.7))
            self.assertFalse(release.is_set())
            self.assertEqual('REPLY_TIMEOUT',guard.reason)
            elapsed=guard.fault_wall-guard.pending
            self.assertGreater(elapsed,.2)
            EVIDENCE.append(dict(case='independent_'+kind,elapsed_wall_s=elapsed,
                executor_still_blocked=True,ros_clock='NO_TICK_API_DOUBLE',reason=guard.reason))
        finally:
            release.set();peer.close();core.close();guard.close()
    def test_blocked_executor_callback_monitor_still_runs(self):self.blocked_test('callback')
    def test_blocked_publish_monitor_still_runs(self):self.blocked_test('publish')
    def test_long_core_computation_cannot_publish_after_timeout(self):
        bus=Bus();guard=SteadyGuard();api=bus.api()
        io=create_scenario_io(request().binding,'core',guard,_test_api=api)
        peer=create_scenario_io(request().binding,'peer',SteadyGuard(),_test_api=api)
        service=ScenarioDdsCore(request().binding,previous.new_core(),io)
        manual_start(io);service.start()
        io.receive(NS(data=encode_scenario_request(request())))
        entered,release=Event(),Event();errors=[];original=service.endpoint.core.observe
        def slow(*args,**kwargs):entered.set();release.wait(1.5);return original(*args,**kwargs)
        def run():
            try:service.process_once()
            except RuntimeError as exc:errors.append(str(exc))
        with patch.object(service.endpoint.core,'observe',side_effect=slow):
            t=Thread(target=run);t.start()
            try:
                self.assertTrue(entered.wait(.2));self.assertTrue(guard.fault.wait(.7))
                self.assertEqual(0,io.tx.qsize())
            finally:release.set();t.join(1.)
        self.assertFalse(t.is_alive());self.assertTrue(errors);self.assertEqual(0,io.tx.qsize())
        service.close();peer.close()


class SessionDdsTests(unittest.TestCase):
    """Run selected existing local brake/readback cases with the new API path."""
    setUp=previous.SessionTests.setUp
    tearDown=previous.SessionTests.tearDown
    clock=previous.SessionTests.clock
    def build(self):
        # Existing fixture's factory is patched, NOT the production class/type checks.
        with patch.object(previous,'system',system):return previous.SessionTests.build(self)
    def verify_fault(self,mode):
        loop=self.build();self.assertEqual(1,self.b.normal_requests)
        if mode=='no_reply':self.s.bus.filter=lambda t,w:[] if t=='reply' else [w]
        elif mode=='worker_exit':self.s.process.exit_code=7
        elif mode=='duplicate':self.s.bus.filter=lambda t,w:[w,w] if t=='reply' else [w]
        else:raise AssertionError(mode)
        self.clock(29);loop.step()
        self.assertEqual((0.,1.),(self.w.ego.commands[-1].throttle,self.w.ego.commands[-1].brake))
        self.assertIsNone(loop.termination.result)
        self.clock(30);loop.step();self.assertTrue(loop.termination.result['brake_confirmed'])
        self.assertEqual('NOT_PASSED',loop.termination.result['status'])
        self.assertEqual(1,self.b.normal_requests)
        EVIDENCE.append(dict(case='existing_brake_'+mode,request=loop.termination.request,result=loop.termination.result))
    def test_timeout_brake_and_readback(self):self.verify_fault('no_reply')
    def test_worker_exit_brake_and_readback(self):self.verify_fault('worker_exit')
    def test_duplicate_brake_and_readback(self):self.verify_fault('duplicate')
    def test_actual_peer_stays_disabled_at_scenario_session(self):
        with patch.object(previous,'system',system):
            old=system
            def actual_flag(*args):
                s=old(*args);s.backend.offline_only=False;return s
            with patch.object(previous,'system',actual_flag):
                with self.assertRaisesRegex(ValueError,'OFFLINE_BACKEND_SESSION_BINDING_MISMATCH'):previous.SessionTests.build(self)


if __name__=='__main__':unittest.main()

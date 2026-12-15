"""Resume33 explicit offline doubles. Never imports actual rclpy or boots WSL."""
from dataclasses import asdict
import copy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import sys
import time
from threading import Thread
from types import ModuleType
import unittest
from unittest.mock import patch

from test_scenario_dds import system, Bus
from test_ros2_scenario_contract import request
from autonomy.adapters.scenario_dds import SteadyGuard

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('scenario_smoke_driver',ROOT/'scripts/check_m4_scenario_dds.py')
smoke=importlib.util.module_from_spec(spec);spec.loader.exec_module(smoke)


class SmokeContractTests(unittest.TestCase):
    def test_saved_ten_are_contiguous_and_direct_matches(self):
        samples,identity=smoke.load_samples();expected=smoke.direct_expected(samples)
        self.assertEqual(10,len(expected));self.assertEqual(112,identity['ego_id'])
        self.assertEqual(list(range(samples[0]['clock']['frame'],samples[0]['clock']['frame']+10)),
                         [s['clock']['frame'] for s in samples])
        for n in (0,11,-1,True):
            with self.assertRaises(ValueError):smoke.load_samples(n)

    def test_missing_or_stale_approval_cannot_launch(self):
        with patch.object(smoke.subprocess,'Popen') as launch:
            for approval in ({},dict(approved=True,scope=smoke.SCOPE),
                    dict(approved=True,scope=smoke.SCOPE,phase1_status='PASS',approval_id='offline',
                         user_confirmation='offline fixture only',source_manifest={})):
                with self.assertRaises(ValueError):smoke.validate_approval(approval)
            launch.assert_not_called()

    def test_exact_scope_and_source_required(self):
        m={'offline':'hash'}
        good=dict(approved=True,scope=smoke.SCOPE,phase1_status='PASS',approval_id='offline-only',
                  user_confirmation='test fixture NOT actual authorization',source_manifest=m)
        with patch.object(smoke,'source_manifest',return_value=m):
            smoke.validate_approval(good)
            for key,value in [('sessions',15),('ros_children',30),('retries',1),('samples_max',163)]:
                bad=copy.deepcopy(good);bad['scope'][key]=value
                with self.assertRaises(ValueError):smoke.validate_approval(bad)

    def test_exclusive_records_and_foreign_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);m=dict(binding=asdict(request().binding),owner='offline-owner')
            smoke.receipt(folder,'sample.json',m,pid=1)
            with self.assertRaises(FileExistsError):smoke.receipt(folder,'sample.json',m,pid=2)
            self.assertEqual(1,smoke.bound_read(folder,'sample.json',m)['pid'])
            with self.assertRaisesRegex(RuntimeError,'FOREIGN'):smoke.bound_read(folder,'sample.json',{**m,'owner':'other'})

    def test_supervisor_exactly_two_children_and_one_use_approval(self):
        class Child:
            serial=100
            def __init__(self,*args,**kwargs):
                Child.serial+=1;self.pid=Child.serial;self.returncode=0
            def poll(self):return self.returncode
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);approval=folder/'offline-approval.json';sources={'offline':'hash'}
            smoke.write_new(approval,dict(approved=True,scope=smoke.SCOPE,phase1_status='PASS',
                approval_id='OFFLINE-TEST',user_confirmation='test-only',source_manifest=sources))
            identity=asdict(request().binding);identity.pop('run_id');identity.pop('session_id')
            with patch.object(smoke,'source_manifest',return_value=sources), \
                 patch.object(smoke,'load_samples',return_value=([{}],identity)), \
                 patch.object(smoke,'direct_expected',return_value=[]), \
                 patch.object(smoke,'verify_results',return_value=dict(status='PASS')), \
                 patch.object(smoke.sys,'platform','linux'), \
                 patch.dict(os.environ,dict(WSL_DISTRO_NAME='Ubuntu-22.04',RMW_IMPLEMENTATION='rmw_fastrtps_cpp',
                            ROS_LOCALHOST_ONLY='1',ROS_DOMAIN_ID='142')), \
                 patch.object(smoke.subprocess,'Popen',side_effect=Child) as launch:
                self.assertEqual(0,smoke.supervise(folder/'test-session',approval))
                self.assertEqual(2,launch.call_count)
                m=smoke.read(folder/'test-session/manifest.json')
                self.assertTrue(m['binding']['run_id'].startswith('m4dds-resume33-'))
                self.assertEqual(['core','peer'],[c.args[0][4] for c in launch.call_args_list])
                with self.assertRaises(FileExistsError):smoke.supervise(folder/'forbidden-retry',approval)
                self.assertEqual(2,launch.call_count)

    def test_graph_rejects_foreign_namespace(self):
        class Node:
            def get_node_names_and_namespaces(self):return [('scenario_peer','/s'),('scenario_core','/s')]
        class IO:
            namespace='/s';node=Node()
            def record(self,*args,**kw):pass
        io=IO();smoke.check_smoke_graph(io)
        io.node.get_node_names_and_namespaces=lambda:[('scenario_peer','/s'),('other','/foreign')]
        with self.assertRaisesRegex(RuntimeError,'GRAPH'):smoke.check_smoke_graph(io)

    def test_full_child_entrypoints_with_explicit_ros_doubles(self):
        # Two threads are ONLY an offline call-path double, not independent DDS processes.
        samples,identity=smoke.load_samples();binding=smoke.codec.ScenarioBinding('offline33','offline-session33',**identity)
        sources={'explicit_offline_double':'hash'};bus=Bus();real_factory=smoke.create_scenario_io
        class Context:
            def __init__(self):self.live=True
            def ok(self):return self.live
            def shutdown(self):self.live=False
        rclpy=ModuleType('rclpy');rclpy.__file__='EXPLICIT_TEST_DOUBLE'
        rclpy.init=lambda **kwargs:None
        context=ModuleType('rclpy.context');context.Context=Context
        utilities=ModuleType('rclpy.utilities');utilities.get_rmw_implementation_identifier=lambda:'rmw_fastrtps_cpp'
        def factory(*args,**kwargs):
            io=real_factory(*args,**kwargs,_test_api=bus.api())
            io.node.get_node_names_and_namespaces=lambda:[(n.name,n.namespace) for n in bus.nodes if not n.destroyed]
            return io
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);m=dict(binding=asdict(binding),owner='offline-owner',nonce='offline-nonce',
                supervisor_pid=os.getppid(),samples=samples,source_manifest=sources)
            smoke.write_new(folder/'manifest.json',m)
            for role in ('core','peer'):smoke.receipt(folder,role+'-born.json',m,pid=os.getpid())
            codes={};errors=[]
            def child(role):
                try:codes[role]=smoke.run_child(folder,role,m['owner'])
                except BaseException as exc:errors.append(repr(exc));codes[role]=1
                smoke.receipt(folder,role+'-exit.json',m,pid=os.getpid(),exit_code=codes[role])
            with patch.dict(sys.modules,{'rclpy':rclpy,'rclpy.context':context,'rclpy.utilities':utilities}), \
                 patch.object(smoke,'source_manifest',return_value=sources), \
                 patch.object(smoke,'create_scenario_io',side_effect=factory):
                threads=[Thread(target=child,args=(role,),daemon=True) for role in ('core','peer')]
                for t in threads:t.start()
                for t in threads:t.join(8.)
                self.assertFalse(any(t.is_alive() for t in threads))
            result=smoke.verify_results(folder,m,codes,[])
            self.assertEqual([],errors);self.assertEqual('PASS',result['status'],result)
            self.assertEqual(10,result['normal_samples'])
            for role in ('core','peer'):
                events=[json.loads(line)['event'] for line in (folder/(role+'-timeline.jsonl')).read_text().splitlines()]
                self.assertIn('publish_start',events);self.assertIn('receive',events)

    def test_peer_readiness_wire_exchange_before_activation(self):
        s=system();s.pio.trace=s.cio.trace=True;steps=[]
        def startup_pump(seconds):
            s.pio.pump_once();s.cio.pump_once()
            incoming=s.cio.take()
            if incoming:
                self.assertIsNone(s.peer.guard.anchor);self.assertEqual({},s.endpoint.step_counts)
                self.assertEqual(smoke.probe(s.pio.binding,'nonce','HELLO'),incoming[0])
                s.cio.send(smoke.probe(s.pio.binding,'nonce','READY'));steps.append('wire_pair')
            s.cio.pump_once();s.pio.pump_once();s.steady.advance(.001)
        s.pio.wait=startup_pump
        try:
            s.peer.start(before_activate=lambda:smoke.handshake(s.pio,'nonce','peer'))
            self.assertEqual(['wire_pair'],steps);self.assertIsNotNone(s.peer.guard.anchor)
            s.pio.wait=s.pump;r=request();s.peer.observe(r.estimate,r.selection,r.clock)
            self.assertEqual({'request-1':1},s.endpoint.step_counts)
            events={e['event'] for e in s.pio.events}
            self.assertTrue({'request_created','request_deadline','publish_start','publish_end',
                'receive','validation_start','consumed','bidirectional_ready'}<=events)
            self.assertTrue({'compute_start','compute_end'}<={e['event'] for e in s.cio.events})
        finally:s.close()

    def test_core_probe_is_not_controller_request(self):
        s=system();s.service.start()
        try:
            s.cio.receive(type('Msg',(),dict(data=smoke.probe(s.cio.binding,'n','HELLO')))())
            smoke.handshake(s.cio,'n','core')
            self.assertEqual({},s.endpoint.step_counts);self.assertIsNone(s.cio.guard.anchor)
            self.assertEqual(smoke.probe(s.cio.binding,'n','READY'),s.cio.tx.get_nowait())
        finally:s.service.close();s.pio.close()

    def test_readiness_missing_or_wrong_reply_latches_before_request(self):
        for wrong in (False,True):
            s=system()
            def wait(seconds):
                if wrong and s.pio.rx.empty():
                    s.pio.receive(type('Msg',(),dict(data=smoke.probe(s.pio.binding,'wrong','READY')))())
                s.steady.advance(.01)
            s.pio.wait=wait
            try:
                with self.assertRaises(RuntimeError):
                    s.peer.start(before_activate=lambda:smoke.handshake(s.pio,'n','peer',limit_s=.03))
                self.assertEqual('ABORTED',s.peer.state);self.assertEqual({},s.endpoint.step_counts)
                self.assertIsNone(s.peer.guard.anchor)
            finally:s.close()

    def test_monotonic_deadline_and_detection_lateness_distinct(self):
        now=[1.];g=SteadyGuard(lambda:now[0]);g.arm();g.begin()
        now[0]=1.251
        with self.assertRaisesRegex(RuntimeError,'REPLY_TIMEOUT'):g.check()
        value=smoke.guard_result(g)
        self.assertAlmostEqual(1.2,value['deadline_local_s'])
        self.assertAlmostEqual(.051,value['detection_lateness_s'])

    def test_delegated_worker_only_requests_owned_stop(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);m=dict(binding=asdict(request().binding),owner='offline')
            for name in ('core-born.json','core-initialized.json'):smoke.receipt(folder,name,m,pid=42)
            worker=smoke.delegated_worker(folder,m);worker.start();worker.check()
            def owned_exit(seconds):
                smoke.receipt(folder,'core-exit.json',m,pid=42,exit_code=0)
                return 0
            # Explicit fake parent wait, no process creation or OS signal.
            object.__setattr__(worker.handle,'wait',owned_exit)
            self.assertEqual('PASS',worker.close()['status']);worker.close()
            self.assertTrue((folder/'stop-core.json').exists())

    def test_wrong_core_pid_no_worker_authority(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);m=dict(binding=asdict(request().binding),owner='offline')
            smoke.receipt(folder,'core-born.json',m,pid=1);smoke.receipt(folder,'core-initialized.json',m,pid=2)
            worker=smoke.delegated_worker(folder,m)
            with self.assertRaisesRegex(RuntimeError,'PID'):worker.start()
            worker.close();self.assertFalse((folder/'stop-core.json').exists())

    def test_cleanup_only_supplied_owned_handles(self):
        class Child:
            def __init__(self,pid,code=None):self.pid=pid;self.code=code;self.calls=[]
            def poll(self):return self.code
            def terminate(self):self.calls.append('terminate');self.code=-15
            def kill(self):self.calls.append('kill');self.code=-9
        a,b,foreign=Child(1),Child(2,0),Child(3);events=[]
        exits=smoke.close_owned({'core':a,'peer':b},100.,events,clock=lambda:1.)
        self.assertEqual({'core':-15,'peer':0},exits);self.assertEqual([],foreign.calls)
        self.assertEqual(['terminate'],a.calls);self.assertEqual([],b.calls)

    def test_result_requires_core_state_counts_clean_exit_and_rtt(self):
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);sample=dict(command={'a':1},target={'b':2})
            m=dict(binding=asdict(request().binding),owner='offline',samples=[sample])
            base=dict(status='PASS',watchdog_before_close=dict(reason=None),
                      cleanup=dict(io=dict(status='PASS'),guard=dict(status='CLOSED'),errors=[],
                                   worker=dict(status='PASS'),core=dict(state='CLOSED',sensor_cleanup_errors=[])))
            peer=dict(**base,role='peer',consumed={'request-1':1},roundtrips=[dict(request_to_consume_s=.01)],
                observed=[dict(request_id='request-1',expected_state={'i':2},stream_interval_s=None,**sample)])
            core=dict(**base,role='core',step_counts={'request-1':1},controller_calls={'request-1':1},
                observed=[dict(request_id='request-1',state={'i':2})])
            smoke.receipt(folder,'peer-result.json',m,**peer);smoke.receipt(folder,'core-result.json',m,**core)
            self.assertEqual('PASS',smoke.verify_results(folder,m,dict(core=0,peer=0),[])['status'])
            self.assertEqual('FAIL',smoke.verify_results(folder,m,dict(core=1,peer=0),[])['status'])
            self.assertEqual('FAIL',smoke.verify_results(folder,m,dict(core=0,peer=0),['kill'])['status'])
            core['controller_calls']['request-1']=2
            with patch.object(smoke,'bound_read',side_effect=[peer,core]):
                self.assertIn('EXACTLY_ONCE',smoke.verify_results(folder,m,dict(core=0,peer=0),[])['errors'])
            core['controller_calls']['request-1']=1;core['observed'][0]['state']={'i':3}
            with patch.object(smoke,'bound_read',side_effect=[peer,core]):
                self.assertIn('STATE',smoke.verify_results(folder,m,dict(core=0,peer=0),[])['errors'])


if __name__=='__main__':unittest.main()

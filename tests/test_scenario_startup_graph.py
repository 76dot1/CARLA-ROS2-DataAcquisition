"""Deterministic startup order tests, no sleep, process or DDS execution."""
from dataclasses import asdict
import copy
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import m4_dds_startup as startup
import m4_scenario_c_batch as batch
from test_scenario_dds_smoke import smoke as d
from test_ros2_scenario_contract import request


class Fixture:
    def __init__(self,graphs=None,role='core',probe_at=0.,wrong=False):
        self.now=0.;self.binding=request().binding;self.namespace='/offline';self.role=role
        self.expected=[('scenario_core',self.namespace),('scenario_peer',self.namespace)]
        self.graphs=graphs or [self.expected];self.queries=[];self.events=[];self.sent=[];self.taken=False
        self.counts={'subscriptions':1,'publishers':1};self.probe_at=probe_at;self.wrong=wrong
        self.guard=d.SteadyGuard(lambda:self.now)
        self.node=NS(get_node_names_and_namespaces=self.query,count_publishers=lambda topic:self.counts['publishers'])
        self.publisher=NS(get_subscription_count=lambda:self.counts['subscriptions']);self.sub_topic='request'
    def query(self):
        value=self.graphs[min(len(self.queries),len(self.graphs)-1)];self.queries.append(copy.deepcopy(value))
        if isinstance(value,Exception):raise value
        return copy.deepcopy(value)
    def record(self,event,**kw):self.events.append(dict(event=event,**copy.deepcopy(kw)))
    def ready(self):return all(v==1 for v in self.counts.values())
    def wait(self,s):self.now+=.01
    def take(self):
        if not self.taken and self.probe_at is not None and self.now>=self.probe_at:
            self.taken=True;return d.probe(self.binding,'wrong' if self.wrong else 'n','HELLO' if self.role=='core' else 'READY'),self.now
        return None
    def send(self,wire):self.sent.append(wire)
    def run(self,limit=.05,check=lambda:None):
        return d.handshake(self,'n',self.role,check,limit,lambda:d.check_smoke_graph(self))


class GraphStartupTests(unittest.TestCase):
    def test_immediate_ready_same_predicate_probe_and_no_active_anchor(self):
        io=Fixture();io.run();self.assertEqual('READY',io.startup_state['phase'])
        self.assertEqual([d.probe(io.binding,'n','READY')],io.sent);self.assertIsNone(io.guard.anchor)
        self.assertEqual(io.expected,io.startup_state['last_graph']['raw_nodes'])

    def test_hello_before_graph_pending_then_ready_with_one_deadline(self):
        io=Fixture();io.graphs=[io.expected[:1],io.expected[:1],io.expected];io.run()
        samples=[e for e in io.events if e['event']=='startup_graph_snapshot']
        self.assertEqual('PENDING',samples[0]['status']);self.assertTrue(samples[1]['hello_received'])
        self.assertEqual({.05},{e['deadline_s'] for e in samples});self.assertAlmostEqual(.02,io.now)
        self.assertEqual(1,len(io.sent));self.assertEqual('READY',io.startup_state['phase'])

    def test_graph_before_hello_and_peer_ready_before_graph(self):
        for role in ('core','peer'):
            io=Fixture(role=role,probe_at=.02);io.run();self.assertEqual('READY',io.startup_state['phase'])
            self.assertEqual(1,len(io.sent))
        io=Fixture(role='peer');io.graphs=[[],io.expected];io.run()
        self.assertEqual('READY',io.startup_state['phase']);self.assertEqual(1,len(io.sent))

    def test_missing_timeout_fixed_origin_no_deadline_reset(self):
        io=Fixture(graphs=[[]])
        with self.assertRaisesRegex(RuntimeError,'STARTUP_TIMEOUT'):io.run()
        self.assertEqual(.05,io.startup_state['deadline_s']);self.assertLessEqual(io.now,.061)
        self.assertTrue(io.startup_state['hello_received']);self.assertEqual([],io.sent)
        terminal=io.events[-1];self.assertEqual('startup_rejected',terminal['event'])
        self.assertEqual([],terminal['graph']['raw_nodes']);self.assertEqual('PENDING',terminal['graph']['status'])

    def test_unexpected_and_duplicate_preserve_raw_and_predicate(self):
        for duplicate in (False,True):
            io=Fixture();raw=io.expected+[io.expected[0] if duplicate else ('foreign','/other')];io.graphs=[raw]
            with self.assertRaisesRegex(RuntimeError,'GRAPH'):io.run()
            evidence=io.events[-1]['graph'];self.assertEqual(raw,evidence['raw_nodes'])
            self.assertEqual(3,len(evidence['raw_nodes']));self.assertEqual(1,len(io.queries))
            self.assertFalse(evidence['predicates']['no_duplicate' if duplicate else 'no_unexpected'])
            self.assertEqual([],io.sent)

    def test_bad_binding_rejected_not_pending(self):
        io=Fixture(wrong=True)
        with self.assertRaisesRegex(RuntimeError,'PROBE_MISMATCH'):io.run()
        self.assertEqual('ABORTED',io.startup_state['phase']);self.assertEqual([],io.sent)

    def test_query_error_and_child_exit_are_distinct(self):
        io=Fixture(graphs=[RuntimeError('query offline error')])
        with self.assertRaisesRegex(RuntimeError,'GRAPH_QUERY_ERROR'):io.run()
        self.assertEqual('ERROR',io.events[-1]['graph']['status'])
        self.assertIn('query offline error',io.events[-1]['graph']['query_error'])
        io=Fixture()
        def died():raise RuntimeError('WORKER_EXIT:7')
        with self.assertRaisesRegex(RuntimeError,'WORKER_EXIT:7'):io.run(check=died)
        self.assertEqual([],io.queries);self.assertEqual('WORKER_EXIT:7',io.events[-1]['error'])

    def test_connection_missing_pending_excess_conflict(self):
        io=Fixture();io.counts['subscriptions']=0
        def check():
            if io.now>=.02:io.counts['subscriptions']=1
        io.run(check=check);self.assertEqual('READY',io.startup_state['phase'])
        io=Fixture();io.counts['publishers']=2
        with self.assertRaisesRegex(RuntimeError,'CONFLICT'):io.run()
        self.assertTrue(io.events[-1]['graph']['predicates']['connection_conflict'])

    def test_active_or_aborted_cannot_reenter_pending(self):
        io=Fixture();io.run();io.graphs=[[]]
        with self.assertRaisesRegex(RuntimeError,'CONFLICT'):d.check_smoke_graph(io)
        with self.assertRaisesRegex(RuntimeError,'CANNOT_REENTER'):io.run()
        io=Fixture();io.guard.arm()
        with self.assertRaisesRegex(RuntimeError,'CANNOT_REENTER'):io.run()
        io=Fixture(graphs=[[]])
        with self.assertRaisesRegex(RuntimeError,'TIMEOUT'):io.run()
        io.graphs=[io.expected]
        with self.assertRaisesRegex(RuntimeError,'CANNOT_REENTER'):io.run()

    def test_evidence_and_decision_same_query_no_postfailure_replacement(self):
        io=Fixture();bad=[*io.expected,('other','/')];io.graphs=[bad,io.expected]
        with self.assertRaises(RuntimeError):io.run()
        self.assertEqual([bad],io.queries);self.assertEqual(bad,io.events[-1]['graph']['raw_nodes'])
        bad.clear();self.assertEqual(3,len(io.events[-1]['graph']['raw_nodes']))

    def test_diagnostic_failure_never_ready_and_keeps_primary_conflict(self):
        for conflict in (False,True):
            io=Fixture()
            if conflict:io.graphs=[io.expected+[('other','/')]]
            old=io.record
            def record(event,**fields):
                if event=='startup_graph_snapshot':raise OSError('offline evidence writer')
                old(event,**fields)
            io.record=record
            with self.assertRaisesRegex(RuntimeError,'GRAPH_CONFLICT' if conflict else 'DIAGNOSTIC_ERROR'):io.run()
            self.assertTrue(io.startup_diagnostic_errors);self.assertEqual('ABORTED',io.startup_state['phase'])

    def test_C11_callback_hook_inactive_until_normal_prefix_armed(self):
        events=[];received=[]
        guard=NS(reason=None,fault=NS(is_set=lambda:True))
        io=NS(receive=lambda msg:received.append(msg.data),subscription=NS(callback=None),guard=guard,
              record=lambda event,**kw:events.append(event),rx=NS(qsize=lambda:0))
        wire='{"kind":"reply","payload":{"request_id":"request-3"}}'
        batch.install_callback_hook(io,'C11')
        with patch.object(batch,'Event') as event:
            io.subscription.callback(NS(data=wire));event.assert_not_called()
            self.assertNotIn('occupied_callback_enter',events)
            io.c_callback_fault_armed=True;io.subscription.callback(NS(data=wire))
            event.return_value.wait.assert_called_once_with(.3)
        self.assertEqual(2,len(received));self.assertEqual(1,events.count('occupied_callback_enter'))

    def test_new_remaining_contract_excludes_C01_to_C10(self):
        value=dict(test_profile=batch.PROFILE,batch_contract=batch.REMAINING_CONTRACT,scope=batch.REMAINING_SCOPE)
        self.assertEqual(('C11','C12','C13'),batch.batch_spec(value)[2])
        for contract in ({**batch.REMAINING_CONTRACT,'cases':['C10','C11','C12','C13']},
                         {**batch.REMAINING_CONTRACT,'cases':['C12','C11','C13']}):
            with self.assertRaises(ValueError):batch.validate_batch({**value,'batch_contract':contract})
        with self.assertRaises(ValueError):batch.validate_batch({**value,'scope':batch.SCOPE})

    def test_remaining_batch_exact_three_new_sessions_and_no_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);a=root/'approval.json';source={'offline':'hash'};calls=[]
            d.write_new(a,dict(approved=True,phase1_status='PASS',approval_id='OFFLINE44',user_confirmation='TEST ONLY',
                test_profile=batch.PROFILE,batch_contract=batch.REMAINING_CONTRACT,scope=batch.REMAINING_SCOPE,source_manifest=source))
            def supervise(folder,approval):
                v=d.read(approval);batch.validate_case(v);batch.child_authority(d,approval,v)
                calls.append(v['case_id']);folder.mkdir();d.write_new(folder/'assessment.json',dict(status='PASS'));return 0
            with patch.object(d,'source_manifest',return_value=source),patch.object(d,'supervise',side_effect=supervise):
                self.assertEqual(0,batch.supervise(d,root/'batch',a));self.assertEqual(['C11','C12','C13'],calls)
                with self.assertRaises(FileExistsError):batch.supervise(d,root/'retry',a)
                self.assertEqual(3,len(calls))

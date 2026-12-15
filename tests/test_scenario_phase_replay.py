"""Resume50 same child with ROS doubles, plus pure schedule/assessment gates."""
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace as NS
from threading import Thread
from unittest.mock import patch
import copy,json,os,time,unittest
from test_scenario_phase_actual_test import d,suite,auth,api_double
import m4_phase_replay as r

EVIDENCE=[]
def manifest():
    samples,expected,plan,identity=r.inputs(d)
    return dict(test_profile=r.PROFILE,time_contract=auth.POLICY,scope=copy.deepcopy(auth.REPLAY_SCOPE),
        phase_test_contract=copy.deepcopy(auth.REPLAY_CONTRACT),case_id='PHASE163',case_spec=r.SPEC,
        samples=samples,expected=expected,timing_plan=plan,input_sha256=r.digest(dict(samples=samples,expected=expected,plan=plan)),
        binding=asdict(d.codec.ScenarioBinding('offline50-only','offline50-session',**identity)),
        supervisor_pid=os.getpid(),owner='OFFLINE50',nonce='OFFLINE50',source_manifest={})

class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m=manifest()
    def test_exact_source_modes_clock_stride_inputs(self):
        r.validate(d,self.m);p=self.m['timing_plan'];s=self.m['samples']
        self.assertAlmostEqual(21.335612213,p['interval_sum_s']);self.assertEqual(9,len(p['over_02']))
        self.assertEqual(81,sum(x['selection']['observation']['stamp']['frame']!=x['clock']['frame'] for x in s))
    def test_wrong_count_hash_case_or_input(self):
        for changes in ({'samples':self.m['samples'][:-1]},{'input_sha256':'bad'},{'case_id':'NORMAL3'},
                        {'timing_plan':{}},{'expected':self.m['expected'][:-1]}):
            with self.subTest(changes=list(changes)),self.assertRaises(ValueError):r.validate(d,{**self.m,**changes})
    def test_profile_scope_and_tolerance_cannot_expand(self):
        for changes in ({'scope':{**auth.REPLAY_SCOPE,'sessions':2}},
            {'phase_test_contract':{**auth.REPLAY_CONTRACT,'fidelity_tolerance_s':.011}},
            {'phase_test_contract':{**auth.REPLAY_CONTRACT,'carla_enabled':True}}):
            with self.assertRaises(ValueError):auth.validate_profile({**self.m,**changes})
    def test_49_and_smoke_defaults_unchanged(self):
        self.assertEqual(3,d.scope_for(auth.PROFILE)['samples_max']);self.assertEqual(5,d.scope_for(auth.PROFILE)['sessions'])
        self.assertEqual(10,d.scope_for()['samples_max']);self.assertEqual(163,d.scope_for(r.PROFILE)['samples_max'])
        self.assertEqual(9,auth.LIMITS['phase_ack_publish_max'])
    def test_reference_mismatch_is_immediate(self):
        p=dict(command=self.m['samples'][0]['command'],detail=dict(target=self.m['samples'][0]['target']))
        r.verify_reply(self.m,0,p,self.m['expected'][0]['state'])
        with self.assertRaises(RuntimeError):r.verify_reply(self.m,0,{**p,'command':{}},self.m['expected'][0]['state'])
        with self.assertRaises(RuntimeError):r.verify_reply(self.m,0,p,{})

class ScheduleTests(unittest.TestCase):
    def make(self,gap=.1):
        self.now=10.;self.fault=False;self.deadline=12.;self.events=[]
        def check():
            if self.fault or self.now>self.deadline:raise RuntimeError('PREPARE_DEADLINE')
        self.wait=NS(check=check)
        self.phase=NS(stage='PREPARE',epoch=1,guard=NS(monotonic=lambda:self.now,deadline=self.deadline))
        io=NS(record=lambda e,**kw:self.events.append(dict(event=e,**kw)))
        def pause(seconds):self.now+=seconds
        return r.Replay({'intervals':[{'interval_s':gap} for _ in range(162)]},self.phase,io,pause=pause)
    def test_fixed_target_no_double_count_or_catch_up(self):
        x=self.make();a=x.deliver(0,self.wait);self.now+=.04;self.phase.epoch=2;b=x.deliver(1,self.wait)
        self.assertAlmostEqual(.1,b['actual_s']-a['actual_s'])
        self.now+=.16;self.phase.epoch=3;c=x.deliver(2,self.wait)
        self.assertTrue(c['fidelity_failed']);self.assertTrue(x.fidelity_fail)
        self.now+=.02;self.phase.epoch=4;z=x.deliver(3,self.wait)
        self.assertAlmostEqual(10.3,z['target_s']);self.assertGreaterEqual(z['actual_s'],c['actual_s']+.1)
    def test_all_162_intervals_and_drift(self):
        x=self.make()
        for i in range(163):
            self.phase.epoch=i+1;self.deadline=self.now+2;self.phase.guard.deadline=self.deadline
            x.deliver(i,self.wait)
        result=r.timing_result(x.rows)
        self.assertEqual('PASS',result['status']);self.assertEqual(162,result['recorded_intervals'])
    def test_timeout_stops_before_input_or_next_cycle(self):
        x=self.make(3);x.deliver(0,self.wait);self.phase.epoch=2
        with self.assertRaisesRegex(RuntimeError,'PREPARE_DEADLINE'):x.deliver(1,self.wait)
        self.assertEqual(1,len(x.rows));self.assertEqual(12.,self.phase.guard.deadline)
    def test_wrong_phase_duplicate_and_skipped_input_rejected(self):
        x=self.make();x.deliver(0,self.wait)
        with self.assertRaises(RuntimeError):x.deliver(0,self.wait)
        with self.assertRaises(RuntimeError):x.deliver(2,self.wait)
        self.phase.stage='REQUEST';self.phase.epoch=2
        with self.assertRaises(RuntimeError):x.deliver(1,self.wait)
    def test_fidelity_boundary_does_not_clear_failure(self):
        for e,status in ((0,'PASS'),(.010,'PASS'),(.0100001,'NOT_PASSED'),(-.000001,'NOT_PASSED')):
            rows=[dict(index=i,interval_error_s=None if i==0 else e) for i in range(163)]
            self.assertEqual(status,r.timing_result(rows)['status'])
        self.assertEqual('NOT_PASSED',r.timing_result([])['status'])

class ChildTest(unittest.TestCase):
    def test_same_children_full163_and_final_end_required(self):
        m=manifest();folder=Path(os.environ['M4_OFFLINE_EVIDENCE'])/'PHASE163';folder.mkdir()
        d.write_new(folder/'manifest.json',m);bus,api=api_double();codes={};threads={};exits={}
        for role in ('core','peer'):d.receipt(folder,role+'-born.json',m,pid=os.getpid(),test_double=True)
        def child(role):codes[role]=suite.run_child(d._driver(),folder,m,role,_test_api=api)
        for role in ('core','peer'):
            threads[role]=Thread(target=child,args=(role,));threads[role].start()
        end=time.monotonic()+39
        while time.monotonic()<end and len(exits)<2:
            for role,t in threads.items():
                if not t.is_alive() and role not in exits:
                    exits[role]=codes.get(role,99);d.receipt(folder,role+'-exit.json',m,pid=os.getpid(),exit_code=exits[role])
            time.sleep(.002)
        for t in threads.values():t.join(.1)
        self.assertEqual(2,len(exits))
        result=suite.classify(d._driver(),folder,m,exits,[])
        result.update(external_ros='TEST_DOUBLE',actual='NOT_RUN')
        d.write_new(folder/'offline-assessment.json',result);EVIDENCE.append(result)
        self.assertEqual('PASS',result['status'],result.get('errors'))
        self.assertEqual(163,result['counts']['cycles']);self.assertEqual(489,result['counts']['acks'])
        self.assertTrue(all(n.destroyed for n in bus.nodes))
        # Assessment must not upgrade 163 consumes when the last END is absent.
        old=d.bound_read;p=old(folder,'peer-result.json',m);bad=copy.deepcopy(p)
        bad['driver']['completed'].pop();bad['phase_acks']-=1
        with patch.object(d,'bound_read',side_effect=lambda f,n,v:bad if n=='peer-result.json' else old(f,n,v)):
            rejected=suite.classify(d._driver(),folder,m,exits,[])
        self.assertEqual('FAIL',rejected['status']);self.assertIn('PHASE_COUNTS',rejected['errors'])

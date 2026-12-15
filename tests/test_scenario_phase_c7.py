"""Real project child entry, local threads; only ROS/World are API doubles."""
import copy,json,os,time,unittest,tempfile
from pathlib import Path
from dataclasses import asdict
from threading import Thread
from types import SimpleNamespace as NS
from unittest.mock import patch
from test_scenario_phase_actual_test import d,suite,auth,api_double
import m4_phase_c7 as c7

EVIDENCE=[]

def manifest(case):
    samples,ident=d.load_samples(3)
    return dict(test_profile=c7.PROFILE,time_contract=auth.POLICY,scope=copy.deepcopy(auth.C7_SCOPE),
        phase_test_contract=copy.deepcopy(auth.C7_CONTRACT),case_id=case,case_spec=copy.deepcopy(c7.SPEC[case]),
        binding=asdict(d.codec.ScenarioBinding('offline53-'+case,'offline53-'+case,**ident)),
        owner='OFFLINE53_ONLY',nonce='OFFLINE53',samples=samples,expected=d.direct_expected(samples),
        supervisor_pid=os.getpid(),source_manifest={})

def clock_api():
    bus,api=api_double();base=api.Node
    class Node(base):
        def __init__(self,*a,**kw):super().__init__(*a,**kw);self.clock_ns=0;self.clock_pub=None
        def get_parameter(self,name):return NS(value=True if name=='use_sim_time' else None)
        def get_clock(self):return NS(now=lambda:NS(nanoseconds=self.clock_ns))
        def create_publisher(self,cls,topic,qos):
            if topic!='/clock':return super().create_publisher(cls,topic,qos)
            owner=self
            class ClockPub:
                def get_subscription_count(self):return sum(not n.destroyed for n in bus.nodes)
                def publish(self,msg):
                    for n in bus.nodes:
                        if not n.destroyed:n.pending.append((lambda m,n=n:setattr(n,'clock_ns',m.clock.sec*10**9+m.clock.nanosec),msg))
            self.clock_pub=ClockPub();return self.clock_pub
        def destroy_publisher(self,pub):
            if pub is not self.clock_pub:raise AssertionError('foreign publisher')
            self.clock_pub=None;return True
    api.Node=Node;api.Clock=lambda:NS(clock=NS(sec=0,nanosec=0));return bus,api

def run_pair(case):
    m=manifest(case);folder=Path(os.environ['M4_OFFLINE_EVIDENCE'])/case;folder.mkdir()
    d.write_new(folder/'manifest.json',m);bus,api=clock_api();codes={};threads={};exits={}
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
    if len(exits)!=2:raise AssertionError('CHILD_NOT_CLOSED')
    result=c7.classify(d._driver(),folder,m,exits,[])
    result.update(actual_dds='NOT_RUN',external_api='TEST_DOUBLE',two_processes='NOT_RUN')
    d.write_new(folder/'offline-assessment.json',result);EVIDENCE.append(result)
    return result,bus,folder,m,exits

class ChildTests(unittest.TestCase):
    def check(self,case):
        result,bus,folder,m,exits=run_pair(case)
        self.assertEqual('PASS',result['status'],result)
        self.assertTrue(all(n.destroyed for n in bus.nodes))
        # Exact same classifier must reject superficially successful safety data.
        original=d.bound_read;p=original(folder,'peer-result.json',m)
        for change in ('consume','brake','positive','cleanup','late'):
            bad=copy.deepcopy(p)
            if change=='consume':bad['consumed']['request-3']=1
            elif change=='brake':bad['recovery']['status']='UNKNOWN_NATIVE_PROGRESS'
            elif change=='positive':bad['driver']['positive_applied']=1
            elif change=='cleanup':bad['cleanup']['io']['status']='FAIL'
            else:bad['after_abort_unchanged']=False
            with patch.object(d,'bound_read',side_effect=lambda f,n,v:bad if n=='peer-result.json' else original(f,n,v)):
                self.assertEqual('FAIL',c7.classify(d._driver(),folder,m,exits,[])['status'])
    def test_c01(self):self.check('C01')
    def test_c05(self):self.check('C05')
    def test_c09_prepare(self):self.check('C09-PREPARE')
    def test_c09_request(self):self.check('C09-REQUEST')
    def test_c10(self):self.check('C10')
    def test_c11(self):self.check('C11')
    def test_c12(self):self.check('C12')

class Gates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m=manifest('C01')
    def test_profile_exact_no_legacy_activation(self):
        c7.validate(self.m,d._driver())
        for change in ({'test_profile':auth.PROFILE},{'scope':{**auth.C7_SCOPE,'sessions':8}},
            {'phase_test_contract':{**auth.C7_CONTRACT,'carla_enabled':True}}, {'time_contract':'legacy'},
            {'case_id':'C09'},{'case_spec':{}},{'samples':self.m['samples'][:2]}):
            with self.subTest(change=change),self.assertRaises((ValueError,KeyError)):
                c7.validate({**self.m,**change},d._driver())
    def test_missing_approval_source_or_confirmation(self):
        good={**self.m,'approved':True,'phase1_status':'PASS','user_confirmation':'OFFLINE_FIXTURE',
              'approval_id':'OFFLINE53','source_manifest':d.source_manifest()}
        d.validate_approval(good)
        for change in ({'approved':False},{'phase1_status':'NOT_RUN'},{'user_confirmation':''},
                       {'source_manifest':{}},{'approval_id':''}):
            with self.subTest(change=change),self.assertRaises(ValueError):d.validate_approval({**good,**change})
    def test_no_capability_no_real_ros(self):
        with self.assertRaisesRegex(ValueError,'ACTUAL_PHASE_PROTOCOL_DISABLED'):
            d.prepare_phase_child(d.ROOT,self.m,'core')
    def test_real_world_rejected_and_old_profile_not_c7_authority(self):
        from autonomy.adapters.scenario_diagnostic import require_offline_profile
        from threading import get_ident
        binding=d.codec.ScenarioBinding(**self.m['binding'])
        cap=auth.PhaseTestAuthority(auth._SEAL,binding,'peer',d.ROOT)
        phase=NS(binding=binding,guard=NS(offline_only=False,phase_test_authority=cap),owner_thread=get_ident())
        with self.assertRaisesRegex(ValueError,'TEST_WORLD_ONLY'):require_offline_profile(c7.PROFILE,object(),phase)
        from m4_phase_test_world import TestWorld
        with self.assertRaisesRegex(ValueError,'C7_AUTHORITY_REQUIRED'):
            require_offline_profile(c7.PROFILE,TestWorld(binding,self.m['samples']),phase)
    def test_old_scope_still_exact(self):
        self.assertEqual(5,d.scope_for(auth.PROFILE)['sessions'])
        self.assertEqual(163,d.scope_for(auth.REPLAY_PROFILE)['samples_max'])
        self.assertEqual(10,d.scope_for()['samples_max'])
        self.assertEqual(7,d.scope_for(c7.PROFILE)['sessions'])
    def test_c7_capability_source_binding_single_claim_and_scope(self):
        m=copy.deepcopy(self.m)
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp);folder=parent/'batch/C01';folder.mkdir(parents=True)
            source=parent/'fixture.txt';source.write_text('OFFLINE_NOT_AUTHORIZATION')
            m['source_manifest']={source.relative_to(d.ROOT).as_posix():auth.sha(source)}
            a={**{k:m[k] for k in ('test_profile','time_contract','scope','phase_test_contract','source_manifest')},
               'approved':True,'phase1_status':'PASS','approval_id':'OFFLINE53','user_confirmation':'TEST_ONLY'}
            ap=parent/'approval.json';d.write_new(ap,a)
            bindings={case:{**m['binding'],'run_id':'offline53-'+case,'session_id':'offline53-'+case} for case in auth.C7_CASES}
            b=dict(batch_id='OFFLINE53',approval_sha256=auth.sha(ap),bindings=bindings)
            bp=folder.parent/'batch-manifest.json';d.write_new(bp,b)
            d.write_new(str(ap)+'.used.json',dict(batch_id='OFFLINE53',approval_sha256=auth.sha(ap)))
            m.update(batch_id='OFFLINE53',batch_sha256=auth.sha(bp),supervisor_pid=os.getppid())
            with patch.object(auth.sys,'platform','linux'),patch.dict(os.environ,{'WSL_DISTRO_NAME':'Ubuntu-22.04'}):
                cap=auth.claim(d.ROOT,folder,m,'core');self.assertEqual(c7.PROFILE,cap.profile)
                with self.assertRaises(FileExistsError):auth.claim(d.ROOT,folder,m,'core')
                for bad in ({'supervisor_pid':-1},{'batch_id':'OTHER'},{'case_id':'C99'},
                            {'binding':{**m['binding'],'session_id':'foreign'}}):
                    with self.assertRaises(ValueError):auth.claim(d.ROOT,folder,{**m,**bad},'peer')
                source.write_text('CHANGED')
                with self.assertRaisesRegex(ValueError,'SOURCE_CHANGED'):auth.claim(d.ROOT,folder,m,'peer')
    def test_supervisor_first_unexpected_failure_stops_remaining_no_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp);ap=parent/'approval.json'
            a={**self.m,'approved':True,'phase1_status':'PASS','approval_id':'OFFLINE53_ONLY',
               'user_confirmation':'TEST_ONLY','source_manifest':d.source_manifest()}
            d.write_new(ap,a);seen=[]
            def failed(driver,folder,m):
                seen.append(m['case_id']);return dict(status='FAIL',case_id=m['case_id'],errors=['INJECTED_SUPERVISOR_FIXTURE'])
            with patch.object(suite,'case_supervise',side_effect=failed),patch.object(d.subprocess,'Popen',side_effect=AssertionError('NO_PROCESS')):
                self.assertEqual(1,c7.supervise(d._driver(),parent/'batch',ap))
                self.assertEqual(['C01'],seen)
                with self.assertRaises(FileExistsError):c7.supervise(d._driver(),parent/'batch',ap)
            result=d.read(parent/'batch/batch-result.json');self.assertEqual(list(auth.C7_CASES[1:]),result['not_run'])
    def test_duplicate_run_session_or_wrong_case_folder_rejected(self):
        b={'bindings':{c:{'run_id':c,'session_id':c} for c in auth.C7_CASES}}
        auth.validate_c7_bindings(b,Path('C01'),self.m)
        with self.assertRaises(ValueError):auth.validate_c7_bindings(b,Path('C05'),self.m)
        for key in ('run_id','session_id'):
            bad=copy.deepcopy(b);bad['bindings']['C05'][key]='C01'
            with self.assertRaises(ValueError):auth.validate_c7_bindings(bad,Path('C01'),self.m)

class PrepareDiagnostics(unittest.TestCase):
    def test_remote_end_publication_retires_cycle_next_park_after_old_deadline(self):
        """Resume53 defect expectation replaced; original failure logs retained.

        Positive completed case here; pending/late ACK negative cases in
        test_scenario_phase_end. Not proof of an OS scheduling cause.
        """
        from test_scenario_phase_dds import PhaseDdsTests
        # Reuse external fixture assembly only, not a testcase/test method.
        from test_scenario_phase import Harness
        from test_scenario_phase_dds import assemble
        h=Harness(assembly=assemble)
        try:
            h.loop.step();old=h.cg.deadline
            h.world.tick();h.boundary.confirm_previous(h.current())
            self.assertEqual('COMPLETE',h.remote.stage)
            self.assertIsNone(h.cg.deadline)
            # Delay PARK transport AFTER SR starts its next PREPARE. Delaying
            # SR itself before PREPARE would test its unchanged CYCLE guard.
            original=h.bus.filter
            def delayed(topic,wire):
                if topic=='phase_request':
                    r=json.loads(wire)['record']
                    if r['stage']=='PARK' and r['epoch']==2:
                        h.clock.advance(max(0.,old-h.cg.monotonic())+.001)
                return original(topic,wire)
            h.bus.filter=delayed
            h.phase.prepare(h.current())
            self.assertFalse(h.pg.fault.is_set(),repr((h.pg.reason,h.cg.reason,h.loop.termination.request,h.clock(),h.cg.monotonic(),old)))
            self.assertEqual('PREPARE',h.remote.stage)
            self.assertEqual(1,sum(h.core.endpoint.step_counts.values()))
            self.assertGreater(h.cg.deadline,old)
            EVIDENCE.append(dict(case='REMOTE_END_TO_NEXT_PARK_DEADLINE',clock='SYNTHETIC',
                remote_reason=h.cg.reason,peer_reason=h.pg.reason,deadline_not_extended=True,
                os_scheduling_cause='UNKNOWN',actual='NOT_RUN'))
        finally:h.close()

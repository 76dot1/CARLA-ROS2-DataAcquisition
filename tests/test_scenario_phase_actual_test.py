"""Resume49 gates and same child functions with explicit external ROS doubles."""
import copy,json,os,sys,tempfile,time,unittest
from pathlib import Path
from threading import Thread
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import check_m4_scenario_dds as d
import m4_phase_dds_suite as suite
from autonomy.adapters import scenario_phase_test_authority as auth
from test_scenario_dds import Bus

EVIDENCE=[]

def api_double():
    bus=Bus();api=bus.api();base=api.Node
    class Subscription:
        def __init__(self,callback):self.callback=callback
        def __call__(self,msg):return self.callback(msg)
    class Node(base):
        def create_subscription(self,cls,topic,callback,qos):
            sub=Subscription(callback);self.subs[self.topic(topic)]=sub;return sub
        def get_node_names_and_namespaces(self):return [(n.name,n.namespace) for n in bus.nodes if not n.destroyed]
    api.Node=Node
    return bus,api

def manifest(case,ident):
    from dataclasses import asdict
    samples,_=d.load_samples(3)
    return dict(test_profile=auth.PROFILE,time_contract=auth.POLICY,scope=copy.deepcopy(auth.SCOPE),
        phase_test_contract=copy.deepcopy(auth.CONTRACT),case_id=case,case_spec=suite.SPEC[case],
        binding=asdict(d.codec.ScenarioBinding('offline49-'+case,'offline49-'+case,**ident)),
        owner='OFFLINE49_TEST_ONLY',nonce='offline49',samples=samples,expected=d.direct_expected(samples),
        supervisor_pid=os.getpid(),source_manifest={})

def run_pair(case):
    samples,ident=d.load_samples(3);m=manifest(case,ident)
    parent=Path(os.environ['M4_OFFLINE_EVIDENCE']);folder=parent/case;folder.mkdir()
    d.write_new(folder/'manifest.json',m)
    bus,api=api_double();codes={};threads={};exits={}
    for role in ('core','peer'):d.receipt(folder,role+'-born.json',m,pid=os.getpid(),test_double=True)
    def child(role):codes[role]=suite.run_child(d._driver(),folder,m,role,_test_api=api)
    for role in ('core','peer'):
        threads[role]=Thread(target=child,args=(role,));threads[role].start()
    deadline=time.monotonic()+38
    while time.monotonic()<deadline and len(exits)<2:
        for role,t in threads.items():
            if not t.is_alive() and role not in exits:
                exits[role]=codes.get(role,99);d.receipt(folder,role+'-exit.json',m,pid=os.getpid(),exit_code=exits[role])
        time.sleep(.002)
    for t in threads.values():t.join(.1)
    if len(exits)!=2:raise AssertionError('OFFLINE_CHILD_STILL_RUNNING')
    result=suite.classify(d._driver(),folder,m,exits,[])
    result['external_ros_api']='TEST_DOUBLE';result['two_processes']='NOT_RUN'
    d.write_new(folder/'offline-assessment.json',result);EVIDENCE.append(result)
    return result,bus

class ChildPathTests(unittest.TestCase):
    def check_case(self,case):
        result,bus=run_pair(case)
        self.assertEqual('PASS',result['status'],result)
        self.assertTrue(all(n.destroyed for n in bus.nodes))
    def test_normal3(self):self.check_case('NORMAL3')
    def test_park_missing(self):self.check_case('PARK_MISSING')
    def test_begin_delay(self):self.check_case('BEGIN_DELAY')
    def test_end_missing(self):self.check_case('END_MISSING')
    def test_ack_after_abort(self):self.check_case('ACK_AFTER_ABORT')

class ApprovalTests(unittest.TestCase):
    def test_missing_authority_actual_factory_remains_blocked(self):
        _,ident=d.load_samples(3);binding=d.codec.ScenarioBinding('offline49','offline49',**ident)
        with self.assertRaisesRegex(ValueError,'ACTUAL_PHASE_PROTOCOL_DISABLED'):
            d.prepare_phase_child(ROOT,dict(time_contract=auth.POLICY,binding=d.codec._scenario_plain(binding)),'core')
    def test_wrong_profile_and_budget(self):
        good=dict(test_profile=auth.PROFILE,time_contract=auth.POLICY,scope=auth.SCOPE,phase_test_contract=auth.CONTRACT)
        auth.validate_profile(good)
        for key,val in [('test_profile','legacy'),('time_contract','legacy'),('scope',{**auth.SCOPE,'sessions':6}),
                        ('phase_test_contract',{**auth.CONTRACT,'carla_enabled':True})]:
            with self.subTest(field=key),self.assertRaises(ValueError):auth.validate_profile({**good,key:val})
    def test_bad_case_and_sample_count(self):
        _,ident=d.load_samples(3);m=manifest('NORMAL3',ident)
        for change in ({'case_id':'FOREIGN'},{'samples':[]},{'case_spec':suite.SPEC['END_MISSING']}):
            with self.subTest(change=change),self.assertRaises(ValueError):suite.validate_case({**m,**change})
    def test_private_authority_and_foreign_world(self):
        with self.assertRaises(ValueError):auth.PhaseTestAuthority(object(),None,'peer',ROOT)
        # Explicit capability unit double; it is never passed to a ROS factory.
        _,ident=d.load_samples(3);binding=d.codec.ScenarioBinding('offline49','offline49',**ident)
        cap=auth.PhaseTestAuthority(auth._SEAL,binding,'peer',ROOT)
        with self.assertRaisesRegex(ValueError,'NO_CARLA'):cap.world(object())
        with self.assertRaises(ValueError):cap.check(binding,'core')
    def test_legacy_defaults_preserved(self):
        self.assertEqual(10,d.scope_for()['samples_max'])
        with self.assertRaisesRegex(ValueError,'ACTUAL_PHASE_PROTOCOL_DISABLED'):
            d.validate_approval({'time_contract':auth.POLICY})
    def test_claim_consumed_binding_source_and_single_use(self):
        _,ident=d.load_samples(3);m=manifest('NORMAL3',ident)
        with tempfile.TemporaryDirectory(dir=ROOT/'results') as tmp:
            out=Path(tmp);folder=out/'batch'/'NORMAL3';folder.mkdir(parents=True)
            source=out/'source.txt';source.write_text('offline fixture')
            m['source_manifest']={source.relative_to(ROOT).as_posix():auth.sha(source)}
            approval={**{k:m[k] for k in ('test_profile','time_contract','scope','phase_test_contract','source_manifest')},
                'approved':True,'phase1_status':'PASS','user_confirmation':'OFFLINE_TEST_ONLY','approval_id':'OFFLINE49'}
            ap=out/'approval.json';d.write_new(ap,approval)
            batch=dict(approval_sha256=auth.sha(ap),batch_id='OFFLINE49',bindings={'NORMAL3':m['binding']})
            d.write_new(folder.parent/'batch-manifest.json',batch)
            d.write_new(str(ap)+'.used.json',dict(batch_id='OFFLINE49',approval_sha256=auth.sha(ap)))
            m.update(batch_id='OFFLINE49',batch_sha256=auth.sha(folder.parent/'batch-manifest.json'),supervisor_pid=os.getppid())
            with patch.object(auth.sys,'platform','linux'),patch.dict(os.environ,{'WSL_DISTRO_NAME':'Ubuntu-22.04'}):
                cap=auth.claim(ROOT,folder,m,'core');self.assertTrue(cap.check(role='core'))
                with self.assertRaises(FileExistsError):auth.claim(ROOT,folder,m,'core')
                with self.assertRaises(ValueError):auth.claim(ROOT,folder,{**m,'batch_id':'foreign'},'peer')
                source.write_text('changed')
                with self.assertRaisesRegex(ValueError,'SOURCE_CHANGED'):auth.claim(ROOT,folder,m,'peer')

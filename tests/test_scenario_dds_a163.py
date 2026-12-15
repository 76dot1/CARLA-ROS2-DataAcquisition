"""A-only supervisor contract. Explicit transport doubles; actual WSL/DDS never run."""
import copy,json,os,sys,tempfile,unittest,subprocess
from dataclasses import asdict
from pathlib import Path
from threading import Thread
from types import ModuleType
from unittest.mock import patch
from test_scenario_dds_smoke import smoke,Bus,ROOT


class FullAContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples,cls.identity=smoke.load_samples(163,profile='a163')
        cls.expected=smoke.direct_expected(cls.samples)

    def test_default_and_explicit_full_profile(self):
        self.assertEqual(10,len(smoke.load_samples()[0]));self.assertEqual(163,len(self.samples))
        self.assertEqual(smoke.load_samples()[0],self.samples[:10]);self.assertEqual(10,smoke.SCOPE['samples_max'])
        for count,profile in [(163,'smoke10'),(10,'a163'),(162,'a163'),(164,'a163'),(163,'unknown')]:
            with self.subTest(count=count,profile=profile),self.assertRaises(ValueError):smoke.load_samples(count,profile=profile)

    def test_approval_scope_requires_explicit_profile(self):
        source={'offline':'hash'}
        good=dict(approved=True,phase1_status='PASS',approval_id='OFFLINE_ONLY',user_confirmation='TEST ONLY',
                  test_profile='a163',scope=smoke.scope_for('a163'),source_manifest=source)
        with patch.object(smoke,'source_manifest',return_value=source):
            smoke.validate_approval(good)
            for field,value in [('test_profile','smoke10'),('test_profile','B'),('scope',{**good['scope'],'case_seconds':41}),
                                ('scope',{**good['scope'],'sessions':2}),('scope',{**good['scope'],'retries':1})]:
                bad=copy.deepcopy(good);bad[field]=value
                with self.assertRaises(ValueError):smoke.validate_approval(bad)
            missing=copy.deepcopy(good);missing.pop('test_profile')
            with self.assertRaises(ValueError):smoke.validate_approval(missing)

    def test_original_order_evidence_and_direct_states(self):
        raw=[json.loads(v) for v in (smoke.RAW/'sensors/commands.jsonl').read_text().splitlines()]
        raw=[v for v in raw if v.get('detail',{}).get('state')=='RUNNING']
        for s,e,r in zip(self.samples,self.expected,raw):
            self.assertEqual(s['estimate'],r['detail']['ego_estimate'])
            self.assertEqual(s['selection']['observation'],r['detail']['observation'])
            self.assertEqual(e['command'],r['command']);self.assertEqual(e['target'],r['detail']['target'])
        self.assertEqual(163,len(self.expected));self.assertIn('FOLLOW',{s['target']['behavior'] for s in self.samples})
        self.assertIn('CRUISE',{s['target']['behavior'] for s in self.samples})

    def test_percentiles_and_invalid_samples(self):
        d=smoke.distribution([0.,1.,2.,3.,4.]);self.assertEqual(2.,d['p50_s']);self.assertAlmostEqual(3.8,d['p95_s'])
        self.assertAlmostEqual(3.96,d['p99_s']);self.assertEqual(4.,d['max_s'])
        for values in ([],[float('nan')],[-1.]):
            with self.assertRaises(ValueError):smoke.distribution(values)

    def test_A_supervisor_selects_163_once_with_two_owned_child_handles(self):
        class Child:
            serial=1000
            def __init__(self,*args,**kwargs):Child.serial+=1;self.pid=Child.serial;self.returncode=0
            def poll(self):return 0
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);approval=folder/'OFFLINE-approval.json';source={'OFFLINE_ONLY':'hash'}
            smoke.write_new(approval,dict(approved=True,phase1_status='PASS',approval_id='OFFLINE_ONLY',user_confirmation='TEST ONLY',
                test_profile='a163',scope=smoke.scope_for('a163'),source_manifest=source))
            with patch.object(smoke,'source_manifest',return_value=source), \
                 patch.object(smoke,'load_samples',wraps=smoke.load_samples) as load, \
                 patch.object(smoke,'verify_results',return_value=dict(status='PASS')), \
                 patch.object(smoke.sys,'platform','linux'), \
                 patch.dict(os.environ,dict(WSL_DISTRO_NAME='Ubuntu-22.04',RMW_IMPLEMENTATION='rmw_fastrtps_cpp',ROS_LOCALHOST_ONLY='1',ROS_DOMAIN_ID='142')), \
                 patch.object(smoke.subprocess,'Popen',side_effect=Child) as launch:
                code=smoke.supervise(folder/'case',approval)
                result=smoke.read(folder/'case/assessment.json')
                evidence=ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-36'/('supervisor-double-'+str(os.getpid())+'.json')
                evidence.write_text(json.dumps(result,indent=2),encoding='utf8')
                self.assertEqual(0,code,result)
                load.assert_called_once_with(163,profile='a163');self.assertEqual(2,launch.call_count)
                m=smoke.read(folder/'case/manifest.json')
                self.assertEqual('a163',m['test_profile']);self.assertEqual(163,len(m['samples']))
                self.assertEqual(self.expected,m['expected']);self.assertEqual(40,m['scope']['case_seconds'])
                for call in launch.call_args_list:
                    self.assertEqual(sys.executable,call.args[0][0]);self.assertEqual(ROOT,call.kwargs['cwd'])
                    self.assertEqual(str(ROOT/'scripts/check_m4_scenario_dds.py'),call.args[0][2])
                with self.assertRaises(FileExistsError):smoke.supervise(folder/'forbidden-retry',approval)
                self.assertEqual(2,launch.call_count)

    def test_python_getcwd_readback_blocks_mismatch_before_environment(self):
        # Execute only the actual Windows Python entry boundary; force non-WSL identity.
        for wrong in (False,True):
            with tempfile.TemporaryDirectory() as d:
                out=Path(d).resolve();approval=out/'approval.json'
                a=dict(approved=True,phase1_status='PASS',approval_id='OFFLINE_ONLY',user_confirmation='TEST ONLY',
                    test_profile='a163',scope=smoke.scope_for('a163'),source_manifest=smoke.source_manifest(),entry_session_id='m4dds-entry-offline36')
                approval.write_text(json.dumps(a),encoding='utf8')
                env=dict(os.environ,WSL_DISTRO_NAME='OFFLINE_TEST',PWD='FALSE_PWD_IS_NOT_AUTHORITY')
                p=subprocess.run([sys.executable,'-X','utf8','-B',str(ROOT/'scripts/run_m4_scenario_dds_environment.py'),
                    '--output',str(out),'--approval',str(approval),'--entry-session',a['entry_session_id']],
                    cwd=out if wrong else ROOT,env=env,capture_output=True,encoding='utf8',timeout=15)
                self.assertEqual(1,p.returncode,p.stderr)
                row=json.loads((out/'phase2-entered.json').read_bytes())
                self.assertEqual(not wrong,row['cwd_matches_root']);self.assertEqual(out if wrong else ROOT,Path(row['cwd']))
                self.assertIn('LINUX_WORKING_DIRECTORY_MISMATCH' if wrong else 'DISTRIBUTION_MISMATCH',p.stdout)
                self.assertFalse((out/'environment-actual.json').exists())

    def test_actual_child_call_paths_163_with_explicit_transport_double(self):
        # Same production child loops; two local threads, zero ROS processes.
        binding=smoke.codec.ScenarioBinding('offline36','offline36-session',**self.identity)
        source={'EXPLICIT_OFFLINE_DOUBLE':'hash'};bus=Bus();real_factory=smoke.create_scenario_io
        class Context:
            def __init__(self):self.live=True
            def ok(self):return self.live
            def shutdown(self):self.live=False
        ros=ModuleType('rclpy');ros.__file__='EXPLICIT_TEST_DOUBLE';ros.init=lambda **kw:None
        context=ModuleType('rclpy.context');context.Context=Context
        utilities=ModuleType('rclpy.utilities');utilities.get_rmw_implementation_identifier=lambda:'rmw_fastrtps_cpp'
        def factory(*args,**kwargs):
            io=real_factory(*args,**kwargs,_test_api=bus.api())
            io.node.get_node_names_and_namespaces=lambda:[(n.name,n.namespace) for n in bus.nodes if not n.destroyed]
            return io
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d);m=dict(binding=asdict(binding),owner='OFFLINE_OWNER',nonce='offline-nonce',
                supervisor_pid=os.getppid(),samples=self.samples,source_manifest=source,test_profile='a163',
                scope=smoke.scope_for('a163'),expected=self.expected)
            smoke.write_new(folder/'manifest.json',m)
            for role in ('core','peer'):smoke.receipt(folder,role+'-born.json',m,pid=os.getpid())
            codes={};errors=[]
            def child(role):
                try:codes[role]=smoke.run_child(folder,role,m['owner'])
                except BaseException as exc:errors.append(repr(exc));codes[role]=1
                smoke.receipt(folder,role+'-exit.json',m,pid=os.getpid(),exit_code=codes[role])
            with patch.dict(sys.modules,{'rclpy':ros,'rclpy.context':context,'rclpy.utilities':utilities}), \
                 patch.object(smoke,'source_manifest',return_value=source), \
                 patch.object(smoke,'create_scenario_io',side_effect=factory):
                threads=[Thread(target=child,args=(role,),daemon=True) for role in ('core','peer')]
                for t in threads:t.start()
                for t in threads:t.join(30.)
                self.assertFalse(any(t.is_alive() for t in threads))
            result=smoke.verify_results(folder,m,codes,[])
            # Keep records before asserting, including first failure evidence.
            dest=ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-36'/('double-'+str(os.getpid()))
            dest.mkdir()
            import shutil
            for p in folder.iterdir():shutil.copyfile(p,dest/p.name)
            smoke.write_new(dest/'offline-assessment.json',{**result,'actual_dds':'NOT_RUN','kind':'THREADS_AND_EXPLICIT_ROS_API_DOUBLE'})
            self.assertEqual([],errors);self.assertEqual('PASS',result['status'],result)
            for role in ('core','peer'):
                row=smoke.read(folder/(role+'-result.json'))
                self.assertEqual(163,len(row['observed']));self.assertTrue(row['working_directory']['matches'])
            # Missing logs and partial sample sets cannot pass full A.
            lines=(folder/'peer-timeline.jsonl').read_text().splitlines()
            (folder/'peer-timeline.jsonl').write_text('\n'.join(lines[:-3])+'\n')
            self.assertEqual('FAIL',smoke.verify_results(folder,m,codes,[])['status'])
            bad={**m,'samples':m['samples'][:10]}
            self.assertEqual('FAIL',smoke.verify_results(folder,bad,codes,[])['status'])


if __name__=='__main__':unittest.main()

"""Production C01 child/parent functions with explicit ROS/process doubles."""
import copy
from dataclasses import asdict
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from threading import Thread
import time
from types import ModuleType
import unittest
from unittest.mock import patch
from test_scenario_dds import Bus
from test_scenario_dds_smoke import smoke as d
import m4_scenario_c as c

EVIDENCE=[]
def manifest():
    samples,identity=d.load_samples(3,profile=c.PROFILE)
    return dict(test_profile=c.PROFILE,case_id='C01',c_contract=c.CONTRACT,scope=c.SCOPE,
        binding=asdict(d.codec.ScenarioBinding('OFFLINE42','OFFLINE42-CASE',**identity)),
        samples=samples,expected=d.direct_expected(samples))

class C01DriverTests(unittest.TestCase):
    def test_exact_scope_case_and_old_contract_rejected(self):
        m=manifest();c.validate_manifest(d,m)
        for key,value in (('case_id','C02'),('case_id','ALL'),('scope',{**c.SCOPE,'samples_max':4}),
            ('scope',{**c.SCOPE,'retries':1}),('c_contract',{**c.CONTRACT,'version':'resume40-c-v1'})):
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):c.validate_actual({**m,key:value})
        for profile in ('smoke10','a163','b163_original'):
            with self.assertRaises(ValueError):c.validate_actual({**m,'test_profile':profile})

    def test_parent_two_handles_one_receipt_no_retry(self):
        class Child:
            serial=200
            def __init__(self,*a,**kw):Child.serial+=1;self.pid=Child.serial;self.returncode=0
            def poll(self):return self.returncode
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);a=folder/'approval.json';sources={'OFFLINE':'hash'}
            d.write_new(a,dict(approved=True,phase1_status='PASS',approval_id='OFFLINE42',user_confirmation='TEST ONLY',
                test_profile=c.PROFILE,case_id='C01',c_contract=c.CONTRACT,scope=c.SCOPE,source_manifest=sources))
            with patch.object(d,'source_manifest',return_value=sources),patch.object(d,'verify_results',return_value=dict(status='PASS')), \
                 patch.object(d.sys,'platform','linux'),patch.dict(os.environ,dict(WSL_DISTRO_NAME='Ubuntu-22.04',RMW_IMPLEMENTATION='rmw_fastrtps_cpp',ROS_LOCALHOST_ONLY='1',ROS_DOMAIN_ID='142')), \
                 patch.object(d.subprocess,'Popen',side_effect=Child) as spawn:
                self.assertEqual(0,d.supervise(folder/'session',a));self.assertEqual(2,spawn.call_count)
                m=d.read(folder/'session/manifest.json');c.validate_manifest(d,m)
                self.assertIn('resume42-c01',m['binding']['run_id'])
                with self.assertRaises(FileExistsError):d.supervise(folder/'retry',a)
                self.assertEqual(2,spawn.call_count)

    def test_actual_child_entry_double_and_independent_rejection(self):
        m=manifest();bus=Bus();factory=d.create_scenario_io;source={'OFFLINE':'hash'};real_guard=d.SteadyGuard
        class Context:
            def __init__(self):self.live=True
            def ok(self):return self.live
            def shutdown(self):self.live=False
        ros=ModuleType('rclpy');ros.__file__='EXPLICIT_TEST_DOUBLE';ros.init=lambda **kw:None
        ctx=ModuleType('rclpy.context');ctx.Context=Context
        util=ModuleType('rclpy.utilities');util.get_rmw_implementation_identifier=lambda:'rmw_fastrtps_cpp'
        def io_factory(*a,**kw):
            io=factory(*a,**kw,_test_api=bus.api())
            io.node.get_node_names_and_namespaces=lambda:[(n.name,n.namespace) for n in bus.nodes if not n.destroyed]
            def spin_once(timeout_sec):
                if io.node.pending:
                    callback,msg=io.node.pending.pop(0);callback(msg)
                else:time.sleep(0)
            def wait(seconds):
                until=io.guard.monotonic()+min(seconds,.005)
                while io.guard.monotonic()<until and not io.guard.fault.is_set():time.sleep(0)
            io.executor.spin_once=spin_once;io.wait=wait
            return io
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);m.update(owner='OFFLINE_ONLY',nonce='offline42',supervisor_pid=os.getppid(),source_manifest=source)
            d.write_new(folder/'manifest.json',m)
            for role in ('core','peer'):d.receipt(folder,role+'-born.json',m,pid=os.getpid())
            codes={};errors=[]
            def child(role):
                try:codes[role]=d.run_child(folder,role,m['owner'])
                except BaseException as exc:codes[role]=1;errors.append(repr(exc))
                d.receipt(folder,role+'-exit.json',m,pid=os.getpid(),exit_code=codes[role])
            with patch.dict(sys.modules,{'rclpy':ros,'rclpy.context':ctx,'rclpy.utilities':util}), \
                 patch.object(d,'source_manifest',return_value=source),patch.object(d,'create_scenario_io',side_effect=io_factory), \
                 patch.object(d,'SteadyGuard',side_effect=lambda:real_guard(time.perf_counter)):
                threads=[Thread(target=child,args=(r,),daemon=True) for r in ('core','peer')]
                for t in threads:t.start()
                for t in threads:t.join(12.)
                self.assertFalse(any(t.is_alive() for t in threads))
            result=d.verify_results(folder,m,codes,[])
            out=Path(os.environ['M4_OFFLINE_EVIDENCE'])/('c01-child-'+str(os.getpid()));out.mkdir()
            for p in folder.iterdir():shutil.copyfile(p,out/p.name)
            d.write_new(out/'offline-assessment.json',{**result,'actual_dds':'NOT_RUN','local_threads_only':True,'child_errors':errors})
            EVIDENCE.append(dict(status=result['status'],classification=result['classification'],codes=codes,errors=errors))
            self.assertEqual([],errors);self.assertEqual({'core':0,'peer':0},codes)
            self.assertEqual('PASS',result['status'],result)
            peer=d.bound_read(folder,'peer-result.json',m);core=d.bound_read(folder,'core-result.json',m)
            ts={r:[json.loads(x) for x in (folder/(r+'-timeline.jsonl')).read_text().splitlines()] for r in ('peer','core')}
            # Corrupted evidence must fail; each one changes only the named fact.
            for fault in ('no_injection','third_consume','missing_step','wrong_hash','not_closed','early_timeout','forced'):
                with self.subTest(fault=fault):
                    p,k,t=copy.deepcopy((peer,core,ts));forced=[]
                    if fault=='no_injection':t['core']=[e for e in t['core'] if e['event']!='c01_reply_dropped']
                    elif fault=='third_consume':p['consumed']['request-3']=1
                    elif fault=='missing_step':k['step_counts'].pop('request-3')
                    elif fault=='wrong_hash':next(e for e in t['core'] if e['event']=='c01_reply_dropped')['wire_sha256']='wrong'
                    elif fault=='not_closed':k['cleanup']['core']['state']='NOT_CLOSED'
                    elif fault=='early_timeout':p['watchdog_before_close']['detected']=p['watchdog_before_close']['anchor']+.1
                    else:forced=[{'action':'terminate'}]
                    self.assertEqual('FAIL',c.classify(d,m,p,k,t,codes,forced)['status'])

    def test_normal_profiles_do_not_dispatch_C_hook(self):
        # Existing smoke/A/B child functions remain independent; inspect dispatch.
        import inspect
        self.assertNotIn('ReplyDropBoundary',inspect.getsource(d.run_child))
        self.assertNotIn('ReplyDropBoundary',inspect.getsource(d.b_test.run_child))
        self.assertEqual((10,163,163,3),tuple(d.scope_for(p)['samples_max'] for p in ('smoke10','a163','b163_original',c.PROFILE)))

    def test_manifest_values_and_input_count_cannot_be_changed(self):
        m=manifest()
        for key in ('samples','expected'):
            bad=copy.deepcopy(m);bad[key].pop()
            with self.assertRaises(ValueError):c.validate_manifest(d,bad)
        with self.assertRaises(ValueError):d.load_samples(2,profile=c.PROFILE)

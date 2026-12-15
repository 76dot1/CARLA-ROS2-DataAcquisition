"""Explicit API/process doubles execute the actual C02-C13 child entry functions."""
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from threading import Thread
import time
from types import ModuleType,SimpleNamespace as NS
import unittest
from unittest.mock import patch
from test_scenario_dds import Bus
from test_scenario_dds_smoke import smoke as d
import m4_scenario_c as c
import m4_scenario_c_batch as batch
from test_scenario_c01_actual_driver import manifest

EVIDENCE=[]


def run_case(case):
    m=manifest();m.update(case_id=case,c_contract=batch.case_contract(case),batch_id='OFFLINE43',batch_sha256='offline-only-hash')
    bus=Bus();api=bus.api();base=api.Node;factory=d.create_scenario_io;source={'OFFLINE':'hash'};real_guard=d.SteadyGuard
    class Node(base):
        def __init__(self,*a,**kw):super().__init__(*a,**kw);self.clock_ns=0
        def create_subscription(self,cls,topic,callback,qos):
            sub=NS(callback=callback)
            super().create_subscription(cls,topic,lambda msg:sub.callback(msg),qos)
            return sub
        def get_parameter(self,name):return NS(value=True)
        def get_clock(self):return NS(now=lambda:NS(nanoseconds=self.clock_ns))
        def create_publisher(self,cls,topic,qos):
            if topic!='/clock':return super().create_publisher(cls,topic,qos)
            def publish(msg):
                for n in bus.nodes:
                    if not n.destroyed:n.pending.append((lambda _,node=n:setattr(node,'clock_ns',msg.clock.sec*1000000000),None))
            return NS(publish=publish,get_subscription_count=lambda:sum(not n.destroyed for n in bus.nodes))
        def destroy_publisher(self,p):return True
    api.Node=Node
    class Context:
        def __init__(self):self.live=True
        def ok(self):return self.live
        def shutdown(self):self.live=False
    ros=ModuleType('rclpy');ros.__file__='EXPLICIT_TEST_DOUBLE';ros.init=lambda **kw:None
    ctx=ModuleType('rclpy.context');ctx.Context=Context
    util=ModuleType('rclpy.utilities');util.get_rmw_implementation_identifier=lambda:'rmw_fastrtps_cpp'
    clock=ModuleType('rosgraph_msgs.msg');clock.Clock=lambda:NS(clock=NS(sec=0,nanosec=0))
    def io_factory(*a,**kw):
        io=factory(*a,**kw,_test_api=api)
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
        folder=Path(tmp);m.update(owner='OFFLINE_ONLY',nonce='offline43',supervisor_pid=os.getppid(),source_manifest=source)
        d.write_new(folder/'manifest.json',m)
        for role in ('core','peer'):d.receipt(folder,role+'-born.json',m,pid=os.getpid())
        codes={};errors=[]
        def child(role):
            try:codes[role]=d.run_child(folder,role,m['owner'])
            except BaseException as exc:codes[role]=1;errors.append(repr(exc))
            d.receipt(folder,role+'-exit.json',m,pid=os.getpid(),exit_code=codes[role])
        with patch.dict(sys.modules,{'rclpy':ros,'rclpy.context':ctx,'rclpy.utilities':util,'rosgraph_msgs.msg':clock}), \
             patch.object(d,'source_manifest',return_value=source),patch.object(d,'create_scenario_io',side_effect=io_factory), \
             patch.object(d,'SteadyGuard',side_effect=lambda:real_guard(time.perf_counter)):
            threads=[Thread(target=child,args=(r,),daemon=True) for r in ('core','peer')]
            for t in threads:t.start()
            for t in threads:t.join(12.)
            if any(t.is_alive() for t in threads):raise AssertionError('OWNED_TEST_THREAD_TIMEOUT')
        result=d.verify_results(folder,m,codes,[])
        out=Path(os.environ['M4_OFFLINE_EVIDENCE'])/(case+'-child-'+str(os.getpid()));out.mkdir()
        for p in folder.iterdir():shutil.copyfile(p,out/p.name)
        d.write_new(out/'offline-assessment.json',{**result,'actual_dds':'NOT_RUN','local_threads_only':True,'child_errors':errors})
        EVIDENCE.append(dict(case_id=case,result=result,codes=codes,errors=errors))
        rows={r:d.bound_read(folder,r+'-result.json',m) for r in ('peer','core')}
        ts={r:[json.loads(x) for x in (folder/(r+'-timeline.jsonl')).read_text().splitlines()] for r in rows}
        return result,m,rows,ts,codes


class Cases(unittest.TestCase):
    pass


def add_case(case):
    def check(self):
        result,m,rows,ts,codes=run_case(case)
        self.assertEqual('PASS',result['status'],result)
        # Missing actual boundary evidence or extra consume cannot become PASS.
        p=copy.deepcopy(rows['peer']);p['consumed']['request-forbidden']=1
        self.assertEqual('FAIL',batch.classify(d,m,p,rows['core'],ts,codes,[])['status'])
        bad=copy.deepcopy(ts);bad['peer']=[e for e in bad['peer'] if e['event']!='bidirectional_ready']
        self.assertEqual('FAIL',batch.classify(d,m,rows['peer'],rows['core'],bad,codes,[])['status'])
    setattr(Cases,'test_'+case,check)
for case in batch.CASE_IDS:add_case(case)


class Gates(unittest.TestCase):
    def test_parent_accepts_only_owned_expected_core_exit_and_collects_peer(self):
        for actual_code in (7,1):
            with self.subTest(code=actual_code),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);folder=root/'C09';a=root/'C09-approval.json';source={'OFFLINE':'hash'}
                plan=dict(batch_id='OFFLINE43',contract=batch.CONTRACT,scope=batch.SCOPE,source_manifest=source,
                    cases=[batch.case_contract(c) for c in batch.CASE_IDS])
                d.write_new(root/'batch-manifest.json',plan)
                value=dict(approved=True,phase1_status='PASS',approval_id='OFFLINE43-C09',user_confirmation='TEST ONLY',
                    test_profile=c.PROFILE,scope=c.SCOPE,case_id='C09',c_contract=batch.case_contract('C09'),
                    batch_id='OFFLINE43',batch_sha256=d.digest(root/'batch-manifest.json'),source_manifest=source)
                d.write_new(a,value)
                class Child:
                    def __init__(self,cmd,**kw):
                        self.role=cmd[cmd.index('--child')+1];self.pid=201 if self.role=='core' else 202;self.returncode=None
                        if self.role=='core':d.receipt(folder,'exit-injected.json',d.read(folder/'manifest.json'),pid=self.pid,exit_code=7,after_steps=2)
                    def poll(self):
                        if self.role=='core':self.returncode=actual_code
                        elif (folder/'core-exit.json').exists():self.returncode=0
                        return self.returncode
                with patch.object(d,'source_manifest',return_value=source),patch.object(d,'verify_results',return_value=dict(status='PASS')), \
                     patch.object(d.sys,'platform','linux'),patch.dict(os.environ,dict(WSL_DISTRO_NAME='Ubuntu-22.04',RMW_IMPLEMENTATION='rmw_fastrtps_cpp',ROS_LOCALHOST_ONLY='1',ROS_DOMAIN_ID='142')), \
                     patch.object(d.subprocess,'Popen',side_effect=Child) as spawn:
                    # Parent must classify even when both children exit in one polling sweep.
                    code=d.supervise(folder,a)
                    self.assertEqual(0 if actual_code==7 else 1,code)
                    self.assertEqual(2,spawn.call_count)

    def test_batch_authority_and_child_case_binding(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);a=root/'C02-approval.json';v=dict(case_id='C02',batch_id='offline43',source_manifest={'x':'y'})
            plan=dict(batch_id=v['batch_id'],contract=batch.CONTRACT,scope=batch.SCOPE,
                source_manifest=v['source_manifest'],cases=[batch.case_contract(c) for c in batch.CASE_IDS])
            d.write_new(root/'batch-manifest.json',plan);v['batch_sha256']=d.digest(root/'batch-manifest.json')
            batch.child_authority(d,a,v)
            for bad in ({**v,'batch_id':'other'},{**v,'case_id':'C03'},{**v,'batch_sha256':'bad'}):
                with self.assertRaises(ValueError):batch.child_authority(d,a,bad)

    def test_exact_batch_rejects_old_cases_budget_and_reorder(self):
        value=dict(test_profile=batch.PROFILE,scope=batch.SCOPE,batch_contract=batch.CONTRACT)
        batch.validate_batch(value)
        for update in ({'test_profile':'c_fault'},{'scope':{**batch.SCOPE,'sessions':13}},
                       {'batch_contract':{**batch.CONTRACT,'cases':['C01',*batch.CASE_IDS]}},
                       {'batch_contract':{**batch.CONTRACT,'cases':list(reversed(batch.CASE_IDS))}}):
            with self.assertRaises(ValueError):batch.validate_batch({**value,**update})
        with self.assertRaises(ValueError):batch.case_contract('C01')
        with self.assertRaises(ValueError):c.validate_actual({**manifest(),'case_id':'C02'})

    def test_batch_single_use_stop_on_first_failure_no_unlisted_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);a=root/'approval.json';sources={'OFFLINE':'hash'}
            d.write_new(a,dict(approved=True,phase1_status='PASS',approval_id='OFFLINE43',user_confirmation='TEST ONLY',
                test_profile=batch.PROFILE,scope=batch.SCOPE,batch_contract=batch.CONTRACT,source_manifest=sources))
            calls=[]
            def supervise(folder,approval):
                child=d.read(approval);batch.validate_case(child);calls.append(child['case_id']);folder.mkdir()
                code=0 if child['case_id']=='C02' else 1
                d.write_new(folder/'assessment.json',dict(status='FAIL' if code else 'PASS'))
                return code
            with patch.object(d,'source_manifest',return_value=sources),patch.object(d,'supervise',side_effect=supervise):
                self.assertEqual(1,batch.supervise(d,root/'batch',a))
                self.assertEqual(['C02','C03'],calls)
                with self.assertRaises(FileExistsError):batch.supervise(d,root/'retry',a)
                self.assertEqual(['C02','C03'],calls)

    def test_nonzero_exit_needs_exact_owned_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);m=manifest();m.update(owner='OFFLINE',case_id='C09')
            d.receipt(folder,'core-born.json',m,pid=17)
            self.assertFalse(batch.expected_exit(d,folder,m,'core',7))
            d.receipt(folder,'exit-injected.json',m,pid=17,exit_code=7,after_steps=2)
            self.assertTrue(batch.expected_exit(d,folder,m,'core',7))
            for role,code in [('peer',7),('core',1),('core',9)]:self.assertFalse(batch.expected_exit(d,folder,m,role,code))
            self.assertFalse(batch.expected_exit(d,folder,{**m,'case_id':'C02'},'core',7))

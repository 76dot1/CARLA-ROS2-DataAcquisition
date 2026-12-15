"""Live execution constructors and ownership with external OS/ROS/CARLA doubles."""
import copy,hashlib,io,json,tempfile,unittest,uuid
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from dataclasses import asdict
from autonomy.adapters import scenario_live3_authority as auth
from autonomy.adapters.scenario_live3_runtime import ActualLive3Runtime
from autonomy.adapters import scenario_live3_process as proc
from autonomy.adapters.scenario_runtime import validate_approval
from test_scenario_phase_brake import Rig
import test_scenario_phase_brake as brake_tests
from test_scenario_backend import SteadyDouble
import test_scenario_runtime as fixtures

ROOT=Path(__file__).resolve().parents[1];EVIDENCE=[]

def approval():
    token=uuid.uuid4().hex
    a={**fixtures.approved(),**auth.SCOPE,'approval_id':'m4-live3-'+token,'run_id':'m4sr-live3-'+token,
       'instruction_sha256':'0'*64,'live3_lifetime':dict(auth.LIFETIME),'criteria':dict(auth.CRITERIA),'offline_fixture':True,
       'source_manifest':{n:auth.sha(ROOT/n) for n in auth.source_paths(ROOT)}}
    a['session_id']=a['run_id'];return a

class ContextDouble:
    made=[]
    def __init__(self,root,role):
        self.context=object();self.environment={'evidence':'EXTERNAL_ROS_API_DOUBLE'};self.closed=0
        self.made.append(self)
    def close(self,io_closed):
        self.closed+=1;return {'status':'PASS' if io_closed else 'NOT_CLOSED'}


class LivePathTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.folder=Path(self.tmp.name);self.a=approval();self.owner=None
        outer=self
        def runtime(root,**ports):
            clock=ports['monotonic'];clock.value=0
            owner=auth.RuntimeOwner(auth._SEAL,ROOT,outer.a,'1'*64,auth.Lease(580.,600.,clock),outer.folder)
            outer.owner=owner
            api=ports['ros_api']
            api.Node.get_node_names_and_namespaces=lambda node:[('scenario_peer',node.namespace),('scenario_core',node.namespace)]
            class ProcessDouble:
                def __init__(self,owner,folder):
                    self.folder=folder;self.process=NS(pid=999);folder.mkdir();auth.write_new(folder/'manifest.json',dict(nonce='fixture-hello'))
                def __call__(self,binding,session,worker,token):
                    from dataclasses import replace
                    h=ports['child_factory'](binding,session,worker,token)
                    def wait(seconds):
                        code=h.wait(seconds)
                        auth.write_new(self.folder/'result.json',dict(pid=999,binding=asdict(binding),status='PASS' if code==0 else 'FAIL',
                            step_counts=outer.r.core.service.endpoint.step_counts,stop_lf=True,errors=[],scope='EXTERNAL_PROCESS_DOUBLE'))
                        return code
                    return replace(h,wait=wait)
            result=ActualLive3Runtime(owner,outer.folder,context_factory=ContextDouble,process_factory=ProcessDouble,
                assembler=lambda root,authority,**kw:proc.assemble_live_child(root,authority,_test_api=api,**kw))
            bind=result.bind
            def external_world(*args,**kw):
                args[1]._world.evidence_source='EXTERNAL_CARLA_API_DOUBLE'
                return bind(*args,**kw)
            result.bind=external_world;return result
        def core(binding,clock,api,contract):
            authority=auth.LiveAuthority(auth._SEAL,ROOT,self.a,'1'*64,self.owner.lease,'core',binding)
            child=proc.assemble_live_child(ROOT,authority,_test_api=api)
            receive=child.io.receive
            def external_startup(msg):
                if msg.data==proc.probe(binding,'fixture-hello','HELLO'):
                    child.io.send(proc.probe(binding,'fixture-hello','READY'))
                else:receive(msg)
            child.io.node.subs[child.io.namespace+'/request']=external_startup
            return child
        self.r=Rig(runtime_factory=runtime,core_assembler=core,profile=self.a['phase_brake_profile'],session_id=self.a['run_id'])

    def tearDown(self):
        r=self.r;result=r.close()
        EVIDENCE.append(dict(case=self.id(),scope='EXTERNAL_API_DOUBLES',step=r.core.service.endpoint.step_counts,
            consume=r.peer.tracker.consumed,apply=r.boundary.diagnostic_requests,readback=r.boundary.diagnostic_confirmations,
            positive=sum(c.throttle>0 for c in r.raw.ego.commands),termination=r.loop.termination.result,
            cleanup=result,owner_cleanup=r.runtime.cleanup,child_starts=r.process.starts,child_stops=r.process.stops,
            context_closes=r.runtime.context_owner.closed,phase=r.phase.events,io=r.child.io.events))
        self.tmp.cleanup()

    def test_normal3_actual_runtime_factory(self):
        r=self.r;proposals=[]
        for _ in range(3):
            p=r.loop.step();proposals.append(asdict(p));self.assertGreater(p.throttle,0)
            r.world.tick();r.boundary.confirm_previous(r.now())
        result=r.finish_brake()
        self.assertEqual('DIAGNOSTIC_COMPLETE',result['status'])
        self.assertEqual({'request-1':1,'request-2':1,'request-3':1},r.core.service.endpoint.step_counts)
        self.assertEqual(r.core.service.endpoint.step_counts,r.peer.tracker.consumed)
        self.assertEqual((3,3,9),(r.boundary.diagnostic_requests,r.boundary.diagnostic_confirmations,len(r.phase.link.records)))
        self.assertTrue(all(c.throttle==0 and c.brake==1 for c in r.raw.ego.commands))
        self.assertTrue(r.child.io.startup_state['ready_received'])
        EVIDENCE.append(dict(case='LIVE3_NORMAL3',scope='SYNTHETIC_NOT_ACTUAL',proposals=proposals))
        r.close();self.assertEqual([],r.runtime.cleanup['errors'])
        runtime,supervisor=fixtures.RuntimeTests.finalization_evidence(self)
        runtime.update(scope='PHASE_BRAKE_ONLY',actual_driving='NOT_RUN',ros2_in_control_path=True,
            live3_termination=result,diagnostic_requests=3,diagnostic_confirmations=3,
            live3_cleanup=r.runtime.cleanup,world_restored=True,weather_precheck={'status':'PASS'})
        from autonomy.adapters.scenario_runtime import finalize_result
        self.assertEqual('PASS',finalize_result(runtime,supervisor)['status'])
        for key,value in [('diagnostic_confirmations',2),('world_restored',False),('live3_cleanup',{}),
                          ('live3_termination',{'status':'NOT_PASSED'}),('errors',['deadline'])]:
            self.assertEqual('NOT_PASSED',finalize_result(dict(runtime,**{key:value}),supervisor)['status'])

    test_timeout=brake_tests.PhaseBrakeTests.test_control_reply_lost_no_ack_needed_to_brake
    test_core_exit=brake_tests.PhaseBrakeTests.test_core_exit_no_fallback
    test_native_unknown=brake_tests.PhaseBrakeTests.test_tick_timeout_no_retry
    test_unknown_cleanup=brake_tests.PhaseBrakeTests.test_unknown_worker_exit_not_closed

    def test_duplicate_reply_no_second_consumption(self):
        import test_scenario_live3_runtime as old
        old.Live3Tests.test_duplicate_reply_cannot_consume(self)

    def test_wrong_reply_binding(self):
        r=self.r
        def corrupt(topic,wire):
            v=json.loads(wire)
            if topic=='reply' and v.get('kind')=='reply':v['payload']['binding']['world_id']+=1
            return [json.dumps(v)]
        r.bus.filter=corrupt;r.loop.step()
        self.assertEqual({},r.peer.tracker.consumed);self.assertEqual(0,r.boundary.diagnostic_requests)
        self.assertTrue(r.child.guard.fault.is_set())

    def test_closed_owner_no_resume(self):
        self.r.loop.step();self.r.finish_brake();self.r.loop.close();self.r.runtime.close()
        with self.assertRaises(ValueError):auth.require(self.owner.authority)
        self.r.runtime.close();self.assertEqual(1,self.r.runtime.context_owner.closed)


class AuthorityLifetimeTests(unittest.TestCase):
    def test_partial_io_cleanup_failure_is_preserved_for_context_owner(self):
        from autonomy.adapters import scenario_ros2_node as node
        from autonomy.adapters.scenario_phase import PhaseGuard
        from test_ros2_scenario_contract import request
        guard=PhaseGuard(lambda:0.,offline_only=True)
        io_double=NS(close=lambda:dict(status='FAIL',reason='THREAD_STILL_RUNNING'))
        with patch.object(node,'create_scenario_io',return_value=io_double),patch.object(node,'load_scenario_dds_core',side_effect=ValueError('CONSTRUCTION_FAILED')):
            with self.assertRaisesRegex(ValueError,'CONSTRUCTION_FAILED') as caught:
                node._assemble_phase_services(ROOT,request().binding,'core',guard,requested_speed_mps=10/3.6,_test_api=NS())
        self.assertEqual('FAIL',caught.exception.phase_assembly_cleanup['io']['status'])

    def test_atomic_publication_single_writer_even_after_failed_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'record.json'
            with self.assertRaises(ValueError):auth.write_new(path,dict(nonfinite=float('nan')))
            self.assertFalse(path.exists())
            with self.assertRaises(FileExistsError):auth.write_new(path,dict(retry='forbidden'))

    def test_missing_runtime_before_base_client(self):
        from autonomy.adapters.scenario_runtime import runner_type
        called=[]
        class Base:
            def __init__(self,*a):called.append(True)
        with self.assertRaisesRegex(ValueError,'RUNTIME_OWNER_REQUIRED'):
            runner_type(Base,None,None,None)(NS(),ROOT,ROOT,approval(),None)
        self.assertEqual([],called)

    def test_runtime_claim_single_use_consumed_binding_and_no_clock_reset(self):
        import os,sys
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);a=approval();a['source_manifest']={}
            checks=root/'results/m4'/(a['run_id']+'-checks');checks.mkdir(parents=True)
            used=root/'results/m4/live3-authorities';used.mkdir()
            path=checks/'approval.json';auth.write_new(path,a);digest=auth.sha(path)
            clock=SteadyDouble();clock.value=4.
            def reply(seconds):
                q=auth.read(checks/'live3-lease-request.json');clock.advance(.1)
                auth.write_new(checks/'live3-lease-response.json',dict(q,normal_remaining_s=570.,cleanup_remaining_s=590.))
            with patch.object(sys,'platform','linux'),patch.dict(os.environ,{'WSL_DISTRO_NAME':'Ubuntu-22.04'}):
                with self.assertRaises(FileNotFoundError):auth.claim_runtime(root,a,path,checks,clock=clock,wait=reply)
                auth.write_new(used/(a['approval_id']+'.used.json'),dict(run_id=a['run_id'],approval_sha256=digest))
                owner=auth.claim_runtime(root,a,path,checks,clock=clock,wait=reply)
                self.assertEqual((574.,594.),(owner.lease.normal_until,owner.lease.cleanup_until))
                with self.assertRaises(FileExistsError):auth.claim_runtime(root,a,path,checks,clock=clock,wait=reply)

    def test_production_powershell_parser_gates(self):
        import subprocess,os
        shell=Path(os.environ['USERPROFILE'])/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe'
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);a=approval();a['host']='172.29.80.1'
            auth.write_new(folder/'fixture.json',a)
            result=subprocess.run([str(shell),'-NoProfile','-File',str(ROOT/'tests/check_m4_live3_entry.ps1'),
                '-Fixture',str(folder/'fixture.json'),'-Evidence',str(folder/'evidence.json')],capture_output=True,text=True,encoding='utf8')
            EVIDENCE.append(dict(case=self.id(),exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
            self.assertEqual(0,result.returncode,result.stdout+result.stderr)
            EVIDENCE.append(auth.read(folder/'evidence.json'))

    def test_exact_scope_source_and_no_c7_reuse(self):
        a=approval();validate_approval(a);auth.validate(a,ROOT)
        for key,value in [('execution_authorized',False),('phase_brake_profile','phase_brake_only_c7_v1'),
                          ('approval_id','m4-resume56'),('session_id','other'),('normal_cycles',4)]:
            b=copy.deepcopy(a);b[key]=value
            with self.assertRaises(ValueError):auth.validate(b,ROOT)
        b=copy.deepcopy(a);b['source_manifest'][next(iter(b['source_manifest']))]='0'*64
        with self.assertRaisesRegex(ValueError,'SOURCE_CHANGED'):auth.validate(b,ROOT)

    def test_cross_clock_transfer_conservative_and_not_renewed(self):
        clock=SteadyDouble();clock.value=10.
        # Receiver request at2; owner remaining measured later; delivery at10.
        reply=dict(nonce='n',run_id='r',approval_sha256='s',normal_remaining_s=570.,cleanup_remaining_s=590.)
        lease=auth.Lease.accept(2.,reply,'n','r','s',clock)
        self.assertEqual((572.,592.),(lease.normal_until,lease.cleanup_until))
        clock.value=572.;lease.check();clock.value=572.000001
        with self.assertRaises(RuntimeError):lease.check()
        lease.check(cleanup=True);clock.value=592.001
        with self.assertRaises(RuntimeError):lease.check(cleanup=True)
        self.assertEqual(572.,lease.normal_until)

    def test_expired_transfer_and_forged_budget_rejected(self):
        c=lambda:10.
        for n,h in [(1.,21.),(600.,620.),(float('nan'),20.)]:
            with self.assertRaises((ValueError,RuntimeError)):
                auth.Lease.accept(0.,dict(nonce='n',run_id='r',approval_sha256='s',normal_remaining_s=n,cleanup_remaining_s=h),'n','r','s',c)

    def test_private_seal_and_owner_binding_once(self):
        with self.assertRaises(ValueError):auth.RuntimeOwner(object(),ROOT,approval(),'x',None,ROOT)
        with self.assertRaises(ValueError):auth.require(NS())

    def test_context_ownership_and_failed_io(self):
        contexts=[]
        class Context:
            def __init__(self):self.live=False;self.stops=0;contexts.append(self)
            def ok(self):return self.live
            def shutdown(self):self.stops+=1;self.live=False
        ros=NS(init=lambda args,context:setattr(context,'live',True))
        with patch.object(proc,'environment',return_value={'scope':'OFFLINE'}),patch.dict('sys.modules',{'rclpy':ros,'rclpy.context':NS(Context=Context)}):
            a=proc.ContextOwner(ROOT,'peer');a.close(True);a.close(True)
            self.assertEqual(1,contexts[0].stops)
            b=proc.ContextOwner(ROOT,'core');self.assertEqual('NOT_CLOSED',b.close(False)['status'])
            self.assertEqual(0,contexts[1].stops)

    def test_core_process_exact_argv_stop_wait_once(self):self._process_case(False)

    def test_core_process_early_exit_closes_logs_without_stop_or_wait(self):self._process_case(True)

    def _process_case(self,early):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp)/'core';a=approval();clock=SteadyDouble();clock.value=0
            binding=NS(run_id=a['run_id'],session_id=a['run_id'])
            from test_ros2_scenario_contract import request
            from dataclasses import replace
            binding=replace(request().binding,run_id=a['run_id'],session_id=a['run_id'])
            owner=auth.RuntimeOwner(auth._SEAL,ROOT,a,'1'*64,auth.Lease(580,600,clock),Path(tmp))
            owner.authority=auth.LiveAuthority(auth._SEAL,ROOT,a,'1'*64,owner.lease,'peer',binding)
            calls=[]
            class Input(io.BytesIO):
                def close(self):self.saved=self.getvalue();super().close()
            class Process:
                pid=1234
                def __init__(self):self.code=None;self.stdin=Input();self.waits=0
                def poll(self):return self.code
                def wait(self,timeout):self.waits+=1;self.code=0;return 0
            process=Process()
            def popen(argv,**kwargs):calls.append((argv,kwargs));return process
            original=Path.read_text;isfile=Path.is_file
            def read(path,*args,**kw):return ' '.join(['0']*22) if str(path).replace('\\','/')=='/proc/self/stat' else original(path,*args,**kw)
            def exists(path):return True if str(path).replace('\\','/')=='/usr/bin/python3' else isfile(path)
            with patch.object(Path,'read_text',read),patch.object(Path,'is_file',exists):
                factory=proc.CoreProcessFactory(owner,folder,popen=popen,clock=clock)
                from autonomy.adapters.scenario_worker import OwnedScenarioWorker
                worker=OwnedScenarioWorker(a['run_id'],'core',lambda s,w,t:factory(binding,s,w,t),close_timeout_s=5)
                # Actual readiness uses PID/binding + lease; fake only OS process.
                def wait(seconds):
                    m=auth.read(folder/'manifest.json')
                    if not (folder/'lease-request.json').exists():auth.write_new(folder/'lease-request.json',dict(nonce=m['nonce'],run_id=a['run_id'],approval_sha256='1'*64))
                    elif (folder/'lease-response.json').exists() and not (folder/'initialized.json').exists():
                        auth.write_new(folder/'initialized.json',dict(pid=1234,binding=asdict(binding)))
                    clock.advance(.001)
                factory.wait=wait;worker.start()
                if early:process.code=7
                worker.close();worker.close()
            self.assertEqual(1,len(calls));self.assertEqual('/usr/bin/python3',calls[0][0][0])
            self.assertFalse(calls[0][1]['shell'])
            self.assertEqual(0 if early else 1,process.waits)
            if not early:self.assertEqual(b'STOP\n',process.stdin.saved)
            self.assertTrue(all(f.closed for f in factory.logs))
            self.assertEqual(7 if early else 0,auth.read(folder/'parent-exit-observation.json')['exit_code'])

if __name__=='__main__':unittest.main()

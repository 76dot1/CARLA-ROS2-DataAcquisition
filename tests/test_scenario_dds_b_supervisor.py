"""Resume39: existing ROS API doubles/fake clock only. No WSL or real DDS."""
import copy,json,os,tempfile,sys,time
from dataclasses import asdict
from pathlib import Path
from threading import Thread
from types import ModuleType
import unittest
from unittest.mock import patch
from test_scenario_dds_smoke import smoke as d,ROOT,Bus
from test_scenario_dds import system
import m4_scenario_b as b

EVIDENCE=[]


def manifest():
    samples,identity=d.load_samples(163,profile=b.PROFILE)
    return dict(binding=asdict(d.codec.ScenarioBinding('OFFLINE39','OFFLINE39-SESSION',**identity)),
        samples=samples,expected=d.direct_expected(samples),b_plan=b.plan_for(d),b_contract=b.CONTRACT,
        test_profile=b.PROFILE,scope=d.scope_for(b.PROFILE))


def exercise(m,delay=0.,scheduling_delay=0.,drop_reply=False):
    binding=d.codec.ScenarioBinding(**m['binding'])
    s=system(binding,d.load_stationary_lead_bridge(ROOT,requested_speed_mps=d.SPEED))
    s.pio.trace=s.cio.trace=True
    b.instrument(d,s.pio,s.peer,'peer');calls=b.instrument(d,s.cio,s.service,'core')
    if drop_reply:s.bus.filter=lambda t,w:[] if t=='reply' else [w]
    def pump(seconds):
        s.pio.pump_once();s.cio.pump_once()
        if not s.cio.rx.empty():s.steady.advance(delay[len(s.endpoint.step_counts)] if isinstance(delay,list) else delay)
        if not s.service.guard.fault.is_set():s.service.process_once()
        s.cio.pump_once();s.pio.pump_once();s.steady.advance(.001)
    s.pio.wait=pump;s.peer.start()
    s.pio.record('graph_verified');s.pio.record('bidirectional_ready')
    s.cio.record('graph_verified');s.cio.record('ready_reply_queued')
    replay=b.replay(d,s.peer,m['samples'],m['b_plan'],m['expected'],
        wait=lambda seconds:s.steady.advance(seconds+scheduling_delay))
    peer=dict(role='peer',pid=os.getpid(),status='STOPPED' if replay['error'] else 'COMPLETE',ready=True,
        observed=replay['observed'],replay=replay,consumed=dict(s.peer.tracker.consumed),roundtrips=s.peer.roundtrips,
        peer_state=s.peer.state,peer_ready=s.peer.ready,watchdog_before_close=b.snapshot(s.peer.guard))
    core=dict(role='core',pid=os.getpid(),status='STOPPED' if replay['error'] else 'COMPLETE',ready=True,
        observed=[dict(request_id=e['request_id'],state=e['state']) for e in s.cio.events if e['event']=='controller_end'],
        step_counts=dict(s.endpoint.step_counts),controller_calls=calls,watchdog_before_close=b.snapshot(s.service.guard))
    # Poll core at the same fake instant, as its independent guard would do.
    try:s.service.guard.check()
    except RuntimeError:pass
    core['watchdog_before_close']=b.snapshot(s.service.guard)
    timelines=dict(peer=b.timeline(s.pio,'peer',os.getpid()),core=b.timeline(s.cio,'core',os.getpid()))
    peer['cleanup']=s.close();core['cleanup']=s.service.cleanup
    return peer,core,timelines


class BSupervisorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.m=manifest()
    def assess(self,a,c,t):return b.classify(d,self.m,a,c,t,dict(core=0,peer=0),[])

    def admissible_delays(self):
        # Explicit variable latency double, not actual performance prediction.
        # completion_i - completion_(i-1) = gap_i + delay_i - delay_(i-1).
        delays=[0.]*163
        for i in range(161,-1,-1):delays[i]=max(0.,self.m['b_plan']['intervals'][i]['interval_s']+delays[i+1]-.19)
        self.assertLess(max(delays),.2)
        return delays

    def test_original_plan_hash_and_manifest_strict(self):
        self.assertEqual(163,len(self.m['samples']));self.assertEqual(162,len(b.validate_manifest(d,self.m)['intervals']))
        for key,value in [('b_contract',{}),('expected',self.m['expected'][:-1]),('scope',d.scope_for()),('b_plan',{})]:
            m={**self.m,key:value}
            with self.assertRaises(ValueError):b.validate_manifest(d,m)
        self.assertEqual(10,d.scope_for()['samples_max']);self.assertEqual(163,d.scope_for('a163')['samples_max'])
        self.assertNotIn('intervals_max',d.scope_for('a163'))

    def test_fresh_B_approval_and_old_scope_rejected_before_spawn(self):
        a=dict(approved=True,phase1_status='PASS',approval_id='OFFLINE39',user_confirmation='TEST ONLY',
            test_profile=b.PROFILE,b_contract=b.CONTRACT,scope=d.scope_for(b.PROFILE),source_manifest=d.source_manifest())
        with patch.object(d.subprocess,'Popen') as spawn:
            d.validate_approval(a)
            for key,value in [('b_contract',{}),('scope',d.scope_for('a163')),('phase1_status','FAIL'),('source_manifest',{})]:
                with self.assertRaises(ValueError):d.validate_approval({**a,key:value})
            spawn.assert_not_called()

    def test_expected_timeout_is_not_infrastructure_failure(self):
        a,c,t=exercise(self.m);r=self.assess(a,c,t)
        EVIDENCE.append(dict(case='expected_original_fake_clock',**r))
        self.assertEqual('EXPECTED_FAIL_CLOSED',r['classification'],r)
        self.assertEqual('PASS',r['status'],r);self.assertEqual(56,r['normal_samples'])
        self.assertEqual(107,r['blocked_suffix']);self.assertEqual('PASS',r['cleanup_status'])

    def test_full_original_no_timeout_valid_is_not_timeout_evidence(self):
        delays=self.admissible_delays();a,c,t=exercise(self.m,delay=delays);r=self.assess(a,c,t)
        EVIDENCE.append(dict(case='normal_original_variable_queue_double',explicit_delay_s=delays,**r))
        self.assertEqual('NO_TIMEOUT_VALID',r['classification'],r);self.assertEqual('PASS',r['status'],r)
        self.assertEqual(163,r['normal_samples']);self.assertFalse(r['timeout_verified'])
        self.assertEqual('NOT_VERIFIED',r['timeout_fail_closed_test'])

    def test_interval_drift_fail_is_not_hidden_by_timeout(self):
        a,c,t=exercise(self.m,scheduling_delay=.02);r=self.assess(a,c,t)
        EVIDENCE.append(dict(case='scheduling_delay_double',**r))
        self.assertEqual('REPLAY_FIDELITY_FAIL',r['classification'],r);self.assertEqual('FAIL',r['status'])
        self.assertTrue(r['fidelity_errors']);self.assertEqual(2,len(a['observed']))
        self.assertEqual('B_REPLAY_FIDELITY_FAIL',a['replay']['error'])
        self.assertEqual('ABORTED',a['peer_state']);self.assertFalse(a['peer_ready'])
        self.assertEqual(2,len([e for e in t['peer'] if e['event']=='request_created']))
        # Even with independently proven timeout, replay corruption is not PASS.
        a,c,t=exercise(self.m)
        event=next(e for e in t['peer'] if e['event']=='publish_start' and
                   json.loads(e['wire']).get('payload',{}).get('request_id')=='request-2')
        event['local_s']+=.02
        r=self.assess(a,c,t)
        self.assertTrue(r['timeouts']);self.assertEqual('REPLAY_FIDELITY_FAIL',r['classification'])

    def test_reply_timeout_separate_and_insufficient_replay_not_pass(self):
        a,c,t=exercise(self.m,drop_reply=True);r=self.assess(a,c,t)
        self.assertTrue(any(x['reason']=='REPLY_TIMEOUT' for x in r['timeouts']),r)
        self.assertNotEqual('PASS',r['status']);self.assertIn('REPLAY_INTERVAL_NOT_OBSERVED',r['missing_evidence'])

    def test_corrupted_evidence_cannot_fake_safety_pass(self):
        original=exercise(self.m)
        cases=['late_admission','late_publish','expired_consume','duplicate_step','reuse_command','resume','wrong_frame','missing_trace']
        for case in cases:
            a,c,t=copy.deepcopy(original)
            if case=='late_admission':
                event=next(e for e in t['core'] if e['event']=='controller_start');event['admitted_s']=event['guard_snapshot']['anchor']+.201
            elif case=='late_publish':
                event=next(e for e in t['core'] if e['event']=='publish_start');event['guard_snapshot']['reason']='STREAM_TIMEOUT'
            elif case=='expired_consume':
                event=next(e for e in t['peer'] if e['event']=='consumed');event['guard_snapshot']['reason']='STREAM_TIMEOUT'
            elif case=='duplicate_step':c['controller_calls']['request-1']=2
            elif case=='reuse_command':a['observed'][1]['command']=a['observed'][0]['command']
            elif case=='resume':a['peer_state']='RUNNING';a['peer_ready']=True
            elif case=='wrong_frame':a['observed'][0]['frame']+=1
            else:t['core']=[]
            with self.subTest(case=case):
                r=self.assess(a,c,t);self.assertEqual('FAIL',r['status'],r)
                self.assertIn(r['classification'],('SAFETY_CONTRACT_FAIL','NOT_VERIFIED'))

    def test_missing_timeout_and_not_closed_are_never_pass(self):
        original=exercise(self.m)
        a,c,t=copy.deepcopy(original)
        a['watchdog_before_close']['detected']=a['watchdog_before_close']['anchor']+.1
        c['watchdog_before_close']['detected']=c['watchdog_before_close']['anchor']+.1
        r=self.assess(a,c,t);self.assertFalse(r['timeout_verified']);self.assertEqual('FAIL',r['status'])
        a,c,t=copy.deepcopy(original);c['cleanup']['core']=dict(state='NOT_CLOSED',reason='CORE_CALL_STILL_RUNNING')
        r=self.assess(a,c,t);self.assertEqual('NOT_CLOSED',r['cleanup_status']);self.assertEqual('FAIL',r['status'])
        EVIDENCE.append(dict(case='busy_cleanup',**r))

    def test_no_catchup_targets_and_single_attempt(self):
        a,c,t=exercise(self.m,delay=self.admissible_delays())
        schedule=a['replay']['schedule'];pub=a['replay']['epoch_s']
        offset=0.
        for i,row in enumerate(schedule):
            if i:offset+=self.m['b_plan']['intervals'][i-1]['interval_s']
            self.assertAlmostEqual(pub+offset,row['target_s'],10)
            self.assertGreaterEqual(row['publish_s']+1e-9,row['target_s'])
            if i:self.assertGreaterEqual(row['publish_interval_s']+1e-9,row['original_interval_s'])
        s=system();s.peer._b39_attempted=True
        with self.assertRaisesRegex(RuntimeError,'B_NO_RETRY'):b.replay(d,s.peer,[],{},[])
        s.close()

    def test_owner_handles_only_and_no_retry_receipt(self):
        class P:
            def __init__(self,pid):self.pid=pid;self.actions=[];self.code=None
            def poll(self):return self.code
            def terminate(self):self.actions.append('terminate');self.code=-1
            def kill(self):self.actions.append('kill');self.code=-9
        owned,foreign=P(1),P(2);events=[]
        self.assertEqual({'peer':-1},d.close_owned({'peer':owned},10.,events,clock=lambda:0.,pause=lambda s:None))
        self.assertEqual([],foreign.actions)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'approval.json';p.write_text('{}')
            d.claim_approval(p,d.codec.ScenarioBinding(**self.m['binding']))
            with self.assertRaises(FileExistsError):d.claim_approval(p,d.codec.ScenarioBinding(**self.m['binding']))


class BChildAndParentTests(unittest.TestCase):
    def test_approved_parent_B_dispatch_uses_two_handles_and_one_receipt(self):
        class Child:
            serial=100
            def __init__(self,*a,**kw):Child.serial+=1;self.pid=Child.serial;self.returncode=0
            def poll(self):return self.returncode
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);a=folder/'approval.json';sources={'OFFLINE':'hash'}
            d.write_new(a,dict(approved=True,phase1_status='PASS',approval_id='OFFLINE39',user_confirmation='TEST ONLY',
                test_profile=b.PROFILE,b_contract=b.CONTRACT,scope=d.scope_for(b.PROFILE),source_manifest=sources))
            with patch.object(d,'source_manifest',return_value=sources),patch.object(d,'verify_results',return_value=dict(status='PASS')), \
                 patch.object(d.sys,'platform','linux'),patch.dict(os.environ,dict(WSL_DISTRO_NAME='Ubuntu-22.04',RMW_IMPLEMENTATION='rmw_fastrtps_cpp',ROS_LOCALHOST_ONLY='1',ROS_DOMAIN_ID='142')), \
                 patch.object(d.subprocess,'Popen',side_effect=Child) as spawn:
                self.assertEqual(0,d.supervise(folder/'session',a))
                self.assertEqual(2,spawn.call_count)
                m=d.read(folder/'session/manifest.json');self.assertEqual(b.CONTRACT,m['b_contract']);b.validate_manifest(d,m)
                with self.assertRaises(FileExistsError):d.supervise(folder/'retry',a)
                self.assertEqual(2,spawn.call_count)

    def test_actual_B_child_loops_with_explicit_ROS_API_double(self):
        m=manifest();bus=Bus();factory=d.create_scenario_io;source={'OFFLINE':'hash'}
        real_guard=d.SteadyGuard
        class Context:
            def __init__(self):self.live=True
            def ok(self):return self.live
            def shutdown(self):self.live=False
        ros=ModuleType('rclpy');ros.__file__='EXPLICIT_TEST_DOUBLE';ros.init=lambda **kw:None
        context=ModuleType('rclpy.context');context.Context=Context
        util=ModuleType('rclpy.utilities');util.get_rmw_implementation_identifier=lambda:'rmw_fastrtps_cpp'
        def io_factory(*a,**kw):
            io=factory(*a,**kw,_test_api=bus.api())
            io.node.get_node_names_and_namespaces=lambda:[(n.name,n.namespace) for n in bus.nodes if not n.destroyed]
            # Explicit API-double scheduling, not Windows/Linux DDS latency.
            # The generic Bus's 1ms Event.wait quantizes to ~15ms on this host.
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
            folder=Path(tmp);m.update(owner='OFFLINE_ONLY',nonce='offline39',supervisor_pid=os.getppid(),source_manifest=source)
            d.write_new(folder/'manifest.json',m)
            for role in ('core','peer'):d.receipt(folder,role+'-born.json',m,pid=os.getpid())
            codes={};errors=[]
            def child(role):
                try:codes[role]=d.run_child(folder,role,m['owner'])
                except BaseException as exc:codes[role]=1;errors.append(repr(exc))
                d.receipt(folder,role+'-exit.json',m,pid=os.getpid(),exit_code=codes[role])
            with patch.dict(sys.modules,{'rclpy':ros,'rclpy.context':context,'rclpy.utilities':util}), \
                 patch.object(d,'source_manifest',return_value=source),patch.object(d,'create_scenario_io',side_effect=io_factory), \
                 patch.object(d,'SteadyGuard',side_effect=lambda:real_guard(time.perf_counter)):
                threads=[Thread(target=child,args=(r,),daemon=True) for r in ('core','peer')]
                for t in threads:t.start()
                for t in threads:t.join(38.)
                self.assertFalse(any(t.is_alive() for t in threads))
            result=d.verify_results(folder,m,codes,[])
            # Preserve first attempt, including a failed classification.
            out=Path(os.environ['M4_OFFLINE_EVIDENCE'])/('b-child-'+str(os.getpid()));out.mkdir()
            import shutil
            for p in folder.iterdir():shutil.copyfile(p,out/p.name)
            d.write_new(out/'offline-assessment.json',{**result,'actual_dds':'NOT_RUN','local_threads_only':True,'errors':errors,
                'explicit_test_clock':{n:vars(time.get_clock_info(n)) for n in ('monotonic','perf_counter')}})
            EVIDENCE.append(dict(case='production_B_child_API_double',classification=result.get('classification'),
                status=result['status'],normal_samples=result.get('normal_samples'),exit_codes=codes,errors=errors))
            self.assertEqual([],errors);self.assertEqual({'core':0,'peer':0},codes)
            self.assertEqual('EXPECTED_FAIL_CLOSED',result['classification'],{k:v for k,v in result.items() if k not in ('pacing','rtt_s')})
            self.assertEqual('PASS',result['status'],{k:v for k,v in result.items() if k not in ('pacing','rtt_s')})


if __name__=='__main__':unittest.main()

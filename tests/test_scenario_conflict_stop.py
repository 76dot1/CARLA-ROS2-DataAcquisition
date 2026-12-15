"""R76 current production transport/core/actuation, synthetic external ports only."""
from dataclasses import asdict,replace
import copy,json,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

from autonomy.scenario_conflict import *
from autonomy.ros2_contract import (ScenarioConflictRequest,encode_scenario_request,decode_scenario_request,
    encode_scenario_reply,decode_scenario_reply,scenario_reply_from_core)
from autonomy.adapters.scenario_bridge import load_stationary_lead_bridge
from autonomy.adapters.scenario_backend import ScenarioCoreEndpoint
from autonomy.types import Source,Stamp
from autonomy.sensor_contract import MeasurementOrigin
from test_ros2_scenario_contract import request
import test_scenario_live3_execution as live

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=[]


def packet(req,*,risk=True,person=False,frame=None):
    config=load_config(ROOT);s=replace(req.estimate.ego.stamp,source=Source.SENSOR)
    if frame is not None:s=replace(s,frame=frame,timestamp_s=s.timestamp_s-(req.clock.frame-frame)*.05)
    origins=(MeasurementOrigin('rgb',s),MeasurementOrigin('radar',s),
        *(replace(o,stamp=replace(o.stamp,frame=o.stamp.frame-(req.clock.frame-s.frame),
            timestamp_s=o.stamp.timestamp_s-(req.clock.frame-s.frame)*.05)) for o in req.estimate.origins))
    obj=SurfaceObject(f'rgb/{s.frame}/0',0,0 if person else 2,'person' if person else 'car',.9,
        (40.,40.,60.,60.),(0,),((124.,-105.,1.),),(0.,),(0,))
    rows=tuple(FeatureEvidence(f,'RISK' if risk and (f=='pedestrian')==person else 'UNKNOWN',
        'RGB_RADAR_RETURN_OVERLAPS_ZONE' if risk and (f=='pedestrian')==person else 'CLEARANCE_NOT_PROVEN',
        s,origins,(obj,) if risk and (f=='pedestrian')==person else ()) for f in ('crossing','pedestrian'))
    b=req.binding
    return ConflictPacket(b.run_id,b.session_id,b.world_id,b.ego_id,config['sha256'],ConflictZone(**config['zone']),rows,'a'*64)


def conflict_request(**kw):
    q=request();return ScenarioConflictRequest(q.binding,q.request_id,q.clock,q.estimate,q.selection,packet(q,**kw))


class ConflictCodecTests(unittest.TestCase):
    def test_vehicle_and_person_roundtrip_remote_constraint_single_step(self):
        for person in (False,True):
            q=conflict_request(person=person);core=load_stationary_lead_bridge(ROOT,requested_speed_mps=10/3.6,conflict_config=load_config(ROOT))
            endpoint=ScenarioCoreEndpoint(q.binding,core);endpoint.start()
            with patch.object(core.follow.controller,'step',wraps=core.follow.controller.step) as step:
                wire=encode_scenario_request(q);self.assertEqual(q,decode_scenario_request(wire,q.binding))
                reply=decode_scenario_reply(endpoint.handle(wire),q)
                self.assertEqual(1,step.call_count)
            c=reply.detail['conflict_constraint']
            self.assertGreater(c['base_target']['speed_mps'],0);self.assertEqual('CONFLICT_RISK_STOP',c['reason'])
            self.assertEqual((0.,1.),(reply.command.throttle,reply.command.brake));self.assertTrue(reply.detail['command_is_proposal'])
            with self.assertRaises(RuntimeError):endpoint.handle(wire)
            self.assertEqual({q.request_id:1},endpoint.step_counts)

    def test_unknown_and_stale_evidence_stop_without_clear(self):
        for kwargs in ({'risk':False},{'frame':17}):
            q=conflict_request(**kwargs);core=load_stationary_lead_bridge(ROOT,conflict_config=load_config(ROOT));core.start()
            q=decode_scenario_request(encode_scenario_request(q),q.binding)
            command,d=core.observe(q.estimate,q.selection,q.clock,conflicts=q.conflicts)
            self.assertEqual('UNKNOWN',d['conflict_constraint']['status']);self.assertEqual((0,1),(command.throttle,command.brake))

    def test_malformed_mixed_world_frame_nonfinite_extra_and_unsupported_clear_rejected(self):
        q=conflict_request();wire=json.loads(encode_scenario_request(q))
        changes=[(('world_id',),999),(('actual_ready',),True),(('extra',),1),
            (('evidence',0,'status'),'CLEAR'),(('evidence',0,'origins',0,'stamp','frame'),19),
            (('evidence',0,'objects',0,'world_surface_points_m',0,0),float('nan')),
            (('evidence',0,'objects',0,'cartesian_velocity_mps'),0.)]
        for path,value in changes:
            v=copy.deepcopy(wire);node=v['payload']['conflicts']
            for k in path[:-1]:node=node[k]
            node[path[-1]]=value
            with self.assertRaises(ValueError):decode_scenario_request(json.dumps(v),q.binding)

    def test_missing_feature_disabled_core_and_wrong_configuration_fail_closed(self):
        q=conflict_request()
        for config,p in ((None,q.conflicts),(load_config(ROOT),None),
                (dict(load_config(ROOT),sha256='b'*64),q.conflicts)):
            core=load_stationary_lead_bridge(ROOT,conflict_config=config);core.start()
            with patch.object(core.follow.controller,'step',side_effect=AssertionError('must not enter')):
                command,d=core.observe(q.estimate,q.selection,q.clock,conflicts=p)
            self.assertEqual('ABORTED',d['state']);self.assertEqual(1,command.brake)

    def test_original_producer_person_surface_and_stride_skip(self):
        from test_m3_conflict_observations import adapter,inputs
        from autonomy.adapters.scenario_sensors import FrontPipeline
        from autonomy.types import Point
        a=adapter();config=load_config(ROOT);a.zones={k:ConflictZone(**config['zone']) for k in ('crossing','pedestrian')}
        _,d,r,e,c=inputs();e=replace(e,ego=replace(e.ego,position=Point(113.,-105.,0.)))
        p=object.__new__(FrontPipeline);p.conflict_observer=a;p.conflict_binding=None
        detail=p._conflict_detail(d,r,e,c)
        self.assertEqual('RISK',detail['conflict_observations']['pedestrian']['status'])
        original=a.last_evidence.copy()
        reused=p._conflict_detail(None,replace(r,stamp=replace(r.stamp,frame=101,timestamp_s=5.05)),e,replace(c,frame=101,timestamp_s=5.05))
        self.assertEqual(original,a.last_evidence);self.assertTrue(reused['conflict_reused'])
        q=request();b=q.binding
        typed=make_packet(b,config,a.last_evidence,'a'*64)
        validate_packet(typed,b,c,config=config)
        self.assertIsNone(typed.evidence[1].objects[0].tracking_id)

    def test_official_front_packet_writer_original_hash_and_no_new_frame_on_skip(self):
        from test_m3_conflict_observations import adapter,inputs
        from autonomy.adapters.scenario_sensors import FrontPipeline
        from autonomy.types import Point
        a=adapter();cfg=load_config(ROOT);a.zones={k:ConflictZone(**cfg['zone']) for k in ('crossing','pedestrian')}
        _,d,r,e,c=inputs();e=replace(e,ego=replace(e.ego,position=Point(113.,-105.,0.)))
        p=object.__new__(FrontPipeline);p.conflict_observer=a;p.conflict_binding=request().binding;p.conflict_config=cfg
        rgb=NS(payload=b'original synthetic image bytes')
        p._conflict_detail(d,r,e,c,rgb)
        first=p.conflict_packet
        self.assertEqual(hashlib.sha256(rgb.payload).hexdigest(),first.rgb_sha256)
        p._conflict_detail(None,r,e,replace(c,frame=101,timestamp_s=5.05))
        self.assertIs(first,p.conflict_packet)

    def test_same_frame_mutated_or_old_observation_cannot_reset_remote_history(self):
        q=conflict_request();constraint=ConflictStopConstraint(load_config(ROOT))
        constraint.bind(q.conflicts,q.clock)
        with self.assertRaisesRegex(ValueError,'REPLAY_OR_MUTATION'):
            constraint.bind(replace(q.conflicts,rgb_sha256='b'*64),q.clock)
        q0=replace(q,conflicts=packet(q,frame=19))
        with self.assertRaisesRegex(ValueError,'REPLAY_OR_MUTATION'):constraint.bind(q0.conflicts,q.clock)

    def test_actual_float32_dt_stride_gap_roundoff_and_real_gap(self):
        from test_m3_conflict_observations import adapter,inputs
        a=adapter()
        first=266.67407463490963;second=266.77407463639975  # R75 saved timestamps, no inference rerun.
        def collect(frame,t):
            _,d,r,e,c=inputs(frame)
            s=replace(r.stamp,timestamp_s=t);previous=replace(s,frame=frame-1,timestamp_s=t-.05000000074505806)
            d=replace(d,origin=replace(d.origin,stamp=s));r=replace(r,stamp=s)
            e=replace(e,ego=replace(e.ego,stamp=replace(s,source=Source.DERIVED)),
                origins=tuple(MeasurementOrigin(n,st) for st in (previous,s) for n in ('gnss','imu')))
            a.collect(d,r,e,replace(c,timestamp_s=t))
            return a.last_evidence['pedestrian']
        self.assertEqual('RISK',collect(100,first).status)
        self.assertEqual('RISK',collect(102,second).status)
        self.assertEqual('STALE',collect(105,second+.15).status)


class ConflictLivePathTests(unittest.TestCase):
    def setUp(self):
        original=live.approval
        def selected():
            a=original();a.update(live.auth.scope_for(PROFILE));return a
        with patch.object(live,'approval',side_effect=selected):live.LivePathTests.setUp(self)
        r=self.r;read=r.lease.read;r.lease.front=NS(conflict_packet=None);self.seen=[]
        def with_conflict(clock,**kw):
            e,s,d=read(clock,**kw)
            q=NS(binding=r.peer.binding,clock=clock,estimate=e)
            # Producer stride2: new on odd frames, exact original evidence on even.
            if r.lease.front.conflict_packet is None or clock.frame%2:
                r.lease.front.conflict_packet=packet(q)
            return e,s,d
        r.lease.read=with_conflict
    tearDown=live.LivePathTests.tearDown

    def cycle(self):
        r=self.r;p=r.loop.step();r.world.tick();r.boundary.confirm_previous(r.now());return p

    def test_five_requests_three_new_risks_remote_stop_apply_readback_no_override(self):
        r=self.r
        for _ in range(5):
            p=self.cycle();self.assertEqual((0,1),(p.throttle,p.brake))
        result=r.finish_brake()
        self.assertEqual('CONFLICT_STOP_COMPLETE',result['status'],result)
        self.assertEqual((5,5,15),(r.boundary.normal_requests,r.boundary.normal_confirmations,len(r.phase.link.records)))
        self.assertEqual(r.peer.tracker.consumed,r.core.service.endpoint.step_counts)
        self.assertEqual([1]*5,list(r.peer.tracker.consumed.values()))
        self.assertEqual(0,r.boundary.diagnostic_requests)
        self.assertFalse(r.child.guard.fault.is_set());self.assertTrue(all(c.throttle==0 and c.brake==1 for c in r.raw.ego.commands))
        r.close();self.assertEqual([],r.runtime.cleanup['errors'])
        EVIDENCE.append(dict(case=self.id(),actual='NOT_RUN',terminal=result,phase=r.phase.events,
            cleanup=r.runtime.cleanup,step=r.core.service.endpoint.step_counts,consume=r.peer.tracker.consumed))
        runtime,supervisor=__import__('test_scenario_runtime').RuntimeTests.finalization_evidence(self)
        runtime.update(scope=SCOPE,actual_driving='NOT_RUN',ros2_in_control_path=True,live3_termination=result,
            diagnostic_requests=5,diagnostic_confirmations=5,live3_cleanup=r.runtime.cleanup,world_restored=True,
            weather_precheck={'status':'PASS'},diagnostic_cleanup={'sensors':{'errors':[]}})
        from autonomy.adapters.scenario_runtime import finalize_result
        self.assertEqual('PASS',finalize_result(runtime,supervisor)['status'])
        self.assertEqual('NOT_PASSED',finalize_result(dict(runtime,diagnostic_confirmations=4),supervisor)['status'])

    def test_late_reply_does_not_consume_or_apply_normal(self):
        r=self.r;step=r.core.service.endpoint.core.follow.controller.step
        def late(*a,**k):r.clock.advance(.201);return step(*a,**k)
        with patch.object(r.core.service.endpoint.core.follow.controller,'step',side_effect=late):r.loop.step()
        self.assertEqual({},r.peer.tracker.consumed);self.assertEqual(0,r.boundary.normal_requests)
        self.assertTrue(r.child.guard.fault.is_set());self.assertEqual((0,1),(r.raw.ego.commands[-1].throttle,r.raw.ego.commands[-1].brake))
        r.finish_brake();self.assertNotEqual('CONFLICT_STOP_COMPLETE',r.loop.termination.result['status'])

    def test_wrong_packet_binding_no_core_step(self):
        r=self.r;read=r.lease.read
        def wrong(*a,**k):
            result=read(*a,**k);r.lease.front.conflict_packet=replace(r.lease.front.conflict_packet,world_id=99);return result
        r.lease.read=wrong;r.loop.step()
        self.assertEqual({},r.core.service.endpoint.step_counts);self.assertEqual({},r.peer.tracker.consumed)
        self.assertTrue(r.child.guard.fault.is_set())

    def test_positive_proposal_rejected_at_actuator_no_override_pass(self):
        from autonomy.m2_readiness import brake_candidate
        r=self.r;c=replace(brake_candidate(r.now()),throttle=.1,brake=0.)
        n=len(r.raw.ego.commands)
        with self.assertRaisesRegex(RuntimeError,'NONSTOP_PROPOSAL'):r.boundary._apply(c,r.now(),'NORMAL_SENSOR_CRUISE')
        self.assertEqual(n,len(r.raw.ego.commands))

    def test_exact_scope_old_profile_cannot_enable_conflict(self):
        live.auth.validate(self.a,ROOT)
        for key,val in [('normal_cycles',21),('max_positive_throttle_applications',1),('scope','PHASE_BRAKE_ONLY')]:
            with self.assertRaises(ValueError):live.auth.validate(dict(self.a,**{key:val}))

    def test_unknown_until_twenty_requests_stops_without_false_risk_pass(self):
        r=self.r;read=r.lease.read
        def unknown(clock,**kw):
            result=read(clock,**kw)
            q=NS(binding=r.peer.binding,clock=clock,estimate=result[0])
            r.lease.front.conflict_packet=packet(q,risk=False)
            return result
        r.lease.read=unknown
        for _ in range(20):self.cycle()
        result=r.finish_brake()
        self.assertEqual(20,r.boundary.normal_requests)
        self.assertEqual('NOT_PASSED',result['status'])
        self.assertEqual('CONFLICT_EVIDENCE_LIMIT_NOT_MET',result['reason'])
        self.assertEqual([1]*20,list(r.peer.tracker.consumed.values()))
        self.assertTrue(all(c.throttle==0 and c.brake==1 for c in r.raw.ego.commands))

    def test_missing_packet_blocks_and_latches_no_automatic_restart(self):
        r=self.r;read=r.lease.read
        def missing(*a,**kw):
            result=read(*a,**kw);r.lease.front.conflict_packet=None;return result
        r.lease.read=missing;r.loop.step()
        self.assertEqual({},r.core.service.endpoint.step_counts)
        self.assertTrue(r.child.guard.fault.is_set());r.finish_brake()
        self.assertEqual(0,r.boundary.normal_requests)


if __name__=='__main__':unittest.main()

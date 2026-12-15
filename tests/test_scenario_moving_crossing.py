"""R79 feature/scene boundaries. External saved/synthetic data, no live resources."""
from dataclasses import replace,asdict
import json,tempfile,unittest,copy,hashlib
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from test_ros2_scenario_contract import request
from test_scenario_conflict_stop import packet,conflict_request
from autonomy.scenario_continuity import *
from autonomy.scenario_conflict import load_profile_config
from autonomy.ros2_contract import with_conflicts,encode_scenario_request,decode_scenario_request,decode_scenario_reply
from autonomy.adapters.scenario_backend import ScenarioCoreEndpoint
from autonomy.adapters.scenario_bridge import load_stationary_lead_bridge
from autonomy.adapters.scenario_termination import ConflictStopTermination
from autonomy.adapters.scenario_runtime import prepare_xosc
from autonomy.adapters import scenario_crossing_scene as scene
ROOT=Path(__file__).resolve().parents[1]


def measured(frame=20,*,label='car',shift=0.,count=1,risk=True):
    q=request(frame,speed=0.);p=packet(q,risk=risk)
    if risk:
        row=p.evidence[0];obj=row.objects[0]
        objects=tuple(replace(obj,measurement_id=f'rgb/{frame}/{i}',raw_detection_index=i,raw_label=label,
            radar_indices=(3*i,3*i+1,3*i+2),world_surface_points_m=((124.+shift,-105.,1.),(124.1+shift,-105.,1.),(124.+shift,-105.1,1.)),
            raw_radial_velocity_mps=(0.,0.,0.),inside_point_indices=(0,1,2)) for i in range(count))
        p=replace(p,evidence=(replace(row,objects=objects),p.evidence[1]))
    return q,p


class ContinuityTests(unittest.TestCase):
    def test_stride2_and_category_label_change(self):
        q,a=measured();_,b=measured(22,label='truck',shift=.1)
        m=make_moving_packet(a,b);validate_moving(m,q.binding,request(22).clock)
        self.assertEqual('TENTATIVE_SENSOR_ASSOCIATION',m.continuity[0].status)
        self.assertIn('LABEL_CHANGED',m.continuity[0].reason)
        self.assertFalse(m.continuity[0].object_identity_verified)

    def test_multiple_matches_or_two_objects_not_linked(self):
        _,a=measured(count=2);_,b=measured(22)
        self.assertEqual('UNLINKED',links(a,b)[0].status)
        _,a=measured();_,b=measured(22,count=2)
        self.assertTrue(all(l.status=='UNLINKED' for l in links(a,b)))

    def test_missing_occluded_jump_and_outside_not_clear(self):
        _,a=measured();_,missing=measured(22,risk=False);_,b=measured(24)
        self.assertEqual((),links(a,missing))
        self.assertEqual('UNLINKED',links(missing,b)[0].status)
        self.assertEqual('MEASUREMENT_GAP_NOT_LINKED',links(a,b)[0].reason)
        m=make_moving_packet(missing,b);self.assertFalse(m.actual_ready)
        self.assertTrue(all(e.exit_status=='NOT_PROVEN' and e.coverage=='UNKNOWN' for e in m.evidence))

    def test_clock_reverse_and_binding_mismatch(self):
        _,a=measured();_,b=measured(22)
        for x in (a,replace(b,world_id=99),replace(b,run_id='wrong')):
            with self.assertRaises(ValueError):links(a,x)

    def test_v3_exact_schema_no_v2_downgrade(self):
        q,a=measured();m=make_moving_packet(None,a);v=with_conflicts(q,m)
        wire=encode_scenario_request(v);self.assertEqual(v,decode_scenario_request(wire,q.binding))
        bad=json.loads(wire);bad['schema']='autonomy.scenario.conflict.v2'
        with self.assertRaises(ValueError):decode_scenario_request(json.dumps(bad),q.binding)
        bad=json.loads(wire);bad['payload']['conflicts']['continuity'][0]['object_identity_verified']=True
        with self.assertRaises(ValueError):decode_scenario_request(json.dumps(bad),q.binding)

    def test_remote_step_once_cache_distinct_and_tamper_stop(self):
        q,a=measured();core=load_stationary_lead_bridge(ROOT,requested_speed_mps=10/3.6,conflict_config=load_profile_config(ROOT,PROFILE))
        end=ScenarioCoreEndpoint(q.binding,core);end.start();previous=None;rows=[]
        for f in range(20,25):
            q,p=measured(f)
            if f%2==0:previous=make_moving_packet(previous,p)
            q=replace(q,selection=replace(q.selection,observation=replace(q.selection.observation,stamp=replace(q.selection.observation.stamp,
                frame=previous.evidence[0].stamp.frame,timestamp_s=previous.evidence[0].stamp.timestamp_s)),
                evidence=replace(q.selection.evidence,origins=previous.evidence[0].origins[:2])))
            q=with_conflicts(q,previous)
            with patch.object(core.follow.controller,'step',wraps=core.follow.controller.step) as step:
                reply=decode_scenario_reply(end.handle(encode_scenario_request(q)),q)
                self.assertEqual(1,step.call_count)
            self.assertTrue(reply.valid);self.assertEqual((0.,1.),(reply.command.throttle,reply.command.brake))
            rows.append(reply.detail['conflict_constraint'])
        self.assertEqual(2,len(verified_risk_links(rows)))
        self.assertEqual('REUSED_NOT_NEW_LINK',rows[1]['continuity']['verification'])
        q,p=measured(25);m=make_moving_packet(previous,p)
        forged=replace(m,continuity=(replace(m.continuity[0],previous_raw_label='truck'),))
        q=with_conflicts(q,forged)
        with patch.object(core.follow.controller,'step',side_effect=AssertionError('must not compute')):
            reply=decode_scenario_reply(end.handle(encode_scenario_request(q)),q)
        self.assertEqual('ABORTED',reply.detail['state'])

    def test_old_profile_rejects_v3_and_stale_is_stop(self):
        q,p=measured();m=make_moving_packet(None,p)
        core=load_stationary_lead_bridge(ROOT,conflict_config=load_profile_config(ROOT,'conflict_stop_diagnostic_v1'));core.start()
        c,d=core.observe(q.estimate,q.selection,q.clock,conflicts=m)
        self.assertEqual('ABORTED',d['state']);self.assertEqual(1,c.brake)
        core=load_stationary_lead_bridge(ROOT,conflict_config=load_profile_config(ROOT,PROFILE));core.start()
        old_selection=q.selection;q= replace(request(23,speed=0.),selection=old_selection)
        c,d=core.observe(q.estimate,q.selection,q.clock,conflicts=m)
        self.assertEqual('UNKNOWN',d['conflict_constraint']['status']);self.assertEqual(1,c.brake)

    def test_cached_packet_identity_no_new_producer_measurement(self):
        from autonomy.adapters.scenario_sensors import FrontPipeline
        p=object.__new__(FrontPipeline);p.conflict_observer=NS(last_evidence={})
        _,base=measured();p.conflict_packet=make_moving_packet(None,base)
        old=p.conflict_packet
        self.assertTrue(p._conflict_detail(None,None,None,None)['conflict_reused'])
        self.assertIs(old,p.conflict_packet)

    def test_normal_limit40_requires_links_not_only_three_risks(self):
        phase=NS(events=[],epoch=0);t=ConflictStopTermination(lambda:None,lambda r:None,phase,require_continuity=True)
        for i in range(1,41):
            phase.epoch=i;phase.events.append(dict(event='CYCLE_COMPLETE',epoch=i))
            t.proposed({'conflict_constraint':dict(status='RISK',measurement_frame=i,new_measurement=True,reused=False,base_target={'speed_mps':1.})})
            result=t.decision(request().clock)
            self.assertEqual('CONFLICT_EVIDENCE_LIMIT_NOT_MET' if i==40 else None,result)


class SceneTests(unittest.TestCase):
    def test_xosc_only_new_run_one_target_official_speed_parameter(self):
        source=ROOT/'config/scenarios/m4_town02_stationary_lead.xosc';before=source.read_bytes()
        with tempfile.TemporaryDirectory() as d:
            out=prepare_xosc(ROOT,d,'synthetic',follow_window=True,moving_crossing=True)
            tree=__import__('xml.etree.ElementTree',fromlist=['parse']).parse(out)
            self.assertEqual(2,len(tree.findall('.//ScenarioObject')))
            self.assertEqual('1.0',tree.find('.//Story//AbsoluteTargetSpeed').get('value'))
            self.assertEqual('0',tree.find(".//Init//Private[@entityRef='lead']//AbsoluteTargetSpeed").get('value'))
            self.assertEqual('projectCrossingMove',tree.find('.//Event//ParameterCondition').get('parameterRef'))
            self.assertEqual('0',tree.find("./ParameterDeclarations/ParameterDeclaration[@name='projectCrossingMove']").get('value'))
            self.assertEqual([],tree.findall(".//Actors/EntityRef[@entityRef='hero']"))
        self.assertEqual(before,source.read_bytes())

    def test_motion_eval_safety_is_separate_and_stationary_fails(self):
        c=scene.load(ROOT);base=dict(frame=1,timestamp_s=1.,target_xyz_m=[123.14,108.5,.01],target_yaw_deg=-90.,target_speed_mps=1.,ego_speed_mps=0.,gap_m=10.,target_inside_road=True)
        self.assertEqual([],scene.safety_errors(base,c))
        for key,value in [('target_speed_mps',3.),('ego_speed_mps',.3),('target_inside_road',False),('target_xyz_m',[134.,108.,0.])]:
            self.assertTrue(scene.safety_errors(dict(base,**{key:value}),c))
        self.assertEqual('NOT_PASSED',scene.summary([base],c)['status'])
        rows=[dict(base,frame=i+1,timestamp_s=1.+i*.1,target_xyz_m=[123.14,108.5-i*.1,.01]) for i in range(3)]
        self.assertEqual('PASS',scene.summary(rows,c)['status'])

    def test_profile_scope_preserves_old_budgets(self):
        from autonomy.adapters.scenario_live3_authority import scope_for
        self.assertEqual(40,scope_for(PROFILE)['normal_cycles'])
        self.assertEqual(20,scope_for('conflict_stop_diagnostic_v1')['normal_cycles'])
        self.assertEqual(361,scope_for('remote_follow_limited_v1')['normal_cycles'])
        self.assertEqual(0,scope_for(PROFILE)['max_positive_throttle_applications'])


class MovingLivePathTest(unittest.TestCase):
    def test_optin_session_dds_core_fullbrake_readback_links(self):
        import test_scenario_live3_execution as live
        from autonomy.adapters.scenario_session import ScenarioSession
        from autonomy.adapters.scenario_actuation import ScenarioActuation
        original_approval=live.approval;original_init=ScenarioSession.__init__;supervise=ScenarioActuation._supervise
        self.movement_releases=[]
        def selected():
            a=original_approval();a.update(live.auth.scope_for(PROFILE));return a
        def initialize(session,*a,**kw):
            return original_init(session,*a,**kw,moving_start=lambda c:self.movement_releases.append(c))
        def external_gt(boundary,gt,**kw):
            gt=dict(gt,crossing_motion=dict(target_xyz_m=[123.14,108.5,.01],target_yaw_deg=-90.,
                target_inside_road=True,target_speed_mps=1.,ego_speed_mps=0.))
            return supervise(boundary,gt,**kw)
        with patch.object(live,'approval',side_effect=selected),patch.object(ScenarioSession,'__init__',initialize),patch.object(ScenarioActuation,'_supervise',external_gt):
            live.LivePathTests.setUp(self)
            try:
                r=self.r;read=r.lease.read;r.lease.front=NS(conflict_packet=None)
                def sensing(clock,**kw):
                    e,s,d=read(clock,**kw);q=NS(binding=r.peer.binding,clock=clock,estimate=e)
                    if r.lease.front.conflict_packet is None or clock.frame%2:
                        base=packet(q);obj=base.evidence[0].objects[0]
                        obj=replace(obj,radar_indices=(0,1,2),world_surface_points_m=((124.,-105.,1.),(124.1,-105.,1.),(124.,-105.1,1.)),raw_radial_velocity_mps=(0.,0.,0.),inside_point_indices=(0,1,2))
                        base=replace(base,evidence=(replace(base.evidence[0],objects=(obj,)),base.evidence[1]))
                        r.lease.front.conflict_packet=make_moving_packet(r.lease.front.conflict_packet,base)
                    return e,s,d
                r.lease.read=sensing
                for _ in range(5):
                    c=r.loop.step();self.assertEqual((0,1),(c.throttle,c.brake))
                    r.world.tick();r.boundary.confirm_previous(r.now())
                result=r.finish_brake();self.assertEqual('CONFLICT_STOP_COMPLETE',result['status'])
                self.assertEqual((5,5,15),(r.boundary.normal_requests,r.boundary.normal_confirmations,len(r.phase.link.records)))
                self.assertEqual(r.peer.tracker.consumed,r.core.service.endpoint.step_counts)
                self.assertEqual(2,len(verified_risk_links(result['confirmed_constraints'].values())))
                self.assertEqual(1,len(self.movement_releases))
                self.assertTrue(all(c.throttle==0 and c.brake==1 for c in r.raw.ego.commands))
            finally:live.LivePathTests.tearDown(self)


if __name__=='__main__':unittest.main()

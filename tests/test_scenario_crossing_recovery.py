"""R80 narrow stop-only boundary and actual saved-surface regression. No runtime."""
import copy,json,unittest
from pathlib import Path
from dataclasses import replace,asdict
from types import SimpleNamespace as NS
from unittest.mock import patch
from test_scenario_moving_crossing import measured,MovingLivePathTest
from test_ros2_scenario_contract import request
from autonomy.scenario_continuity import *
from autonomy.scenario_conflict import FeatureEvidence,SurfaceObject,ConflictPacket,load_config,load_profile_config
from autonomy.ros2_contract import (_scenario_value,ScenarioRequest,ScenarioMovingRequest,ScenarioBinding,
    with_conflicts,encode_scenario_request,decode_scenario_request,decode_scenario_reply)
from autonomy.adapters.scenario_bridge import load_stationary_lead_bridge
from autonomy.adapters.scenario_backend import ScenarioCoreEndpoint
from autonomy.m3_sensor_lead import LeadSelection
from autonomy.sensor_contract import MeasurementOrigin,SimulationClock
from autonomy.types import Stamp
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'results/m4/m4sr-live3-2d90fa5cc7434a65a74010e9ff8a3ef5'


def absence(q):
    s=q.selection
    return replace(s,observation=replace(s.observation,exists=False,on_route=False,gap_m=None,relative_speed_mps=None),
        candidate_index=None,bbox=None,diagnostics=dict(s.diagnostics,confidence=None,route_rejected_indices=[0]))


def saved_requests():
    fronts={r['clock']['frame']:r for r in map(json.loads,(RAW/'sensors/front-observations.jsonl').read_text().splitlines())}
    old={}
    for e in json.loads((RAW/'live3-peer-events.json').read_text()):
        if e.get('event')=='publish_start' and e.get('wire'):
            v=json.loads(e['wire'])
            if v.get('kind')=='request':
                payload=dict(v['payload']);payload.pop('conflicts');q=_scenario_value(payload,ScenarioRequest,wire=True);old[q.clock.frame]=q
    # Missing 113829 request never reached DDS. Use its exact saved sensor
    # selection/origins/surfaces with a clock-aligned 113828 Ego estimate double.
    last=old[113828];previous=None;result=[]
    for frame in range(113823,113830):
        row=fronts[frame];prod=row['producer'];q=old.get(frame,last)
        clock=SimulationClock(**row['clock'])
        if 'detection' in prod:
            ev=[]
            for feature,e in sorted(prod['conflict_observations'].items()):
                ev.append(FeatureEvidence(feature,e['status'],e['reason'],_scenario_value(e['observation']['stamp'],Stamp,wire=True),
                    tuple(_scenario_value(o,MeasurementOrigin,wire=True) for o in e['origins']),
                    tuple(_scenario_value({k:o[k] for k in SurfaceObject.__dataclass_fields__},SurfaceObject,wire=True) for o in e['objects'])))
            c=load_config(ROOT);b=q.binding
            from autonomy.crossing_yield import ConflictZone
            p=ConflictPacket(b.run_id,b.session_id,b.world_id,b.ego_id,c['sha256'],ConflictZone(**c['zone']),tuple(ev),row['rgb_sha256'])
            previous=make_moving_packet(previous,p)
        q=replace(q,request_id='saved-'+str(frame),clock=clock)
        if frame not in old:
            q=replace(q,estimate=replace(q.estimate,ego=replace(q.estimate.ego,stamp=replace(q.estimate.ego.stamp,frame=frame,timestamp_s=clock.timestamp_s)),origins=previous.evidence[0].origins[2:]),
                selection=_scenario_value(prod['selection'],LeadSelection,wire=True))
        result.append(with_conflicts(q,previous))
    return result


class StopOnlyTests(unittest.TestCase):
    def evaluate(self,q):
        core=load_stationary_lead_bridge(ROOT,requested_speed_mps=10/3.6,conflict_config=load_profile_config(ROOT,PROFILE))
        ep=ScenarioCoreEndpoint(q.binding,core);ep.start()
        wire=encode_scenario_request(q);self.assertEqual(q,decode_scenario_request(wire,q.binding))
        with patch.object(core.follow.controller,'step',wraps=core.follow.controller.step) as step:
            reply=decode_scenario_reply(ep.handle(wire),q)
            self.assertEqual(1,step.call_count)
        self.assertEqual('VALID_CONFLICT_STOP',reply.detail['observation_status'])
        self.assertEqual((0.,1.),(reply.command.throttle,reply.command.brake))
        self.assertGreater(reply.detail['conflict_constraint']['base_target']['speed_mps'],0)
        self.assertEqual(0,reply.detail['target']['speed_mps'])
        self.assertEqual(asdict(q.selection.observation) if q.selection else None,reply.detail['observation'])
        return reply

    def test_absent_offroute_none_risk_and_unknown_stop(self):
        for risk in (True,False):
            q,p=measured(risk=risk)
            for s in (None,absence(q),replace(q.selection,observation=replace(q.selection.observation,on_route=False))):
                r=self.evaluate(with_conflicts(replace(q,selection=s),make_moving_packet(None,p)))
                self.assertEqual('RISK' if risk else 'UNKNOWN',r.detail['conflict_constraint']['status'])

    def test_invalid_missing_wrong_binding_no_step_or_acceleration(self):
        q,p=measured();q=replace(q,selection=None);m=make_moving_packet(None,p)
        cases=[replace(m,world_id=99),replace(m,evidence=(replace(m.evidence[0],status='INVALID'),m.evidence[1])),None]
        for c in cases:
            core=load_stationary_lead_bridge(ROOT,conflict_config=load_profile_config(ROOT,PROFILE));core.start()
            if c is not None and c.world_id==99:
                with self.assertRaises(ValueError):encode_scenario_request(with_conflicts(q,c))
                continue
            with patch.object(core.follow.controller,'step',side_effect=AssertionError('No step')):
                command,d=core.observe(q.estimate,q.selection,q.clock,conflicts=c)
            self.assertEqual('ABORTED',d['state']);self.assertEqual((0,1),(command.throttle,command.brake))

    def test_v1_v2_absence_still_rejected(self):
        q,p=measured();q=replace(q,selection=absence(q))
        for x in (q,with_conflicts(q,p)):
            with self.assertRaises(ValueError):encode_scenario_request(x)

    def test_saved_r79_failed_frame_reaches_core_and_reuses_not_new(self):
        qs=saved_requests();core=load_stationary_lead_bridge(ROOT,requested_speed_mps=10/3.6,conflict_config=load_profile_config(ROOT,PROFILE))
        end=ScenarioCoreEndpoint(qs[0].binding,core);end.start();rows=[]
        for q in qs:
            with patch.object(core.follow.controller,'step',wraps=core.follow.controller.step) as step:
                reply=decode_scenario_reply(end.handle(encode_scenario_request(q)),q)
                self.assertEqual(1,step.call_count)
            self.assertEqual((0,1),(reply.command.throttle,reply.command.brake));rows.append(reply.detail['conflict_constraint'])
        self.assertFalse(qs[-1].selection.observation.exists)
        self.assertEqual([0],qs[-1].selection.diagnostics['route_rejected_indices'])
        self.assertEqual(3,len(verified_risk_links(rows)))
        self.assertEqual(7,len(end.step_counts))


class SurfacePatchTests(unittest.TestCase):
    def test_background_points_do_not_move_supported_patch(self):
        _,a=measured();_,b=measured(22,shift=.1)
        o=b.evidence[0].objects[0]
        extra=replace(o,radar_indices=(*o.radar_indices,9),world_surface_points_m=(*o.world_surface_points_m,(80.,-101.,1.)),raw_radial_velocity_mps=(*o.raw_radial_velocity_mps,0.))
        b=replace(b,evidence=(replace(b.evidence[0],objects=(extra,)),b.evidence[1]))
        link=links(a,b)[0];self.assertEqual('TENTATIVE_SENSOR_ASSOCIATION',link.status)
        self.assertEqual((0,1,2),link.surface_radar_indices);self.assertAlmostEqual(.1,link.surface_distance_m)

    def test_two_supported_patches_or_singletons_not_identity(self):
        _,a=measured();o=a.evidence[0].objects[0]
        for pts in (((121.,-105.,1.),(121.1,-105.,1.),(121.,-105.1,1.)),):
            obj=replace(o,radar_indices=(0,1,2,3,4,5),world_surface_points_m=(*o.world_surface_points_m,*pts),inside_point_indices=(0,1,2,3,4,5),raw_radial_velocity_mps=(0.,)*6)
            self.assertEqual('AMBIGUOUS_SUPPORTED_PATCHES',surface_support(obj)[2])
        obj=replace(o,radar_indices=(0,),world_surface_points_m=o.world_surface_points_m[:1],inside_point_indices=(0,),raw_radial_velocity_mps=(0.,))
        self.assertEqual((),surface_support(obj)[0])


class NoLeadLivePathTests(unittest.TestCase):
    def test_optin_session_dds_core_fullbrake_readback_links(self):
        import test_scenario_live3_execution as live
        from autonomy.adapters.scenario_session import ProposalLoop,ScenarioSession
        from autonomy.adapters.scenario_actuation import ScenarioActuation
        from test_scenario_conflict_stop import packet
        original_step=ProposalLoop.step;original_init=ScenarioSession.__init__
        original_approval=live.approval;supervise=ScenarioActuation._supervise
        moves=[]
        def selected():
            a=original_approval();a.update(live.auth.scope_for(PROFILE));return a
        def initialize(session,*a,**kw):return original_init(session,*a,**kw,moving_start=lambda c:moves.append(c))
        def external_gt(boundary,gt,**kw):
            return supervise(boundary,dict(gt,crossing_motion=dict(target_xyz_m=[123.14,108.5,.01],target_yaw_deg=-90.,target_inside_road=True,target_speed_mps=1.,ego_speed_mps=0.)),**kw)
        def actual_step(loop):
            if not getattr(loop,'r80_input_hook',False) and loop.lease is not None:
                read=loop.lease.read;loop.lease.front=NS(conflict_packet=None)
                def no_lead(clock,**kwargs):
                    e,s,d=read(clock,**kwargs)
                    if s is None or e.ego is None:return e,s,d
                    previous=loop.lease.front.conflict_packet
                    if previous is None or clock.frame%2:
                        p=packet(NS(binding=loop.bridge.binding,clock=clock,estimate=e));o=p.evidence[0].objects[0]
                        o=replace(o,radar_indices=(0,1,2),world_surface_points_m=((124.,-105.,1.),(124.1,-105.,1.),(124.,-105.1,1.)),raw_radial_velocity_mps=(0.,)*3,inside_point_indices=(0,1,2))
                        p=make_moving_packet(previous,replace(p,evidence=(replace(p.evidence[0],objects=(o,)),p.evidence[1])))
                        loop.lease.front.conflict_packet=p
                    p=loop.lease.front.conflict_packet;s=absence(NS(selection=s))
                    s=replace(s,observation=replace(s.observation,stamp=replace(s.observation.stamp,frame=p.evidence[0].stamp.frame,timestamp_s=p.evidence[0].stamp.timestamp_s)),evidence=replace(s.evidence,origins=p.evidence[0].origins[:2]))
                    return e,s,d
                loop.lease.read=no_lead;loop.r80_input_hook=True
            return original_step(loop)
        with patch.object(live,'approval',selected),patch.object(ScenarioSession,'__init__',initialize),patch.object(ScenarioActuation,'_supervise',external_gt),patch.object(ProposalLoop,'step',actual_step):
            live.LivePathTests.setUp(self)
            try:
                r=self.r
                for _ in range(5):
                    c=r.loop.step();self.assertEqual((0,1),(c.throttle,c.brake));r.world.tick();r.boundary.confirm_previous(r.now())
                result=r.finish_brake();self.assertEqual('CONFLICT_STOP_COMPLETE',result['status'])
                self.assertEqual((5,5,15),(r.boundary.normal_requests,r.boundary.normal_confirmations,len(r.phase.link.records)))
                self.assertEqual(r.peer.tracker.consumed,r.core.service.endpoint.step_counts)
                self.assertEqual(2,len(verified_risk_links(result['confirmed_constraints'].values())))
                self.assertEqual(1,len(moves));self.assertTrue(all(c.throttle==0 and c.brake==1 for c in r.raw.ego.commands))
            finally:live.LivePathTests.tearDown(self)


if __name__=='__main__':unittest.main()

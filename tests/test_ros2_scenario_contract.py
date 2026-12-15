"""Explicit synthetic sensor fixtures; no ROS, CARLA, inference or actuation."""
from dataclasses import replace
import copy
import json
import unittest
from unittest.mock import patch

from autonomy.adapters.scenario_bridge import ScenarioCoreBridge
from autonomy.controller import Controller
from autonomy.m3_sensor_lead import LeadSelection
from autonomy.m3_world import ObservationEvidence
from autonomy.route import Route
from autonomy.sensor_contract import EgoEstimate, MeasurementOrigin, SimulationClock
from autonomy.types import EgoState, LeadVehicleObservation, Point, Source, Stamp
from autonomy.ros2_contract import (ScenarioBinding, ScenarioRequest, encode_scenario_request,
    decode_scenario_request, scenario_reply_from_core, encode_scenario_reply, decode_scenario_reply)


def request(frame=20, speed=2.):
    t=1.+(frame-20)*.05
    stamp=Stamp(Source.DERIVED,t,frame,True)
    raw=replace(stamp,source=Source.SENSOR)
    prev=replace(raw,frame=frame-1,timestamp_s=t-.05)
    estimate=EgoEstimate('READY',EgoState(Point(0.,0.),speed,0.,stamp),
        (MeasurementOrigin('gnss',prev),MeasurementOrigin('imu',prev),
         MeasurementOrigin('gnss',raw),MeasurementOrigin('imu',raw)))
    # Complete shape emitted by select_lead, synthetic values only.
    diagnostics=dict(reason=None,confidence=.8,supporting_point_count=8,
        velocity_supporting_point_count=8,ambiguity_present=False,eligible_candidate_count=1,
        route_rejected_indices=[2],measurement_age_s=0.,minimum_support=6,
        support_rejected=[dict(candidate_index=3,supporting_point_count=2)])
    selection=LeadSelection(LeadVehicleObservation(True,True,8.,-speed,stamp),
        ObservationEvidence((MeasurementOrigin('rgb',raw),MeasurementOrigin('radar',raw)),True),
        1,(0.,0.,10.,10.),diagnostics)
    return ScenarioRequest(ScenarioBinding('test-run','test-session',17474855519469859596,115,'a'*64),
        'request-'+str(frame),SimulationClock(t,frame),estimate,selection)


def bridge():
    value=ScenarioCoreBridge(Route([Point(0,0),Point(90,0)]),
        wheelbase_m=2.86046875,max_steer_rad=1.2217303432379762,requested_speed_mps=10/3.6)
    value.start()
    return value


class ScenarioCodecTests(unittest.TestCase):
    def setUp(self):
        self.req=request()
        self.wire=json.loads(encode_scenario_request(self.req))
        self.core=bridge()
        cmd,detail=self.core.observe(self.req.estimate,self.req.selection,self.req.clock)
        self.reply=scenario_reply_from_core(self.req,cmd,detail)
        self.reply_wire=json.loads(encode_scenario_reply(self.reply,self.req))

    def mutate_request(self, path, value):
        data=copy.deepcopy(self.wire)
        p=data
        for key in path[:-1]:p=p[key]
        p[path[-1]]=value
        return json.dumps(data)

    def test_full_request_and_response_roundtrip(self):
        actual=decode_scenario_request(json.dumps(self.wire),self.req.binding)
        self.assertEqual(actual,self.req)
        self.assertEqual(actual.estimate.origins,self.req.estimate.origins)
        self.assertEqual(actual.selection,self.req.selection)
        self.assertEqual(actual.binding.world_id,17474855519469859596)
        result=decode_scenario_reply(json.dumps(self.reply_wire),actual)
        self.assertEqual(result,self.reply)
        self.assertFalse(result.detail['applied'])
        self.assertFalse(result.detail['actuation_enabled'])
        self.assertTrue(result.detail['command_is_proposal'])

    def test_no_controller_call_or_state_change_during_codec(self):
        integral=self.core.follow.controller.integral
        with patch.object(Controller,'step',side_effect=AssertionError('codec called controller')):
            decoded=decode_scenario_request(encode_scenario_request(self.req),self.req.binding)
            decode_scenario_reply(encode_scenario_reply(self.reply,decoded),decoded)
        self.assertEqual(self.core.follow.controller.integral,integral)

    def test_direct_core_accepts_decoded_types_and_unchanged_sequence(self):
        direct,converted=bridge(),bridge()
        for f in range(20,25):
            raw=request(f,speed=(f-20)*.4)
            wire=decode_scenario_request(encode_scenario_request(raw),raw.binding)
            cmd,d=direct.observe(raw.estimate,raw.selection,raw.clock)
            actual,a=converted.observe(wire.estimate,wire.selection,wire.clock)
            self.assertEqual(actual,cmd)
            self.assertEqual(a['target'],d['target'])
            self.assertEqual(direct.follow.controller.integral,converted.follow.controller.integral)
            self.assertEqual(decode_scenario_reply(encode_scenario_reply(
                scenario_reply_from_core(wire,actual,a),wire),wire).command,actual)

    def test_missing_extra_and_duplicate_fields_or_version_rejected(self):
        for path in [(),('payload',),('payload','estimate'),('payload','selection'),('payload','binding')]:
            for missing in (True,False):
                with self.subTest(path=path,missing=missing):
                    data=copy.deepcopy(self.wire); p=data
                    for key in path:p=p[key]
                    if missing:p.pop(next(iter(p)))
                    else:p['unknown']=1
                    with self.assertRaises(ValueError):decode_scenario_request(json.dumps(data),self.req.binding)
        for key,value in [('schema','autonomy.thin.v1'),('coordinates','carla'),('kind','reply')]:
            with self.assertRaises(ValueError):
                decode_scenario_request(self.mutate_request((key,),value),self.req.binding)
        with self.assertRaises(ValueError):
            decode_scenario_request('{"schema":1,"schema":2}',self.req.binding)

    def test_run_session_world_ego_and_config_mismatch_rejected(self):
        for key,value in [('run_id','other'),('session_id','other'),('world_id',8),('ego_id',9),('core_config_sha256','b'*64)]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                decode_scenario_request(self.mutate_request(('payload','binding',key),value),self.req.binding)
        for key,value in [('world_id',True),('world_id',-1),('ego_id',0),('run_id',' '),('core_config_sha256','oops')]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                decode_scenario_request(self.mutate_request(('payload','binding',key),value),self.req.binding)

    def test_clock_types_nonfinite_and_negative_values_rejected(self):
        cases=[(('payload','clock','frame'),v) for v in [True,20.,'20',-1]]
        cases += [(('payload','clock','timestamp_s'),v) for v in [True,'1',-1,float('nan'),float('inf')]]
        cases += [(('payload','estimate','ego','speed_mps'),v) for v in [-1,float('nan'),float('-inf'),True]]
        for path,value in cases:
            with self.subTest(path=path,value=value),self.assertRaises(ValueError):
                decode_scenario_request(self.mutate_request(path,value),self.req.binding)

    def test_sensor_source_validity_and_four_origin_contract(self):
        for path,value in [
            (('payload','estimate','status'),'INITIALIZING'),
            (('payload','estimate','ego','stamp','valid'),1),
            (('payload','estimate','ego','stamp','valid'),False),
            (('payload','estimate','ego','stamp','source'),'ground_truth'),
            (('payload','estimate','ego','stamp','source'),'mock'),
            (('payload','estimate','origins'),[]),
            (('payload','estimate','origins',0,'stamp','source'),'derived'),
            (('payload','estimate','origins',0,'stamp','frame'),18),
            (('payload','estimate','origins',0,'stamp','timestamp_s'),.9),
            (('payload','estimate','origins',1,'sensor_id'),'gnss'),
            (('payload','estimate','origins',3,'sensor_id'),'new-imu'),
        ]:
            with self.subTest(path=path,value=value),self.assertRaises(ValueError):
                decode_scenario_request(self.mutate_request(path,value),self.req.binding)

    def test_incomplete_or_inconsistent_lead_evidence_rejected(self):
        for path,value in [
            (('observation','exists'),False),(('observation','gap_m'),None),
            (('observation','relative_speed_mps'),None),(('observation','on_route'),False),
            (('evidence','coverage_valid'),False),(('evidence','invalid_reason'),'failure'),
            (('evidence','origins'),[]),(('evidence','origins',0,'stamp','frame'),19),
            (('evidence','origins',0,'stamp','source'),'ground_truth'),
            (('candidate_index',),-1),(('bbox',),[1,0,0,1]),(('bbox',),[1,2,3]),
            (('diagnostics',),{}),(('diagnostics','confidence'),True),
            (('diagnostics','supporting_point_count'),True),(('diagnostics','confidence'),.09),
            (('diagnostics','minimum_support'),9),(('diagnostics','support_rejected'),[{}]),
        ]:
            with self.subTest(path=path),self.assertRaises(ValueError):
                decode_scenario_request(self.mutate_request(('payload','selection')+path,value),self.req.binding)

    def test_reused_original_lead_stamp_is_not_refreshed(self):
        later=request(21)
        later=replace(later,selection=self.req.selection)
        decoded=decode_scenario_request(encode_scenario_request(later),later.binding)
        self.assertEqual(decoded.selection,self.req.selection)
        self.assertEqual(decoded.selection.diagnostics['measurement_age_s'],0.)
        self.assertNotEqual(decoded.selection.observation.stamp.frame,decoded.clock.frame)
        with self.assertRaises(ValueError):encode_scenario_request(replace(request(26),selection=self.req.selection))

    def test_reply_correlation_mismatch_rejected(self):
        for field,value in [('request_id','other'),('clock',SimulationClock(1.05,21)),
                            ('binding',replace(self.req.binding,ego_id=999))]:
            with self.subTest(field=field),self.assertRaises(ValueError):
                encode_scenario_reply(replace(self.reply,**{field:value}),self.req)
        with self.assertRaises(ValueError):decode_scenario_reply(json.dumps(self.reply_wire),request(21))

    def test_reply_command_range_stamp_and_validity_rejected(self):
        cases=[(('command','throttle'),1.1),(('command','brake'),.5),(('command','steer'),float('nan')),
            (('command','stamp','valid'),False),(('command','stamp','frame'),19),
            (('command','stamp','source'),'ground_truth'),(('valid',),False),(('valid',),1),
            (('detail','applied'),True),(('detail','actuation_enabled'),True),
            (('detail','command_is_proposal'),False),(('detail','target','speed_mps'),-1),
            (('detail','observation','gap_m'),3.),(('detail','observation_age_s'),True),
            (('detail','controller_input_origin'),'GROUND_TRUTH')]
        for path,value in cases:
            data=copy.deepcopy(self.reply_wire);p=data['payload']
            for key in path[:-1]:p=p[key]
            p[path[-1]]=value
            with self.subTest(path=path),self.assertRaises(ValueError):
                decode_scenario_reply(json.dumps(data),self.req)

    def test_aborted_core_reply_and_no_command_preserved(self):
        # Actual existing core failure path, induced locally without a vehicle.
        self.core.follow.step=lambda *args: (_ for _ in ()).throw(RuntimeError('synthetic failure'))
        req=request(21)
        command,detail=self.core.observe(req.estimate,req.selection,req.clock)
        aborted=scenario_reply_from_core(req,command,detail)
        self.assertFalse(aborted.valid)
        self.assertEqual(aborted.detail['reason'],'CORE_EXCEPTION:RuntimeError')
        self.assertEqual(decode_scenario_reply(encode_scenario_reply(aborted,req),req),aborted)
        no_command=replace(aborted,command=None)
        self.assertIsNone(decode_scenario_reply(encode_scenario_reply(no_command,req),req).command)
        with self.assertRaises(ValueError):encode_scenario_reply(replace(aborted,valid=True),req)

    def test_reply_envelope_missing_extra_and_stop_contradiction(self):
        for level in ('envelope','payload','detail'):
            for missing in (False,True):
                data=copy.deepcopy(self.reply_wire)
                p=data if level=='envelope' else data['payload'] if level=='payload' else data['payload']['detail']
                if missing:p.pop(next(iter(p)))
                else:p['extra']=1
                with self.subTest(level=level,missing=missing),self.assertRaises(ValueError):
                    decode_scenario_reply(json.dumps(data),self.req)
        for change in ('stop','no_target'):
            data=copy.deepcopy(self.reply_wire)
            target=data['payload']['detail']['target']
            if change=='stop':target.update(stop_required=True,speed_mps=0.)
            else:target['target']=None
            with self.subTest(change=change),self.assertRaises(ValueError):
                decode_scenario_reply(json.dumps(data),self.req)

    def test_python_objects_and_wrong_scalar_types_rejected_before_encoding(self):
        for item in [replace(self.req,clock=object()),replace(self.req,request_id=True),
                     replace(self.req,estimate=replace(self.req.estimate,origins=list(self.req.estimate.origins))),
                     replace(self.req,selection=replace(self.req.selection,diagnostics={'actor':object()}))]:
            with self.assertRaises(ValueError):encode_scenario_request(item)

    def test_codec_is_stateless_not_a_replay_or_deadline_guard(self):
        # Deliberate characterization: identity survives; deduplication is NEXT_STEP.
        a=decode_scenario_request(json.dumps(self.wire),self.req.binding)
        b=decode_scenario_request(json.dumps(self.wire),self.req.binding)
        self.assertEqual(a,b)
        self.assertEqual(decode_scenario_reply(json.dumps(self.reply_wire),a),self.reply)


if __name__=='__main__':unittest.main()

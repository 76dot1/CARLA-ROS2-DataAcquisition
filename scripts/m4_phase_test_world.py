"""Explicit external World/vehicle fixture ONLY. No CARLA import/client/physics.

Reuses the existing external API double, never its unittest test methods.
All receipts produced here are TEST_DOUBLE and cannot authorize a CARLA world.
"""
from pathlib import Path
from types import SimpleNamespace as NS
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests'))
from test_scenario_actuation import World as WorldDouble,API,APPROVED_SYNTHETIC
from autonomy.adapters.scenario_runtime import PacedWorld
from autonomy.adapters.scenario_actuation import ScenarioActuation
from autonomy.adapters.scenario_session import ScenarioSession
from autonomy.sensor_contract import SimulationClock,EgoEstimate
from autonomy.types import EgoState,Source,Stamp

class TestWorld(WorldDouble):
    evidence_source='TEST_DOUBLE_NOT_CARLA'
    def __init__(self,binding,samples):
        super().__init__();self.binding=binding;self.id=binding.world_id;self.samples=samples
        self.first=samples[0]['clock']['frame'];self.base=samples[0]['clock']['timestamp_s']
        self.frame=self.first-2;self.ego.id=binding.ego_id;self.lead.id=binding.ego_id+100
        self.ticks=0
    def stamp(self,frame):
        i=frame-self.first
        if 0<=i<len(self.samples):return self.samples[i]['clock']['timestamp_s']
        return self.base+i*.05 if i<0 else self.samples[-1]['clock']['timestamp_s']+(i-len(self.samples)+1)*.05
    def get_map(self):return NS(name='Town02')
    def get_actor(self,identity):return {self.ego.id:self.ego,self.lead.id:self.lead}.get(identity)
    def get_snapshot(self):return NS(frame=self.frame,timestamp=NS(elapsed_seconds=self.stamp(self.frame)),find=self.get_actor)
    def spawn_actor(self,*args,**kwargs):
        sensor=super().spawn_actor(*args,**kwargs);sensor.type_id='sensor.other.collision';return sensor
    def tick(self,*,seconds=None):self.ticks+=1;self.frame+=1;return self.frame

class Driver:
    def __init__(self,d,child,m,folder,*,input_schedule=None,diagnostic_profile=None):
        self.d,self.child,self.m=d,child,m;self.phase=child.phase;self.samples=m['samples']
        self.input_schedule=input_schedule
        self.diagnostic_profile=diagnostic_profile
        self.raw=TestWorld(child.io.binding,self.samples);self.stops=[];self.completed=[]
        if diagnostic_profile:self.raw.frame-=1
        (folder/'test-world').mkdir(exist_ok=False)
        class Pacer:
            def request(_,fn):return fn(),{'evidence_source':'TEST_DOUBLE_NOT_CARLA'}
        self.world=PacedWorld(self.raw,folder/'test-world',Pacer(),phase_contract=None if diagnostic_profile else self.phase)
        if diagnostic_profile:
            from autonomy.adapters.scenario_bridge import load_stationary_lead_layout
            self.world.bind_diagnostic_phase(self.phase,diagnostic_profile)
            route=load_stationary_lead_layout(d.ROOT)[1]
        else:route=d.load_stationary_lead_bridge(d.ROOT).follow.route
        self.boundary=ScenarioActuation(self.world,self.raw.ego,self.raw.lead,route,folder/'test-actuation',
            carla_api=API,session_id=child.io.binding.session_id,validate_session=lambda actor:None,
            exclusive_writer_check=lambda:True,criteria=APPROVED_SYNTHETIC,enabled=True,phase_contract=self.phase,
            phase_brake_profile=diagnostic_profile)
        def collect(clock):
            e=d.values(self.samples[max(0,min(len(self.samples)-1,clock.frame-self.raw.first))])[0]
            speed=0. if diagnostic_profile else 1.
            truth=EgoState(e.ego.position,speed,e.ego.yaw_rad,Stamp(Source.GROUND_TRUTH,clock.timestamp_s,clock.frame,True))
            return truth,dict(evidence_source='TEST_DOUBLE_NOT_CARLA',
                sample=dict(lane_margin_m=.8,cross_track_m=0.,progress_m=2.),
                gap=dict(longitudinal_gt_gap_m=10.,ego_gt_speed_mps=speed,lead_gt_speed_mps=0.),
                traffic=dict(other_vehicles=[],walkers=[],relevant_signal=False),collisions=[],prior_command_response=None)
        self.boundary._collect=collect;self.boundary.arm(child.io.binding.session_id)
        driver=self
        class Lease:
            start_clock=SimulationClock(driver.raw.stamp(driver.raw.frame),driver.raw.frame)
            def read(_,clock,*,phase_wait=None):
                if diagnostic_profile and clock.frame==driver.raw.first-1:
                    # Explicit bootstrap sensor double, never labelled a saved
                    # observation. Request cycles retain their original bytes.
                    import copy
                    sample=copy.deepcopy(driver.samples[0])
                    def shift(value):
                        if isinstance(value,dict):
                            for k,v in value.items():
                                if k=='frame' and type(v) is int:value[k]=v-1
                                elif k=='timestamp_s' and isinstance(v,(float,int)):value[k]=v-.05
                                else:shift(v)
                        elif isinstance(value,list):
                            for v in value:shift(v)
                    shift(sample);e,s,c=d.values(sample)
                    if c!=clock:raise RuntimeError('BOOTSTRAP_CLOCK')
                    return e,s,{'evidence_source':'SYNTHETIC_BOOTSTRAP_ONLY','live_inference':
                        dict(status='SUCCESS',frame=clock.frame,timestamp_s=clock.timestamp_s)}
                if clock.frame<driver.raw.first:return EgoEstimate('INITIALIZING',None),None,{}
                if phase_wait is None:raise RuntimeError('MISSING_PHASE_WAIT')
                phase_wait.check()
                if driver.input_schedule is not None:
                    driver.input_schedule.deliver(clock.frame-driver.raw.first,phase_wait)
                e,s,c=d.values(driver.samples[clock.frame-driver.raw.first])
                if c!=clock:raise RuntimeError('TEST_STORED_CLOCK_MISMATCH')
                return e,s,{'evidence_source':'SAVED_SENSOR_INPUT_TEST_DOUBLE_SUPPLIER'}
            def close(_):return {'errors':[],'evidence_source':'TEST_DOUBLE'}
        self.session=ScenarioSession(child.io.binding.session_id,self.world,lambda:self.world,d.ROOT,folder/'test-session',
            lambda *a:Lease(),expected_ego_id=self.raw.ego.id,live_boundary_factory=lambda *a:self.boundary,
            actuation_approved=True,follow_complete=lambda:self.stops.append(True),requested_speed_mps=d.SPEED,
            backend='offline_remote',offline_backend_factory=lambda *a:child.service,
            time_contract='sr_step_bound_v1',phase_contract=self.phase,phase_brake_profile=diagnostic_profile)
        self.loop=self.session.claim(self.raw.ego)
        self.loop.step();self.world.tick();self.loop.step();self.world.tick()
        if diagnostic_profile:self.loop.step();self.world.tick()
    def clock(self):return SimulationClock(self.raw.stamp(self.raw.frame),self.raw.frame)
    def cycle(self):
        self.loop.step()
        if self.phase.guard.fault.is_set():return False
        self.world.tick();self.boundary.confirm_previous(self.clock())
        if self.phase.stage!='COMPLETE':raise RuntimeError('TEST_CYCLE_NOT_COMPLETE')
        self.completed.append(dict(epoch=self.phase.epoch,frame=self.phase.frame,
            request_id=self.phase.request_id,deadline=self.phase.guard.deadline,
            ended_s=self.phase.guard.monotonic(),evidence_source='TEST_DOUBLE_WORLD_ACTUATION'))
        return True
    def recover(self):
        # No remote ACK/file rendezvous in this owner recovery path.
        if self.phase.confirmation() and (self.phase.confirmation()['status']=='WAIT_BRAKE'
                or self.loop.termination.request is None):self.loop.step()
        state=self.phase.confirmation()
        if state and state['status']=='BRAKE_APPLIED':self.world.tick();self.loop.step()
        return self.phase.confirmation()
    def result(self):
        return dict(evidence_source='TEST_DOUBLE_NOT_CARLA',completed=self.completed,
            normal_apply=self.boundary.normal_requests,normal_readback=self.boundary.normal_confirmations,
            diagnostic_apply=self.boundary.diagnostic_requests,diagnostic_readback=self.boundary.diagnostic_confirmations,
            positive_applied=sum(c.throttle>0 for c in self.raw.ego.commands),
            total_test_ticks=self.raw.ticks,phase_events=self.phase.events,brake=self.phase.confirmation(),
            stop_callbacks=len(self.stops))
    def close(self):
        result=self.loop.close();self.world.close();return result

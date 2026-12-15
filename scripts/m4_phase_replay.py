"""Resume50 test-only 163 input replay. No alternate core, guard or ROS stack."""
import hashlib,json,math,time
from threading import Event
from autonomy.adapters import scenario_phase_test_authority as auth

PROFILE=auth.REPLAY_PROFILE
SPEC=dict(target=None,controls=163,steps=163,consumes=163,complete=163,ack=489,reason='TEST_NORMAL_END')

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def inputs(d):
    plan=d.b_test.plan_for(d);samples,identity=d.load_samples(163,profile='a163')
    if [s['clock']['frame'] for s in samples]!=list(range(112727,112890)):raise ValueError('PHASE163_FRAMES')
    expected=d.direct_expected(samples)
    if len(plan['intervals'])!=162 or len(plan['rows'])!=163:raise ValueError('PHASE163_TIMING_COUNT')
    if any(s['clock']!=r['clock'] for s,r in zip(samples,plan['rows'])):raise ValueError('PHASE163_TIMING_FRAME')
    if [x['target']['behavior'] for x in samples]!=['CRUISE']*40+['FOLLOW']*123:raise ValueError('PHASE163_MODES')
    return samples,expected,plan,identity

def validate(d,m):
    auth.validate_profile(m)
    if m.get('case_id')!='PHASE163' or m.get('case_spec')!=SPEC:raise ValueError('PHASE163_CASE')
    samples,expected,plan,identity=inputs(d)
    if (m.get('samples')!=samples or m.get('expected')!=expected or m.get('timing_plan')!=plan or
            m.get('input_sha256')!=digest(dict(samples=samples,expected=expected,plan=plan))):
        raise ValueError('PHASE163_INPUT_HASH_OR_CONTENT')
    if any(m['binding'].get(k)!=v for k,v in identity.items()):raise ValueError('PHASE163_BINDING')

class Replay:
    """Same real peer owner clock. Waiting stays inside acknowledged PREPARE."""
    def __init__(self,plan,phase,io,*,pause=None):
        self.phase,self.io=phase,io;self.clock=phase.guard.monotonic
        self.pause=pause or Event().wait
        self.gaps=[r['interval_s'] for r in plan['intervals']];self.offsets=[0.]
        if len(self.gaps)!=162 or any(not math.isfinite(g) or g<=0 for g in self.gaps):raise ValueError('PHASE163_GAPS')
        for g in self.gaps:self.offsets.append(self.offsets[-1]+g)
        self.rows=[];self.t0=None;self.fidelity_fail=False
    def deliver(self,index,wait):
        if index!=len(self.rows) or not 0<=index<163:raise RuntimeError('PHASE163_ORDER')
        if self.phase.stage!='PREPARE' or self.phase.epoch!=index+1:raise RuntimeError('PHASE163_PREPARE_REQUIRED')
        wait.check();now=self.clock()
        if self.t0 is None:self.t0=now
        target=self.t0+self.offsets[index]
        gap=self.gaps[index-1] if index else None
        due=target if index==0 else max(target,self.rows[-1]['actual_s']+gap)
        while now<due:
            wait.check();self.pause(min(.002,due-now));now=self.clock()
        wait.check();now=self.clock()
        actual_gap=None if index==0 else now-self.rows[-1]['actual_s']
        error=None if index==0 else actual_gap-gap
        # Same 1ns subtraction representation tolerance as existing B; the
        # actual dispatch comparison above remains strictly now >= due.
        failed=error is not None and not -1e-9<=error<=.010
        self.fidelity_fail=self.fidelity_fail or failed
        row=dict(index=index,frame=112727+index,original_offset_s=self.offsets[index],original_interval_s=gap,
            target_s=target,no_catchup_due_s=due,actual_s=now,actual_interval_s=actual_gap,
            interval_error_s=error,drift_s=now-target,fidelity_failed=failed,
            prepare_deadline_s=self.phase.guard.deadline,source='SAVED_INPUT_PROVIDER_TEST_DOUBLE')
        self.rows.append(row);self.io.record('saved_input_provided',**row)
        if failed:self.io.record('ORIGINAL_INTERVAL_FIDELITY_FAIL',index=index,error_s=error)
        # No deadline/anchor alteration; timing failure never permits unsafe work.
        return row
    def result(self):
        return dict(rows=self.rows,complete=len(self.rows)==163,fidelity_failed=self.fidelity_fail,
            event='saved_input_provided_after_park_ack',t0=self.t0,offsets=self.offsets)

def verify_reply(m,index,payload,state=None):
    if not 0<=index<163:raise RuntimeError('PHASE163_REPLY_ORDER')
    sample=m['samples'][index];expected=m['expected'][index]
    if payload['command']!=sample['command'] or payload['detail']['target']!=sample['target']:
        raise RuntimeError('PHASE163_COMMAND_TARGET_MISMATCH')
    if state is not None and state!=expected['state']:raise RuntimeError('PHASE163_CONTROLLER_STATE_MISMATCH')

def instrument(child,m,d):
    """Test observer only; comparison inside unchanged deadline, never renews it."""
    io=child.io;service=child.service
    old_record=io.record;io.phase_replay_qmax={k:0 for k in ('control_tx','control_rx','phase_tx','phase_rx')}
    def record(event,**fields):
        occupancy=dict(control_tx=io.tx.qsize(),control_rx=io.rx.qsize(),phase_tx=io.phase.tx.qsize(),phase_rx=io.phase.rx.qsize())
        for k,v in occupancy.items():io.phase_replay_qmax[k]=max(io.phase_replay_qmax[k],v)
        old_record(event,observed_queue_occupancy=occupancy,**fields)
    io.record=record
    if io.role=='core':
        send=io.send;count=[0]
        def checked(wire):
            v=json.loads(wire)
            if v.get('kind')=='reply':
                verify_reply(m,count[0],v['payload'],d.controller_state(service.endpoint.core));count[0]+=1
                io.record('reference_checked_before_reply',index=count[0]-1)
            return send(wire)
        io.send=checked
    else:
        observe=service.observe;count=[0]
        def checked(*args,**kw):
            io.record('control_request_generation_start',index=count[0])
            command,detail=observe(*args,**kw)
            verify_reply(m,count[0],dict(command=d.codec._scenario_plain(command),detail=d.codec._scenario_plain(detail)))
            count[0]+=1;return command,detail
        service.observe=checked
        exchange=child.phase.link.exchange
        def traced(wire,wait):
            io.record('phase_record_generated_before_transport',wire=wire)
            return exchange(wire,wait)
        child.phase.link.exchange=traced
        # Explicit observer timestamps around existing external API boundaries.
    return None

def instrument_driver(driver,io):
    for obj,name in ((driver.boundary,'_apply'),(driver.world,'tick'),(driver.boundary,'confirm_previous')):
        original=getattr(obj,name)
        def traced(*args,_fn=original,_name=name,**kw):
            start=io.guard.monotonic();io.record('test_boundary_start',boundary=_name,frame=driver.raw.frame)
            try:return _fn(*args,**kw)
            finally:io.record('test_boundary_return',boundary=_name,frame=driver.raw.frame,duration_s=io.guard.monotonic()-start,
                evidence_source='TEST_DOUBLE_EXTERNAL_API_NO_PHYSICS')
        setattr(obj,name,traced)

def timing_result(rows):
    intervals=[r for r in rows if r['interval_error_s'] is not None]
    failures=[r['index'] for r in intervals if not -1e-9<=r['interval_error_s']<=.010]
    return dict(status='PASS' if len(rows)==163 and not failures else 'NOT_PASSED',
        recorded_events=len(rows),recorded_intervals=len(intervals),failed_indices=failures,
        first_failure=failures[0] if failures else None,rows=rows)

"""Versioned phase transport on the existing ROS IO executor (actual gated).

ACK proves only the remote state transition. SR-local World/apply/readback
proofs never become remote facts. No clocks/deadlines cross this wire.
"""
from dataclasses import asdict
import json
from queue import Queue, Empty, Full
from threading import Lock

from .scenario_phase import CONTRACT, PhaseRecord, phase_wire, read_phase

WIRE_VERSION = 'scenario_phase_transport_v1'
LIMIT = 8192


def identity(record):
    stage=record.stage.removeprefix('ACK_')
    return f'{record.epoch}:{stage}:{record.frame}:{record.request_id}'


def encode(record, *, accepted=None, reason=''):
    # Preserve the existing PhaseRecord codec; transport adds explicit outcome.
    payload=json.loads(phase_wire(record))
    ack=record.stage.startswith('ACK_')
    if ((ack and (type(accepted) is not bool or type(reason) is not str or not reason or len(reason)>256)) or
            (not ack and (accepted is not None or reason!='')) or
            (ack and record.sender!='core') or (not ack and record.sender!='sr_owner') or
            (record.stage.removeprefix('ACK_')=='PARK') != (record.request_id=='')):
        raise ValueError('PHASE_TRANSPORT_OUTCOME')
    value=dict(wire_version=WIRE_VERSION,time_policy=CONTRACT,kind='ACK' if ack else 'REQUEST',
        phase_id=identity(record),ack_for=identity(record) if ack else '',
        accepted=accepted,reason=reason,record=payload)
    wire=json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
    if len(wire)>LIMIT:raise ValueError('PHASE_TRANSPORT_SIZE')
    return wire


def decode(wire,binding):
    def unique(items):
        out={}
        for key,value in items:
            if key in out:raise ValueError('PHASE_TRANSPORT_DUPLICATE_KEY')
            out[key]=value
        return out
    if type(wire) is not str or len(wire)>LIMIT:raise ValueError('PHASE_TRANSPORT_SIZE')
    value=json.loads(wire,object_pairs_hook=unique,
        parse_constant=lambda value:(_ for _ in ()).throw(ValueError('NONFINITE_PHASE_VALUE')))
    fields={'wire_version','time_policy','kind','phase_id','ack_for','accepted','reason','record'}
    if type(value) is not dict or set(value)!=fields:raise ValueError('PHASE_TRANSPORT_FIELDS')
    record=read_phase(json.dumps(value['record'],allow_nan=False),binding)
    expected=json.loads(encode(record,accepted=value['accepted'],reason=value['reason']))
    # Strict structural and type equality (JSON true must never equal integer 1).
    if json.dumps(value,sort_keys=True,separators=(',',':'))!=json.dumps(expected,sort_keys=True,separators=(',',':')):
        raise ValueError('PHASE_TRANSPORT_IDENTITY')
    return value,record


class PhaseChannels:
    """Two extra topics, each application queue capacity 1, same executor.

    Callback is decode/validate/enqueue only. Remote transition occurs on the
    existing core service thread. No callback waits or additional guard thread.
    """
    def __init__(self,io,api,qos):
        self.io=io;self.guard=io.guard;self.binding=io.binding
        self.tx=Queue(maxsize=1);self.rx=Queue(maxsize=1)
        self.closed=False;self.events=[];self.completed=None
        self.expected=None;self.lock=Lock();self.remote_busy=Lock()
        self.pub_topic='phase_request' if io.role=='peer' else 'phase_ack'
        self.sub_topic='phase_ack' if io.role=='peer' else 'phase_request'
        self.publisher=io.node.create_publisher(api.String,self.pub_topic,qos)
        self.subscription=io.node.create_subscription(api.String,self.sub_topic,self.receive,qos)

    def event(self,name,**fields):
        self.events.append(dict(event=name,local_s=self.guard.monotonic(),**fields))

    def ready(self):
        return self.publisher.get_subscription_count()==1 and self.io.node.count_publishers(self.sub_topic)==1

    def receive(self,msg):
        if self.closed or self.io.closed:return  # late callback never transitions
        try:
            self.guard.check()
            value,record=decode(msg.data,self.binding)
            if value['kind']!=('ACK' if self.io.role=='peer' else 'REQUEST'):
                raise ValueError('PHASE_CHANNEL_KIND')
            # Recheck after decode. Close/abort and queue admission are ordered
            # by the existing guard lock; no publish/core work under this lock.
            with self.guard.lock:
                now=self.guard._check()
                if self.closed or self.io.closed:return
                if self.io.role=='peer':
                    with self.lock:
                        if self.expected!=value['ack_for']:raise ValueError('PHASE_UNSOLICITED_ACK')
                self.rx.put_nowait((value,record,now))
            self.event('receive',phase_id=value['phase_id'])
        except Full:self.guard.abort('PHASE_RX_OVERFLOW')
        except Exception as exc:self.guard.abort(str(exc))

    def send(self,wire,*,rejection=False):
        value,_=decode(wire,self.binding)
        if rejection:
            if self.io.role!='core' or value['kind']!='ACK' or value['accepted'] is not False:
                raise ValueError('PHASE_REJECTION_ONLY')
        try:
            with self.guard.lock:
                if not rejection:self.guard._check()
                if self.closed or self.io.closed:raise RuntimeError('PHASE_IO_CLOSED')
                self.tx.put_nowait((wire,rejection))
        except Full:
            self.guard.abort('PHASE_TX_OVERFLOW');raise RuntimeError('PHASE_TX_OVERFLOW')
        self.event('enqueue',phase_id=value['phase_id'],rejection=rejection)

    def publish_once(self):
        if self.closed:return
        try:wire,rejection=self.tx.get_nowait()
        except Empty:return
        if not rejection:self.guard.check()
        self.event('publish_start')
        self.publisher.publish(self.io.String(data=wire))  # no lock held
        self.event('publish_return')
        if not rejection:
            self.guard.check()
            value,record=decode(wire,self.binding)
            if self.io.role=='core' and record.stage=='ACK_END':
                if self.closed or self.io.closed or not self.io.tx.empty():
                    raise RuntimeError('END_ACK_IO_NOT_COMPLETE')
                self.guard.phase_owner.end_ack_published(record)
                self.event('core_end_complete',phase_id=value['phase_id'],
                           session_deadline_s=self.guard.session_deadline)

    def handle_remote(self):
        if self.io.role!='core':raise RuntimeError('PHASE_CORE_ONLY')
        if not self.remote_busy.acquire(False):
            self.guard.abort('PHASE_HANDLER_REENTRANT');raise RuntimeError('PHASE_HANDLER_REENTRANT')
        record=None
        try:
            self.guard.check()
            if self.closed:raise RuntimeError('PHASE_IO_CLOSED')
            # The IO thread may have delivered END ACK before publish returns.
            # Leave a racing PARK queued until local ACK responsibility ends.
            with self.guard.lock:
                self.guard._check()
                if self.guard.phase_owner.stage=='END_ACK_PENDING':return False
            try:value,record,received=self.rx.get_nowait()
            except Empty:return False
            self.event('handler_start',phase_id=value['phase_id'],received_s=received)
            if record.stage=='END' and self.completed!=(record.epoch,record.frame,record.request_id):
                raise RuntimeError('PHASE_END_BEFORE_CORE_COMPLETION')
            reply=read_phase(self.guard.phase_owner.receive(phase_wire(record)),self.binding)
            wire=encode(reply,accepted=True,reason='REMOTE_TRANSITION_ACCEPTED')
            self.guard.check()  # encoding/handler time is inside the local lease
            self.send(wire)
            self.event('handler_return',phase_id=value['phase_id'])
            return True
        except Exception as exc:
            self.guard.abort(str(exc))
            if record is not None:
                rejected=PhaseRecord(CONTRACT,asdict(self.binding),record.epoch,record.frame,
                    record.request_id,'ACK_'+record.stage,'core')
                self.send(encode(rejected,accepted=False,reason=str(exc)[:256]),rejection=True)
            raise
        finally:self.remote_busy.release()

    def core_completed(self):
        p=self.guard.phase_owner
        self.completed=(p.epoch,p.frame,p.request_id)

    def close(self):
        with self.guard.lock:
            self.closed=True
            # Linearize standalone channel close with END publication commit.
            # IO.close already latched; _trip preserves that original reason.
            self.guard._trip('PHASE_IO_CLOSED',self.guard.monotonic())
        with self.lock:self.expected=None
        pending=dict(tx=self.tx.qsize(),rx=self.rx.qsize())
        for q in (self.tx,self.rx):
            while True:
                try:q.get_nowait()
                except Empty:break
        self.event('close',discarded=pending)
        return pending


class DdsPhaseLink:
    """SR owner wait, never called from a ROS callback; one outstanding ACK.

    Fixed PhaseWait deadline includes encoding/publish/queue/handler/ACK. This
    transport never alters a deadline or waits for a remote Abort ACK.
    """
    def __init__(self,io):
        if io.role!='peer' or io.phase is None:raise ValueError('PHASE_PEER_IO_REQUIRED')
        self.io=io;self.offline_only=io.offline_only;self.busy=Lock();self.records=[]

    def exchange(self,wire,wait):
        if not self.busy.acquire(False):
            self.io.guard.abort('PHASE_REQUEST_IN_PROGRESS');raise RuntimeError('PHASE_REQUEST_IN_PROGRESS')
        channel=self.io.phase
        try:
            wait.check()
            record=read_phase(wire,self.io.binding)
            outgoing=encode(record)
            with channel.lock:
                if channel.closed or channel.expected is not None or not channel.rx.empty():
                    raise RuntimeError('PHASE_PENDING_OR_CLOSED')
                channel.expected=identity(record)
            wait.check();channel.send(outgoing)
            while True:
                wait.check()  # deadline/abort checked even if an ACK is already queued
                try:value,reply,received=channel.rx.get_nowait()
                except Empty:
                    self.io.wait(min(.005,wait.remaining()));continue
                wait.check()
                if (value['ack_for']!=identity(record) or reply.stage!='ACK_'+record.stage or
                        (reply.epoch,reply.frame,reply.request_id)!=(record.epoch,record.frame,record.request_id)):
                    raise RuntimeError('PHASE_ACK_CORRELATION')
                if not value['accepted']:raise RuntimeError('PHASE_REJECTED:'+value['reason'])
                response=phase_wire(reply)
                wait.check()
                self.records.append((wire,response))
                channel.event('consume_ack',phase_id=value['phase_id'],received_s=received)
                return response  # PhaseContract.accept_ack does final guarded commit
        except Exception as exc:
            self.io.guard.abort(str(exc));raise
        finally:
            with channel.lock:channel.expected=None
            self.busy.release()

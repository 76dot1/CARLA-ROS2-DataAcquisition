"""Owned live3 ROS Context and one core process. Imports/launch only on calls."""
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
import json,os,subprocess,sys,time,uuid
from .scenario_live3_authority import (LIFETIME,Lease,read,write_new,require,claim_core,sha,verify_sources)
from .scenario_worker import WorkerHandle
from .scenario_phase import PhaseGuard
from .scenario_ros2_node import _assemble_phase_services


def environment(root,role):
    expected='/usr/bin/python3' if role=='core' else '/home/WSL_USER/.venvs/m4-scenario-runner-0916/bin/python'
    if (sys.platform!='linux' or os.environ.get('WSL_DISTRO_NAME')!='Ubuntu-22.04' or
            sys.executable!=expected or Path.cwd()!=Path(root).resolve() or os.environ.get('ROS_DISTRO')!='humble'):
        raise RuntimeError('LIVE3_PYTHON_CWD_OR_HUMBLE_ENVIRONMENT')
    import rclpy
    from std_msgs.msg import String
    from rosgraph_msgs.msg import Clock
    from rclpy.utilities import get_rmw_implementation_identifier
    if get_rmw_implementation_identifier()!='rmw_fastrtps_cpp':raise RuntimeError('LIVE3_FAST_DDS_REQUIRED')
    return dict(python=sys.executable,cwd=str(Path.cwd()),rclpy=rclpy.__file__,rmw='rmw_fastrtps_cpp',
        clock_import=Clock.__name__,string_import=String.__name__)


class ContextOwner:
    def __init__(self,root,role):
        self.environment=environment(root,role)
        import rclpy
        from rclpy.context import Context
        self.context=Context();self.rclpy=rclpy;self.closed=False;self.result=None
        try:rclpy.init(args=[],context=self.context)
        except BaseException:
            if self.context.ok():self.context.shutdown()
            raise

    def close(self,io_closed):
        if self.closed:return self.result
        self.closed=True
        if not io_closed:
            self.result=dict(status='NOT_CLOSED',reason='IO_STILL_OWNED_CONTEXT_NOT_DESTROYED');return self.result
        try:
            if self.context.ok():self.context.shutdown()
            self.result=dict(status='PASS')
        except Exception as exc:self.result=dict(status='FAIL',error=str(exc))
        return self.result


def probe(binding,nonce,kind):
    # Existing handshake schema; no third readiness participant.
    return json.dumps(dict(schema='scenario.smoke.readiness.v1',binding=asdict(binding),nonce=nonce,kind=kind),
        sort_keys=True,separators=(',',':'))

def handshake(child,nonce,role,check=lambda:None):
    from m4_dds_startup import handshake as exchange,graph
    exchange(child.io,nonce,role,probe,check,limit_s=LIFETIME['startup_s'],ready_check=lambda:graph(child.io))

def assemble_live_child(root,authority,*,worker=None,context=None,_test_api=None):
    require(authority);authority.sources()
    binding,role=authority.binding,authority.role
    if role=='peer' and (worker is None or worker.session_id!=binding.session_id):raise ValueError('LIVE3_WORKER_BINDING')
    guard=PhaseGuard(authority.lease.clock,live_authority=authority)
    guard.bind_session_deadline(authority.lease.normal_until)
    return _assemble_phase_services(root,binding,role,guard,requested_speed_mps=10/3.6,
        worker=worker,context=context,_test_api=_test_api)


class CoreProcessFactory:
    """A returned handle remains owned even if child initialization fails."""
    def __init__(self,owner,folder,*,popen=subprocess.Popen,clock=time.monotonic,wait=time.sleep):
        self.owner,self.folder,self.popen,self.clock,self.wait=owner,Path(folder),popen,clock,wait
        self.used=False;self.process=None;self.logs=[];self.result=None

    def __call__(self,binding,session,worker,token,**unused):
        if self.used:raise RuntimeError('LIVE3_CORE_CREATE_ONCE')
        self.used=True;authority=self.owner.authority;require(authority,binding,'peer');authority.sources()
        self.folder.mkdir(exist_ok=False)
        manifest=dict(binding=asdict(binding),approval=self.owner.approval,approval_sha256=self.owner.approval_sha,
            parent_pid=os.getpid(),parent_start_ticks=Path('/proc/self/stat').read_text().split()[21],
            nonce=uuid.uuid4().hex,worker_id=worker)
        write_new(self.folder/'manifest.json',manifest)
        entry=(self.owner.root/'scripts/run_m4_live3_core.py').resolve()
        if not entry.is_file() or not Path('/usr/bin/python3').is_file():raise RuntimeError('LIVE3_CORE_ENTRY_MISSING')
        argv=['/usr/bin/python3','-u','-B',str(entry),'--root',str(self.owner.root),'--folder',str(self.folder)]
        write_new(self.folder/'invocation.json',dict(argv=argv,cwd=str(self.owner.root),parent_pid=os.getpid(),binding=asdict(binding)))
        try:
            self.logs.append((self.folder/'stdout.txt').open('x'))
            self.logs.append((self.folder/'stderr.txt').open('x'))
            self.process=self.popen(argv,cwd=str(self.owner.root),stdin=subprocess.PIPE,
                stdout=self.logs[0],stderr=self.logs[1],shell=False)
        except BaseException:
            for log in self.logs:log.close()
            raise
        def observed(code):
            if self.result is None:
                for log in self.logs:log.close()
                self.result=dict(pid=self.process.pid,exit_code=code,alive=self.process.poll() is None,forced=False)
                write_new(self.folder/'parent-exit-observation.json',self.result)
            return code
        def poll():
            code=self.process.poll()
            return observed(code) if code is not None else None
        def ready():
            end=min(self.clock()+LIFETIME['startup_s'],self.owner.lease.normal_until)
            while self.clock()<=end:
                if poll() is not None:return False
                request=self.folder/'lease-request.json';response=self.folder/'lease-response.json'
                if request.is_file() and not response.exists():
                    value=read(request)
                    if value!=dict(nonce=manifest['nonce'],run_id=binding.run_id,approval_sha256=self.owner.approval_sha):
                        raise ValueError('LIVE3_CHILD_LEASE_REQUEST_BINDING')
                    write_new(response,self.owner.lease.offer(manifest['nonce'],binding.run_id,self.owner.approval_sha))
                if (self.folder/'initialized.json').is_file():
                    v=read(self.folder/'initialized.json')
                    return v.get('pid')==self.process.pid and v.get('binding')==asdict(binding)
                self.wait(.005)
            return False
        def stop():
            if poll() is None:
                self.process.stdin.write(b'STOP\n');self.process.stdin.flush();self.process.stdin.close()
        def wait_closed(seconds):
            limit=max(0.,min(seconds,self.owner.lease.cleanup_until-self.clock()))
            try:code=self.process.wait(timeout=limit)
            except subprocess.TimeoutExpired:code=None
            return observed(code)
        return WorkerHandle(session,worker,token,ready,poll,stop,wait_closed)


def process_verified_once(child,checkpoint):
    checkpoint.check()
    if not child.io.rx.empty():child.io.record('process_once_enter')
    return child.service.process_once()


def run_core(root,folder,*,clock=time.monotonic,wait=time.sleep):
    """One owned core. stdin LF STOP is local lifecycle, never a ROS callback wait."""
    from threading import Event,Thread
    root,folder=Path(root).resolve(),Path(folder).resolve();m=read(folder/'manifest.json')
    if not folder.is_relative_to(root/'results/m4'/m['binding']['run_id']):raise ValueError('LIVE3_CORE_FOLDER')
    if Path('/proc/'+str(m['parent_pid'])+'/stat').read_text().split()[21]!=m['parent_start_ticks']:
        raise ValueError('LIVE3_CORE_PARENT_REUSED')
    anchor=clock();write_new(folder/'lease-request.json',dict(nonce=m['nonce'],run_id=m['binding']['run_id'],approval_sha256=m['approval_sha256']))
    while not (folder/'lease-response.json').exists():
        if clock()>anchor+LIFETIME['startup_s']:raise RuntimeError('LIVE3_CORE_LEASE_TIMEOUT')
        wait(.005)
    lease=Lease.accept(anchor,read(folder/'lease-response.json'),m['nonce'],m['binding']['run_id'],m['approval_sha256'],clock)
    authority=claim_core(root,m,lease,folder,m['parent_pid']);context=child=None;assembly_cleanup=None
    checkpoint=None
    stop=Event();result=dict(status='FAIL',errors=[],actual='LIVE_CORE',pid=os.getpid(),binding=m['binding'])
    def read_stop():
        if sys.stdin.buffer.readline()==b'STOP\n':stop.set()
        else:stop.set();result['errors'].append('STOP_LF_NOT_CONFIRMED')
    listener=Thread(target=read_stop,name='live3-core-stop',daemon=True)
    try:
        context=ContextOwner(root,'core');child=assemble_live_child(root,authority,context=context.context)
        from .scenario_live3_authority import SessionSourceCheckpoint
        checkpoint=SessionSourceCheckpoint(authority,clock=clock)
        child.io.trace=True;child.service.start();listener.start()
        write_new(folder/'initialized.json',dict(pid=os.getpid(),binding=m['binding'],environment=context.environment))
        def startup_check():
            authority.check()
            if stop.is_set():raise RuntimeError('LIVE3_STOP_DURING_STARTUP')
        handshake(child,m['nonce'],'core',startup_check)
        write_new(folder/'ready.json',dict(pid=os.getpid(),binding=m['binding'],evidence='DDS_HELLO_READY'))
        while not stop.is_set():
            process_verified_once(child,checkpoint);wait(.001)
        child.guard.check();authority.check();result['status']='PASS'
    except BaseException as exc:
        result['errors'].append(type(exc).__name__+':'+str(exc))
        assembly_cleanup=getattr(exc,'phase_assembly_cleanup',None)
    finally:
        cleanup=child.close() if child else None
        result['cleanup']=cleanup
        if cleanup and (cleanup.get('guard',{}).get('status')!='CLOSED' or
                cleanup.get('io',{}).get('status')!='PASS' or cleanup.get('core',{}).get('state')=='NOT_CLOSED'):
            result['errors'].append('CORE_RESOURCES_NOT_CLOSED')
        if cleanup and cleanup.get('errors'):result['errors'].extend(cleanup['errors'])
        if context:
            io_closed=((assembly_cleanup is None or assembly_cleanup.get('io',{}).get('status')=='PASS') if child is None
                       else (cleanup or {}).get('io',{}).get('status')=='PASS')
            result['context']=context.close(io_closed)
            if result['context']['status']!='PASS':result['errors'].append('CONTEXT_NOT_CLOSED')
        if child:
            result.update(step_counts=child.service.endpoint.step_counts,events=child.io.events)
        if checkpoint:
            try:checkpoint.audit()
            except Exception as exc:result['errors'].append('SOURCE_FINAL_AUDIT:'+str(exc))
            result['source_checkpoints']=checkpoint.events
        result['stop_lf']=stop.is_set();result['status']='PASS' if result['status']=='PASS' and not result['errors'] else 'FAIL'
        authority.closed=True;write_new(folder/'result.json',result)
    return 0 if result['status']=='PASS' else 1

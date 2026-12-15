"""Bounded, real two-process DDS proof; synthetic sensor inputs, no CARLA.

Run inside the approved ROS-sourced WSL shell. Main owns only its two children.
Every case uses a new session and fresh Baseline state. Output path must be new.
"""
import argparse
from dataclasses import replace
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from autonomy.behavior import decide
from autonomy.controller import Controller
from autonomy.localization import SensorEgoProvider, TimingPolicy
from autonomy.ros2_contract import encode, decode
from autonomy.sensor_contract import GnssMeasurement, ImuMeasurement, SimulationClock
from autonomy.sensor_coordinates import MapGeoReference, PlanarMount, PROFILE
from autonomy.types import (ControlCommand, LeadVehicleObservation, MotionTarget, Point,
    RouteProgress, Signal, Source, Stamp, TrafficSignalObservation, WorldState)


def record(handle, **value):
    handle.write(json.dumps(dict(pid=os.getpid(), **value), allow_nan=False)+'\n')
    handle.flush()


def sample(provider, frame):
    t = 2. + frame*.05
    d = (frame*.2)/(6378137.*.9996)
    stamp = Stamp(Source.SENSOR, t, frame, True)
    gnss = GnssMeasurement('synthetic_gnss', 0., math.degrees(math.atan(math.sinh(d))), 0., stamp)
    imu = ImuMeasurement('synthetic_imu', math.pi/2, (0.,0.,9.81), (0.,0.,0.), stamp)
    clock = SimulationClock(t, frame)
    estimate = provider.update(gnss, imu, clock)
    if estimate.ego is None:
        return None, clock
    mock = Stamp(Source.MOCK,t,frame,True)
    world = WorldState(estimate.ego,LeadVehicleObservation(False,False,None,None,mock),
        TrafficSignalObservation(False,Signal.UNKNOWN,None,mock),
        RouteProgress(Point(60.,0.,0.),.1,False,mock),mock)
    return world, clock


def core_worker(folder, session):
    import rclpy
    from rclpy.utilities import get_rmw_implementation_identifier
    from autonomy.adapters.ros2_node import create_node
    rclpy.init()
    with (folder/'core.jsonl').open('x') as log:
        record(log,event='start',rmw=get_rmw_implementation_identifier(),monotonic_s=time.monotonic())
        node = create_node(session,synthetic=True,event_sink=lambda v:record(log,**v))
        try:
            deadline=time.monotonic()+20
            while time.monotonic()<deadline and not (folder/'stop-core').exists():
                rclpy.spin_once(node,timeout_sec=.02)
            record(log,event='finish',reason='owned_stop' if (folder/'stop-core').exists() else 'deadline',monotonic_s=time.monotonic())
        finally:
            node.emit(node.bridge.fail('NODE_SHUTDOWN'))
            node.destroy_node()
            rclpy.shutdown()


def peer_worker(folder, session, case):
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
    from rclpy.utilities import get_rmw_implementation_identifier
    from std_msgs.msg import String
    rclpy.init()
    node=Node('synthetic_sensor_peer',namespace='m4_synthetic')
    qos=QoSProfile(history=HistoryPolicy.KEEP_LAST,depth=1,
        reliability=ReliabilityPolicy.RELIABLE,durability=DurabilityPolicy.VOLATILE)
    pubs={name:node.create_publisher(String,name,qos) for name in ('world_state','simulation_clock')}
    received=[]
    with (folder/'peer.jsonl').open('x') as log:
        record(log,event='start',rmw=get_rmw_implementation_identifier(),monotonic_s=time.monotonic())
        def receive(name,msg):
            received.append((name,msg.data))
            record(log,event='receive',topic=name,wire=msg.data,monotonic_s=time.monotonic())
        subs=[node.create_subscription(String,name,lambda msg,k=name:receive(k,msg),qos)
              for name in ('control_command','motion_target','status')]
        def spin_until(predicate,timeout=2.):
            deadline=time.monotonic()+timeout
            while not predicate():
                if time.monotonic()>deadline:raise RuntimeError('DDS wait timed out')
                rclpy.spin_once(node,timeout_sec=.005)
        def commands():
            return [decode(text,ControlCommand,session,synthetic=True) for name,text in received if name=='control_command']
        def send(world,clock,clock_enabled=True):
            for topic,value in [('world_state',world)]+([('simulation_clock',clock)] if clock_enabled else []):
                wire=encode(value,session,synthetic=True)
                record(log,event='publish',topic=topic,wire=wire,monotonic_s=time.monotonic())
                pubs[topic].publish(String(data=wire))
        try:
            spin_until(lambda:all(p.get_subscription_count()==1 for p in pubs.values())
                       and node.count_publishers('control_command')==1
                       and node.count_publishers('motion_target')==1,timeout=8.)
            provider=SensorEgoProvider(MapGeoReference(0.,0.,'synthetic',PROFILE),PlanarMount(),TimingPolicy(.1,.1))
            sample(provider,1)
            direct=Controller(); previous=None
            count=24 if case=='normal' else 2
            for frame in range(2,2+count):
                cycle_start=time.monotonic()
                w,c=sample(provider,frame); target=decide(w)
                dt=.05 if previous is None else c.timestamp_s-previous
                expected=direct.step(w.ego,target,dt);previous=c.timestamp_s
                send(w,c)
                def matched():
                    return any(cmd.stamp.frame==frame and cmd.stamp.valid for cmd in commands()) and any(
                        name=='motion_target' and decode(text,MotionTarget,session,synthetic=True)==target for name,text in received)
                spin_until(matched)
                actual=[cmd for cmd in commands() if cmd.stamp.frame==frame and cmd.stamp.valid]
                assert actual==[expected],(actual,expected)
                record(log,event='normal_match',frame=frame,expected=encode(expected,session,synthetic=True),monotonic_s=time.monotonic())
                while time.monotonic()-cycle_start<.05:rclpy.spin_once(node,timeout_sec=.002)
            if case not in ('normal','publisher_exit'):
                frame+=1;w,c=sample(provider,frame)
                if case=='invalid':w=replace(w,ego=replace(w.ego,stamp=replace(w.ego.stamp,valid=False)))
                if case=='stale':w=replace(w,signal=replace(w.signal,stamp=Stamp(Source.MOCK,c.timestamp_s-1.,0,True)))
                start=len(received);send(w,c,clock_enabled=case!='missing')
                spin_until(lambda:any(name=='control_command' and not decode(text,ControlCommand,session,synthetic=True).stamp.valid for name,text in received[start:]))
                w,c=sample(provider,frame+1)
                start=len(received);send(w,c)
                spin_until(lambda:any(name=='control_command' for name,text in received[start:]))
                for name,text in received[start:]:
                    if name=='control_command':
                        cmd=decode(text,ControlCommand,session,synthetic=True)
                        assert not cmd.stamp.valid and cmd.throttle==0 and cmd.brake==1
                record(log,event='no_auto_resume',monotonic_s=time.monotonic())
            record(log,event='peer_completed',normal_matches=count,case=case,monotonic_s=time.monotonic())
        finally:
            node.destroy_node();rclpy.shutdown()
            record(log,event='publisher_shutdown',monotonic_s=time.monotonic())


def assess(folder,case):
    core=[json.loads(l) for l in (folder/'core.jsonl').read_text().splitlines()]
    peer=[json.loads(l) for l in (folder/'peer.jsonl').read_text().splitlines()]
    start_core=core[0];start_peer=peer[0]
    assert start_core['pid']!=start_peer['pid']
    assert start_core['rmw']==start_peer['rmw']=='rmw_fastrtps_cpp'
    sent=[r for r in peer if r['event']=='publish']
    seen=[r for r in core if r['event']=='receive']
    assert [(r['topic'],r['wire']) for r in sent if r['topic']=='world_state']==[
        ('world_state',r['wire']) for r in seen if r['kind']=='world']
    outputs=[r for r in core if r['event']=='output']
    matches=[r for r in peer if r['event']=='normal_match']
    assert len(matches)==(24 if case=='normal' else 2)
    errors={'invalid':'INVALID_SOURCE_OR_STAMP','stale':'STALE_INPUT',
            'missing':'MISSING_OR_TIMEOUT','publisher_exit':'MISSING_OR_TIMEOUT'}
    result=dict(case=case,core_pid=start_core['pid'],peer_pid=start_peer['pid'],normal_matches=len(matches),
        world_wire_preserved=True,rmw=start_core['rmw'],status='PASS')
    if case in errors:
        fault=next(r for r in outputs if r['status']==errors[case])
        after=[r for r in outputs if r['monotonic_s']>=fault['monotonic_s']]
        for row in after:
            cmd=json.loads(row['wire']['control_command'])['payload']
            assert cmd['throttle']==0 and cmd['brake']==1 and cmd['stamp']['valid'] is False
            assert row['integral']==0
        result.update(fault=errors[case],stopped_outputs=len(after),first_fault_monotonic_s=fault['monotonic_s'])
        if case=='publisher_exit':
            shutdown=next(r for r in peer if r['event']=='publisher_shutdown')
            last_good=max(r['monotonic_s'] for r in outputs if r['status']=='CORE_OUTPUT_ONLY')
            result.update(timeout_after_last_good_s=fault['monotonic_s']-last_good,
                          timeout_after_publisher_shutdown_s=fault['monotonic_s']-shutdown['monotonic_s'])
            assert fault['monotonic_s']>shutdown['monotonic_s']
            assert .19<=fault['monotonic_s']-last_good<1.
        else:assert any(r['event']=='no_auto_resume' for r in peer)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--folder',type=Path,required=True)
    parser.add_argument('--role',choices=['main','core','peer'],default='main')
    parser.add_argument('--case');parser.add_argument('--session')
    args=parser.parse_args()
    if args.role=='core':return core_worker(args.folder,args.session)
    if args.role=='peer':return peer_worker(args.folder,args.session,args.case)
    args.folder.mkdir(parents=True,exist_ok=False)
    results=[]
    for case in ('normal','invalid','stale','missing','publisher_exit'):
        folder=args.folder/case;folder.mkdir()
        session='m4-'+args.folder.name+'-'+case
        base=[sys.executable,'-B',str(Path(__file__).resolve()),'--folder',str(folder),'--session',session,'--case',case]
        with (folder/'core-console.txt').open('w') as c, (folder/'peer-console.txt').open('w') as p:
            core=subprocess.Popen([*base,'--role','core'],stdout=c,stderr=subprocess.STDOUT)
            peer=subprocess.Popen([*base,'--role','peer'],stdout=p,stderr=subprocess.STDOUT)
            try:
                peer_exit=peer.wait(timeout=16)
                # Publisher is genuinely exited. Only B's own log observes loss.
                deadline=time.monotonic()+.65
                while time.monotonic()<deadline:time.sleep(.02)
                (folder/'stop-core').write_text('owned normal stop')
                core_exit=core.wait(timeout=3)
            finally:
                for owned in (peer,core):
                    if owned.poll() is None:owned.terminate();owned.wait(timeout=3)
            (folder/'processes.json').write_text(json.dumps(dict(core_pid=core.pid,peer_pid=peer.pid,
                core_exit=core.returncode,peer_exit=peer.returncode)))
            if core.returncode or peer.returncode:raise RuntimeError('worker failed: '+case)
        result=assess(folder,case);results.append(result);print(json.dumps(result),flush=True)
    (args.folder/'summary.json').write_text(json.dumps(results,indent=2))


if __name__=='__main__':main()

"""Run one continuous seeded course; world access is limited to staging and verification."""
import argparse
from contextlib import ExitStack
import math
import random

import carla
import numpy as np
import rclpy
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import Bool, UInt8
from rclpy.signals import SignalHandlerOptions

from check_pedestrian_course import walk
from course_sensor_driver import CourseDriver
from demo_junction_course import make_cross_traffic, plan
from demo_optical_merges import Inputs
from route_traffic import RouteTraffic, crossing_edges
from course_route import initial_connector_section, lane_changes, junction_checks, right_branch_exits
from merge_event import select_sites
from collision_avoidance_system.signal_timing import JunctionSignals


def georeference(road):
    def geodetic(x,y):
        g=road.transform_to_geolocation(carla.Location(x=x,y=y))
        return np.array([g.latitude,g.longitude])
    origin=geodetic(0,0)
    projection=np.linalg.inv(np.column_stack(((geodetic(100,0)-origin)/100,
                                             (geodetic(0,100)-origin)/100)))
    return origin,projection


class StagedCrossing:
    """Observe this scenario walker on successive world snapshots for scoring."""
    walking_speed = 1.15

    def __init__(self,line,edges):
        right,left=edges
        self.side=line.get_right_vector() * (1. if right<=left else -1.)
        self.origin=line.location+self.side*min(edges)+carla.Location(z=.7)
        self.distance=sum(edges)
        self.near_curb=min(edges)
        self.started=False
        self.last_stamp=None
        self.travelled=0.

    def observe(self, actor_frame, stamp):
        if actor_frame is None or not math.isfinite(stamp) or (self.last_stamp is not None and stamp<=self.last_stamp):
            return None
        location=actor_frame.get_transform().location
        if (not all(math.isfinite(v) for v in (location.x,location.y,location.z))
                or location.x==location.y==location.z==0.):
            return None
        delta=location-self.origin
        travelled=-delta.dot(self.side)
        if not self.started:
            if math.hypot(delta.x,delta.y)>.55 or abs(delta.z)>1.:
                return None
            self.started=True
            event='start'
        else:
            if (abs(travelled-self.travelled)>self.walking_speed*(stamp-self.last_stamp)+.4
                    or abs(delta.x*self.side.y-delta.y*self.side.x)>1.):
                return None
            event='crossed' if travelled>=self.distance else None
        self.last_stamp=stamp
        self.travelled=travelled
        return event


def run(seed, *, selected=None, client=None, poll_selection=None, events=True, relocate=True):
    random.seed(seed)
    rng=random.Random(seed)
    client=client or carla.Client('localhost',2000)
    client.set_timeout(10.)
    world=client.get_world()
    road=world.get_map()
    scripted=selected is None
    route,checks=(plan(road,JunctionSignals(world,road),variety_rng=rng) if scripted
                  else (selected,junction_checks(selected)))
    points=np.array([(w.transform.location.x,w.transform.location.y) for w,_ in route])
    changes=lane_changes(route)
    junctions=[(a,b,m.name.split('-')[-1]) for a,b,m in checks]
    origin,projection=georeference(road)
    driver=CourseDriver(points,junctions,changes,origin,projection,
                        initial_section=initial_connector_section(route), branch_exits=right_branch_exits(checks))
    print('SEED',seed,'points',len(route),'turns',junctions,'merges',changes,flush=True)
    if scripted:
        station=min(rng.randint(31,44),checks[0][0]-25)
        candidates=[i for i in range(16,checks[0][0]-24) if crossing_edges(route[i][0])]
        if not candidates:
            raise RuntimeError('Insufficient approach for a pedestrian crossing')
        station=min(candidates,key=lambda i:abs(i-station))
    else:
        eligible=[i for i in range(18,len(route)-12) if not route[i][0].is_junction
                  and all(not (a-12<=i<=b+9) for a,b,_ in checks)
                  and all(not (m-12<=i<=m+43) for m,_ in changes)
                  and crossing_edges(route[i][0])]
        station=rng.choice(eligible) if eligible and events else None
    line=route[station][0].transform if station is not None else None
    crossing=StagedCrossing(line,crossing_edges(route[station][0])) if line is not None else None
    ego=next(a for a in world.get_actors().filter('vehicle.*') if a.attributes.get('role_name')=='hero')
    with ExitStack() as resources:
        if not rclpy.ok():
            rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
            resources.callback(rclpy.try_shutdown)
        node=rclpy.create_node('sensor_course')
        resources.callback(node.destroy_node)
        qos=QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL)
        override=node.create_publisher(Bool,'/carla/hero/vehicle_control_manual_override',qos)
        lamps=node.create_publisher(UInt8,'/carla/hero/indicator_request',qos)
        rig=Inputs(world,ego,'both',node,resources)
        rig.driver=driver
        override.publish(Bool(data=True))
        resources.callback(lambda:override.publish(Bool(data=False)))
        resources.callback(rig.brake)
        def apply_lamps(turn_bits, brake):
            lamps.publish(UInt8(data=turn_bits))
            if lamps.get_subscription_count()==0:
                # Sensor-only RViz can run without the separate ROS light
                # actuator. Write the commanded lights on the ego vehicle.
                mask=int(carla.VehicleLightState.LeftBlinker)|int(carla.VehicleLightState.RightBlinker)
                brake_bit=int(carla.VehicleLightState.Brake)
                current=int(ego.get_light_state())
                desired=(current & ~(mask|brake_bit))|turn_bits|(brake_bit if brake else 0)
                if desired!=current:
                    ego.set_light_state(carla.VehicleLightState(desired))
        resources.callback(lambda:apply_lamps(0,True))
        rig.brake()
        if relocate:
            pose=route[0][0].transform
            pose.location+=carla.Location(z=.3)
            ego.set_simulate_physics(False)
            try:
                ego.set_transform(pose)
                world.wait_for_tick(5)
            finally:
                ego.set_simulate_physics(True)
        contacts=[]
        impact=world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),carla.Transform(),attach_to=ego)
        resources.callback(impact.destroy)
        impact.listen(lambda event:contacts.append(event.other_actor.type_id))
        resources.callback(impact.stop)
        traffic=RouteTraffic(client,world,road,ego,background_limit=2)
        resources.callback(traffic.clear)
        preferred=None
        if not scripted and changes:
            sites=select_sites(route)
            preferred=next((site for site in sites for mark,side in changes if side=='right'
                            and site.first<=mark<=site.last and any(a>=mark and m.name=='right'
                            for a,b,m in checks)),None)
        if events:
            traffic.begin(route,preferred_site=preferred,crossing=False)
        streams=[]
        for first,last,move in checks:
            if not events or (move.name!='3-unsigned-right' if scripted else move.name!='right'):
                continue
            stream=make_cross_traffic(world,road,route,first,last,move,resources,approach_trigger=9.,
                                      trial_timeout=180. if scripted else None)
            if stream is not None:
                streams.append((first,last,stream))
        if scripted and not streams:
            raise RuntimeError('No merging traffic lane on the requested demonstration course')
        print('EVENTS walking station',station,'rear traffic site',traffic.site.station if traffic.site else None,
              'cross-traffic turns',[a for a,b,_ in streams],flush=True)
        camera_yield=False
        hazard_on=hazard_off=False
        last_indicator=None
        last_hazard=None
        rear_staged=False
        hazard_mismatch=None
        hazard_mask=int(carla.VehicleLightState.LeftBlinker)|int(carla.VehicleLightState.RightBlinker)
        starts=len(traffic.cars)
        print('BACKGROUND',starts,flush=True)
        walker=None
        stopped=crossed=resumed=False
        seen=set()
        last_report=0.
        last_idx=-1
        approach_errors={}
        t0=world.get_snapshot().timestamp.elapsed_seconds
        progress=t0
        while True:
            if poll_selection and poll_selection():
                print('RViz selected a new route',flush=True)
                return False
            snap=world.wait_for_tick(6)
            t=snap.timestamp.elapsed_seconds
            if t-t0<1.:
                rig.brake()
                continue
            rig.control()
            e=snap.find(ego.id)
            tf=e.get_transform()
            speed=e.get_velocity().length()*3.6
            # Staging only. The ego driver receives no notification or NPC data.
            if traffic.site and not rear_staged:
                cursor=traffic.cursor
                if traffic.site.first<=cursor<=traffic.site.last:
                    request=next(((mark,side) for mark,side in changes
                                  if traffic.site.first<=mark<=traffic.site.last),None)
                    if request:
                        mark,side=request
                        lane=route[cursor][0]
                        if cursor<=mark:
                            lane=lane.get_left_lane() if side=='left' else lane.get_right_lane()
                        if lane is not None:
                            traffic.request_merge_traffic(lane)
                            rear_staged=traffic.rear is not None
            traffic.tick(snap,tf)
            xgap=((line.location-tf.location).dot(line.get_forward_vector())-ego.bounding_box.extent.x
                  if line is not None else math.inf)
            lead=(12.+max(0.,crossing.near_curb-2.15)*speed/(3.6*crossing.walking_speed)
                  if crossing is not None else 0.)
            if walker is None and crossing and 0<xgap<lead and tf.location.distance(line.location)<lead+4.:
                bp=rng.choice(list(world.get_blueprint_library().filter('walker.pedestrian.*')))
                walker=world.spawn_actor(bp,carla.Transform(crossing.origin))
                resources.callback(walker.destroy)
            elif walker and not crossed:
                event=crossing.observe(snap.find(walker.id),t)
                if event=='start':
                    walk(walker,-1*crossing.side,crossing.walking_speed)
                    print(f'PEDESTRIAN crossing at {speed:.1f} km/h, gap {xgap:.1f}',flush=True)
                stopped |= crossing.started and speed<.8 and driver.reason.startswith('depth obstacle')
                if event=='crossed':
                    crossed=True
                    walk(walker,-1*crossing.side,0.)
                    print(f'PEDESTRIAN crossed {crossing.travelled:.1f} m to far sidewalk; camera stop {stopped}',flush=True)
            resumed |= crossed and speed>7.
            i=driver.index
            for mark, direction in driver.merged[-1:]:
                next_turn=next(((a,m) for a,b,m in checks if a>mark),None)
                if direction=='right' and next_turn and next_turn[1].name=='right' and mark<i<next_turn[0]:
                    center=route[i][0].transform
                    error=abs((tf.location-center.location).dot(center.get_right_vector()))
                    approach_errors[mark]=max(approach_errors.get(mark,0.),error)
            for first,last,stream in streams:
                if first-8 <= i <= last+14 or (stream.begin is not None and stream.cleared_count<stream.count):
                    stream.observe(snap,ego,None)
                    camera_yield |= (driver.reason.startswith('right turn traffic') and speed<1.)
            for j,(a,b,m) in enumerate(checks):
                if j not in seen and i>=b:
                    d=tf.location-m.departure.transform.location
                    if abs(d.dot(m.departure.transform.get_right_vector()))<1.7 and tf.get_forward_vector().dot(m.departure.transform.get_forward_vector())>.93 and d.length()<8.:
                        seen.add(j)
                        print('VERIFIED',m.name,flush=True)
            if contacts:
                raise RuntimeError(f'Collision {contacts}')
            if i>last_idx:
                last_idx,progress=i,t
            if scripted and (t-progress>245 or t-t0>1000):
                raise RuntimeError(f'Stalled at {i}: {driver.reason}')
            if t-last_report>6.:
                locerr=(np.linalg.norm(driver.position-np.array([tf.location.x,tf.location.y])) if driver.position is not None else math.inf)
                print(f'idx={i}/{len(points)} speed={speed:.1f} pose_err={locerr:.1f} steer={driver.steer:.2f} {driver.reason}',flush=True)
                last_report=t
            light={'left':carla.VehicleLightState.LeftBlinker,'right':carla.VehicleLightState.RightBlinker}.get(driver.blink,0)
            if driver.hazards:
                light=hazard_mask
            apply_lamps(int(light),getattr(rig,"pedals",(0.,1.))[1]>0.)
            # Readback is scoring only; it never enters the lamp or pedal policy.
            applied_turn=int(ego.get_light_state()) & hazard_mask
            if applied_turn!=last_indicator:
                print(f"TURN LAMP actual={applied_turn} route_index={i} time={t-t0:.1f}s",flush=True)
                last_indicator=applied_turn
            actual_hazard=applied_turn == hazard_mask
            if actual_hazard!=last_hazard:
                print(f'LAMPS actual hazards={actual_hazard} at {t-t0:.1f}s, {speed:.1f} km/h',flush=True)
                last_hazard=actual_hazard
            if walker and not crossed and actual_hazard:
                hazard_on=True
            if hazard_on and resumed and not actual_hazard:
                hazard_off=True
            if actual_hazard and not driver.hazards:
                if hazard_mismatch is None:
                    hazard_mismatch=t
                elif t-hazard_mismatch>1.:
                    raise RuntimeError('Emergency lamps stayed on after release')
            else:
                hazard_mismatch=None
            if driver.finished:
                if not scripted:
                    actual_gap=math.hypot(tf.location.x-points[-1,0],tf.location.y-points[-1,1])
                    print('Right lane centre maximum lateral errors after merge (m)',approach_errors,flush=True)
                    print(f'RVIZ ARRIVED gap={actual_gap:.2f} m, speed={speed:.2f} km/h, contacts=0, completed merges', driver.merged,
                          'deferred merges',sorted(driver.deferred_merges),'camera right-turn yield',camera_yield,
                          'RGB signed yield crossings',sorted(driver.unsigned_entries),'turns verified',sorted(seen),flush=True)
                    return True
                if not (hazard_on and hazard_off):
                    raise RuntimeError(f'Emergency lamp readback failed: on={hazard_on} off={hazard_off}')
                stream=streams[0][2]
                stream.verify_traffic()
                if not camera_yield:
                    raise RuntimeError('Unsigned turn had no verified camera yield')
                if not stream.entry_passes:
                    raise RuntimeError('No crossing vehicle passed before lane entry')
                if not all(a in (driver.unsigned_entries if '-unsigned-' in move.name else driver.green_entries)
                           for a,_,move in checks if not move.name.endswith('right')):
                    raise RuntimeError('Missing RGB entry permission')
                if not (stopped and resumed and len(seen)==len(checks) and len(driver.merged)==len(changes) and starts):
                    raise RuntimeError(f'Incomplete: stopped={stopped} resumed={resumed} turns={seen} merges={driver.merged}')
                print('ARRIVED, continuous course, contacts=0, completed merges',driver.merged,flush=True)
                return


def drive_rviz(client,events=True):
    from collections import deque
    from agents.navigation.global_route_planner import GlobalRoutePlanner
    from route_picker import RoutePicker
    from nav_msgs.msg import Path as RoutePath
    from route_messages import publish_path
    from signal_view import SignalView

    world=client.get_world()
    world.wait_for_tick(8)
    road=world.get_map()
    ego=next(v for v in world.get_actors().filter('vehicle.*') if v.attributes.get('role_name')=='hero')
    origin,projection=georeference(road)
    fixes,headings=deque(maxlen=1),deque(maxlen=1)
    def sensor_pose():
        if not fixes or not headings or abs(fixes[0].timestamp-headings[0].timestamp)>.3:
            return None
        fix=fixes[0]
        x,y=projection @ (np.array([fix.latitude,fix.longitude])-origin)
        return carla.Transform(carla.Location(x=x,y=y,z=fix.altitude),
                               carla.Rotation(yaw=math.degrees(headings[0].compass)-90.))

    with ExitStack() as resources:
        node=rclpy.create_node('rviz_sensor_route')
        resources.callback(node.destroy_node)
        legacy_path=node.create_publisher(RoutePath,'/carla/hero/waypoints',
                        QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
        publish_path(legacy_path,[])
        for kind,buf in [('gnss',fixes),('imu',headings)]:
            bp=world.get_blueprint_library().find('sensor.other.'+kind)
            bp.set_attribute('sensor_tick','.1')
            sensor=world.spawn_actor(bp,carla.Transform(),attach_to=ego)
            resources.callback(sensor.destroy)
            sensor.listen(buf.append)
            resources.callback(sensor.stop)
        display=SignalView(world)
        resources.callback(display.close)
        picker=RoutePicker(node,road,GlobalRoutePlanner(road,1.),world,ego,display.signal_positions,
                           current_pose=sensor_pose)
        viewer=picker.open(resources)
        print('RVIZ READY: 2D Pose Estimate, then 2D Goal Pose',flush=True)
        def poll():
            rclpy.spin_once(node,timeout_sec=0.)
            return picker.pending is not None or viewer.poll() is not None
        while rclpy.ok() and viewer.poll() is None:
            if picker.pending is None:
                rclpy.spin_once(node,timeout_sec=.15)
                continue
            start,goal=picker.pending
            picker.pending=None
            if goal is None:
                continue
            selected=picker.selected_route
            try:
                done=run(random.SystemRandom().randrange(2**32),selected=selected,client=client,
                         poll_selection=poll,events=events,relocate=start is not None)
                if done:
                    picker.mark(goal.transform.location,'ARRIVED',False)
            except RuntimeError as exc:
                node.get_logger().error(str(exc))
                picker.mark(goal.transform.location,'Drive interrupted: '+str(exc),False)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--seed',type=int,default=random.SystemRandom().randrange(2**32))
    run(parser.parse_args().seed)


if __name__ == '__main__':
    main()

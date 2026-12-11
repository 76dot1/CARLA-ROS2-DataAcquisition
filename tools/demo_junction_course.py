"""Plan and drive a single itinerary covering four-way and T-junction movements."""
from collections import Counter
from contextlib import ExitStack
from dataclasses import dataclass
from heapq import heappush, heappop
import math
import random

from merge_event import select_sites
from demo_right_turn_stream import TrafficStream
from collision_avoidance_system.right_turn_depth import conflict_strips
from collision_avoidance_system.left_turn_signal import LeftTurnSignals

import carla
import rclpy
from agents.navigation.local_planner import RoadOption
from rcl_interfaces.msg import Log

from check_pedestrian_course import walk
from collision_avoidance_system.lane_geometry import lane_walk, coincides
from collision_avoidance_system.lane_guidance import connector_direction
from collision_avoidance_system.signal_timing import JunctionSignals
from drive_to import drive
from turn_entry import adjacent_driving

REQUIRED = ('4-straight', '4-left', '4-right', '3-unsigned-right')
FOLLOW = RoadOption.LANEFOLLOW


@dataclass
class Movement:
    name: str
    inside: list
    approach: object
    departure: object
    action: RoadOption


def movements(road, signals):
    junctions = {p.junction_id: p.get_junction() for edge in road.get_topology() for p in edge if p.is_junction}
    result = []
    for junction in junctions.values():
        edges = junction.get_waypoints(carla.LaneType.Driving)
        bearings = []
        for a,b in edges:
            for yaw in (a.transform.rotation.yaw+180, b.transform.rotation.yaw):
                if all(abs((yaw-other+180)%360-180)>48 for other in bearings):
                    bearings.append(yaw)
        for a,b in edges:
            before, after = a.previous(.5), b.next(.5)
            if len(before)!=1 or len(after)!=1 or before[0].is_junction or after[0].is_junction:
                continue
            entry, exit_lane = before[0], after[0]
            direction = connector_direction(entry.transform.rotation.yaw,exit_lane.transform.rotation.yaw)
            if direction=='uturn':
                continue
            if direction in ('left','right') and (adjacent_driving(entry,direction) or adjacent_driving(exit_lane,direction)):
                continue
            approaches = [ap for ap,stop,_ in signals.stops_for(entry) if coincides(stop.transform,entry.transform,2)]
            if not approaches:
                continue
            unsigned = approaches[0].yield_only and direction=='right'
            name = f'{len(bearings)}-' + ('unsigned-' if unsigned else '') + direction
            action = {'left':RoadOption.LEFT,'right':RoadOption.RIGHT,'straight':RoadOption.STRAIGHT}[direction]
            result.append(Movement(name,[a]+list(a.next_until_lane_end(1.))+[b],entry,exit_lane,action))
    return result


def road_links(moves):
    links = [[] for _ in moves]
    for i, move in enumerate(moves):
        block = list(lane_walk(move.departure,500))
        possibilities = [(block, [(w,FOLLOW) for w in block], 0)]
        for direction,action,flag in (('left',RoadOption.CHANGELANELEFT,carla.LaneChange.Left),
                                      ('right',RoadOption.CHANGELANERIGHT,carla.LaneChange.Right)):
            prefix = []
            current = block
            for count in range(1,4):
                # Reserve enough straight pavement both to merge and to settle.
                mark = 12 if count==1 else 44
                if len(current)<mark+48 or not all(w.lane_change & flag for w in current[mark:mark+28]):
                    break
                source = current[mark]
                if not adjacent_driving(source,direction):
                    break
                target = source.get_left_lane() if direction=='left' else source.get_right_lane()
                prefix = prefix + [(w,FOLLOW) for w in current[:mark]] + [(source,action),(target,action)]
                current = list(lane_walk(target,500))
                possibilities.append((current,prefix+[(w,FOLLOW) for w in current[1:]],count))
        for end, road_path, count in possibilities:
            for j, dest in enumerate(moves):
                if coincides(end[-1].transform,dest.approach.transform,2.):
                    cost = len(road_path)+len(dest.inside)+50*count+ (25 if dest.action!=RoadOption.STRAIGHT else 0)
                    links[i].append((j,cost,road_path))
    return links


def plan(road, signals):
    moves = movements(road,signals)
    print('Available movements',dict(Counter(m.name for m in moves)),flush=True)
    links = road_links(moves)
    def bit(move):
        return 1<<REQUIRED.index(move.name) if move.name in REQUIRED else 0
    frontier, costs, parent = [],{},{}
    starts = {}
    for i, m in enumerate(moves):
        if m.name=='3-unsigned-right':
            prefix = list(reversed(list(lane_walk(m.approach,115,backward=True))))
            if len(prefix)>=75:
                starts[i] = [(w,FOLLOW) for w in prefix]
                state = (i,bit(m))
                costs[state]=len(m.inside)
                heappush(frontier,(costs[state],state))
            continue
        if m.name not in ('4-left','4-right'):
            continue
        prefix = list(reversed(list(lane_walk(m.approach,130,backward=True))))
        if len(prefix) < 100:
            continue
        left = m.action == RoadOption.LEFT
        change = RoadOption.CHANGELANELEFT if left else RoadOption.CHANGELANERIGHT
        source = [w.get_right_lane() if left else w.get_left_lane() for w in prefix[:9]]
        if any(not w or w.lane_type != carla.LaneType.Driving or
               w.transform.get_forward_vector().dot(prefix[k].transform.get_forward_vector()) < .95
               for k,w in enumerate(source)):
            continue
        entry = [(w,FOLLOW) for w in source[:-1]] + [(source[-1],change),(prefix[8],change)]
        entry.extend((w,FOLLOW) for w in prefix[9:])
        if not select_sites(entry):
            continue
        starts[i] = entry
        state = (i,bit(m) | (1<<len(REQUIRED)))
        costs[state] = len(m.inside)
        heappush(frontier,(costs[state],state))
    while frontier:
        cost,state = heappop(frontier)
        if cost!=costs[state]:
            continue
        i,mask = state
        if mask == (2<<len(REQUIRED))-1 and len(list(lane_walk(moves[i].departure,18)))>=19:
            break
        for j,weight,path in links[i]:
            if moves[j].name in ('3-left', '3-right'):
                continue
            merge_bit = (1<<len(REQUIRED)) if any(a in (RoadOption.CHANGELANELEFT,RoadOption.CHANGELANERIGHT) for _,a in path) and select_sites(path) else 0
            nxt=(j,mask|bit(moves[j])|merge_bit)
            if cost+weight < costs.get(nxt,math.inf):
                parent[nxt]=state,path
                costs[nxt]=cost+weight
                heappush(frontier,(cost+weight,nxt))
    else:
        raise RuntimeError('No continuous legal course covering the requested junctions')
    parts = []
    while state in parent:
        prev, path = parent[state]
        parts.append((path,moves[state[0]]))
        state=prev
    first=moves[state[0]]
    parts.append((starts[state[0]],first))
    route, checks = [],[]
    for path,move in reversed(parts):
        route.extend(path)
        begin=len(route)
        route.extend((w,move.action) for w in move.inside)
        checks.append((begin,len(route)-1,move))
    route.extend((w,FOLLOW) for w in lane_walk(parts[0][1].departure,18))
    return route, checks


class Course:
    background=2
    crossing=False

    def __init__(self, route, checks, world, resources, messages):
        self.route,self.checks=route,checks
        self.site = select_sites(route)[0]
        self.pedestrian_index = min(48, checks[0][0]-28)
        self.stream = None
        self.stream_begin, self.stream_end, self.unsigned = next(row for row in checks if row[2].name=='3-unsigned-right')
        self.points=[w.transform.location for w,_ in route]
        self.index=self.completed=0
        self.visited=set()
        self.world,self.resources,self.messages=world,resources,messages
        self.road = world.get_map()
        self.walker=self.observed=self.hazards=None
        self.stopped=self.walked=False
        self.contacts=[]
        self.last_progress=0.
        self.last_log=0.
        self.end_verified=False

    def observe(self,snap,ego,events):
        now=snap.timestamp.elapsed_seconds
        pose=ego.get_transform()
        loc=pose.location
        idx=min(range(self.index,min(len(self.points),self.index+18)),key=lambda i:self.points[i].distance(loc))
        if idx>self.index or not self.last_progress:
            self.last_progress=now
        self.index=idx
        if self.contacts or now-self.last_progress>270:
            raise RuntimeError(f'Contact or stalled at waypoint {idx}: {self.contacts}')
        speed=ego.get_velocity().length()*3.6
        if now-self.last_log>10:
            print(f'progress {idx}/{len(self.route)}, speed {speed:.1f}',flush=True)
            self.last_log=now
        if self.completed<len(self.checks):
            begin,end,move=self.checks[self.completed]
            if idx>=end:
                delta=loc-move.departure.transform.location
                if (delta.dot(move.departure.transform.get_forward_vector())>=-1
                    and abs(delta.dot(move.departure.transform.get_right_vector()))<2.
                    and pose.get_forward_vector().dot(move.departure.transform.get_forward_vector())>.9):
                    print(f'PASSED {move.name}, exit distance {delta.length():.1f} m',flush=True)
                    self.visited.add(move.name)
                    self.completed+=1
        # The actor is controlled only by the scenario. Ego uses the normal camera pipeline.
        if self.stream_begin-8 <= idx <= self.stream_end+16:
            self.stream.observe(snap, ego, events)
        lane=self.route[self.pedestrian_index][0]
        tf=lane.transform
        gap=(tf.location-loc).dot(tf.get_forward_vector())-ego.bounding_box.extent.x
        if self.walker is None and abs(idx-self.pedestrian_index)<24 and 0<gap<15.5:
            bp=self.world.get_blueprint_library().filter('walker.pedestrian.*')[0]
            self.walker=self.world.spawn_actor(bp,carla.Transform(tf.location+tf.get_right_vector()*3.2+carla.Location(z=.65)))
            self.resources.callback(self.walker.destroy)
            walk(self.walker,tf.get_right_vector()*-1,2.)
            print(f'PEDESTRIAN at {speed:.1f} km/h, gap {gap:.1f} m',flush=True)
        if self.walker and not self.walked:
            for _ in range(12):rclpy.spin_once(self.messages,timeout_sec=0.)
            crossing=snap.find(self.walker.id)
            if crossing:
                both=int(carla.VehicleLightState.LeftBlinker)|int(carla.VehicleLightState.RightBlinker)
                if self.observed and ego.get_control().brake>.8 and int(ego.get_light_state())&both==both:
                    self.hazards=True
                self.stopped |= bool(self.hazards and speed<.4)
                pos = crossing.get_transform().location
                side = (pos-tf.location).dot(tf.get_right_vector())
                refuge = self.road.get_waypoint(pos, project_to_road=False,
                                            lane_type=carla.LaneType.Shoulder | carla.LaneType.Sidewalk)
                fully_across = side < -lane.lane_width/2 - self.walker.bounding_box.extent.y
                if fully_across and (refuge is not None or side < -5):
                    self.walked=True
                    walk(self.walker,tf.get_right_vector()*-1,0.)
                    print('CROSSED, camera emergency',self.observed,'stopped',self.stopped,flush=True)
        return False

    def finish(self,events):
        if (not set(REQUIRED).issubset(self.visited) or self.completed!=len(self.checks)
                or not (self.observed and self.stopped and self.walked) or self.contacts):
            raise RuntimeError(f'Incomplete course: {self.visited}, pedestrian stop={self.stopped}, contacts={self.contacts}')
        if not events.completed or not self.stream.waited or self.stream.entry_passes != self.stream.count:
            raise RuntimeError(f'Traffic verification: merge={events.completed}, waited={self.stream.waited}, '
                               f'cars passed before entry={self.stream.entry_passes}/{self.stream.count}')
        self.end_verified=True


def main():
    client=carla.Client('localhost',2000)
    client.set_timeout(8)
    world=client.get_world()
    road=world.get_map()
    route,checks=plan(road,JunctionSignals(world,road))
    print('Route',len(route),'waypoints:',[m.name for _,_,m in checks],flush=True)
    ego=next(a for a in world.get_actors().filter('vehicle.*') if a.attributes.get('role_name')=='hero')
    rclpy.init()
    with ExitStack() as resources:
        resources.callback(rclpy.try_shutdown)
        node=rclpy.create_node('junction_course_observer')
        resources.callback(node.destroy_node)
        course=Course(route,checks,world,resources,node)
        unsigned = course.unsigned
        first, last = course.stream_begin, course.stream_end
        signals = JunctionSignals(world,road)
        turns = LeftTurnSignals(road,{})
        turns.set_route(course.points[first-10:last+12],signals.stops)
        turn = turns.right_turn_at(0)
        edges = unsigned.inside[0].get_junction().get_waypoints(carla.LaneType.Driving)
        entry, exit_lane = next((a,b) for a,b in edges if b.transform.location.distance(unsigned.inside[-1].transform.location)<1
                                and a.transform.get_forward_vector().dot(b.transform.get_forward_vector())>.95)
        fixture = unsigned.approach,route[-1][0],route,entry,exit_lane
        course.stream = TrafficStream(world,fixture,resources,conflict_strips(road,turn)[0].boundary,
                                      count=random.randint(2,4), interval=random.uniform(6.5,7.5))
        print(f'Unsigned approach: {course.stream.count} cross-traffic vehicles',flush=True)
        def report(message):
            if 'Front camera: pedestrian emergency' in message.msg:
                course.observed=True
        node.create_subscription(Log,'/rosout',report,100)
        pose=route[0][0].transform
        pose.location+=carla.Location(z=.3)
        ego.set_simulate_physics(False)
        try:
            ego.set_transform(pose)
            ego.set_target_velocity(carla.Vector3D())
            world.wait_for_tick(6)
        finally:
            ego.set_simulate_physics(True)
        sensor=world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),carla.Transform(),attach_to=ego)
        resources.callback(sensor.destroy)
        sensor.listen(lambda e: course.contacts.append(e.other_actor.type_id))
        resources.callback(sensor.stop)
        drive(client,route[-1][0].transform.location,True,course)
        if not course.end_verified:
            raise RuntimeError('Destination not verified')
        print('ARRIVED, all movements and pedestrian stop verified, no contacts',flush=True)


if __name__=='__main__':
    main()

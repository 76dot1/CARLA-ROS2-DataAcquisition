"""Lightweight actors confined to the selected route and its merge approach."""
import math
import random
from collision_avoidance_system.lane_geometry import LaneIndex

import carla
from merge_event import CHANGES, rear_path, select_sites
from agents.navigation.local_planner import LocalPlanner, RoadOption
from collision_avoidance_system.left_turn_signal import LeftTurnSignals
from collision_avoidance_system.longitudinal_control import approach_speed, stop_line_gap
from collision_avoidance_system.signal_timing import JunctionSignals, GREEN, YELLOW


def approaching_overlap(actor, other):
    """Check whether the two oriented bodies overlap within the next two seconds."""
    pose, target = actor.get_transform(), other.get_transform()
    delta = target.location - pose.location
    if abs(delta.z) > 2 or delta.length() > 35:
        return False
    forward, right = pose.get_forward_vector(), pose.get_right_vector()
    other_forward, other_right = target.get_forward_vector(), target.get_right_vector()
    velocity = other.get_velocity() - actor.get_velocity()
    a, b = actor.bounding_box.extent, other.bounding_box.extent
    enter, leave = 0., 2.
    for axis in (forward, right, other_forward, other_right):
        half = (a.x * abs(forward.dot(axis)) + a.y * abs(right.dot(axis)) +
                b.x * abs(other_forward.dot(axis)) + b.y * abs(other_right.dot(axis)) + .25)
        distance, rate = delta.dot(axis), velocity.dot(axis)
        if abs(rate) < .02:
            if abs(distance) > half:
                return False
            continue
        t1, t2 = (-half - distance) / rate, (half - distance) / rate
        enter, leave = max(enter, min(t1, t2)), min(leave, max(t1, t2))
        if enter > leave:
            return False
    return True


def npc_turn_occupied(traffic, npc_id, turn, first_point=0):
    """Predict crossing traffic for a scenario NPC following its scripted route."""
    for other in traffic:
        if other.id == npc_id or not other.is_alive:
            continue
        position = other.get_location()
        velocity = other.get_velocity()
        if position.distance(turn.line.location) > 45 + 6 * velocity.length():
            continue
        clearance = 1.5 + other.bounding_box.extent.y + other.bounding_box.extent.x
        speed2 = velocity.x**2 + velocity.y**2
        for point in turn.movement[first_point:]:
            delta = point - position
            t = min(6, max(0, (delta.x*velocity.x + delta.y*velocity.y) / speed2)) if speed2 else 0
            if point.distance(position + velocity*t) < clearance:
                return True
    return False


def bend_limits(path, cruise):
    """Cap lateral acceleration through bends and brake on the approach (km/h)."""
    limits = [cruise] * len(path)
    for i in range(len(path)-2, -1, -1):
        a, b = path[i][0].transform, path[i+1][0].transform
        distance = a.location.distance(b.location)
        angle = abs(math.radians((b.rotation.yaw - a.rotation.yaw + 180) % 360 - 180))
        if angle > .001:
            limits[i] = min(cruise, 3.6 * math.sqrt(2.5 * distance / angle))
        limits[i] = min(limits[i], 3.6 * math.sqrt((limits[i+1] / 3.6)**2 + 4 * distance))
    return limits


def crossing_edges(wp):
    edges = []
    for side in ('right', 'left'):
        lane = wp
        width = wp.lane_width / 2
        while True:
            # CARLA left/right is relative to the direction of each lane.
            outward = side if lane.lane_id * wp.lane_id > 0 else ('right' if side == 'left' else 'left')
            lane = getattr(lane, 'get_' + outward + '_lane')()
            if lane is None:
                return None
            if lane.lane_type == carla.LaneType.Sidewalk:
                edges.append(width + min(.8, lane.lane_width / 2))
                break
            if lane.lane_type not in (carla.LaneType.Driving, carla.LaneType.Shoulder,
                                      carla.LaneType.Parking, carla.LaneType.Bidirectional) or width > 22:
                return None
            width += lane.lane_width
    return edges


class RouteTraffic:
    def __init__(self, client, world, road, ego, background_limit=4):
        self.background_limit = background_limit
        self.client, self.world, self.road, self.ego = client, world, road, ego
        self.network = JunctionSignals(world, road)
        self.cars = []
        self.walker = self.crossing = self.rear = None
        self.merge_request = self.yield_measurement = None
        self.started = False
        self.route = []
        self.site = None
        self.remaining_sites = []
        self.yielded = self.passed = self.completed = False
        self.last_spawn, self.next_refill = -10., 0.
        self.cursor = 0
        self.target_lanes = LaneIndex()
        self.accelerate_at = None
        self.rear_initial_speed = 0.

    def remove_actors(self, ids):
        if ids:
            responses = self.client.apply_batch_sync([carla.command.DestroyActor(i) for i in ids], False)
            for i, result in zip(ids, responses):
                if result.error and self.world.get_actor(i) is not None:
                    raise RuntimeError(f'Could not remove route actor #{i}: {result.error}')

    def clear(self):
        ids = [row[0].id for row in self.cars]
        if self.walker:
            ids.append(self.walker.id)
        self.remove_actors(ids)
        self.cars.clear()
        self.walker = self.crossing = self.rear = None
        self.merge_request = self.yield_measurement = None
        self.started = False
        self.accelerate_at = None
        self.route = []
        self.site = None
        self.remaining_sites.clear()
        self.yielded = self.passed = self.completed = False
        self.target_lanes = LaneIndex()
        self.cursor = 0
        self.last_spawn = -10.
        self.next_refill = 0.

    def car(self, route, speed, role='route_traffic'):
        # Stop at the next lateral jump; an NPC may only follow continuous lanes.
        path = []
        for wp, action in route:
            if action in (RoadOption.CHANGELANELEFT, RoadOption.CHANGELANERIGHT):
                break
            path.append((wp, action))
        if len(path) < (26 if role == 'route_traffic' else 12):
            return None
        pose = path[0][0].transform
        if any(a.get_location().distance(pose.location)<9 for a in self.world.get_actors().filter('vehicle.*')):
            return None
        pose.location += carla.Location(z=.35)
        library = self.world.get_blueprint_library()
        model = 'vehicle.tesla.model3'
        if role == 'route_traffic':
            model = random.choice((model, 'vehicle.audi.a2', 'vehicle.nissan.micra'))
        bp = library.find(model)
        bp.set_attribute('role_name', role)
        actor = self.world.try_spawn_actor(bp, pose)
        if actor is None:
            return None
        try:
            local = LocalPlanner(actor, opt_dict={'target_speed':speed}, map_inst=self.road)
            local.set_global_plan(path, stop_waypoint_creation=True)
            points = [wp.transform.location for wp, _ in path]
            turns = LeftTurnSignals(self.road, {})
            turns.set_route(points, self.network.stops)
            if role == 'route_traffic':
                actor.set_target_velocity(pose.get_forward_vector() * (speed / 3.6))
            born = self.world.get_snapshot().timestamp.elapsed_seconds
            self.cars.append([actor, local, points, turns, 0, speed, born])
        except Exception:
            actor.destroy()
            raise
        return actor

    def begin(self, route, preferred_site=None, crossing=None):
        # A killed driver cannot run its exit handler. Reclaim only vehicles
        # bearing this single-hero scenario's reserved roles when starting a route.
        stale = [a.id for a in self.world.get_actors().filter('vehicle.*')
                 if a.attributes.get('role_name') in ('merge_rear', 'route_traffic')]
        self.remove_actors(stale)
        self.started = True
        self.route = route
        self.route_points = [wp.transform.location for wp, _ in route]
        sites = select_sites(route)
        self.site = preferred_site or (random.choice(sites) if sites else None)
        self.remaining_sites = [site for site in sites if site.first > self.site.last] if self.site else []
        if self.site:
            print(f'Merge traffic scheduled at route sample {self.site.station}/{len(route)-1}', flush=True)
        if crossing is None:
            candidates = [(i, wp) for i,(wp, _) in enumerate(route[20:-12],20) if not wp.is_junction]
            random.shuffle(candidates)
            for _, wp in candidates:
                edges = crossing_edges(wp)
                if edges:
                    print(f"Route crossing selected at {wp.transform.location}", flush=True)
                    self.crossing = wp, edges
                    break
        else:
            self.crossing = crossing or None
        self.fill_background(self.background_limit)
        self.next_refill = self.world.get_snapshot().timestamp.elapsed_seconds + 4.

    def fill_background(self, count):
        # Spawn ahead on the selected approach or its parallel lane. Keep the
        # chosen passing lane clear on both sides of the scheduled encounter.
        offsets = list(range(35, min(136, len(self.route) - self.cursor - 25), 8))
        random.shuffle(offsets)
        for offset in offsets:
            i = self.cursor + offset
            wp = self.route[i][0]
            if wp.is_junction:
                continue
            sides = ['same', 'left', 'right']
            random.shuffle(sides)
            for side in sides:
                if side == 'same':
                    path = self.route[i:i+170]
                else:
                    path = []
                    for p, action in self.route[i:i+130]:
                        if p.is_junction or action in CHANGES:
                            break
                        lane = p.get_left_lane() if side == 'left' else p.get_right_lane()
                        if (not lane or lane.lane_type != carla.LaneType.Driving
                                or lane.lane_id * p.lane_id <= 0
                                or (path and path[-1][0].transform.location.distance(lane.transform.location) > 2.2)):
                            break
                        path.append((lane, RoadOption.LANEFOLLOW))
                if len(path) < 26 or any(action in CHANGES for _, action in path[:26]):
                    continue
                loc = path[0][0].transform.location
                if self.site and any(self.site.lanes.matches(path[0][0])) and (
                        self.site.station - 45 <= i <= self.site.station + 50):
                    continue
                if any((row[0].get_location() if row[4] else row[2][0]).distance(loc) < 19
                       for row in self.cars):
                    continue
                if self.car(path, random.uniform(21., 25.)):
                    count -= 1
                    if not count:
                        return
                    break

    def request_merge_traffic(self, lane, detour=False):
        self.merge_request = lane, detour

    def report_camera_yield(self, lane, cameras):
        if cameras.visible or cameras.reason in ('close surface', 'incomplete view'):
            self.yield_measurement = lane, cameras.rear, cameras.closing

    def prepare_merge(self, lane, snap, detour=False):
        """Time the attempt on the route. The driver's gap check decides whether to yield."""
        if not self.started or self.completed or self.passed:
            return
        if self.rear is not None:
            return
        if self.site:
            if detour:
                return  # Keep the scheduled event for the planned maneuver.
            if not any(self.site.lanes.matches(lane)) or self.cursor < self.site.first:
                return
        now = snap.timestamp.elapsed_seconds
        if now - self.last_spawn < .7:
            return
        self.last_spawn = now
        cruise = random.uniform(43., 51.)
        for distance in (random.randint(19, 24), 18):
            path = rear_path(lane, distance, True)
            if path:
                self.rear = self.car(path, cruise, role='merge_rear')
                if self.rear is not None:
                    break
        else:
            return
        behind = path[0][0]
        self.target_lanes = LaneIndex()
        for wp, _ in path:
            self.target_lanes.add(wp, True)
        self.yielded = False
        speed = max(3., min(7., self.ego.get_velocity().length()))
        self.rear_limits = bend_limits(path, cruise)
        self.rear_initial_speed = speed * 3.6
        self.rear.set_target_velocity(behind.transform.get_forward_vector() * speed)
        self.accelerate_at = snap.timestamp.elapsed_seconds + random.uniform(.5, 1.0)
        print(f'Rear traffic #{self.rear.id}: {distance:.1f} m behind in target lane, '
              f'{self.rear_initial_speed:.1f} km/h, target {cruise:.1f} km/h', flush=True)

    def observe_yield(self, risk):
        if (risk and self.rear and not self.yielded and risk[0] == self.rear.id
                and risk[1] < 0 and risk[2] > .5):
            self.yielded = True
            print(f'Yielded to rear #{risk[0]}: gap {-risk[1]:.1f} m, closing {3.6*risk[2]:.1f} km/h',
                  flush=True)

    def observe_camera_yield(self, lane, rear_range, closing, snap):
        if not self.rear or self.yielded or not math.isfinite(rear_range):
            return
        actor = snap.find(self.rear.id)
        if actor is None or not any(self.target_lanes.matches(lane)):
            return
        delta = actor.get_transform().location - lane.transform.location
        gap = delta.dot(lane.transform.get_forward_vector())
        if abs(-gap - rear_range) < self.rear.bounding_box.extent.x + 3.:
            self.observe_yield((self.rear.id, gap, closing))

    def merged_into(self, lane):
        if self.passed and any(self.target_lanes.matches(lane)) and not self.completed:
            self.completed = True
            print('Merge traffic completed: yielded, rear passed, ego merged into target lane', flush=True)

    def tick(self, snap, pose):
        now = snap.timestamp.elapsed_seconds
        if self.started:
            idx = self.cursor
            self.cursor = min(range(idx, min(idx+25, len(self.route))),
                              key=lambda i: self.route_points[i].distance(pose.location))
            if self.site and self.cursor > self.site.last:
                self.site = self.remaining_sites.pop(0) if self.remaining_sites else None
            if self.yield_measurement:
                self.observe_camera_yield(*self.yield_measurement, snap)
                self.yield_measurement = None
            if self.merge_request:
                lane, detour = self.merge_request
                self.prepare_merge(lane, snap, detour)
                self.merge_request = None
            if self.yielded and self.rear and not self.passed:
                rear = snap.find(self.rear.id)
                if rear:
                    delta = rear.get_transform().location - pose.location
                    ego_lane = self.road.get_waypoint(pose.location)
                    rear_lane = self.road.get_waypoint(rear.get_transform().location)
                    if (4.5 < delta.dot(pose.get_forward_vector()) < 35 and ego_lane
                            and rear_lane and any(self.target_lanes.matches(rear_lane))
                            and not any(self.target_lanes.matches(ego_lane))):
                        self.passed = True
                        print(f'Rear #{self.rear.id} passed while ego held its lane', flush=True)
            if now >= self.next_refill:
                normal = sum(row[0] is not self.rear for row in self.cars)
                if normal < self.background_limit:
                    self.fill_background(1)
                self.next_refill = now + 4.
        if self.crossing:
            wp, (start, end) = self.crossing
            line = wp.transform
            delta = line.location - pose.location
            if 15 < delta.dot(pose.get_forward_vector()) < 27 and delta.length() < 30 and line.get_forward_vector().dot(pose.get_forward_vector()) > .8:
                side = line.get_right_vector()
                origin = line.location + side*start + carla.Location(z=.55)
                bp = random.choice(list(self.world.get_blueprint_library().filter('walker.pedestrian.*')))
                self.walker = self.world.try_spawn_actor(bp, carla.Transform(origin))
                if self.walker:
                    print("Pedestrian crossing started", flush=True)
                    self.walk_end = line.location - side*end
                    self.walk_direction = carla.Vector3D(-side.x,-side.y,0)
                    self.walker.apply_control(carla.WalkerControl(direction=self.walk_direction, speed=1.5))
                    self.crossing = None
        walker_frame = snap.find(self.walker.id) if self.walker else None
        if walker_frame and (self.walk_end-walker_frame.get_transform().location).dot(self.walk_direction) <= 0:
            self.walker.apply_control(carla.WalkerControl(speed=0.0))
        traffic = [a for a in self.world.get_actors() if a.type_id.startswith(('vehicle.', 'walker.pedestrian.'))] if self.cars else []
        for row in self.cars[:]:
            actor, local, points, turns, idx, speed, born = row
            frame = snap.find(actor.id)
            if frame is None:
                # Refills can be newer than this snapshot. Keep their slots
                # until CARLA has published them or confirmed an external removal.
                if now - born < 1. or self.world.get_actor(actor.id) is not None:
                    continue
                if self.rear is actor:
                    self.rear = None
                self.cars.remove(row)
                continue
            tf = frame.get_transform()
            idx = min(range(idx,min(idx+15,len(points))),key=lambda i:points[i].distance(tf.location))
            row[4] = idx
            if (local.done() or tf.location.distance(points[-1]) < 3
                    or (actor is not self.rear and tf.location.distance(pose.location) > 160)):
                self.remove_actors([actor.id])
                if self.rear is actor:
                    self.rear = None
                self.cars.remove(row)
                continue
            if actor is self.rear and self.accelerate_at is not None:
                if now < self.accelerate_at:
                    speed = self.rear_initial_speed
                else:
                    self.accelerate_at = None
                    print(f'Rear traffic #{actor.id} accelerating from '
                          f'{actor.get_velocity().length()*3.6:.1f} km/h', flush=True)
            if actor is self.rear:
                speed = min(speed, self.rear_limits[idx])
            def inspect_npc_turn(turn, first_point):
                if not turns.entered and npc_turn_occupied(traffic, actor.id, turn, first_point):
                    return 'traffic'
                return 'clear'

            limit = min(speed, turns.update(tf, actor.bounding_box, idx, now,
                                            lambda msg: None, inspect_npc_turn,
                                            lambda light: light.phase(now).left))
            lane = self.road.get_waypoint(tf.location)
            right = turns.right_turn_at(idx)
            for signal, _, line in self.network.stops_for(lane):
                if line.location.distance(tf.location)>45:
                    continue
                gap = stop_line_gap(tf,actor.bounding_box,line)
                if gap < -.3 or (turns.active and signal in turns.active.lights):
                    continue
                if right and signal in right.lights:
                    if npc_turn_occupied(traffic, actor.id, right):
                        limit = min(limit,approach_speed(gap))
                    continue
                if signal.yield_only:
                    continue
                state = signal.phase(now).through
                if state != GREEN and (state != YELLOW or gap > actor.get_velocity().length()**2/4+1):
                    limit = min(limit,approach_speed(gap))
            for other in traffic:
                if other.id == actor.id or not other.is_alive:
                    continue
                delta = other.get_location()-tf.location
                ahead = delta.dot(tf.get_forward_vector())
                if 0 < ahead < 25 and abs(delta.z)<2 and abs(delta.dot(tf.get_right_vector())) < 1.1+other.bounding_box.extent.y:
                    limit = min(limit,approach_speed(ahead-actor.bounding_box.extent.x-other.bounding_box.extent.x-1))
            if approaching_overlap(actor, self.ego):
                limit = 0.
            local.set_speed(limit)
            control = local.run_step()
            if limit < .2:
                control.throttle, control.brake = 0., 1.
            actor.apply_control(control)

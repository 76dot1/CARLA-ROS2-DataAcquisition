"""Show a protected left turn waiting for an actual vehicle and pedestrian."""
import argparse
from contextlib import ExitStack

import carla
import rclpy
from agents.navigation.local_planner import LocalPlanner, RoadOption
from rcl_interfaces.msg import Log

from collision_avoidance_system.lane_geometry import coincides, lane_walk, pose_key
from collision_avoidance_system.longitudinal_control import stop_line_gap
from collision_avoidance_system.signal_timing import JunctionSignals
from demo_unsigned_turns import TurnTrial
from drive_to import drive
from junction_movements import movements


def choose(world, road):
    """Find an actual through lane crossing the early arc of a legal protected left."""
    signals = JunctionSignals(world, road)
    candidates = []
    for move in movements(road, signals):
        if move.action != RoadOption.LEFT:
            continue
        for approach, lane, line in signals.stops_for(move.approach):
            if not approach.has_left or approach.yield_only or not coincides(lane.transform, move.approach.transform, 2):
                continue
            for a, b in move.inside[0].get_junction().get_waypoints(carla.LaneType.Driving):
                if a.transform.get_forward_vector().dot(b.transform.get_forward_vector()) < .96:
                    continue
                through = [a] + list(a.next_until_lane_end(1.))
                after = b.next(.5)
                if len(after) != 1:
                    continue
                through += list(lane_walk(after[0], 22))
                for i, wp in enumerate(through[:-12]):
                    tf = wp.transform
                    delta = tf.location - line.location
                    ahead = delta.dot(line.get_forward_vector())
                    side = delta.dot(line.get_right_vector())
                    if not 5. < ahead < 13. or not -9. < side < -1.:
                        continue
                    nearest = min(move.inside, key=lambda p: p.transform.location.distance(tf.location))
                    miss = nearest.transform.location.distance(tf.location)
                    if miss > .65 or abs(nearest.transform.get_forward_vector().dot(tf.get_forward_vector())) > .67:
                        continue
                    # The blocker must be able to clear the turn in its original lane.
                    path = through[i:]
                    separation = min(p.transform.location.distance(path[10].transform.location) for p in move.inside)
                    if separation < 5.:
                        continue
                    rank = (approach.plan != 'split', abs(ahead-8.), miss, pose_key(move.approach))
                    candidates.append((rank, move, (approach, line), path))
    if not candidates:
        raise RuntimeError('No protected left with a clear transverse driving lane')
    return min(candidates, key=lambda row: row[0])[1:]


class BlockedLeft(TurnTrial):
    def __init__(self, move, signal, kind, actor, path, node, planner):
        super().__init__(move, signal)
        self.kind, self.blocker = kind, actor
        self.direction = path[0].transform.get_forward_vector()
        self.sweep = [wp.transform.location for wp in move.inside]
        self.node, self.planner = node, planner
        self.camera = None
        self.hold_since = self.release = self.clear_at = None
        self.saw_camera_clear = False
        self.last_report = -10.
        self.launch_sample = self.last_accel = None
        self.peak_accel = self.peak_jerk = self.peak_throttle = 0.
        self.entered_at = self.launch_until = None
        self.road = actor.get_world().get_map()
        self.refuge = False
        self.node.create_subscription(Log, '/rosout', self.camera_log, 100)

    def camera_log(self, msg):
        prefix = 'Left turn camera: '
        if 'collision_monitor_control' in msg.name and msg.msg.startswith(prefix):
            self.camera = msg.msg[len(prefix):].strip()
            if self.release is not None and self.camera == 'clear':
                self.saw_camera_clear = True

    def observe(self, snap, ego, events):
        for _ in range(16):
            rclpy.spin_once(self.node, timeout_sec=0.)
        now = snap.timestamp.elapsed_seconds
        car = snap.find(ego.id)
        blocker = snap.find(self.blocker.id)
        if blocker is None:
            raise RuntimeError('Blocker vanished during left-turn trial')
        loc = blocker.get_transform().location
        margin = min(p.distance(loc) for p in self.sweep)
        blocked = margin < ego.bounding_box.extent.y + self.blocker.bounding_box.extent.x + .35
        speed = car.get_velocity().length()
        approach, line = self.signal
        gap = stop_line_gap(car.get_transform(), ego.bounding_box, line)
        arrow = approach.phase(now).left
        if now - self.last_report >= 10:
            print(f'{self.kind}: arrow={arrow}, speed={3.6*speed:.1f} km/h, line gap={gap:.1f} m, '
                  f'camera={self.camera}, blocker offset={margin:.1f} m', flush=True)
            self.last_report = now
        if self.release is None:
            if gap <= 0:
                raise RuntimeError('Crossed the stop line before the blocker was released')
            held = arrow and blocked and self.camera == self.kind and speed < .12 and gap <= 6.
            if held:
                if self.hold_since is None:
                    self.hold_since = now
                if now - self.hold_since >= 1.2:
                    self.release = now
                    print(f'HOLD VERIFIED: {self.kind} camera detection on green arrow, '
                          f'speed={speed*3.6:.2f} km/h for {now-self.hold_since:.1f} s, '
                          f'gap={gap:.2f} m; blocker now proceeds', flush=True)
            else:
                self.hold_since = None
        if self.release is not None:
            if self.kind == 'vehicle':
                self.blocker.apply_control(self.planner.run_step())
            elif not self.refuge:
                walk = carla.WalkerControl(direction=self.direction, speed=1.7)
                if self.road.get_waypoint(loc, False, carla.LaneType.Sidewalk) and margin > 5.:
                    walk.speed = 0.
                    self.refuge = True
                self.blocker.apply_control(walk)
            if not blocked and self.clear_at is None:
                self.clear_at = now
                print(f'{self.kind} physically cleared the turn', flush=True)
        if gap <= 0 and not self.entered_on_arrow:
            if self.clear_at is None or not self.saw_camera_clear or blocked:
                raise RuntimeError('Crossed stop line without verified physical and camera clearance')
            self.entered_at = now
            self.launch_until = now + 2.
        if self.clear_at is not None and (self.launch_until is None or now <= self.launch_until):
            self.peak_throttle = max(self.peak_throttle, ego.get_control().throttle)
            if self.launch_sample is None:
                self.launch_sample = now, speed
            t, v = self.launch_sample
            if now - t >= .6:
                accel = (speed-v)/(now-t)
                self.peak_accel = max(self.peak_accel, accel)
                if self.last_accel is not None:
                    self.peak_jerk = max(self.peak_jerk, abs(accel-self.last_accel)/(now-t))
                self.launch_sample, self.last_accel = (now, speed), accel
        return super().observe(snap, ego, events)


def run_case(client, world, ego, fixture, kind):
    move, signal, path = fixture
    with ExitStack() as cleanup:
        node = rclpy.create_node('protected_left_demo_observer')
        cleanup.callback(node.destroy_node)
        library = world.get_blueprint_library()
        bp = library.find('vehicle.tesla.model3') if kind == 'vehicle' else library.find('walker.pedestrian.0001')
        if kind == 'pedestrian' and bp.has_attribute('is_invincible'):
            bp.set_attribute('is_invincible', 'false')
        pose = path[0].transform
        pose.location += carla.Location(z=.3 if kind == 'vehicle' else 1.)
        actor = world.spawn_actor(bp, pose)
        cleanup.callback(actor.destroy)
        planner = None
        if kind == 'vehicle':
            actor.apply_control(carla.VehicleControl(brake=1.))
            planner = LocalPlanner(actor, opt_dict={'target_speed': 16.}, map_inst=world.get_map())
            planner.set_global_plan([(w, RoadOption.LANEFOLLOW) for w in path], stop_waypoint_creation=True)
        trial = BlockedLeft(move, signal, kind, actor, path, node, planner)
        for target in (ego, actor):
            sensor = world.spawn_actor(library.find('sensor.other.collision'), carla.Transform(), attach_to=target)
            cleanup.callback(sensor.destroy)
            sensor.listen(lambda event: trial.contacts.append(event.other_actor.type_id))
            cleanup.callback(sensor.stop)
        # Scenario placement only. The normal route driver owns every subsequent ego control.
        start = trial.route[0][0].transform
        start.location += carla.Location(z=.3)
        ego.apply_control(carla.VehicleControl(brake=1.))
        ego.set_simulate_physics(False)
        try:
            ego.set_transform(start)
            ego.set_target_velocity(carla.Vector3D())
            ego.set_target_angular_velocity(carla.Vector3D())
            world.wait_for_tick(8)
        finally:
            ego.set_simulate_physics(True)
        print(f'START {kind}: entry {move.approach.transform.location}, blocker {pose.location}', flush=True)
        drive(client, trial.goal, False, trial)
        if (trial.contacts or not trial.finished or not trial.saw_exit or not trial.entered_on_arrow
                or trial.release is None or trial.clear_at is None or ego.get_location().distance(trial.goal) > 4):
            raise RuntimeError(f'Incomplete {kind} trial; contacts={trial.contacts}')
        if trial.peak_throttle > .55 or trial.peak_accel > 3.5:
            raise RuntimeError(f'Abrupt launch: throttle={trial.peak_throttle:.2f}, accel={trial.peak_accel:.2f} m/s²')
        print(f'PASS {kind}: camera hold, arrow entry {trial.entered_at-trial.clear_at:.1f} s '
              f'after physical clearance, aligned exit, no contact; '
              f'peak launch throttle {trial.peak_throttle:.2f}, acceleration {trial.peak_accel:.2f} m/s², '
              f'jerk {trial.peak_jerk:.2f} m/s³ (0.6 s windows)', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=('vehicle', 'pedestrian'))
    args = parser.parse_args()
    client = carla.Client('localhost', 2000)
    client.set_timeout(12)
    world = client.get_world()
    world.wait_for_tick(8)
    road = world.get_map()
    fixture = choose(world, road)
    ego = next(v for v in world.get_actors().filter('vehicle.*') if v.attributes.get('role_name') == 'hero')
    rclpy.init()
    try:
        for kind in ([args.case] if args.case else ['vehicle', 'pedestrian']):
            run_case(client, world, ego, fixture, kind)
    finally:
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()

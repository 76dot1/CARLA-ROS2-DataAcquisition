"""Show every legal left/right turn from an unsigned approach on the loaded map."""
import argparse
from contextlib import ExitStack

import carla
import rclpy
from agents.navigation.local_planner import RoadOption

from collision_avoidance_system.lane_geometry import coincides, lane_walk, pose_key
from collision_avoidance_system.longitudinal_control import stop_line_gap
from demo_junction_course import FOLLOW, movements
from collision_avoidance_system.signal_timing import JunctionSignals
from drive_to import drive


def available_trials(road, signals, origin):
    unsigned = {a for a in signals.approaches if a.yield_only}
    expected = {(a, d) for a in unsigned for exits in a.movements.values()
                for d in exits if d in ('left', 'right')}
    choices = {}
    signed_left = []
    for move in movements(road, signals, require_stream_merge=False):
        if move.action not in (RoadOption.LEFT, RoadOption.RIGHT):
            continue
        direction = 'left' if move.action == RoadOption.LEFT else 'right'
        for a, lane, line in signals.stops_for(move.approach):
            if not coincides(lane.transform, move.approach.transform, 2.):
                continue
            if not a.yield_only and direction == 'left' and a.has_left:
                signed_left.append((move, (a, line)))
            key = (a, direction)
            if key in expected:
                if key not in choices or len(move.inside) < len(choices[key].inside):
                    choices[key] = move
    missing = expected - choices.keys()
    if missing:
        details = [(d, pose_key(a.lanes_left_to_right[0][0])) for a, d in missing]
        raise RuntimeError(f'No legal entry/exit lane pair for {details}')
    # Show both directions early, then work through the remaining approaches.
    ordered = sorted(choices.values(), key=lambda m: pose_key(m.approach))
    first = [next((m for m in ordered if m.action == direction), None)
             for direction in (RoadOption.RIGHT, RoadOption.LEFT)]
    trials = [(m, None) for m in first if m] + [(m, None) for m in ordered if m not in first]
    if first[1] is None and signed_left:
        reference = trials[-1][0].departure.transform.location if trials else origin
        trials.append(min(signed_left, key=lambda pair: pair[0].approach.transform.location.distance(reference)))
    return trials


class TurnTrial:
    site = crossing = None
    background = 0

    def __init__(self, move, signal):
        self.signal = signal
        self.entered_on_arrow = False
        entry = list(lane_walk(move.approach, 16, backward=True))
        exit_lanes = list(lane_walk(move.departure, 12))
        self.route = ([(w, FOLLOW) for w in reversed(entry)] +
                      [(w, move.action) for w in move.inside] +
                      [(w, FOLLOW) for w in exit_lanes])
        self.entry = move.approach.transform
        self.departure = move.departure.transform
        self.goal = exit_lanes[-1].transform.location
        self.saw_entry = self.saw_exit = self.finished = False
        self.contacts = []
        self.begin = None

    def observe(self, snap, ego, events):
        pose = snap.find(ego.id).get_transform()
        now = snap.timestamp.elapsed_seconds
        if self.begin is None:
            self.begin = now
        if self.contacts or now - self.begin > 300:
            raise RuntimeError(f'Contact or timeout; contacts={self.contacts}')
        if self.signal and not self.entered_on_arrow:
            approach, line = self.signal
            if stop_line_gap(pose, ego.bounding_box, line) <= 0:
                if not approach.phase(now).left:
                    raise RuntimeError('Crossed the signalized stop line without a left arrow')
                self.entered_on_arrow = True
                print('Verified green left arrow at entry', flush=True)
        if pose.location.distance(self.entry.location) < 5:
            self.saw_entry = True
        delta = pose.location - self.departure.location
        if (self.saw_entry and delta.length() < 6
                and abs(delta.dot(self.departure.get_right_vector())) < 1.75
                and pose.get_forward_vector().dot(self.departure.get_forward_vector()) > .9):
            self.saw_exit = True
        return False

    def finish(self, events):
        self.finished = True


def run(client, world, ego, move, signal):
    trial = TurnTrial(move, signal)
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
    with ExitStack() as cleanup:
        sensor = world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                                   carla.Transform(), attach_to=ego)
        cleanup.callback(sensor.destroy)
        sensor.listen(lambda event: trial.contacts.append(event.other_actor.type_id))
        cleanup.callback(sensor.stop)
        drive(client, trial.goal, False, trial)
        if (trial.contacts or not trial.saw_exit or not trial.finished or (signal and not trial.entered_on_arrow)
                or ego.get_location().distance(trial.goal) > 4):
            raise RuntimeError(f'Exit/arrival not verified; contacts={trial.contacts}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--list', action='store_true', help='Print turns without moving the car')
    parser.add_argument('--start-at', type=int, default=1, metavar='N', help='Resume at case N')
    parser.add_argument('--contrast-only', action='store_true', help='Drive only the signalized left-turn comparison')
    args = parser.parse_args()
    client = carla.Client('localhost', 2000)
    client.set_timeout(15)
    world = client.get_world()
    world.wait_for_tick(8)
    road = world.get_map()
    ego = next(v for v in world.get_actors().filter('vehicle.*') if v.attributes.get('role_name') == 'hero')
    turns = available_trials(road, JunctionSignals(world, road), ego.get_location())
    if args.contrast_only:
        turns = [pair for pair in turns if pair[1]]
    labels = []
    for i, (move, signal) in enumerate(turns, 1):
        tf = move.approach.transform
        kind = 'SIGNALIZED' if signal else 'UNSIGNALIZED'
        labels.append(f'{i}/{len(turns)} {kind} {move.action.name} from CARLA '
                      f'({tf.location.x:.1f}, {tf.location.y:.1f}) yaw={tf.rotation.yaw:.0f}')
        print(labels[-1], flush=True)
    if args.list:
        return
    if not 1 <= args.start_at <= len(turns):
        parser.error(f'Case must be between 1 and {len(turns)}')
    rclpy.init()
    try:
        for label, (move, signal) in zip(labels[args.start_at-1:], turns[args.start_at-1:]):
            print('START', label, flush=True)
            run(client, world, ego, move, signal)
            print('PASS', label, 'exit and arrival verified, no contacts', flush=True)
    finally:
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()

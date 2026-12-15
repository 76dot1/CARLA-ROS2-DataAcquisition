"""Estimate pedestrian motion from successive front-camera observations."""
from dataclasses import dataclass
import math

from .longitudinal_control import approach_speed


@dataclass(frozen=True)
class Person:
    x: float            # ROS map coordinates of the visible surface
    y: float
    gap: float          # distance along the route from the front bumper
    lateral: float      # signed lateral distance from the route
    edge: float         # nearest visible surface distance from the route
    heading: float      # route tangent at the observation, in map radians


@dataclass
class Track:
    person: Person
    time: float
    vx: float = 0.
    vy: float = 0.
    age: float = 0.
    limit: float = math.inf
    emergency: bool = False


class PedestrianTracker:
    def __init__(self):
        self.tracks = []

    def update(self, people, stamp, speed, half_width, latency=0.):
        """Return a speed cap (km/h), emergency brake and nearest risk gap (m)."""
        self.tracks = [t for t in self.tracks if 0 <= stamp - t.time <= .8]
        # Match positions in a fixed frame; ego motion must not look like crossing.
        pairs = []
        for j, track in enumerate(self.tracks):
            dt = stamp - track.time
            for i, person in enumerate(people):
                error = math.hypot(person.x - track.person.x - track.vx*dt,
                                   person.y - track.person.y - track.vy*dt)
                if error < .65 + 4*dt:
                    pairs.append((error, i, j))
        matches, used = {}, set()
        for _, i, j in sorted(pairs):
            if i not in matches and j not in used:
                matches[i] = self.tracks[j]
                used.add(j)
        for i, person in enumerate(people):
            track = matches.get(i)
            if track is None:
                track = Track(person, stamp)
                self.tracks.append(track)
            dt = stamp - track.time
            if dt > .01:
                weight = 1 - math.exp(-dt/.30)
                track.vx += weight*((person.x - track.person.x)/dt - track.vx)
                track.vy += weight*((person.y - track.person.y)/dt - track.vy)
                track.age += dt
            track.person, track.time = person, stamp
            track.limit, track.emergency = self.response(track, speed/3.6, half_width, latency)
        # Brief gaps in segmentation should not release an active brake.
        risks = [t for t in self.tracks if math.isfinite(t.limit)]
        return (min((t.limit for t in risks), default=math.inf),
                any(t.emergency for t in risks), min((t.person.gap for t in risks), default=math.inf))

    @staticmethod
    def response(track, speed, half_width, latency):
        p = track.person
        lateral_speed = -math.sin(p.heading)*track.vx + math.cos(p.heading)*track.vy
        inward = -lateral_speed if p.lateral >= 0 else lateral_speed
        clearance = p.edge - half_width - .45
        gap = max(0., p.gap - speed*latency)
        stopping = 2. + .45*speed + speed**2 / 6.
        inside = clearance <= 0
        # A newly visible person at the front corner requires an immediate response.
        sudden = track.age < .35 and clearance < .8 and gap < max(12., stopping)
        crossing = False
        imminent = False
        if inward > .3 and track.age >= .1:
            entry = max(0., clearance)/inward
            leave = (abs(p.lateral) + half_width + .65)/inward
            longitudinal = math.cos(p.heading)*track.vx + math.sin(p.heading)*track.vy
            arrival = gap / max(1., speed - longitudinal)
            crossing = entry < 6 and entry < arrival + 1.2 and leave + 1.2 > arrival
            imminent = entry < 1.2 and gap <= stopping + 2.5
        hold = track.emergency and (inside or imminent or (clearance < 1.0 and inward > .3))
        if not (inside or sudden or crossing or hold):
            return math.inf, False
        urgent = hold or sudden or (imminent and crossing and speed > .5) or (
            (inside or clearance < .8) and gap <= stopping and speed > .5)
        if urgent:
            return 0., True
        return approach_speed(gap - 3.), False

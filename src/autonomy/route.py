"""Project-frame polyline geometry; no simulator dependency."""
from dataclasses import dataclass
import math
from .types import Point


@dataclass(frozen=True)
class Projection:
    s: float
    lateral: float
    distance: float
    segment: int


class Route:
    def __init__(self, points):
        self.points = tuple(points)
        if len(self.points) < 2 or not all(p.valid() for p in self.points):
            raise ValueError('Invalid route')
        self.lengths = [math.hypot(b.x_m-a.x_m, b.y_m-a.y_m) for a,b in zip(points, points[1:])]
        if min(self.lengths) < 1e-6:
            raise ValueError('Duplicate route point')
        self.cumulative = [0.0]
        for length in self.lengths:
            self.cumulative.append(self.cumulative[-1]+length)
        self.length = self.cumulative[-1]

    def project(self, position, hint=0):
        if not position.valid():
            raise ValueError('Invalid position')
        candidates = []
        for i in range(max(0,hint-3), min(len(self.lengths),hint+9)):
            a,b = self.points[i:i+2]
            dx,dy = b.x_m-a.x_m,b.y_m-a.y_m
            u = ((position.x_m-a.x_m)*dx+(position.y_m-a.y_m)*dy)/self.lengths[i]**2
            bounded = max(0.,min(1.,u))
            distance = math.hypot(position.x_m-a.x_m-bounded*dx,position.y_m-a.y_m-bounded*dy)
            lateral = (dx*(position.y_m-a.y_m)-dy*(position.x_m-a.x_m))/self.lengths[i]
            # Extrapolate at endpoints so overshoot remains signed and measurable.
            progress_u = u if (i==0 and u<0) or (i==len(self.lengths)-1 and u>1) else bounded
            candidates.append(Projection(self.cumulative[i]+progress_u*self.lengths[i],lateral,distance,i))
        return min(candidates,key=lambda p:p.distance)

    def at(self,s):
        s=max(0.,min(self.length,s))
        for i,length in enumerate(self.lengths):
            if s <= self.cumulative[i+1]:
                a,b=self.points[i:i+2]
                u=(s-self.cumulative[i])/length
                return Point(a.x_m+u*(b.x_m-a.x_m),a.y_m+u*(b.y_m-a.y_m),a.z_m+u*(b.z_m-a.z_m))
        return self.points[-1]

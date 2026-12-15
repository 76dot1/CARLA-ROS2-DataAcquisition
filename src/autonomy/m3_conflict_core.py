"""Optional Route -> existing Behavior/caps -> conflict constraints -> Controller.

No simulator/actuation. Inputs are perception-local Cartesian tracks and separate
free-space evidence; no existing radar/rgb producer currently supplies this contract.
"""
from dataclasses import dataclass
from .controller import Controller
from .crossing_yield import ConflictZone, CrossingYield, PedestrianYield
from .m3_urban import constrained_target
from .route import Route
from .types import finite


@dataclass(frozen=True)
class ConflictFeatures:
    crossing: bool = False
    pedestrian: bool = False

    def __post_init__(self):
        if any(type(v) is not bool for v in vars(self).values()):
            raise ValueError('explicit feature booleans required')


def route_conflict_entry(route, zone, half_width_m):
    """Polyline/expanded rectangle intersection, project-world XY metres.

    Expansion bounds the ego lateral footprint conservatively. Route loops or
    disjoint visits to one zone require a separate session/zone, not a guessed gap.
    """
    if not isinstance(route, Route) or not isinstance(zone, ConflictZone) or not zone.valid():
        raise ValueError('route and valid conflict zone required')
    if zone.coordinates != 'project_world_xy_m' or not finite(half_width_m) or half_width_m <= 0:
        raise ValueError('route coordinate/vehicle width mismatch')
    spans = []
    for i, (a, b) in enumerate(zip(route.points, route.points[1:])):
        lo, hi = 0., 1.
        for p, v, low, high in ((a.x_m,b.x_m-a.x_m,zone.x_min,zone.x_max),
                               (a.y_m,b.y_m-a.y_m,zone.y_min,zone.y_max)):
            low -= half_width_m; high += half_width_m
            if v == 0:
                if not low <= p <= high: lo, hi = 1., 0.; break
            else:
                x, y = sorted(((low-p)/v,(high-p)/v));lo=max(lo,x);hi=min(hi,y)
        if lo <= hi:
            spans.append((route.cumulative[i]+lo*route.lengths[i],route.cumulative[i]+hi*route.lengths[i]))
    if not spans:return None
    end=spans[0][1]
    for lo,hi in spans[1:]:
        if lo>end+1e-6:raise ValueError('ambiguous repeated route conflict')
        end=max(end,hi)
    return spans[0][0]


class ConflictCore:
    """One controller/state owner, two independent conflict-state instances.

    This optional production module is not enabled in existing actual runners.
    Missing observations when opted in produce a stop, never invented CLEAR.
    """
    def __init__(self, route, *, features=ConflictFeatures(), crossing_zone=None,
                 pedestrian_zone=None, config=None, half_width_m=1., front_offset_m=2.5,
                 controller=None):
        if not finite(front_offset_m) or front_offset_m<=0:raise ValueError('vehicle front offset')
        self.route=route;self.features=features;self.front_offset_m=front_offset_m
        self.controller=controller if controller is not None else Controller()
        self.constraints={};self.entries={}
        for name,zone,cls in (('crossing',crossing_zone,CrossingYield),('pedestrian',pedestrian_zone,PedestrianYield)):
            if getattr(features,name):
                self.entries[name]=route_conflict_entry(route,zone,half_width_m)
                self.constraints[name]=cls(zone,config,enabled=True)

    def step(self, world, *, curve_cap_mps, remaining_m, request_mps=20/3.6,
             crossing=None, pedestrian=None, dt=.05, ego_origins=()):
        target,caps,binding=constrained_target(world,curve_cap_mps,remaining_m,request_mps)
        decisions={}
        # Existing Route projection is sensor-Ego based, never actor GT.
        progress=self.route.project(world.ego.position).s if self.constraints else 0.
        for name, policy in self.constraints.items():
            entry=self.entries[name]
            if entry is None:continue  # Geometry proves this configured zone is off route.
            observation=crossing if name=='crossing' else pedestrian
            decision=policy.evaluate(target,world.ego,observation,
                entry-progress-self.front_offset_m,world.stamp.timestamp_s,world.stamp.frame,ego_origins=ego_origins)
            decisions[name]=decision;target=decision.target
        command=self.controller.step(world.ego,target,dt)
        return target,command,decisions

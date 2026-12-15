"""Front camera surface clearance along a ROS map-frame route."""
from dataclasses import dataclass
import math

import cv2
import numpy as np

from .pedestrian_tracking import Person


@dataclass
class Observation:
    """Closest observed surface along the path, measured from the front bumper."""

    vehicle: float = math.inf       # metres in front of the bumper
    people: tuple = ()
    structure: float = math.inf
    roadside: bool = False
    surface: tuple | None = None   # world coordinates, never an actor lookup
    valid: bool = True


def observe(seg, depth, focal, camera, pose, path, front, half_width, body_z=None):
    """Project foreground pixels onto the swept path in the ROS map frame."""
    result = Observation()
    if seg.ndim != 2 or seg.shape != depth.shape or focal <= 0 or not path:
        return Observation(valid=False)
    height, width = depth.shape
    tags = seg[::2, ::2]
    depth = depth[::2, ::2]
    usable = np.isfinite(depth) & (depth > .05)
    if np.count_nonzero(usable) < depth.size * .5:
        return Observation(valid=False)
    # CARLA 0.9.16 semantic IDs: pedestrians/riders 12-13,
    # cars, trucks, buses, trains, motorcycles and bicycles 14-19.
    moving_classes = (tags >= 12) & (tags <= 19)
    # Static walls occupy large image regions. Sample on a coarser grid to
    # keep the existing low-resolution CPU/GPU budget.
    structures = np.zeros(tags.shape, dtype=bool)
    if body_z is not None:
        structures[::3, ::3] = np.isin(tags[::3, ::3], (3, 4, 5, 20, 28))
    foreground = moving_classes | (structures & (depth < 22.))

    if np.any(foreground & ~usable):
        return Observation(valid=False)
    rows, cols = np.where(foreground & (depth < 50))
    if not len(rows):
        return result
    d = depth[rows, cols]
    right = (2 * cols - width / 2) * d / focal
    up = (height / 2 - 2 * rows) * d / focal
    world = camera @ np.stack([d, right, up, np.ones_like(d)])
    ex, ey, yaw = pose
    co, si = math.cos(yaw), math.sin(yaw)
    dx, dy = world[0] - ex, -world[1] - ey
    x, y = dx * co + dy * si, dy * co - dx * si
    # Distance to a polyline, including its segment interiors on sparse paths.
    nearest = np.full(len(x), np.inf)
    along = np.zeros(len(x))
    labels = tags[rows, cols]
    human = (labels == 12) | (labels == 13)
    has_people = np.any(human)
    if has_people:
        lateral = np.zeros(len(x))
        heading = np.zeros(len(x))
    ax = ay = total = 0.
    for wx, wy in path:
        bx, by = (wx - ex) * co + (wy - ey) * si, (wy - ey) * co - (wx - ex) * si
        if not total and bx < 0:
            continue
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        if length < .05:
            continue
        u = np.clip(((x - ax) * dx + (y - ay) * dy) / length**2, 0, 1)
        squared = (x - ax - u * dx)**2 + (y - ay - u * dy)**2
        closer = squared < nearest
        if has_people:
            update = closer & human
            lateral[update] = ((y[update] - ay)*dx - (x[update] - ax)*dy) / length
            heading[update] = yaw + math.atan2(dy, dx)
        along[closer] = total + u[closer] * length
        nearest = np.minimum(nearest, squared)
        total += length
        ax, ay = bx, by
        if total > 45:
            break
    if not total:
        return Observation(valid=False)
    gap = along - front
    vehicles = (labels >= 14) & (labels <= 19)
    if body_z is not None:
        fixed = structures[rows, cols] & (world[2] >= body_z[0]) & (world[2] <= body_z[1])
        on_path = fixed & (nearest <= (half_width + .12)**2) & (x > 0)
        if np.any(on_path):
            result.structure = float(gap[on_path].min())
        # The physical nose also needs protection when a bad path points away.
        nose = fixed & (np.abs(y) <= half_width) & (x > 0) & (x < front + 2.5)
        if np.any(nose):
            result.structure = min(result.structure, float(np.min(x[nose]) - front))

    # Sweep the known vehicle footprint through turns. The extra margin covers
    # tracking error and front-corner swing on the project sedan.
    covered = nearest <= (half_width + .38)**2
    blocking = covered & vehicles
    if np.any(blocking):
        result.vehicle = float(gap[blocking].min())
        face = blocking & (gap < result.vehicle + .6)
        fx, fy = float(np.median(x[face])), float(np.median(y[face]))
        result.surface = ex + fx * co - fy * si, ey + fx * si + fy * co
    nearby = vehicles & (nearest <= (half_width + 1.25)**2) & (gap < 16)
    result.roadside = bool(np.any(nearby))
    if has_people:
        mask = np.zeros(tags.shape, dtype=np.uint8)
        mask[rows[human], cols[human]] = 1
        _, components = cv2.connectedComponents(mask)
        groups = components[rows[human], cols[human]]
        pixels = np.flatnonzero(human)
        people = []
        for group in np.unique(groups):
            indices = pixels[groups == group]
            indices = indices[np.argsort(d[indices])]
            # Touching silhouettes can belong to people at different depths.
            for idx in np.split(indices, np.flatnonzero(np.diff(d[indices]) > 1.) + 1):
                center = idx[np.argsort(lateral[idx])[len(idx)//2]]
                if x[center] <= 0 or nearest[center] > 12**2:
                    continue
                people.append(Person(float(np.median(world[0, idx])), -float(np.median(world[1, idx])),
                                     float(gap[idx].min()), float(lateral[center]),
                                     math.sqrt(nearest[idx].min()), float(heading[center])))
        result.people = tuple(people)
    return result

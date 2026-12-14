"""Depth-camera clearance along a proposed path, in ego body coordinates."""
import math
from collections import deque

import cv2
import numpy as np

from optical_merge import RangeTrack


# Dodge Charger body envelope including suspension travel, in metres.
ROOF_CLEARANCE = 1.80
HALF_LENGTH, HALF_WIDTH = 2.55, 1.12


class CrossingObjects:
    """Track compact depth silhouettes moving into the near driving corridor."""
    def __init__(self):
        self.history = deque(maxlen=9)

    def gap(self, stamp, surfaces, position, axes, speed):
        cell = .30
        near = surfaces[(surfaces[:, 0] > 2.) & (surfaces[:, 0] < 20.) &
                        (abs(surfaces[:, 1]) < 6.)]
        grid = np.zeros((61, 41), np.uint8)
        cells = np.floor((near - [2., -6.]) / cell).astype(int)
        grid[cells[:, 0], cells[:, 1]] = 1
        n, labels, stats, _ = cv2.connectedComponentsWithStats(grid, connectivity=8)
        centres = []
        for j in range(1, n):
            width, length = stats[j, 2:4] * cell
            if width > 1.5 or length > 1.5:
                continue
            cluster = near[labels[cells[:, 0], cells[:, 1]] == j]
            if len(cluster) >= 4:
                centres.append(np.median(cluster, axis=0))
        local = np.asarray(centres).reshape(-1, 2)
        world = local @ axes + position
        gap = math.inf
        for old_time, old_world in self.history:
            dt = stamp - old_time
            if not .3 <= dt <= .65 or not len(old_world):
                continue
            for point, now in zip(local, world):
                delta = now - old_world
                motion = delta[np.argmin(np.linalg.norm(delta, axis=1))] @ axes.T / dt
                if not .45 < np.linalg.norm(motion) < 3.5 or motion[1]*point[1] >= 0:
                    continue
                entry = max(0., abs(point[1])-HALF_WIDTH-.40) / max(.01, abs(motion[1]))
                if entry < min(2., .45 + (point[0]-HALF_LENGTH)/max(2.,speed)):
                    gap = min(gap, point[0]-HALF_LENGTH)
            break
        self.history.append((stamp, world))
        return gap


def body_returns(images, strip, views=None, min_z=.32, max_z=ROOF_CLEARANCE):
    surfaces = []
    for index,(image,mount) in enumerate(zip(images,strip.mounts)):
        if image is None or (views is not None and index not in views):
            continue
        d = image[::2, :]
        valid = np.isfinite(d) & (d > .18) & (d < 55.)
        x,y,z = mount[:3,:3] @ (strip.rays[:,valid]*d[valid]) + mount[:3,3,None]
        other = (abs(x) > HALF_LENGTH+.06) | (abs(y) > HALF_WIDTH+.10)
        mask = other & (z > min_z + .12*d[valid]/strip.f) & (z < max_z)
        surfaces.append(np.column_stack((x[mask], y[mask])))
    return np.concatenate(surfaces) if surfaces else np.empty((0,2))


def visible_stations(centers, normals, images, strip, views=None):
    """Check independent rays across the width at two bumper/window heights."""
    offsets = np.array([-.88, 0., .88])
    xy = centers[:,None,:] + offsets[None,:,None]*normals[:,None,:]
    xy = np.repeat(xy, 2, axis=1)
    heights = np.tile([.66,1.05], 3)
    probes = np.dstack((xy, np.broadcast_to(heights, xy.shape[:2]))).reshape(-1,3).T
    # Space occupied by our own body cannot contain a second vehicle.
    own = (abs(probes[0]) < HALF_LENGTH+.05) & (abs(probes[1]) < HALF_WIDTH+.05)
    seen = own.copy()
    for index,(image,mount) in enumerate(zip(images,strip.mounts)):
        if image is None or (views is not None and index not in views):
            continue
        x,y,z = mount[:3,:3].T @ (probes-mount[:3,3,None])
        h,w = image.shape
        u = np.rint((w-1)/2 + strip.f*y/np.maximum(.1,x)).astype(int)
        v = np.rint((h-1)/2 - strip.f*z/np.maximum(.1,x)).astype(int)
        valid = (x > .15) & (u >= 0) & (u < w) & (v >= 0) & (v < h)
        measured = image[v[valid],u[valid]]
        seen[valid] |= np.isfinite(measured) & (measured >= x[valid]-.45)
    return seen.reshape(-1,3,2).any(axis=2).sum(axis=1) >= 2


class JunctionExitWatch:
    """Look across both sides of the remaining connector before clearing it."""
    def __init__(self):
        self.clear_since = None
        self.last_frame = None
        self.history = deque(maxlen=10)

    def _hold(self, reason):
        self.clear_since = None
        return 0., reason

    def _crossing(self, t, position, axes, surfaces, path, horizon):
        # Associate visible groups of depth returns over time in a GNSS-fixed
        # frame. This also sees a person or bicycle crossing at an angle.
        reach = max(20.,min(36.,path[:,0].max()+2.))
        near = surfaces[(surfaces[:,0] > -5.) & (surfaces[:,0] < reach)
                        & (abs(surfaces[:,1]) < 26.)]
        cell = .45
        grid = np.zeros((math.ceil((reach+5.)/cell), 117), np.uint8)
        cells = np.floor((near - [-5.,-26.])/cell).astype(int)
        grid[cells[:,0],cells[:,1]] = 1
        n, labels, stats, _ = cv2.connectedComponentsWithStats(grid,connectivity=8)
        cluster_ids=labels[cells[:,0],cells[:,1]]
        fixed = near @ axes + position
        # Keep the individual surface observations, including long faces that
        # can split into apparently moving short segments as the car rotates.
        resolution = .08
        fixed_cells = np.floor(fixed/resolution).astype(np.int32)
        corner = fixed_cells.min(axis=0)-1 if len(fixed_cells) else np.zeros(2,np.int32)
        relative = fixed_cells-corner
        shape = relative.max(axis=0)+2 if len(relative) else (1,1)
        raster = np.zeros(shape,np.uint8)
        raster[relative[:,0],relative[:,1]] = 1
        support = cv2.dilate(raster,np.ones((3,3),np.uint8))
        objects = []
        for j in range(1,n):
            if max(stats[j,2:4])*cell > 8.5:
                continue
            selected = cluster_ids==j
            cloud = near[selected]
            if len(cloud)>=4:
                bounds = np.array([cloud.min(axis=0),cloud.max(axis=0)])
                points = fixed[selected]
                # Compute both bounds in the same frame on successive scans.
                center = .5*(points.min(axis=0)+points.max(axis=0))
                objects.append((center,bounds,points))
        world = np.array([c for c,_,_ in objects]).reshape(-1,2)
        prior = [scan for scan in self.history if .3<=t-scan[0]<=.65 and len(scan[1])]
        self.history.append((t,world,corner,support,axes[0].copy()))
        if not prior:
            return False
        old_time,previous,_,_,old_heading = prior[0]
        dt = t-old_time
        for center,bounds,points in objects:
            delta = center-previous
            motion = delta[np.argmin(np.linalg.norm(delta,axis=1))]/dt
            speed = np.linalg.norm(motion)
            if not .55 < speed < 24.:
                continue
            # Sweep the observed silhouette across the upcoming vehicle
            # footprint. The clearance horizon includes sensor/control lag.
            travel = np.arange(.15, horizon+.01, .15)[:,None]*(motion @ axes.T)
            future = path[None,:,:]-travel[:,None,:]
            distance = future - np.clip(future,bounds[0],bounds[1])
            if not np.any(np.sum(distance**2,axis=2) < (HALF_WIDTH+.45)**2):
                continue
            # A contracting silhouette can move its midpoint metres while
            # every observed surface, including the approaching edge, stays
            # fixed. Require two distinct registered scans to explain it.
            # Compact targets (e.g. people) retain the early motion veto.
            if (old_heading @ axes[0] > math.cos(math.radians(1.))
                    or np.ptp(points,axis=0).max()<1.4 or dt<.45
                    or prior[-1][0]-old_time<.14):
                return True
            pixels = np.unique(np.floor(points/resolution).astype(np.int32),axis=0)
            along = (pixels*resolution) @ (motion/speed)
            leading = along >= along.max()-.30
            for _,_,origin,seen,_ in (prior[0],prior[-1]):
                indices = pixels-origin
                inside = ((indices>=0) & (indices<seen.shape)).all(axis=1)
                matched = np.zeros(len(indices),bool)
                matched[inside] = seen[indices[inside,0],indices[inside,1]]
                if matched.mean()<.97 or not matched[leading].all():
                    return True
        return False

    def limit(self, t, position, axes, local_path, images, strip, surfaces, *,
              sight_start=HALF_LENGTH, side_distances=(2.2,4.,6.5,9.), horizon=2.5,
              motion_path=None):
        """Return permitted m/s and the reason from a synchronized depth frame."""
        if self.last_frame is not None and not 0.<t-self.last_frame<=.35:
            self.clear_since=None
            self.history.clear()
        self.last_frame=t
        groups = [[i for i,m in enumerate(strip.mounts) if sign*m[1,3]>.2 and sign*m[1,0]>.2]
                  for sign in (-1,1)]
        front = [i for i,m in enumerate(strip.mounts) if m[0,0]>.6]
        needed = {i for group in [*groups,front] for i in group}
        if (not all([*groups,front]) or any(i>=len(images) or images[i] is None or
                np.mean(np.isfinite(images[i]) & (images[i]>.15))<.5 for i in needed)):
            self.history.clear()
            return self._hold('depth camera unavailable')
        points = np.asarray(local_path).reshape(-1,2)
        points = np.vstack(([0.,0.],points[points[:,0]>.3]))
        arc = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        if len(points)<2:
            return self._hold('no visible exit direction')
        # Extend the exit tangent if the goal is just inside the connector;
        # the nose and the cross-traffic sightline still need clearance.
        direction=points[-1]-points[-2]
        reach=sight_start+6.5
        if arc[-1]<reach+1. and np.linalg.norm(direction)>.01:
            extension=reach+1.-arc[-1]
            points=np.vstack((points,points[-1]+extension*direction/np.linalg.norm(direction)))
            arc=np.r_[arc,arc[-1]+extension]
        stations=np.arange(HALF_LENGTH,reach+.06,.6)
        path=np.column_stack([np.interp(stations,arc,column) for column in points.T])
        tangent = np.gradient(path,axis=0)
        tangent /= np.maximum(.01,np.linalg.norm(tangent,axis=1)[:,None])
        normal=np.column_stack((-tangent[:,1],tangent[:,0]))
        near=surfaces[(surfaces[:,0]>0.) & (surfaces[:,0]<reach+2.) & (abs(surfaces[:,1])<12.)]
        blocked=any(np.count_nonzero(np.sum((near-p)**2,axis=1)<(HALF_WIDTH+.35)**2)>=3 for p in path)
        if self._crossing(t,position,axes,surfaces,path if motion_path is None else motion_path,horizon) or blocked:
            return self._hold('crossing or occupied path')
        if not visible_stations(path,normal,images,strip,front).all():
            return self._hold('forward view obstructed')
        # From each side inspect a continuous line from the near corridor to
        # approaching traffic. A roadside object cannot clear an unseen lane.
        sight_rows = np.flatnonzero(stations >= sight_start-.01)[1::4]
        for sign,views in zip((-1,1),groups):
            probes = path[sight_rows,None,:]+sign*np.asarray(side_distances)[None,:,None]*normal[sight_rows,None,:]
            normals = np.broadcast_to(tangent[sight_rows,None,:],probes.shape)
            seen=visible_stations(probes.reshape(-1,2),normals.reshape(-1,2),images,strip,views)
            if not seen.reshape(-1,len(side_distances)).all(axis=1).any():
                return self._hold('side view obstructed')
        if self.clear_since is None:
            self.clear_since=t
        if t-self.clear_since < .65:
            return 0., 'observing both sides'
        return 1.35, 'clear'


class BranchExitWatch(JunctionExitWatch):
    """Inspect the turning corridor and its left edge on a sole-entry branch."""
    def limit_turn(self, t, position, axes, local, images, strip, surfaces):
        left = [i for i,m in enumerate(strip.mounts) if m[1,3]<-.2 and m[1,0]<-.2]
        front = [i for i,m in enumerate(strip.mounts) if m[0,0]>.95 and abs(m[1,3])<.2]
        if self.last_frame is None or not 0.<t-self.last_frame<=.35:
            self.history.clear()
            self.clear_since=None
        self.last_frame=t
        if not left or not front or any(i>=len(images) or images[i] is None or
                np.mean(np.isfinite(images[i]) & (images[i]>.15))<.5 for i in left+front):
            self.history.clear()
            return self._hold('camera unavailable')
        points = np.vstack(([0.,0.],local[local[:,0]>.5]))
        arc = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        if arc[-1]<4.:
            return self._hold('unknown turn path')
        stations = np.arange(3.2,min(11.,arc[-1])+.01,.6)
        path = np.column_stack([np.interp(stations,arc,col) for col in points.T])
        tangent = np.gradient(path,axis=0)
        tangent /= np.maximum(.01,np.linalg.norm(tangent,axis=1))[:,None]
        normal = np.column_stack((-tangent[:,1],tangent[:,0]))
        if not visible_stations(path,normal,images,strip).all():
            return self._hold('turn path obscured')
        flank = np.array([[1.5,-2.4],[1.5,-3.6],[2.5,-2.4],[2.5,-3.6]])
        if not visible_stations(flank,np.tile([1.,0.],(4,1)),images,strip,left).all():
            return self._hold('left edge obscured')
        # Compare clearance at the same ground positions across exposures.
        # A rotating camera can make the centroid of a long stationary fence
        # move even though its distance to the turning path is unchanged.
        fixed_path=path@axes+position
        close=surfaces[(abs(surfaces[:,1])<20.) & (surfaces[:,0]>-8.) & (surfaces[:,0]<22.)]
        fixed=close@axes+position
        def clearance(points):
            if len(points)<3:
                return np.full(len(path),np.inf)
            return np.array([np.sqrt(np.partition(np.sum((points-p)**2,axis=1),2)[2])
                             for p in fixed_path])
        current=clearance(fixed)
        previous=[(stamp,cloud) for stamp,cloud in self.history if .18<=t-stamp<=.65]
        self.history.append((t,fixed))
        if (current < HALF_WIDTH+.55).any():
            return self._hold('occupied turn path')
        if len(previous)>=2 and previous[-1][0]-previous[0][0]>=.15:
            t0,first=previous[0]
            t1,last=previous[-1]
            d0,d1=clearance(first),clearance(last)
            valid=(current<6.) & np.isfinite(d0) & np.isfinite(d1)
            rate=(d1[valid]-current[valid])/(t-t1)
            approaching=(d0[valid]-d1[valid]>.45*(t1-t0)) & (rate>.55)
            if np.any(approaching & (current[valid]-rate*1.8<HALF_WIDTH+.45)):
                return self._hold('traffic approaching turn path')
        if self.clear_since is None:
            self.clear_since=t
        return (12./3.6,'clear') if t-self.clear_since>=.4 else (0.,'observing')


class UnsignalizedStraightWatch:
    """Approach an optically identified unsigned connector and yield on both sides."""
    def __init__(self):
        self.sight = JunctionExitWatch()
        self.openings = None
        self.entered = False

    def _flanks_visible(self, tangent, images, strip):
        """Recheck the space immediately beside the rear and front corners."""
        normal=np.array([-tangent[1],tangent[0]])
        centres=np.array([-HALF_LENGTH,-1.,1.,HALF_LENGTH])[:,None]*tangent
        for sign in (-1,1):
            views=[i for i,m in enumerate(strip.mounts) if sign*m[1,3]>.2 and sign*m[1,0]>.2]
            probes=centres[:,None,:]+sign*np.array([2.2,4.,6.5])[None,:,None]*normal
            seen=visible_stations(probes.reshape(-1,2),np.broadcast_to(tangent,probes.shape).reshape(-1,2),
                                  images,strip,views)
            if not seen.all():
                return False
        return True

    def _side_openings(self, entry, direction, length, progress, extent, position, axes, images, strip):
        # A T's access road can be well inside the connector. Search its
        # length for a vehicle-width opening rather than looking into the
        # nearest wall. Remember only the location of previously observed
        # openings; their traffic and visibility are measured afresh.
        stations=np.linspace(0.,length,max(3,math.ceil(length/1.25)+1))
        if self.openings is None:
            self.openings=np.zeros((2,len(stations)),bool)
        remaining=stations>=progress-extent-1.25
        nearby=remaining & (stations<=progress+32.)
        if not nearby.any():
            return False, 'unseen side road'
        centres=(entry + stations[nearby,None]*direction-position) @ axes.T
        tangent=direction @ axes.T
        normal=np.array([-tangent[1],tangent[0]])
        offsets=np.array([2.2,4.,6.5,9.,13.,18.])
        past_opening=False
        for side,sign in enumerate((-1,1)):
            views=[i for i,m in enumerate(strip.mounts) if sign*m[1,3]>.2 and sign*m[1,0]>.2]
            probes=centres[:,None,:]+sign*offsets[None,:,None]*normal
            seen=visible_stations(probes.reshape(-1,2),np.broadcast_to(tangent,probes.shape).reshape(-1,2),
                                  images,strip,views)
            live=np.zeros(len(stations),bool)
            live[nearby]=seen.reshape(-1,len(offsets)).all(axis=1)
            # Adjacent rows must be continuously visible across the mouth.
            pairs=live[:-1] & live[1:]
            measured=live & (np.r_[False,pairs] | np.r_[pairs,False])
            self.openings[side] |= measured
            known=self.openings[side]
            if not known.any():
                return False, 'side view obstructed'
            pending=np.flatnonzero(known & remaining)
            if not len(pending):
                past_opening=True
                continue  # rear has cleared all previously observed access on this side
            for group in np.split(pending,np.flatnonzero(np.diff(pending)>1)+1):
                if not live[group].any():
                    return False, 'side view obstructed'
        return True, 'past side openings' if past_opening else 'clear'

    def limit(self, t, position, axes, entry, exit_point, images, strip, surfaces):
        entry, end = np.asarray(entry), np.asarray(exit_point)
        direction = end - entry
        length = np.linalg.norm(direction)
        if length < .5:
            return 0., 'unknown crossing direction'
        direction = direction / length
        extent = HALF_LENGTH*abs(axes[0] @ direction) + HALF_WIDTH*abs(axes[1] @ direction)
        if (position-end) @ direction > extent+.35:
            return math.inf, 'cleared'
        # Range to the nearest edge of the connector along the preplanned
        # driving corridor. The two depth views establish whether it is clear.
        start_distance = (entry-position) @ direction
        bumper_gap = start_distance-extent
        along = np.arange(1.,27.)
        route = entry + (along-start_distance)[:,None]*direction
        local = (route-position) @ axes.T
        # Inspect the mouths at the connector itself on approach, then continue
        # scanning across the next part of the path as the car traverses it.
        look = float(np.clip(start_distance,HALF_LENGTH,12.))
        progress=-start_distance
        # Watch moving surfaces ahead and alongside while the tail is still
        # in a conflict area, including traffic moving toward a farther mouth.
        conflict_s=np.arange(max(-extent, -progress-1.),
                             max(10.,min(32.,length-progress+extent))+1.,.6)
        conflict_path=(entry+(progress+conflict_s)[:,None]*direction-position) @ axes.T
        speed, reason = self.sight.limit(t,position,axes,local,images,strip,surfaces,
                                         sight_start=look,side_distances=(2.2,4.,6.5),
                                         horizon=3.,motion_path=conflict_path if len(conflict_path) else None)
        if reason in ('depth camera unavailable','no visible exit direction'):
            return 0., reason
        if progress>=length and self.entered:
            # The car is already leaving a connector it entered on measured
            # clearance. Still guard the rear as it passes the side road. A
            # retaining wall ahead can hide the old mouth's distant sightline.
            if not self._flanks_visible(direction @ axes.T,images,strip):
                self.sight.clear_since=None
                return 0.,'exit flank obstructed'
            return (1.35,'clearing rear') if speed>0. else (0.,reason)
        if len(conflict_path):
            visible,side_status=self._side_openings(entry,direction,length,progress,extent,
                                                    position,axes,images,strip)
            if not visible and reason in ('clear','observing both sides'):
                self.sight.clear_since=None
                speed,reason=0.,side_status
            elif speed>0. and side_status=='past side openings':
                return 1.8,side_status
        if speed>0.:
            self.entered |= progress >= -extent
            return 3.5, 'clear'
        # Approach a visibility restriction or traffic smoothly. Stop before
        # the bumper enters, and keep evaluating the cameras while stationary.
        braking = math.sqrt(2.4*max(0.,bumper_gap-1.2))
        return min(4.2,braking), reason


class CrossingWatch:
    def __init__(self):
        self.track = RangeTrack()
        self.clear_since = None
        self.waiting = False
        self.yielded = False
        self.joined = False
        self.last_frame = None
        self.boundary_anchor = None
        self.boundary_since = None
        self.verified_face = None
        self.verified_tall = False
        self.motion = JunctionExitWatch()

    def _road_end(self,t,position,axes,origin,tangent,lateral,across,along,gap,images,strip,views):
        """Prove an extended stationary face closes the extrapolated incoming lane."""
        candidate=None
        if 12. <= gap <= 39.:
            mask=(abs(across)<=10.5) & (abs(along+gap+.75)<3.2)
            indices=np.floor(across[mask]+10.5).astype(int).clip(0,20)
            distances=along[mask]
            medians=np.array([np.median(distances[indices==j]) if np.count_nonzero(indices==j)>=3
                              else np.nan for j in range(21)])
            offsets=np.arange(-10.,11.)
            valid=np.isfinite(medians)
            if valid.sum()>=19:
                slope,intercept=np.polyfit(offsets[valid],medians[valid],1)
                fit=valid & (abs(medians-slope*offsets-intercept)<.30)
                if (abs(slope)<.32 and fit[0] and fit[-1] and fit.sum()>=19
                        and not np.any(~fit[:-1] & ~fit[1:])):
                    slope,intercept=np.polyfit(offsets[fit],medians[fit],1)
                    # Two walls beside a driveway and a waiting car between
                    # them can appear coplanar in coarse bins. Require actual
                    # closely spaced returns across the centre and both sides.
                    face=(abs(across)<4.8) & (abs(along-(intercept+slope*across))<.23)
                    gaps=np.diff(np.r_[-4.8,np.sort(across[face]),4.8])
                    if gaps.max()<=.75:
                        # A van in a narrow driveway may fill the opening at
                        # bumper height. If the fence rises above a vehicle
                        # on either side, require its upper face to continue
                        # through the opening too.
                        upper=body_returns(images,strip,views,2.,3.2)-origin
                        x=upper @ lateral
                        upper_face=x[abs(upper @ tangent - slope*x-intercept)<.28]
                        coverage,_=np.histogram(upper_face,bins=np.arange(-6.5,7.))
                        tall=(np.count_nonzero(coverage[:5]>=2)>=4
                              and np.count_nonzero(coverage[-5:]>=2)>=4)
                        central=upper_face[abs(upper_face)<2.5]
                        if not tall or np.diff(np.r_[-2.5,np.sort(central),2.5]).max()<=.75:
                            candidate=slope,intercept,tall
        if candidate is None:
            self.boundary_anchor=self.boundary_since=None
            return None
        slope,intercept,_=candidate
        center=(origin+tangent*intercept) @ axes+position
        normal=(tangent-slope*lateral) @ axes / math.hypot(1.,slope)
        # On a rotating car the position on the fence can slide along its
        # length. Compare plane normals and perpendicular displacement in GNSS
        # coordinates, not raw depth from a moving camera.
        if (self.boundary_anchor is None or normal @ self.boundary_anchor[1]<.995
                or abs((center-self.boundary_anchor[0]) @ normal)>.28):
            self.boundary_anchor=center,normal
            self.boundary_since=t
        return candidate if t-self.boundary_since>=1. else None

    def _reobserve_face(self,position,axes,origin,tangent,lateral,lane,station,finishing,images,strip,views):
        """Reobserve the middle of a finite, previously verified boundary while turning."""
        if self.verified_face is None:
            return None
        anchor,world_normal,verified_position=self.verified_face
        if np.linalg.norm(position-verified_position)<.65:
            return None
        normal=world_normal @ axes.T
        alignment=tangent @ normal
        if alignment<.94:
            return None
        intercept=((anchor-position) @ axes.T-origin) @ normal/alignment
        if not -40.<intercept<-12.:
            return None
        slope=-(lateral @ normal)/alignment
        current_center=(origin+intercept*tangent) @ axes+position
        if np.linalg.norm(current_center-anchor)>5.:
            return None  # the next 8 m must be inside the original 20 m span
        # A partial view can reconfirm a surveyed barrier, never create one.
        close=abs(station-intercept-slope*lane)<.23
        hits,_=np.histogram(lane[close],bins=np.arange(-5.5,6.))
        consistent=hits>=2
        if not consistent[4:7].all():
            return None
        if not finishing and not any(consistent[i:i+9].all() for i in range(3)):
            return None
        if finishing:
            center=lane[close & (abs(lane)<1.5)]
            if np.diff(np.r_[-1.5,np.sort(center),1.5]).max()>.75:
                return None
            if self.verified_tall:
                upper=body_returns(images,strip,views,2.,3.2)-origin
                x=upper@lateral
                support=x[(abs(x)<1.5) & (abs(upper@tangent-slope*x-intercept)<.28)]
                if np.diff(np.r_[-1.5,np.sort(support),1.5]).max()>.75:
                    return None
        return slope,intercept

    def _exit_corridor_clear(self,origin,tangent,lateral,images,strip,surfaces):
        # The left views inspect the incoming lane. The bumper camera looks
        # down the lane we are entering, including the front passenger corner.
        front=[i for i,m in enumerate(strip.mounts) if m[0,0]>.95 and abs(m[1,3])<.2]
        if not front or any(i>=len(images) or images[i] is None or
                            np.mean(np.isfinite(images[i]) & (images[i]>.15))<.5 for i in front):
            return False
        center=origin-tangent*(origin@tangent)
        ahead=center+np.arange(4.,8.1,.5)[:,None]*tangent
        if not visible_stations(ahead,np.broadcast_to(lateral,ahead.shape),images,strip,front).all():
            return False
        cloud=np.vstack((surfaces,body_returns(images,strip,front)))
        delta=cloud-center
        conflict=(abs(delta@lateral)<HALF_WIDTH+.35) & (delta@tangent>0.) & (delta@tangent<8.5)
        return np.count_nonzero(conflict)<3

    def limit(self, t, position, axes, route_exit, direction, images, strip):
        # The calibrated left front, flank and quarter views follow traffic
        # from the left throughout the rotation. A missing side frame vetoes entry.
        if self.last_frame is not None and not 0. < t-self.last_frame <= .35:
            self.clear_since=None
            self.track=RangeTrack()
            self.boundary_anchor=self.boundary_since=None
            self.verified_face=None
            self.motion.history.clear()
        self.last_frame=t
        views = [i for i,m in enumerate(strip.mounts) if m[1,3]<-.2 and m[1,0]<-.2]
        if not views or any(i>=len(images) or images[i] is None or
                            np.count_nonzero(np.isfinite(images[i]) & (images[i]>.15)) < images[i].size*.5
                            for i in views):
            self.clear_since=None
            self.boundary_anchor=self.boundary_since=None
            self.verified_face=None
            self.motion.history.clear()
            return 0., 'left camera unavailable'
        surfaces=body_returns(images,strip,views)
        # Extend the intended outbound direction back toward approaching traffic.
        # This specifies where to look. Only depth returns can indicate traffic.
        tangent = direction @ axes.T
        lateral = np.array([-tangent[1], tangent[0]])
        origin = (route_exit-position) @ axes.T
        # Measure arrival at our projected merge point. The route exit can
        # be several vehicle lengths downstream of the first contact point.
        origin = origin + tangent * min(0., 3. - origin @ tangent)
        offsets = np.arange(-43., 4., 1.5)
        centers = origin + offsets[:,None]*tangent
        normals = np.broadcast_to(lateral, centers.shape)
        seen = visible_stations(centers,normals,images,strip,views)
        relative = surfaces-origin
        lane = relative @ lateral
        station = relative @ tangent
        within=(abs(lane)<1.45) & (station>-44.) & (station<4.)
        # Reject isolated depth pixels. Use the nearest occupied bin, including
        # the vehicle's trailing body until it has passed the exit.
        def nearest(in_lane):
            counts,_=np.histogram(station[in_lane],bins=np.arange(-45.,6.,1.5))
            occupied=np.flatnonzero(counts>=3)
            return max(0.,45.-1.5*(occupied[-1]+1)) if len(occupied) else math.inf
        gap=nearest(within)
        survey=self._road_end(t,position,axes,origin,tangent,lateral,lane,station,gap,images,strip,views)
        boundary=survey[:2] if survey is not None else None
        # Near the outbound centre the left cameras rotate out of view of
        # the ends of a surveyed fence. Require a current return across the
        # lane itself and a separate unobstructed view down the exit.
        finishing=(self.verified_face is not None and tangent[0]>=.89 and abs(origin@lateral)<.75)
        if boundary is None:
            boundary=self._reobserve_face(position,axes,origin,tangent,lateral,lane,station,
                                          finishing,images,strip,views)
        horizon=39.
        nearby_risk=False
        if boundary is not None:
            slope,intercept=boundary
            # Remove only the fence face and returns behind it. A stopped
            # vehicle in front, even close to the fence, still occupies the lane.
            foreground=station>slope*lane+intercept+.30
            gap=nearest(within & foreground)
            horizon=min(horizon,-intercept-.35)
            turn_path=np.vstack((np.linspace([HALF_LENGTH,0.],origin,8),
                                 origin+np.arange(1.,6.)[:,None]*tangent))
            returns=surfaces[foreground]
            occupied=any(np.count_nonzero(np.linalg.norm(returns-p,axis=1)<HALF_WIDTH+.30)>=3
                         for p in turn_path)
            nearby_risk=self.motion._crossing(t,position,axes,returns,turn_path,3.) or occupied
        else:
            self.motion.history.clear()
        closing, tracked = self.track.update(t,gap)
        # A briefly level range can be a changing silhouette or the next
        # vehicle behind an occluding one. The immediate conflict zone
        # remains occupied regardless of its estimated closing rate.
        risk = (nearby_risk or gap < 20. or (gap < 39. and not tracked)
                or gap < 7. + 6.*max(0.,closing)
                or (boundary is not None and gap<horizon and closing>=-.5))
        # Six seconds for a 6 m/s vehicle to reach us, plus a front bumper.
        # An intervening vehicle cannot certify the lane behind it is empty.
        required = (offsets >= -horizon) & (offsets <= -4.)
        visible = bool(np.all(seen[required]))
        edge = abs(origin @ lateral) - (HALF_LENGTH*abs(lateral[0]) + HALF_WIDTH*abs(lateral[1])) - 1.65
        # Once aligned on the outbound lane, longitudinal following takes over.
        extent=HALF_LENGTH*abs(lateral[0])+HALF_WIDTH*abs(lateral[1])
        aligned = tangent[0] > .96 and abs(origin@lateral)+extent <= 1.65
        if finishing and not self.joined and not self._exit_corridor_clear(
                origin,tangent,lateral,images,strip,surfaces):
            self.clear_since=None
            return 0., 'outbound view occupied or obstructed'
        if aligned:
            self.joined=True
        if self.joined:
            self.waiting = False
            return math.inf, 'joined'
        if risk or not visible:
            self.clear_since = None
        elif self.clear_since is None:
            self.clear_since = t
        self.waiting = risk
        if risk:
            self.yielded = True
        # Once a vehicle has crossed our sightline, reacquire continuously:
        # a short glimpse off its rear corner cannot reveal a following car.
        clear_window=2.75 if self.yielded else .65
        if self.clear_since is not None and t-self.clear_since >= clear_window:
            if boundary is not None:
                if survey is not None and self.verified_face is None:
                    anchor,normal=self.boundary_anchor
                    self.verified_face=anchor.copy(),normal.copy(),position.copy()
                    self.verified_tall=survey[2]
                source='surveyed' if survey is not None else 'reobserved'
                return (1.2 if edge>-.6 else 2.),f'bounded-clear {source} stationary face at {-intercept:.1f} m'
            return (1.45 if edge > -.6 else 2.8), 'clear'
        status = (f'traffic gap={gap:.1f} closing={closing:.1f}' if risk else
                  f'inspecting visible={int(seen[required].sum())}/{int(required.sum())}')
        # Approach slowly for sight and hold the bumper outside the merge lane.
        # Reserve a full metre for range/heading uncertainty and the braking
        # transient. Never creep into the lane while a new gap is unconfirmed.
        return min(1.2, math.sqrt(1.4*max(0.,edge-1.2))), status

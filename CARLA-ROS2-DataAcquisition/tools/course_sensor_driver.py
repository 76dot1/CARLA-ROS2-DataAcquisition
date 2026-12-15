"""Continuous navigation on a frozen itinerary, with onboard-only perception."""
import math

import numpy as np

from collision_avoidance_system.rgb_signal import SignalTracker, find_signal
from collision_avoidance_system.stop_line_camera import painted_bar
from collision_avoidance_system.unsigned_sign_camera import UnsignedSignTracker
from optical_merge import RangeTrack, rear_clearance
from course_clearance import BranchExitWatch, CrossingObjects, CrossingWatch, JunctionExitWatch, UnsignalizedStraightWatch, HALF_LENGTH, HALF_WIDTH, body_returns, visible_stations


def lane_center_offset(points, idx, target_tangent):
    """Signed perpendicular spacing between two directed route lane centres.

    A lateral planner link can also span several metres longitudinally. On a
    bend that displacement lies along the bisector of the endpoint tangents.
    Projecting on its normal cancels the longitudinal component.
    """
    delta = points[idx] - points[idx + 1]
    target_length = np.linalg.norm(target_tangent)
    if target_length < .001:
        return 0.
    target = target_tangent / target_length
    normal = np.array([-target[1], target[0]])
    for previous in reversed(points[:idx]):
        incoming = points[idx] - previous
        length = np.linalg.norm(incoming)
        if length < .01:
            continue
        source = incoming / length
        alignment = source @ target
        if alignment > 0.:
            # For parallel circular arcs this equals the difference in radii.
            normal = (normal + np.array([-source[1], source[0]])) / (1. + alignment)
        break
    return float(delta @ normal)


class CourseDriver:
    def __init__(self, points, junctions, changes, origin, projection, *, initial_section=None, branch_exits=()):
        self.points = np.asarray(points)
        self.station = np.r_[0., np.cumsum(np.linalg.norm(np.diff(self.points, axis=0), axis=1))]
        self.junctions = list(junctions)
        self.branch_exits = frozenset(branch_exits)
        self.initial_section = initial_section
        self.exit_watch = None
        self.initial_exit_cleared = False
        self.changes = list(changes)
        self.origin = origin
        self.projection = projection
        self.position = None
        self.index = 0
        self.merge = None
        self.watch = None
        self.cross_status = None
        self.green_entries = {}
        self.unsigned_entries = set()
        self.merged = []
        self.deferred_merges = set()
        self.blend = None
        self.signal = SignalTracker()
        self.junction = self.line_point = self.pending_line = None
        self.permitted = False
        self.reason = 'initializing'
        self.trim = .28
        self.steer = 0.
        self.clear_since = None
        self.last = None
        self.hold_until = -1.
        self.emergency_range = None
        self.hazard_until = -math.inf
        self.hazards = False
        self.previous_range = math.inf
        self.follow_track = RangeTrack()
        self.crossing_objects = CrossingObjects()
        self.finished = self.at_goal = False
        self.blink = None

    def exit_tangent(self, end):
        """Use the outgoing lane, stopping before any later lateral link."""
        last=min(end+5,len(self.points)-1)
        last=min([last]+[index for index,_ in self.changes if end<=index<=last])
        first=end
        while first>0 and np.linalg.norm(self.points[last]-self.points[first])<2.:
            first-=1
        vec=self.points[last]-self.points[first]
        return vec/max(.01,np.linalg.norm(vec))

    def localize(self, lat, lon, compass):
        self.position = self.projection @ (np.array([lat, lon])-self.origin)
        yaw = compass - math.pi/2
        self.axes = np.array([[math.cos(yaw), math.sin(yaw)], [-math.sin(yaw), math.cos(yaw)]])

    def check_initial_position(self):
        # A goal-only selection may have snapped to a nearby lane. Establish
        # which side of the entrance the whole car occupies from its first fix.
        point, direction = np.asarray(self.initial_section)
        self.initial_section = None
        if not self.junctions or self.junctions[0][0] != 0:
            return
        path = self.points[1:] - self.points[0]
        forward = path[np.linalg.norm(path,axis=1)>.5]
        if not len(forward):
            return
        tangent = forward[0] / np.linalg.norm(forward[0])
        displacement = self.position-self.points[0]
        if np.linalg.norm(displacement)>3. or self.axes[0] @ tangent<.85:
            return
        body_extent=HALF_LENGTH*abs(self.axes[0] @ direction)+HALF_WIDTH*abs(self.axes[1] @ direction)
        if (self.position-point) @ direction > body_extent+.35:
            self.exit_watch=JunctionExitWatch()
            print('START already inside first junction; observing cross traffic on both sides',flush=True)

    def obstacle_gap(self, surfaces, path):
        for pt in path:
            delta = surfaces - pt
            if np.count_nonzero(np.einsum('ij,ij->i',delta,delta) < 1.25**2) >= 4:
                return np.hypot(*pt)-2.55
        return math.inf

    def merge_control(self, t, dt, side, idx, depths, strip, speed, surfaces,
                      approach_limit=math.inf, crossing_gap=math.inf):
        if self.merge is None:
            self.merge = 'observe'
            self.return_pending = False
            self.finishing_with_rear = False
            self.front_track, self.rear_track = RangeTrack(), RangeTrack()
            self.clear_since = self.blend = None
            self.source_front, self.source_rear = RangeTrack(), RangeTrack()
        exit_idx = next((a for a,_,_ in self.junctions if a>idx),len(self.points)-1)
        if len(self.changes)>1:
            exit_idx=min(exit_idx,self.changes[1][0])
        target = self.points[idx+1:exit_idx+1]
        # The preloaded target lane supplies the intended corridor. Register it
        # against ego GNSS for each new synchronized set of camera exposures.
        lengths = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(target,axis=0),axis=1))]
        if len(lengths)<2 or lengths[-1]<1.:
            self.reason='insufficient longitudinal space for lane change'
            return 0.,1.,self.steer
        def at(s):
            s = np.atleast_1d(s)
            result = np.column_stack([np.interp(s,lengths,target[:,n]) for n in (0,1)])
            before = np.flatnonzero(lengths>.5)[0]
            result += np.minimum(s,0.)[:,None]*(target[before]-target[0])/lengths[before]
            penultimate = np.flatnonzero(lengths<lengths[-1]-.5)[-1]
            end_tangent=(target[-1]-target[penultimate])/(lengths[-1]-lengths[penultimate])
            result+=np.maximum(s-lengths[-1],0.)[:,None]*end_tangent
            return result
        station = lengths[np.argmin(np.linalg.norm(target-self.position,axis=1))]
        start_tangent = at(1.)[0]-at(0.)[0]
        if station == 0.:
            station = min(0.,(self.position-target[0]) @ start_tangent)
        offsets = np.arange(-34.,21.,1.5)
        samples = at(station+offsets)
        diffs = at(station+offsets+1.)-at(station+offsets-1.)
        directions = diffs/np.maximum(.01,np.linalg.norm(diffs,axis=1)[:,None])
        normals = np.column_stack((-directions[:,1],directions[:,0])) @ self.axes.T
        centers = (samples-self.position) @ self.axes.T
        close = surfaces[(abs(surfaces[:,0])<40.) & (abs(surfaces[:,1])<15.)]
        def clearance(lane_centers, front_tracker, rear_tracker):
            visible = visible_stations(lane_centers,normals,depths,strip)
            front = back = math.inf
            hits = np.zeros(len(offsets),dtype=bool)
            for j,(center,normal) in enumerate(zip(lane_centers,normals)):
                relative = close-center
                tangent = np.array([normal[1],-normal[0]])
                inside = (abs(relative @ normal)<1.46) & (abs(relative @ tangent)<.9)
                if inside.sum() < 3:
                    continue
                hits[j] = True
                x = close[inside,0]
                if (x>=0.).any():
                    front=min(front,float(x[x>=0.].min())-2.55)
                if (x<=0.).any():
                    back=min(back,float(-x[x<=0.].max())-2.55)
            front_rate, front_track = front_tracker.update(t,front)
            rear_rate, rear_track = rear_tracker.update(t,back)
            required = (offsets>=-min(30.,back+3.)) & (offsets<=min(17.,front+3.))
            covered = bool(np.all((visible|hits)[required]))
            front_safe=(front_track or front>16.) and front>3.+max(0.,front_rate)*2.
            rear_safe=(rear_track or back>27.) and back>rear_clearance(speed)+.4+2.5*max(0.,rear_rate)
            return covered and front_safe and rear_safe, front, back, rear_rate, rear_track, covered, front_safe, rear_safe

        safe,front,back,rear_rate,rear_track,covered,front_safe,rear_safe = clearance(centers,self.front_track,self.rear_track)
        prev = self.merge
        tangent = (at(station+1.)-at(station-1.))[0]
        tangent /= max(.01,np.linalg.norm(tangent))
        normal = np.array([-tangent[1],tangent[0]])
        lateral = (self.position-at(station)[0]) @ normal
        source_offset = lane_center_offset(self.points,idx,start_tangent)
        # The split between parallel lane centres is the shared lane boundary.
        # Check vehicle corners in that frame before considering a rear-gap veto.
        half_lane=abs(source_offset)*.5
        cross_heading=abs(self.axes[0] @ normal)
        body_span=HALF_WIDTH*abs(self.axes[0] @ tangent)+HALF_LENGTH*cross_heading
        in_target=abs(lateral)+body_span <= half_lane and self.axes[0] @ tangent>.92
        in_source=abs(lateral-source_offset)+body_span <= half_lane and self.axes[0] @ tangent>.92
        source_safe, *_ = clearance(centers+normals*source_offset,self.source_front,self.source_rear)
        # A distant return can jump between surfaces as the camera rotates.
        # Hold lateral position while fitting the new track. A close return or
        # a confirmed unsafe approach must still veto the manoeuvre promptly.
        reacquire_rear=(covered and front_safe and not rear_safe and not rear_track
                        and back>max(8.,rear_clearance(speed)+3.))
        # Once nearly in lane, compare the time for the trailing corner to
        # clear the divider with the camera-measured closing rear gap. A new
        # lane entry still requires the full observation interval and gap.
        finish_in_target = False
        if (self.merge=='merge' and not self.return_pending and not in_target and
                covered and front_safe and not rear_safe and rear_track and
                abs(lateral)<min(HALF_WIDTH,half_lane) and self.axes[0] @ tangent>.95):
            from_source=math.copysign(1.,source_offset)
            across_speed=-from_source*(self.axes[0] @ normal)*speed
            overhang=from_source*lateral+body_span-half_lane
            if across_speed>.15 and overhang>=0.:
                clear_time=.6+(overhang+.2)/across_speed
                # Allow for the observation/steering lag and further rear
                # acceleration while finishing. Reevaluate at every frame.
                predicted=back-max(0.,rear_rate)*clear_time-clear_time**2
                # The observed gap must still meet the ordinary following
                # distance. Until the corner is across, retain a bumper
                # buffer under closure; reversing would prolong the overlap.
                finish_in_target=(back>rear_clearance(speed)+.4 and predicted>2.4)
        if (not safe and not in_target and not finish_in_target and rear_track and
                math.isfinite(back) and rear_rate>.5 and not rear_safe and idx not in self.deferred_merges):
            self.deferred_merges.add(idx)
            print(f'LANE {side} yielding to camera rear range {back:.1f} m, closing {rear_rate:.1f} m/s, '
                  f'GNSS {speed*3.6:.1f} km/h, transverse speed {-(self.axes[0] @ normal)*speed*math.copysign(1.,source_offset):.2f} m/s',flush=True)
        if finish_in_target and not self.finishing_with_rear:
            print(f'LANE finishing {side}: rear {back:.1f} m closing {rear_rate:.1f} m/s, '
                  f'divider clearance in {clear_time:.2f} s, predicted rear gap {predicted:.1f} m',flush=True)
        self.finishing_with_rear=finish_in_target
        # Brake for a lead vehicle or pedestrian instead of swerving back when
        # most of the ego is already across and its rear approach is clear.
        forward_blocked=covered and abs(lateral)<half_lane and front>0. and rear_safe and not safe
        if in_target:
            self.merged.append(self.changes.pop(0))
            self.merge='settled'
            self.return_pending=False
        elif not safe and not finish_in_target:
            self.clear_since = None
            if self.merge in ('merge','hold') and (forward_blocked or reacquire_rear):
                self.merge='hold'
                if forward_blocked:
                    crossing_gap=min(crossing_gap,front)
            elif self.merge in ('merge','hold'):
                self.return_pending=True
        elif self.clear_since is None:
            self.clear_since=t
        # A blocked source can pause a return. A newly open target must not
        # reverse the lateral command while the vehicle still straddles lanes.
        returned=self.return_pending and in_source
        if returned:
            self.return_pending=False
            self.merge='observe'
            self.clear_since=t if safe else None
        elif self.return_pending:
            self.merge='return' if source_safe else 'hold'
        if not self.return_pending and self.merge in ('observe','hold') and safe and t-self.clear_since>=.5:
            self.merge='merge'
            self.blend=(station,lateral,min(21.,max(9.,(lengths[-1]-station-3.)*.85)))
        look = 4.+.65*speed
        offset=source_offset
        if self.merge=='settled':
            offset=0.
        if self.merge=='hold':
            offset=lateral
        if self.merge=='merge':
            u=np.clip((station+look-self.blend[0])/self.blend[2],0.,1.)
            offset=self.blend[1]*(1.-u**3*(10.-15.*u+6.*u*u))
        goal = at(station+look)[0]+normal*offset
        aim=(goal-self.position) @ self.axes.T
        desired=math.atan2(5.8*aim[1],max(2.,aim@aim))/math.radians(70)
        self.steer+=float(np.clip(np.clip(desired,-.42,.42)-self.steer,-.30*dt,.30*dt))
        state=self.merge
        if state=='settled':
            self.merge=None
        self.blink=None if state=='settled' else side
        self.reason=(f'merge {side} {state} camera front={front:.1f} rear={back:.1f} '
                     f'closing={rear_rate:.1f} coverage={covered} lane_offset={lateral:.2f} '
                     f'body_margin={half_lane-abs(lateral)-body_span:.2f}')
        if prev != state:
            print('LANE',self.reason,flush=True)
            if returned:
                print(f'LANE back in source: centre error={abs(lateral-source_offset):.2f} m, '
                      f'body clearance={half_lane-abs(lateral-source_offset)-body_span:.2f} m, '
                      f'GNSS speed={speed*3.6:.1f} km/h',flush=True)
        # During an abort the car is between the two centre lines. Protect its
        # actual nose and the curved path to the steering target on every frame.
        s=np.arange(2.55, max(9.,2.55+speed*1.6), .45)
        curvature=2.*aim[1]/max(2.,aim@aim)
        arc=np.column_stack((s*np.sinc(curvature*s/np.pi),
                             .5*curvature*s**2*np.sinc(curvature*s/(2*np.pi))**2))
        gap=min(crossing_gap,self.obstacle_gap(surfaces,arc))
        runway=lengths[-1]-station
        # A small final alignment is possible up to the front-bumper limit.
        # Reserving a full four metres here could pin one rear corner to the
        # divider forever. The RGB stop line and optical leads still apply.
        aligning=(state=='merge' and safe and abs(lateral)<HALF_WIDTH
                  and self.axes[0] @ tangent>.95 and body_span-half_lane+abs(lateral)<.5)
        end_margin=HALF_LENGTH+.25 if aligning else 4.
        speed_limit=min(25./3.6,math.sqrt(2.*max(0.,runway-end_margin)))
        if state == 'observe' or (state == 'hold' and in_source):
            # Reserve space for a retry only once the vehicle is in its own lane.
            reserve=min(27.,max(7.,lengths[-1]*.55))
            speed_limit=min(speed_limit,14./3.6,math.sqrt(2.4*max(0.,runway-reserve)))
        elif state in ('return','hold'):
            # Steering back across a divider requires forward motion. The
            # junction limit, real end of the lane and obstacle brakes still apply.
            speed_limit=min(speed_limit,10./3.6)
        elif runway<30.:
            speed_limit=min(speed_limit,12./3.6)
        return self.follow(t,dt,gap,speed,min(approach_limit,speed_limit))

    def signal_limit(self, t, rgb, a, turn, reading):
        i = self.index
        confirmed = self.signal.update(a, round(t*1000), t, t, reading)
        green = confirmed and (confirmed.left if turn=='left' else confirmed.through=='green')
        stripe = painted_bar(rgb,90.)
        if stripe:
            point = self.position + (stripe[0]+2.)*self.axes[0]
            if (self.pending_line is not None and 0. < t-self.line_stamp <= .35
                    and np.linalg.norm(point-self.pending_line)<1.):
                if self.line_point is None or np.linalg.norm(point-self.line_point)<1.5:
                    self.line_point=point
            self.pending_line=point
            self.line_stamp=t
        else:
            self.pending_line=None
        line_gap = (math.inf if self.line_point is None else
                    (self.line_point-self.position) @ self.axes[0] - 2.55)
        # A farther crosswalk stripe can remain in view through a
        # turn. Once we physically enter the planned connector on a
        # confirmed green/arrow, losing sight of the head must not
        # revoke that entry. Only RGB supplies movement permission.
        crossed_line=line_gap<=0. or i>=a
        if green and crossed_line:
            self.permitted=True
            self.green_entries[a] = confirmed
            print(f"SIGNAL entered {turn} on RGB {confirmed}, line gap={line_gap:.1f}",flush=True)
        if not green:
            self.reason='signal '+str(reading)
            if math.isfinite(line_gap):
                self.reason+=f', tracked RGB stripe {line_gap:.1f} m from bumper'
                return math.sqrt(2.5*max(0.,line_gap-.9))
            self.reason+=', no tracked RGB stripe'
            return 0. if i>=a-2 else 1.8
        return math.inf

    def step(self, t, rgb, depths, strip, speed):
        if self.position is None or speed is None:
            return 0., 1., 0.
        if self.initial_section is not None:
            self.check_initial_position()
        dt = np.clip(t-self.last if self.last is not None else .1, 0., .3)
        self.last = t
        lo = self.index
        window = self.points[lo:lo+22]
        self.index += int(np.argmin(np.linalg.norm(window-self.position,axis=1)))
        i = self.index
        st = self.station
        local = (self.points[i:i+45]-self.position) @ self.axes.T
        def ahead(distance):
            return min(len(self.points)-1, int(st.searchsorted(st[i]+distance)))
        self.reason = 'route'
        self.blink = None
        self.hazards = False
        surfaces = body_returns(depths,strip)
        check = next(((a,b,turn) for a,b,turn in self.junctions if i<=b+3),None)
        crossing_gap=self.crossing_objects.gap(t,surfaces,self.position,self.axes,speed)
        near_turn = check and st[check[0]]-st[i] < 28.
        target = 25/3.6
        if check and check[2]=="right" and st[check[0]]-st[i]<45.:
            self.blink="right"
        if near_turn:
            a,b,turn = check
            if turn != 'straight':
                self.blink = turn
                target = 12/3.6
            if self.junction != a:
                self.junction = a
                self.line_point = self.pending_line = None
                self.line_stamp = -math.inf
                self.permitted = False
                self.watch = BranchExitWatch() if a in self.branch_exits else CrossingWatch()
                self.unsigned_sign = UnsignedSignTracker()
                self.unsigned_watch = None
                self.saw_signal = False
                self.cross_status = None
            if turn == 'right':
                vec = self.exit_tangent(b)
                if a in self.branch_exits:
                    limit, status = self.watch.limit_turn(t,self.position,self.axes,local,depths,strip,surfaces)
                    status = "branch " + status
                else:
                    limit, status = self.watch.limit(t,self.position,self.axes,self.points[b],vec,depths,strip)
                target=min(target,limit)
                self.reason='right turn '+status
                change=status.split()[0]
                if change!=self.cross_status:
                    print('RIGHT left depth cameras',status,flush=True)
                    self.cross_status=change
            if a==0 and self.exit_watch is not None:
                # Stay on the current connector until beyond the exit; the
                # next route link may be a lateral jump to another lane.
                if not self.initial_exit_cleared:
                    outbound=self.exit_tangent(b)
                    progress=(self.position-self.points[b]) @ outbound
                    span=HALF_LENGTH*abs(self.axes[0] @ outbound)+HALF_WIDTH*abs(self.axes[1] @ outbound)
                    self.initial_exit_cleared=i>=b and progress>span+.35
                    if not self.initial_exit_cleared:
                        extension=max(0.,progress)+np.arange(1.,12.)
                        exit_path=np.vstack((self.points[i:b+1],
                                             self.points[b]+extension[:,None]*outbound))
                        path=(exit_path-self.position) @ self.axes.T
                        limit, status=self.exit_watch.limit(t,self.position,self.axes,path,depths,strip,surfaces)
                        target=min(target,limit)
                        self.reason='clearing initial junction: '+status
            elif turn != 'right' and not self.permitted:
                reading, housing = find_signal(rgb)
                ahead_m = st[a]-st[i]
                next_ahead = next((st[entry]-st[i] for entry,_,_ in self.junctions if entry>b), None)
                current_head = reading is not None
                if housing is not None and turn == 'straight':
                    # Range a forward-facing shell from its 3.5 m apparent
                    # width in the 90-degree front camera. A distant head on
                    # the following block cannot grant this crossing.
                    head_m = 2. + rgb.shape[1]*.5*3.5/housing[2]
                    uncertainty = 2.+.12*head_m
                    current_head = ahead_m-uncertainty <= head_m <= ahead_m+43.+uncertainty
                    ambiguous = next_ahead is not None and head_m >= next_ahead-uncertainty
                    if not current_head or ambiguous:
                        reading = None
                # An observed head governs this approach even if it is later
                # occluded. A missing RGB reading never identifies an unsigned road.
                if current_head and a not in self.unsigned_entries:
                    self.saw_signal = True
                    self.unsigned_watch = None
                if (turn == 'straight' and not self.saw_signal and self.unsigned_watch is None
                        and i <= a and self.unsigned_sign.update(t, rgb, entrance_ahead_m=ahead_m,
                                                                next_entrance_ahead_m=next_ahead)):
                    self.unsigned_watch = UnsignalizedStraightWatch()
                    print(f'UNSIGNED straight: camera confirmed approach sign at {st[a]-st[i]:.1f} m', flush=True)
                if self.unsigned_watch is not None:
                    limit, status = self.unsigned_watch.limit(
                        t, self.position, self.axes, self.points[a], self.points[b], depths, strip, surfaces)
                    target = min(target, limit)
                    self.reason = 'unsigned straight ' + status
                    if i >= a and limit > 0. and a not in self.unsigned_entries:
                        self.unsigned_entries.add(a)
                        print('UNSIGNED straight: entered on camera clearance', flush=True)
                else:
                    target = min(target, self.signal_limit(t, rgb, a, turn, reading))
        if self.changes:
            idx,side=self.changes[0]
            finishing_turn=bool(check and check[0]-2<=i<=check[1]+3 and idx>=check[0])
            prior_exit=next((b for _,b,m in reversed(self.junctions)
                             if m in ('right','left') and b<=idx and st[idx]-st[b]<7.),None)
            if prior_exit is not None and i>=prior_exit:
                outbound=self.exit_tangent(prior_exit)
                distance_past=(self.position-self.points[prior_exit]) @ outbound
                finishing_turn |= (distance_past<HALF_LENGTH+3. or self.axes[0] @ outbound<.97)
            if st[i]>=st[idx]-8. and not finishing_turn:
                return self.merge_control(t,dt,side,idx,depths,strip,speed,surfaces,target,crossing_gap)
        remaining = np.linalg.norm(self.points[-1]-self.position)
        if i >= len(self.points)-10:
            target=min(target,math.sqrt(2*max(0.,remaining-1.)))
            self.at_goal |= remaining < 1.2
            if self.at_goal:
                self.finished = remaining < 2. and speed < .12
                self.reason='destination hold'
                self.blink=None
                return 0.,1.,0.
        look = 3.3 + .65*speed
        look_index=ahead(look)
        target_point=self.points[look_index]
        if self.changes and finishing_turn and look_index>idx:
            # Follow the exit tangent until the pending adjacent lane is cleared.
            tangent=(self.exit_tangent(prior_exit) if prior_exit is not None else
                     self.points[idx]-self.points[max(0,idx-2)])
            tangent=tangent/max(.01,np.linalg.norm(tangent))
            station=(self.position-self.points[idx]) @ tangent
            target_point=self.points[idx]+max(0.,station+look)*tangent
            local=local[:max(0,idx-i+1)]
            extension=self.points[idx]+np.arange(max(0.,station),max(0.,station)+20.)[:,None]*tangent
            local=np.vstack([local,(extension-self.position) @ self.axes.T])
        aim = (target_point-self.position) @ self.axes.T
        desired = math.atan2(5.8*aim[1], max(2., aim@aim))/math.radians(70)
        self.steer += float(np.clip(np.clip(desired,-.93,.93)-self.steer,-.65*dt,.65*dt))
        gap=min(crossing_gap,self.obstacle_gap(surfaces,local[local[:,0]>2.5]))
        return self.follow(t,dt,gap,speed,target)

    def follow(self,t,dt,gap,speed,target):
        target = self.front_limit(t, gap, speed, target)
        if t < self.hold_until:
            self.reason=f'depth obstacle {gap:.1f} m'
            return 0., 1., self.steer
        return self.pedals(target,speed,dt)

    def front_limit(self, t, gap, speed, target):
        # GNSS speed and successive bumper ranges distinguish a newly
        # intruding obstacle from ordinary following and a stationary queue.
        closing, tracked = self.follow_track.update(t,gap)
        sudden = self.previous_range-gap > max(2., .45*speed)
        self.previous_range = gap
        stopping = 3.3+.45*speed+speed**2/7.
        acute = (speed>1.3 and gap<stopping and
                 (sudden or (tracked and closing>2.5 and gap<1.5+.45*closing+closing**2/8.)))
        if acute and self.emergency_range is None:
            self.hazard_until=t+3.
            self.emergency_range=gap
        if self.emergency_range is not None:
            if gap<=self.emergency_range+1.25:
                self.emergency_range=min(self.emergency_range,gap)
                self.hold_until=t+.45
            else:
                self.emergency_range=None
        if gap<3.3 or (t<self.hold_until and gap<stopping):
            self.hold_until=t+.45
        braking=t<self.hold_until
        self.hazards=braking and t<self.hazard_until
        if not braking:
            self.hazard_until=-math.inf
        if math.isfinite(gap):
            lead_speed=max(0.,speed-closing) if tracked else 0.
            target=min(target,lead_speed+math.sqrt(2.6*max(0.,gap-3.3)))
        return target

    def pedals(self,target,speed,dt):
        error=target-speed
        self.trim=float(np.clip(self.trim+.015*error*dt,.12,.5))
        effort=self.trim+.21*error
        if target<.1:
            return 0., .8, self.steer
        return float(np.clip(effort,0.,.52)),float(np.clip(-effort,0.,.75)),self.steer

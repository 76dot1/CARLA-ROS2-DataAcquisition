"""Continuous station or landing preview from G."""
from collections import deque
import argparse
import secrets
from sketch_traffic import Traffic
import math
import xml.etree.ElementTree as ET

import carla
import cv2
import numpy as np
import pygame

from collision_avoidance_system.sketch_exhibit import draw_ground_cover
from collision_avoidance_system.sketch_hangars import placements, named_hangars, parking_stops, draw_layout
from collision_avoidance_system.sketch_plaza import Plaza
from collision_avoidance_system.sketch_markings import SketchMarkings
from preview_sketch_grass import grass_image
from sketch_hangar import shade_hangar
from sketch_hazards import (Hazards, LidarPerception, PULL_OFFSET,
                            can_pull_over, night_weather)


def resample(points):
    points = np.array(points)
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
    return np.column_stack([np.interp(np.arange(0,arc[-1],.4),arc,v) for v in points.T])


def vehicle_network(town):
    # Select permitted streets before constructing the directed junction graph.
    elements = ET.fromstring(town.to_opendrive()).findall('road')
    streets = {'B', 'I', 'A_access', 'F_access', 'top_access', 'lowleft_access',
               'bottom_access', 'E12', 'E23', 'G_in', 'G_plaza', 'H_gate'}
    roads = {r.get('name'): r for r in elements if r.get('name') in streets}
    edges = {}
    for road in elements:
        name = road.get('name')
        if '->' not in name:
            continue
        source, target = name.split(':')[-1].split('->')
        if source in roads and target in roads:
            edges.setdefault(source, {})[target] = name
            roads[name] = road
    return roads, edges


def itinerary(town, second=4, mixed=False, tour=False):
    roads, edges = vehicle_network(town)
    def lane(name, side, start, end):
        road = int(roads[name].get('id'))
        points = []
        for s in np.linspace(start,end,int(abs(end-start))*2):
            p = town.get_waypoint_xodr(road,side,float(s)).transform.location
            points.append((p.x,p.y))
        return points
    def connecting_path(source, via, target):
        queue = deque([(source, [])])
        visited = set()
        while queue:
            here, segments = queue.popleft()
            if here == target:
                points = []
                for segment, side in segments:
                    length = float(roads[segment].get('length'))
                    start,end = (.01,length-.01) if side==-1 else (length-.01,.01)
                    points.extend(lane(segment,side,start,end))
                print('Vehicle route', source, [s for s,_ in segments], target, flush=True)
                return points
            if here in visited:
                continue
            visited.add(here)
            for nxt, connector in edges.get(here,{}).items():
                if not segments and nxt != via:
                    continue
                steps = segments + [(connector,-1)]
                if nxt != target:
                    entry = roads[connector].find('link/successor').get('contactPoint')
                    steps.append((nxt,-1 if entry=='start' else 1))
                queue.append((nxt,steps))
        raise ValueError(f'No vehicle connection from {source} via {via} to {target}')

    def arc(x,y,r,start,end):
        return [(x+r*math.cos(a),y+r*math.sin(a)) for a in np.linspace(start,end,65)]
    path = lane('G_plaza',1,42.58,.1)+lane('G_in',1,137.7,0)
    inbound = len(resample(path))-1
    path += arc(223,-39.5,15,math.pi/2,math.pi)
    if mixed:
        path += arc(193,-79.5,15,0,-math.pi/2)
        path += [(179,-94.5)] + arc(168,-91,8,-math.pi/2,-1.5*math.pi)
        path += [(179,-87.5)]
        north_start = len(resample(path))
        path += connecting_path('F_access','B','A_access')
        north_end = len(resample(path))
        path += lane('A_access',-1,.01,15.99)
        path += arc(-260,-10.75,10,-math.pi/2,-1.5*math.pi)
        path += [(-251,-11)] + lane('A_access',1,15.99,.01)
        south_start = len(resample(path))
        path += connecting_path('A_access','I','G_in')
    else:
        path += [(208,-111)] + arc(203,-126,8,0,-math.pi)
        if tour:
            # Alpha 1 -> alpha 2 -> north on the hub road -> alpha 4 -> home
            path += [(198,-111)] + arc(183,-109.5,15,0,math.pi/2) + [(179,-94.5)]
            path += arc(168,-91,8,-math.pi/2,-1.5*math.pi)
            path += [(179,-87.5)] + arc(183,-72.5,15,-math.pi/2,0)
            path += [(198,69)] + arc(203,84,8,math.pi,0)
            path += [(208,69)] + arc(223,-2.5,15,math.pi,1.5*math.pi)
        elif second == 2:
            path += [(198,-111)] + arc(183,-109.5,15,0,math.pi/2) + [(179,-94.5)]
            path += arc(168,-91,8,-math.pi/2,-1.5*math.pi)
            path += [(179,-87.5)] + arc(183,-72.5,15,-math.pi/2,0)
            path += arc(213,-32.5,15,math.pi,math.pi/2)
        else:
            path += [(198,-111),(198,69)] + arc(203,84,8,math.pi,0)
            path += [(208,69)] + arc(223,-2.5,15,math.pi,1.5*math.pi)
    outbound = len(resample(path))-1
    path += lane('G_in',-1,.1,137.7)+lane('G_plaza',-1,.1,42.58)
    private = [(north_start,north_end),(south_start,outbound)] if mixed else []
    return resample(path), inbound, outbound, private


def sees_model(frame, near_only=False):
    rgb = np.frombuffer(frame.raw_data,np.uint8).reshape(frame.height,frame.width,4)
    roi = rgb[80:148,65:255,:3]
    blue = cv2.inRange(roi,(125,0,0),(255,95,95))
    dark = cv2.inRange(roi,(0,0,0),(55,55,55))
    # Require a coherent silhouette low enough in the image to occupy the
    # near roadway. Small distant canopy reflections alone do not block it.
    for x,y,w,h,area in cv2.connectedComponentsWithStats(dark)[2][1:]:
        if area < 280 or w < 36 or y+h < 36 or x > 107 or x+w < 83:
            continue
        if near_only and (y+h < 43 or w < 55):
            continue
        if cv2.countNonZero(blue[max(0,y-12):y+h,x:x+w]) > 5:
            return True
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed",type=int,default=secrets.randbits(32))
    parser.add_argument("--mode",choices=("station","landing"),default="landing")
    parser.add_argument("--second",type=int,choices=(2,4))
    parser.add_argument("--alpha2-delta3", action="store_true")
    parser.add_argument("--click", action="store_true",
                        help="Minimap clicks place a crossing jet (L), an oncoming jet (R) or a pedestrian (M)")
    parser.add_argument("--lidar", action="store_true",
                        help="Add a ray-cast LiDAR, size-based classes and pull-over for oncoming jets")
    parser.add_argument("--night", action="store_true", help="Night lighting with headlights")
    parser.add_argument("--encounters", action="store_true",
                        help="Do not wait for the reserved crossing window at the shared junction")
    parser.add_argument("--scenario", action="store_true",
                        help="Scripted hazards (oncoming jet, crossing jet, pedestrian); implies --lidar")
    parser.add_argument("--alpha-tour", action="store_true",
                        help="Visit alpha 1, alpha 2 and alpha 4 on the hub roads")
    args = parser.parse_args()
    if args.scenario:
        args.lidar = True
    mixed = args.alpha2_delta3
    tour = args.alpha_tour
    if sum(map(bool, (mixed, args.second, tour))) > 1:
        parser.error("Choose one of --alpha2-delta3, --second, --alpha-tour")
    second = args.second or (2 if args.mode=="station" else 4)
    station = args.mode=="station"
    codes = ('A1', 'A2', 'A4') if tour else ('A2', 'D3') if mixed else ('A1', f'A{second}')
    title = f'{args.mode.upper()}   G > ' + ' > '.join(codes) + ' > G'
    client = carla.Client('localhost',2000)
    client.set_timeout(10.)
    world = client.get_world()
    town = world.get_map()
    route, inbound, outbound, private = itinerary(town,second,mixed,tour)
    layout = tuple(placements(town))
    labels = dict(named_hangars(layout)) if station else parking_stops(layout)
    destinations = ('알파 1','알파 2','알파 4') if tour else ('알파 2','델타 3') if mixed else ('알파 1',f'알파 {second}')
    traffic = Traffic(labels,args.seed,args.mode,destinations)
    plaza = Plaza(town)
    markings = SketchMarkings(town)
    def nearest(xy):
        return int(np.argmin(np.linalg.norm(route-xy,axis=1)))
    visits = [nearest((203,-134)),nearest((160,-91) if second==2 else (203,92)),len(route)-1]
    gates = [nearest((208,-116)),nearest((181,-94.5) if second==2 else (198,74))]
    if mixed:
        visits = [nearest((160,-91)),nearest((-270,-10.75)),len(route)-1]
        gates = [nearest((181,-94.5)),nearest((-245,-25))]
    if tour:
        visits = [nearest((203,-134)),nearest((160,-91)),nearest((203,92)),len(route)-1]
        gates = [nearest((208,-116)),nearest((181,-94.5)),nearest((198,74))]
    stops = len(destinations)
    # Round the tangent changes at the apron entrances without moving the
    # access-road endpoints. Blend into the original route over eight metres.
    for visit in visits[:-1]:
        section = slice(visit-85, visit+86)
        window = route[section]
        smooth = cv2.GaussianBlur(window, (1, 31), sigmaX=5., sigmaY=5.)
        blend = np.clip((85-np.abs(np.arange(-85,86)))/20,0,1)
        route[section] += blend[:,None]*(smooth-window)
    # Limit lateral acceleration and taper the speed before each curve.
    headings = np.unwrap(np.arctan2(*np.gradient(route,axis=0).T[::-1]))
    arc_length = np.r_[0.,np.cumsum(np.linalg.norm(np.diff(route,axis=0),axis=1))]
    curvature = abs(np.gradient(headings,arc_length))
    curvature = np.convolve(curvature, np.ones(9)/9, mode="same")
    limits = np.minimum(7.,np.sqrt(1.5/np.maximum(.001,curvature)))
    for visit in visits[:-1]:
        limits = np.minimum(limits, 3.25 + .17*np.maximum(0.,abs(arc_length-arc_length[visit])-22))
    for i in range(len(limits)-2,-1,-1):
        limits[i] = min(limits[i],math.sqrt(limits[i+1]**2+2*.4*1.2))
    can_pull = can_pull_over(town,route) if args.lidar else np.zeros(len(route),bool)
    origin = town.transform_to_geolocation(carla.Location())
    scale = np.array([100/town.transform_to_geolocation(carla.Location(100,0,0)).longitude,
                      100/town.transform_to_geolocation(carla.Location(0,100,0)).latitude])
    original = world.get_settings()
    original_weather = world.get_weather()
    settings = world.get_settings()
    settings.synchronous_mode = True
    settings.fixed_delta_seconds = .08
    settings.max_substeps = 10
    actors = []
    def spawn(name,pose,parent=None,**attrs):
        bp = world.get_blueprint_library().find(name)
        for k,v in attrs.items():
            bp.set_attribute(k,str(v))
        actor = world.spawn_actor(bp,pose,attach_to=parent)
        actors.append(actor)
        return actor
    try:
        world.apply_settings(settings)
        car = spawn('vehicle.dodge.charger_2020',plaza.departure(),color='210,10,4')
        car.apply_control(carla.VehicleControl(brake=1.))
        display,front,fixes,imu,hits = [deque(maxlen=n) for n in (1,1,80,1,10)]
        spawn('sensor.camera.rgb',carla.Transform(carla.Location(x=-10,z=8),
              carla.Rotation(pitch=-25)),car,image_size_x=800,image_size_y=480,sensor_tick=.08).listen(display.append)
        spawn('sensor.camera.rgb',carla.Transform(carla.Location(x=1.6,z=1.7)),car,
              image_size_x=320,image_size_y=200,sensor_tick=.08).listen(front.append)
        spawn('sensor.other.gnss',carla.Transform(),car).listen(fixes.append)
        spawn('sensor.other.imu',carla.Transform(),car).listen(imu.append)
        spawn('sensor.other.collision',carla.Transform(),car).listen(hits.append)
        lidar = hazards = None
        ground_z = town.get_waypoint(carla.Location(float(route[0][0]),float(route[0][1]),0.)).transform.location.z
        lights = carla.VehicleLightState
        base_lights = (lights.LowBeam | lights.Position) if args.night else lights.NONE
        if args.night:
            night_weather(world)
            car.set_light_state(lights(base_lights))
        if args.lidar:
            lidar = LidarPerception(spawn,car)
        pygame.init()
        screen = pygame.display.set_mode((800,480))
        pygame.display.set_caption(title)
        font = pygame.font.Font(None,26)
        clock = pygame.time.Clock()
        if args.click or args.scenario:
            hazards = Hazards(world,town,route,headings,actors,ground_z,args.lidar)
            if args.scenario:
                hazards.scenario(can_pull,visits,tour,labels)
        lifetime = len(route)*.4/3+120
        draw_ground_cover(world.debug,lifetime)
        draw_layout(world.debug,layout,lifetime,keyed=True)
        plaza.draw(world.debug,lifetime,True)
        markings.draw(world.debug,lifetime)
        # Aim to reach the shared junction after the reserved crossing window.
        # The approach stays on its original lane centreline.
        stop_line = inbound - round((2.0 + 2.5 + 1.)/.4)
        seen = False
        index = stage = 0
        start = hold = None
        blocked_until = -1
        last = -1
        hazard = False
        cruise = 0.
        pedal = 0.
        last_steer = 0.
        sightings = 0
        offset = offset_target = 0.
        pull = 'LANE'
        last_large = -10.
        hold_since = 0.
        no_room_said = False
        lidar_was = False
        seen_l = None
        def fix(g):
            return np.array([g.longitude-origin.longitude,g.latitude-origin.latitude])*scale
        while True:
            clock.tick(30 if mixed else 13)
            world.tick(10.)
            events = pygame.event.get()
            if any(e.type==pygame.QUIT or (e.type==pygame.KEYDOWN and e.key==pygame.K_ESCAPE)
                   for e in events):
                break
            if hazards is not None:
                hazards.handle(events)
            if not display or not front or len(fixes)<6 or not imu:
                continue
            frame = display.pop()
            g = fixes[-1]
            if start is None:
                start = g.timestamp
            t = g.timestamp-start
            pos = fix(g)
            earlier = fixes[-3]
            speed = np.linalg.norm(pos-fix(earlier))/max(.01,g.timestamp-earlier.timestamp)
            yaw = imu[-1].compass-math.pi/2
            index += int(np.argmin(np.linalg.norm(route[index:index+32]-pos,axis=1)))
            normal = np.array([-math.sin(headings[index]), math.cos(headings[index])])
            error = np.linalg.norm(route[index]+offset*normal-pos)
            parked = traffic.update(world.debug,t,pos,yaw)
            if hazards is not None:
                hazards.update(world.debug,t,pos,yaw)
            if hold is not None and t-hold>=3 and stage<stops:
                stage += 1
                hold = None
            ready = stage==stops or destinations[stage] in parked
            goal = visits[stage] if ready else gates[stage]
            shared = inbound <= index < outbound and not any(a <= index < b for a,b in private)
            # On a confirmed parking approach the route turns across the apron.
            # Test the near roadway rather than the entire far hangar facade.
            on_apron = any(key in parked and abs(index-visit)*.4 < 24
                           for key,visit in zip(destinations,visits))
            visible = sees_model(front[-1], near_only=not shared or on_apron)
            sightings = sightings+1 if visible else 0
            if visible and (not on_apron or sightings >= 3):
                blocked_until = t+1.5
                if not seen:
                    print('RGB sighting',round(t,1),flush=True)
                    seen = True
            stale = g.timestamp-front[-1].timestamp>.6
            time_left = traffic.crossing_end - t
            approach = not args.encounters and index <= stop_line and time_left > 0
            line_gap = (stop_line-index)*.4
            forward = np.array([math.cos(headings[index]), math.sin(headings[index])])
            progress = arc_length[index] + np.dot(pos-route[index],forward)
            gap = arc_length[goal]-progress
            # LiDAR: obstacles in the swept corridor, size classes, pull-over state.
            lidar_stop = lidar_brake = False
            lidar_cap = 99.
            decision = ''
            if lidar is not None:
                ahead = np.arange(index, min(len(route), index+int(40/.4)))
                normals = np.column_stack([-np.sin(headings[ahead]), np.cos(headings[ahead])])
                drawn = list(traffic.poses.values()) + (hazards.jet_poses() if hazards is not None else [])
                # While shifting, check the corridor at the target offset: the
                # car keeps creeping to the edge as long as the edge is clear.
                lane_offset = offset_target if pull in ('PULL', 'RETURN') else offset
                seen_l = lidar.update(pos, yaw, route[ahead]+lane_offset*normals,
                                      arc_length[ahead]-arc_length[index], max(0., min(38., gap+1.)),
                                      jets=drawn)
                if on_apron:
                    lidar_brake = seen_l['stop'] < 1.5
                else:
                    lidar_brake = seen_l['stop'] < 2. + speed*speed/8.
                    # Wait well back from anything moving across the path.
                    lidar_stop = seen_l['stop'] < 4. or (seen_l['stop_moving'] and seen_l['stop'] < 20.)
                    lidar_cap = math.sqrt(4.*max(0., seen_l['stop']-3.5))
                if seen_l['large_near'] or seen_l['oncoming'] is not None:
                    last_large = t
                # measured shift of the car from the lane centre (+ = right)
                shift = float(np.dot(pos-route[index], normal))
                if pull == 'LANE' and seen_l['oncoming'] is not None:
                    if can_pull[index] and not on_apron:
                        pull, offset_target = 'PULL', PULL_OFFSET
                        print('LiDAR oncoming JET', round(seen_l['oncoming'],1), 'm -> PULL OVER', round(t,1), flush=True)
                    else:
                        lidar_cap = min(lidar_cap, 2.)
                        if not no_room_said:
                            print('Oncoming JET but no room to pull over here',
                                  'apron' if on_apron else 'lane', round(t,1), flush=True)
                            no_room_said = True
                # HOLD only once the car itself is at the edge, not the command
                if pull == 'PULL' and offset > PULL_OFFSET-.15 and shift > PULL_OFFSET-.5:
                    pull, hold_since = 'HOLD', t
                    print('HOLD at the edge, hazards on, shift', round(shift,1), 'm', round(t,1), flush=True)
                if pull == 'HOLD' and t-hold_since > 1.5 and (t-last_large > 2. or t-hold_since > 25.):
                    pull, offset_target = 'RETURN', 0.
                    print('Jet passed -> RETURN', round(t,1), flush=True)
                if pull == 'RETURN' and offset < .15 and abs(shift) < .4:
                    pull = 'LANE'
                    print('Back in lane', round(t,1), flush=True)
                if (lidar_stop or lidar_brake) and not lidar_was:
                    print('LiDAR STOP', seen_l['stop_cls'], round(seen_l['stop'],1), 'm', round(t,1), flush=True)
                lidar_was = lidar_stop or lidar_brake
                if pull != 'LANE':
                    decision = {'PULL': 'PULL OVER', 'HOLD': 'YIELD AT EDGE', 'RETURN': 'RETURN TO LANE'}[pull]
                elif lidar_stop or lidar_brake:
                    decision = f"STOP {seen_l['stop_cls']} {max(0., seen_l['stop']):.1f}m"
                elif seen_l['stop'] < 30:
                    decision = f"SLOW {seen_l['stop_cls']} {seen_l['stop']:.1f}m"
            offset += float(np.clip(offset_target-offset, -.12, .12))
            rgb_block = t<blocked_until
            if lidar is not None and seen_l is not None and seen_l['stop'] > 25:
                rgb_block = False   # camera sighting not confirmed in the LiDAR corridor
            if lidar is not None and pull in ('PULL','RETURN') and not lidar_brake:
                rgb_block = False   # the LiDAR shows the shifted path is clear
            blocked = stale or rgb_block or lidar_brake
            if error>4 or hits:
                raise RuntimeError((pos,error,[(h.other_actor.type_id,h.normal_impulse) for h in hits]))
            if ready and gap<.55 and speed<.08 and hold is None:
                hold = t
                print('STOP',stage,pos.round(1),round(t,1),'events',parked,flush=True)
            target = min(7.,math.sqrt(2.0*max(0.,gap-.35)))
            if approach:
                # Smooth the approach. Stop only if the crossing is still reserved
                # when the bumper reaches the line.
                target = min(target, line_gap/(time_left+1), math.sqrt(3*line_gap))
            target = min(target,limits[index])
            target = min(target,lidar_cap)
            if pull in ('PULL','RETURN'):
                target = min(target,2.2)
            cruise = min(target,cruise+.08*1.35)
            target = cruise
            stop = blocked or (approach and line_gap<.8) or gap<.55 or hold is not None or t<1
            stop = stop or lidar_stop or pull == 'HOLD'
            if stop:
                cruise = 0.
            boarding = hold is not None and stage < stops
            requested_hazard = boarding or (shared and blocked)
            requested_hazard = requested_hazard or (lidar is not None and (lidar_stop or lidar_brake or pull != 'LANE'))
            requested_hazard = requested_hazard or (hazards is not None and blocked)
            if hazard != requested_hazard:
                hazard = requested_hazard
                car.set_light_state(lights(base_lights | lights.LeftBlinker | lights.RightBlinker)
                                    if hazard else lights(base_lights))
                print('Hazards',hazard,round(t,1),flush=True)
            aim = min(len(route)-1,np.searchsorted(arc_length,progress+4.4))
            aim_normal = np.array([-math.sin(headings[aim]), math.cos(headings[aim])])
            dx,dy = route[aim]+offset*aim_normal-pos
            steer = np.clip(math.atan2(5.8*(dy*math.cos(yaw)-dx*math.sin(yaw)),
                                      max(2.,dx*dx+dy*dy))/1.22,-.9,.9)
            last_steer += float(np.clip(steer-last_steer,-.065,.065))
            # One signed pedal command. Safety stops bypass comfort limits.
            request = .19 + .23*(target-speed)
            if stop:
                request = -.45
            if blocked:
                pedal = -.75
            else:
                pedal += float(np.clip(request-pedal,-.07,.07))
                if not stop and pedal < 0 and speed < .1:
                    pedal = 0.
            car.apply_control(carla.VehicleControl(steer=last_steer,
                throttle=min(.65,max(0.,pedal)), brake=max(0.,-pedal)))
            rgb = cv2.cvtColor(np.frombuffer(frame.raw_data,np.uint8).reshape(480,800,4),cv2.COLOR_BGRA2RGB)
            mask = cv2.inRange(rgb,(0,126,0),(49,255,49))
            cv2.copyTo(grass_image(800,480,90,frame.transform),mask,rgb)
            shade_hangar(rgb)
            screen.blit(pygame.image.frombuffer(rgb,(800,480),'RGB'),(0,0))
            if hazards is not None:
                hazards.draw(screen,pos,list(traffic.poses.values()))
            if lidar is not None:
                bev = lidar.bev(decision=decision)
                screen.blit(pygame.image.frombuffer(bev.tobytes(),(180,180),'RGB'),(10,262))
            name = (*codes,'G')[stage]
            status = 'VISITED' if hold else 'RGB HOLD' if blocked else 'WAIT' if stop else 'APPROACH' if approach else 'DRIVE'
            if hold is not None and stage<stops:
                status = 'DROP OFF / HAZARDS' if station else 'PICK UP / HAZARDS'
            elif pull != 'LANE':
                status = {'PULL':'PULL OVER / HAZARDS','HOLD':'YIELD AT EDGE / HAZARDS','RETURN':'RETURN TO LANE'}[pull]
            elif lidar_stop or lidar_brake:
                status = f"LIDAR STOP {seen_l['stop_cls']}"
            text = f'{title}   |   {name}   {status}    {speed*3.6:.1f} km/h'
            screen.blit(font.render(text,True,'white','#16242c'),(10,10))
            arrivals = sorted((at,k) for k,at in parked.items() if k in destinations)
            summary = 'Arrivals   ' + '   '.join(f'{codes[destinations.index(k)]} {at:.1f}s' for at,k in arrivals)
            if station:
                summary = ' + '.join(codes) + f' parked   |   At D: {len(traffic.events)}/{len(labels)-stops}'
            screen.blit(font.render(summary,True,'white','#16242c'),(10,448))
            pygame.display.flip()
            if int(t/10)!=last:
                last=int(t/10)
                print(round(t),pos.round(1),status,round(speed*3.6,1),'km/h hazards',hazard,flush=True)
            if stage==stops and hold is not None and t-hold>12:
                break
        print('Model contacts',traffic.contacts,'physical contacts',len(hits),flush=True)
        if hazards is not None:
            print('Clicked hazard contacts',hazards.contacts,flush=True)
    finally:
        for actor in reversed(actors):
            actor.destroy()
        world.set_weather(original_weather)
        world.apply_settings(original)
        pygame.quit()


if __name__=='__main__':
    main()

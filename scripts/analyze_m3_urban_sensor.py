"""Static route/box geometry and ray-distribution expectation. NO CARLA/model."""
import argparse
import json
import math
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_urban_profile import UrbanProfile
from autonomy.m3_radar_camera import project_camera
from autonomy.route import Route
from autonomy.types import Point


def slab(origin,direction,low,high):
    near,far=0.,1.
    for o,d,a,b in zip(origin,direction,low,high):
        if abs(d)<1e-12:
            if not a<=o<=b:return None
        else:
            left,right=sorted(((a-o)/d,(b-o)/d));near=max(near,left);far=min(far,right)
            if near>far:return None
    return near


def analyze(document,profile,ray_samples=2048):
    route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in document['route']])
    prior=profile.data['body_prior'];front,rear,width=prior['front_m'],prior['rear_m'],prior['half_width_m']
    radar=profile.radar;th=math.tan(math.radians(radar.horizontal_fov_deg/2));tv=math.tan(math.radians(radar.vertical_fov_deg/2))
    rng=random.Random(2042);rays=[]
    for _ in range(ray_samples):
        radius=rng.random();angle=rng.uniform(0,2*math.pi)
        rays.append((radar.range_m,radar.range_m*th*radius*math.cos(angle),radar.range_m*tv*radius*math.sin(angle)))
    report=[]
    for gap in (3.,7.3,11.3333333333,16.,20.):
        rows=[]
        for i,p in enumerate(document['route']):
            s=route.cumulative[i];lead_s=s+gap+front+rear
            if lead_s+front>=route.length:continue
            q=route.at(lead_s);a=route.at(lead_s-.05);b=route.at(lead_s+.05)
            ly=math.atan2(b.y_m-a.y_m,b.x_m-a.x_m);c,sn=math.cos(p['yaw_rad']),math.sin(p['yaw_rad'])
            lc,ls=math.cos(ly),math.sin(ly)
            def local(x,y,z,mount):
                dx=q.x_m+lc*x-ls*y-p['x_m'];dy=q.y_m+ls*x+lc*y-p['y_m']
                return (c*dx+sn*dy-mount[0],sn*dx-c*dy-mount[1],z-mount[2])
            vertices=[local(x,y,z,profile.camera_mount.translation_m) for x in (-rear,front) for y in (-width,width) for z in (0.,prior['height_m'])]
            pixels=[project_camera(v,profile.camera) for v in vertices]
            az=max(abs(math.degrees(math.atan2(v[1],v[0]))) for v in vertices)
            rv=[local(x,y,z,profile.radar_mount.translation_m) for x in (-rear,front) for y in (-width,width) for z in (0.,prior['height_m'])]
            raz=max(abs(math.degrees(math.atan2(v[1],v[0]))) for v in rv)
            clipped=any(v is None or not (0<=v[0]<profile.camera.width and 0<=v[1]<profile.camera.height) for v in pixels)
            xs=[v[0] for v in pixels if v];ys=[v[1] for v in pixels if v]
            # Ray/opaque oriented-box intersections; no surrounding occluders,
            # material response, RF detector, random CARLA run or sensor actors.
            mount=profile.radar_mount.translation_m
            sx=p['x_m']+c*mount[0]+sn*mount[1];sy=p['y_m']+sn*mount[0]-c*mount[1]
            dx,dy=sx-q.x_m,sy-q.y_m
            origin=(lc*dx+ls*dy,-ls*dx+lc*dy,mount[2])
            hits=0
            for vx,vy,vz in rays:
                wx,wy=c*vx+sn*vy,sn*vx-c*vy
                direction=(lc*wx+ls*wy,-ls*wx+lc*wy,vz)
                u=slab(origin,direction,(-rear,-width,0.),(front,width,prior['height_m']))
                if u is None:continue
                pixel=profile.project_radar((u*vx,u*vy,u*vz))
                if pixel and 0<=pixel[0]<profile.camera.width and 0<=pixel[1]<profile.camera.height:hits+=1
            rows.append(dict(route_s_m=route.cumulative[i],camera_azimuth_deg=az,radar_azimuth_deg=raz,
                camera_clipped=clipped,bbox_width_px=max(xs)-min(xs),bbox_height_px=max(ys)-min(ys),
                expected_common_hits_per_tick=hits/ray_samples*int(radar.points_per_second*.05)))
        values=sorted(r['expected_common_hits_per_tick'] for r in rows)
        report.append(dict(nominal_gap_m=gap,positions=len(rows),camera_clipped_count=sum(r['camera_clipped'] for r in rows),
            max_camera_azimuth_deg=max(r['camera_azimuth_deg'] for r in rows),max_radar_azimuth_deg=max(r['radar_azimuth_deg'] for r in rows),
            min_bbox_width_px=min(r['bbox_width_px'] for r in rows),min_bbox_height_px=min(r['bbox_height_px'] for r in rows),
            expected_common_hits_min=values[0],expected_common_hits_median=values[len(values)//2],
            expected_below_six_positions=sum(v<6 for v in values),rows=rows))
    return dict(scope='SYNTHETIC_GEOMETRY_ONLY_NO_REFLECTION_OR_DETECTOR',ray_samples_per_pose=ray_samples,
        focal_px=profile.focal_px,ray_count_per_tick=int(radar.points_per_second*.05),
        max_radar_payload_bytes_per_tick=16*int(radar.points_per_second*.05),gaps=report)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args()
    result=analyze(json.loads((ROOT/'config/m3_urban_town02_candidate.json').read_text()),UrbanProfile.load(ROOT/'config/m3_urban_sensor_candidate.json'))
    with Path(args.output).open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({**result,'gaps':[{k:v for k,v in r.items() if k!='rows'} for r in result['gaps']]},indent=2))

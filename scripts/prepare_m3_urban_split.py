"""One analytically chosen split profile, ideal box visibility only; no CARLA."""
import json, math, random, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from autonomy.route import Route
from autonomy.types import Point
from autonomy.m3_raw import SensorMount,RgbSpec
from autonomy.m3_radar_camera import radar_to_camera,project_camera,_rotation
from analyze_m3_urban_sensor import slab


def analyze(doc,prior):
    route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in doc['route']])
    f,r,w=prior['front_m'],prior['rear_m'],prior['half_width_m']
    # Existing measured envelope 76.506 and front Radar edge15; center midpoint
    # rounded to5deg =45, half span rounded up with overlap/margin =40deg.
    sensors=dict(front=dict(yaw_deg=0.,camera_fov=90.,radar_fov=30.,pps=1500),
                 left=dict(yaw_deg=-45.,camera_fov=90.,radar_fov=80.,pps=3500))
    rows=[]
    rng=random.Random(2042);samples=[(rng.random(),rng.uniform(0,2*math.pi)) for _ in range(2048)]
    for gap in (3.,7.3,11.3333333333,16.,20.):
        for idx,p in enumerate(doc['route']):
            progress=route.cumulative[idx];lead_s=progress+gap+f+r
            if lead_s+f>=route.length:continue
            q=route.at(lead_s);a=route.at(lead_s-.05);b=route.at(lead_s+.05)
            ly=math.atan2(b.y_m-a.y_m,b.x_m-a.x_m);c,s=math.cos(p['yaw_rad']),math.sin(p['yaw_rad']);lc,ls=math.cos(ly),math.sin(ly)
            def ego_point(x,y,z):
                dx=q.x_m+lc*x-ls*y-p['x_m'];dy=q.y_m+ls*x+lc*y-p['y_m']
                return (c*dx+s*dy,s*dx-c*dy,z)
            vertices=[ego_point(x,y,z) for x in (-r,f) for y in (-w,w) for z in (0.,prior['height_m'])]
            row=dict(gap=gap,route_s=progress,ego=p,lead=dict(x_m=q.x_m,y_m=q.y_m,z_m=q.z_m,yaw_rad=ly),streams={})
            for name,cfg in sensors.items():
                cm=SensorMount((1.5,0.,2.),(0.,cfg['yaw_deg'],0.));rm=SensorMount((f+.1,0.,.8),(0.,cfg['yaw_deg'],0.))
                pixels=[project_camera(radar_to_camera(v,SensorMount((0.,0.,0.),(0.,0.,0.)),cm),RgbSpec(1280,720,90.)) for v in vertices]
                full=all(v and 0<=v[0]<1280 and 0<=v[1]<720 for v in pixels)
                valid=[v for v in pixels if v];xs=[v[0] for v in valid];ys=[v[1] for v in valid]
                rot=_rotation(rm);sx=p['x_m']+c*(f+.1);sy=p['y_m']+s*(f+.1)
                dx,dy=sx-q.x_m,sy-q.y_m;origin=(lc*dx+ls*dy,-ls*dx+lc*dy,.8)
                hits=0
                for radius,angle in samples:
                    ray=(60.,60*math.tan(math.radians(cfg['radar_fov']/2))*radius*math.cos(angle),60*math.tan(math.radians(5))*radius*math.sin(angle))
                    ex,ey,ez=[sum(rot[i][j]*ray[j] for j in range(3)) for i in range(3)]
                    wx,wy=c*ex+s*ey,s*ex-c*ey
                    u=slab(origin,(lc*wx+ls*wy,-ls*wx+lc*wy,ez),(-r,-w,0.),(f,w,prior['height_m']))
                    if u is None:continue
                    px=project_camera(radar_to_camera(tuple(u*v for v in ray),rm,cm),RgbSpec(1280,720,90.))
                    if px and 0<=px[0]<1280 and 0<=px[1]<720:hits+=1
                row['streams'][name]=dict(full_body=full,bbox_width=max(xs)-min(xs) if xs else None,bbox_height=max(ys)-min(ys) if ys else None,expected_common_points=hits/len(samples)*cfg['pps']*.05)
            rows.append(row)
    summary=[]
    for gap in (3.,7.3,11.3333333333,16.,20.):
        rr=[r for r in rows if r['gap']==gap]
        summary.append(dict(gap=gap,poses=len(rr),neither_full=sum(not any(x['full_body'] for x in r['streams'].values()) for r in rr),
            both_full=sum(all(x['full_body'] for x in r['streams'].values()) for r in rr),
            no_common_hits=sum(max(x['expected_common_points'] for x in r['streams'].values())==0 for r in rr),
            best_support_min=min(max(x['expected_common_points'] for x in r['streams'].values()) for r in rr),
            both_support_below6=sum(max(x['expected_common_points'] for x in r['streams'].values())<6 for r in rr)))
    # Fixed before any session: no outcome-driven pose search in runtime.
    desired=[('straight',20.,7.3),('entry',60.,11.3333333333),('middle',70.,7.3),('difficult',60.,20.),('exit',85.,7.3)]
    setups=[]
    for name,s,g in desired:
        row=min((r for r in rows if r['gap']==g),key=lambda r:abs(r['route_s']-s))
        setups.append(dict(name=name,**row))
    return dict(sensors=sensors,summary=summary,setups=setups,rows=rows)


if __name__=='__main__':
    doc=json.loads((ROOT/'config/m3_urban_town02_candidate.json').read_text());prior=json.loads((ROOT/'config/m3_urban_sensor_candidate.json').read_text())['body_prior']
    result=analyze(doc,prior)
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
    (out/'geometry.json').write_text(json.dumps(result,indent=2))
    config=dict(scope='STATIC_COLLECTION_ONLY',route_file='config/m3_urban_town02_candidate.json',sensors=result['sensors'],setups=result['setups'],startup_ticks=30,observation_ticks=40,selected_offsets=[40,60],images_per_camera=3,budget_bytes=200*1024**2,body_prior=prior)
    (ROOT/'config/m3_urban_split_candidate.json').write_text(json.dumps(config,indent=2)+'\n')
    print(json.dumps(result['summary'],indent=2))

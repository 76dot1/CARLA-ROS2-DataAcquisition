"""Derived RGB footprint overlays from saved common-pose witnesses only."""
import json
import math
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from analyze_m3_urban_static import camera_matrix,config


def render(raw,comparison):
    from PIL import Image,ImageDraw
    import numpy as np
    raw,comparison=Path(raw),Path(comparison)
    records=json.loads((comparison/'records.json').read_text())
    targets={('straight',6017,0),('entry',6927,0),('middle',7855,0),('difficult',8790,8)}
    for row in records:
        for candidate in row['candidates']:
            if (row['setup'],row['frame'],candidate['index']) not in targets:continue
            witnesses=candidate['search'].get('extremes')
            if not witnesses:continue
            folder=raw/row['setup'];direction=row['direction']
            inventory=[json.loads(s) for s in (folder/direction/'images/inventory.jsonl').read_text().splitlines()]
            entry=next(x for x in inventory if x['frame']==row['frame'])
            pixels=(folder/direction/'images'/entry['file']).read_bytes()
            image=Image.fromarray(np.frombuffer(pixels,np.uint8).reshape(720,1280,4)[:,:,[2,1,0]].copy())
            draw=ImageDraw.Draw(image)
            tick=next(x for x in map(json.loads,(folder/'ticks.jsonl').read_text().splitlines()) if x['frame']==row['frame'])
            ego=tick['sensor_estimate']['ego'];pose=dict(position=[ego['position'][k] for k in ('x_m','y_m','z_m')],yaw_rad=ego['yaw_rad'])
            cam=config(json.loads((folder/'sensor-configs.json').read_text())[direction][0]);matrix=np.array(camera_matrix(pose,cam.mounting))
            focal=1280/(2*math.tan(math.radians(cam.spec.horizontal_fov_deg/2)))
            def pixel(x,y):
                # World project's y-left; plane z=0 is an illustrative footprint,
                # not an assumed observed vehicle height or fitted silhouette.
                q=matrix@np.array([x,y,0.,1.])
                return (640+focal*q[1]/q[0],360-focal*q[2]/q[0]) if q[0]>0 else None
            draw.rectangle(candidate['bbox'],outline='yellow',width=2)
            labels=[]
            for w,color in zip(witnesses,('magenta','cyan')):
                c,s=math.cos(w['yaw_rad']),math.sin(w['yaw_rad']);cx,cy=w['center_world_xy_m']
                corners=[pixel(cx+c*x-s*y,cy+s*x+c*y) for x,y in [(-w['length_m']/2,-w['width_m']/2),(-w['length_m']/2,w['width_m']/2),(w['length_m']/2,w['width_m']/2),(w['length_m']/2,-w['width_m']/2)]]
                if all(p is not None for p in corners):draw.line(corners+[corners[0]],fill=color,width=3)
                labels.append(f"{color}: rear gap {w['rear_gap_m']:.3f}m, residual <= {w['max_residual_m']:.3f}m")
            draw.rectangle((0,0,1280,76),fill='black')
            draw.text((12,5),f"{row['setup']} / {direction} / frame {row['frame']} / candidate {candidate['index']} - sampled feasible witnesses, NOT certified bounds",fill='white')
            draw.text((12,23),' | '.join(labels),fill='white')
            draw.text((12,43),'Ground-plane footprints (z=0), yaw-only sensor projection; not fitted image silhouettes. Yellow: original detector bbox.',fill='white')
            image.save(comparison/f"witness-{row['setup']}-{row['frame']}-candidate{candidate['index']}.png")


if __name__=='__main__':render(sys.argv[1],sys.argv[2])

"""Pure geometry and labeled collection schedule; no GT dynamic state input."""
from math import cos,sin
from colorsys import rgb_to_hsv
from .types import Source
from .m3_signal import projected_roi

def camera_points(world_points,ego,mount=(1.5,0.,2.)):
    if not ego.stamp.valid or ego.stamp.source not in (Source.SENSOR,Source.DERIVED):
        raise ValueError('Sensor-derived ego required')
    # Internal ego y-left, CARLA world y-right. Flat approach, fixed zero camera rotation.
    yaw=-ego.yaw_rad; c,s=cos(yaw),sin(yaw)
    out=[]
    for x,y,z in world_points:
        dx,dy=x-ego.position.x_m,y+ego.position.y_m
        out.append((c*dx+s*dy-mount[0],-s*dx+c*dy-mount[1],z-ego.position.z_m-mount[2]))
    return out

def sensor_roi(world_points,ego,spec,camera_frame,camera_time):
    if ego.stamp.frame!=camera_frame or ego.stamp.timestamp_s!=camera_time:
        raise ValueError('Same-frame pose required')
    return projected_roi(camera_points(world_points,ego),spec)

def phase_at(cycle):
    if not 0<=cycle<260:raise ValueError('Outside fixed observation window')
    if cycle<180:
        segment=cycle//60; offset=cycle%60
        return dict(phase='A',command=('RED','YELLOW','GREEN')[segment],transition=offset<5,
                    subset='excluded' if offset<5 else ('calibration' if offset<32 else 'holdout'))
    return dict(phase='B',command='GREEN',transition=False,subset='moving')

def roi_pixels(raw,width,roi):
    if roi is None:return []
    x0,y0,x1,y1=roi
    return [tuple(raw[4*(y*width+x):4*(y*width+x)+3][::-1]) for y in range(y0,y1) for x in range(x0,x1)]

def hsv_pixels(pixels):
    return [(h*360,s,v) for h,s,v in (rgb_to_hsv(r/255,g/255,b/255) for r,g,b in pixels)]

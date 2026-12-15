"""Offline automatic image-region probe. No GT, model, actor or control input."""
import math
import time


def roi_for(candidate,candidates,width,height):
    b=candidate['bbox'];area=max(1.,(b[2]-b[0])*(b[3]-b[1]))
    donors=[]
    for c in candidates:
        q=c['bbox'];intersection=max(0.,min(b[2],q[2])-max(b[0],q[0]))*max(0.,min(b[3],q[3])-max(b[1],q[1]))
        if intersection/area>=.90:donors.append(c)
    # A containing box supplies context, NOT an assertion of shared identity.
    donor=max(donors or [candidate],key=lambda c:(c['bbox'][2]-c['bbox'][0])*(c['bbox'][3]-c['bbox'][1]))
    q=donor['bbox'];mx=max(8.,.15*(q[2]-q[0]));my=max(8.,.15*(q[3]-q[1]))
    raw=[math.floor(q[0]-mx),math.floor(q[1]-my),math.ceil(q[2]+mx),math.ceil(q[3]+my)]
    roi=[max(0,raw[0]),max(0,raw[1]),min(width,raw[2]),min(height,raw[3])]
    return dict(roi=roi,donor_index=donor['index'],donor_bbox=q,clipped=raw!=roi,
                potential_context_donors=[c['index'] for c in donors],identity_proven=False)


def extract(rgb,context,seed_offset=(0,0)):
    import numpy as np
    from scipy import ndimage as ndi
    start=time.perf_counter();x0,y0,x1,y1=context['roi'];crop=rgb[y0:y1,x0:x1]
    if min(crop.shape[:2])<5:raise ValueError('ROI_TOO_SMALL')
    # Fixed RGB gradient -> watershed. No manual mask, Radar or GT seeds.
    channels=crop.astype(float)/255
    gx=ndi.sobel(channels,axis=1,mode='nearest');gy=ndi.sobel(channels,axis=0,mode='nearest')
    grad=np.sqrt(np.sum(gx*gx+gy*gy,axis=2))
    gradient=np.clip(grad/8*255,0,255).astype(np.uint8)
    markers=np.zeros(crop.shape[:2],np.int32)
    markers[:2,:]=2;markers[-2:,:]=2;markers[:,:2]=2;markers[:,-2:]=2
    q=context['donor_bbox'];cx=(q[0]+q[2])/2-x0;cy=(q[1]+q[3])/2-y0
    cx+=seed_offset[0];cy+=seed_offset[1]
    rx=max(1.,.05*(q[2]-q[0]));ry=max(1.,.05*(q[3]-q[1]))
    yy,xx=np.indices(markers.shape);seed=((xx-cx)/rx)**2+((yy-cy)/ry)**2<=1
    markers[seed]=1
    labels=ndi.watershed_ift(gradient,markers)
    local=labels==1
    mask=np.zeros(rgb.shape[:2],bool);mask[y0:y1,x0:x1]=local
    boundary=mask&~ndi.binary_erosion(mask)
    ys,xs=np.where(mask)
    bbox=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)] if len(xs) else None
    roi_fraction=float(local.mean());status='REGION_CANDIDATE_UNVERIFIED'
    if roi_fraction<.01:status='EXTRACTION_COLLAPSED'
    elif roi_fraction>.85:status='BACKGROUND_LEAK_SUSPECT'
    return mask,boundary,dict(status=status,area_px=int(mask.sum()),bbox_xyxy=bbox,
        roi_fraction=roi_fraction,extraction_s=time.perf_counter()-start,
        rear_status='REAR_NOT_IDENTIFIED',occlusion='UNKNOWN',mask_is_truth=False,
        seed_rule='donor center ellipse 5% half-axes; ROI border background',context=context)


def minimum_width(witness,error=.15):
    """Widths compatible with SAME fixed witness pose/length and point errors."""
    required=[]
    for r in witness['residuals']:
        dx=max(abs(r['longitudinal_m'])-witness['length_m']/2,0.)
        if dx>error:return None
        required.append(2*max(0.,abs(r['lateral_m'])-math.sqrt(max(0.,error**2-dx**2))))
    return max(required,default=0.)


def projected_box(witness,width,height,ground_z,matrix,camera_spec):
    import numpy as np
    from scipy.spatial import ConvexHull
    from PIL import Image,ImageDraw
    cx,cy=witness['center_world_xy_m'];c,s=math.cos(witness['yaw_rad']),math.sin(witness['yaw_rad'])
    focal=camera_spec.width/(2*math.tan(math.radians(camera_spec.horizontal_fov_deg/2)))
    pixels=[]
    for x in (-witness['length_m']/2,witness['length_m']/2):
        for y in (-width/2,width/2):
            for z in (ground_z,ground_z+height):
                q=matrix@np.array([cx+c*x-s*y,cy+s*x+c*y,z,1.])
                if q[0]<=0:return None,None
                pixels.append((camera_spec.width/2+focal*q[1]/q[0],camera_spec.height/2-focal*q[2]/q[0]))
    hull=ConvexHull(np.array(pixels));polygon=[pixels[i] for i in hull.vertices]
    canvas=Image.new('1',(camera_spec.width,camera_spec.height));ImageDraw.Draw(canvas).polygon(polygon,fill=1)
    return np.asarray(canvas,dtype=bool),polygon


def containment_score(mask,box):
    import numpy as np
    n=int(mask.sum())
    if box is None or n==0:return dict(status='NOT_EVALUATED',coverage=None)
    missed=mask&~box;ys,xs=np.where(missed)
    return dict(status='DIAGNOSTIC_ONLY',coverage=float((mask&box).sum()/n),
        missed_mask_pixels=int(missed.sum()),missed_bbox=[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)] if len(xs) else None,
        missed_centroid=[float(xs.mean()),float(ys.mean())] if len(xs) else None,
        empty_box_space_penalized=False,impossibility_proven=False)

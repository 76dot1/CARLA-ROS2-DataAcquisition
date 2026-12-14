"""Recognize the upstream face of the unsigned-approach sign in the front RGB."""
from dataclasses import dataclass
import math

import cv2
import numpy as np


@dataclass(frozen=True)
class UnsignedSign:
    center_x: float
    center_y: float
    width: int
    # Range along the optical axis, measured from the vehicle origin. The
    # front camera is 2 m ahead of the origin, with 90-degree horizontal FOV.
    forward_m: float


def _plaque(blue, white, x, y, w, h):
    """The blue supplemental plaque sits directly below the triangle tip."""
    image_h, image_w = blue.shape
    top = y+h
    end = min(image_h, top+max(4, int(math.ceil(.54*h))))
    left, right = max(0, x), min(image_w, x+w)
    if end <= top or right <= left:
        return False
    patch = blue[top:end, left:right]
    # A white slash can split the blue face into two components. Measure
    # their shared extent over rows belonging to the plate.
    rows = np.flatnonzero(np.count_nonzero(patch, axis=1) >= max(3, .33*w))
    if not len(rows):
        return False
    first, last = rows[0], rows[-1]
    if (last-first+1 < max(2, .13*h) or last-first+1 > .49*h+1 or
            first > .22*h+1 or np.any(np.diff(rows)>2)):
        return False
    cols = np.flatnonzero(patch[first:last+1].any(axis=0))
    if not (.43*w <= cols[-1]-cols[0]+1 <= .89*w+1):
        return False
    if abs((cols[0]+cols[-1])*.5-(w-1)*.5) > .15*w+1:
        return False
    if w>=22:
        # A resolved plaque must also contain its white diagonal. Ignore
        # everything outside its measured outline (sky and sign supports).
        interior = white[top+first:top+last+1, left+cols[0]:left+cols[-1]+1]
        r,c = np.nonzero(interior)
        ph,pw = interior.shape
        if len(c)<max(2, .08*pw) or np.ptp(c)<.28*pw:
            return False
        near_middle = (c>.12*pw) & (c<.88*pw)
        r,c = r[near_middle],c[near_middle]
        if len(c)<2 or np.ptp(c)<.2*pw:
            return False
        # Projection of the upward-right slash has negative image-row slope.
        if first!=last and ph>=5 and np.mean((r-r.mean())*(c-c.mean())) >= 0.:
            return False
    return True


def _matches_entrance(forward, ahead):
    # A sign is installed 1–5 m before its entrance. The thin red border,
    # image quantization and oblique views perturb width-based range. Allow
    # these errors on either side instead of choosing the nearest junction.
    return -4.-.10*forward <= ahead-forward <= 9.+.12*forward


def find_unsigned_sign(pixels, entrance_ahead_m=None, next_entrance_ahead_m=None):
    """Find one resolved, right-hand, forward-facing triangle-and-plaque.

    Distances along the preplanned route are used only to reject detections
    that are incompatible with this entrance or also fit the following one.
    """
    if pixels is None or pixels.ndim!=3 or pixels.shape[2]<3:
        return None
    b,g,r = pixels[:,:,:3].astype(np.int16).transpose(2,0,1)
    height,width = r.shape
    red = (r>=90) & (r>g+38) & (r>b+32) & (r>1.38*g)
    blue = (b>=80) & (b>r+32) & (b>g+28)
    high,low = np.maximum(np.maximum(r,g),b),np.minimum(np.minimum(r,g),b)
    white = (low>=115) & (high-low<53)
    # A right-side sign clipped by the image edge cannot be authenticated.
    roi = red[:,width//2:].astype(np.uint8)
    contours,_ = cv2.findContours(roi,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    found = []
    for contour in contours:
        x,y,w,h = cv2.boundingRect(contour)
        x+=width//2
        if w<10 or h<8 or w>width*.30 or not .92 <= w/h <= 1.42:
            continue
        if x<=width//2 or x+w>=width or y<=0 or y+h>=height:
            continue
        cx = x+(w-1)*.5
        # A 1.6-m wide sign sits right of the travel lane. Its lower tip
        # is 2.07 m high, almost level with the calibrated front camera.
        lateral = (cx-width*.5)*1.6/w
        if not .7 <= lateral <= 14. or abs(y+h-height*.5)>.35*w+4.:
            continue
        area = cv2.contourArea(contour)
        if not .32*w*h <= area <= .68*w*h:
            continue
        poly = cv2.approxPolyDP(cv2.convexHull(contour),.055*cv2.arcLength(contour,True),True)[:,0,:]
        if len(poly)!=3:
            continue
        top1,top2,tip = sorted(poly, key=lambda p:p[1])
        if (abs(top1[1]-top2[1])>.19*h or abs(top1[0]-top2[0])<.73*w or
                abs(tip[0]-(top1[0]+top2[0])*.5)>.18*w or tip[1] < y+.75*h):
            continue
        core=white[y+int(.22*h):y+int(.48*h)+1, x+int(.39*w):x+int(.61*w)+1]
        if core.mean()<.68 or not _plaque(blue,white,x,y,w,h):
            continue
        forward = 2.+width*.5*1.6/w
        if entrance_ahead_m is not None:
            ahead=float(entrance_ahead_m)
            if not math.isfinite(ahead) or not _matches_entrance(forward,ahead):
                continue
        if next_entrance_ahead_m is not None:
            following=float(next_entrance_ahead_m)
            if (math.isnan(following) or (entrance_ahead_m is not None and following<=ahead)
                    or _matches_entrance(forward,following)):
                continue
        found.append(UnsignedSign(cx,y+(h-1)*.5,w,forward))
    return found[0] if len(found)==1 else None


class UnsignedSignTracker:
    """Require three consistent recent, distinct RGB exposures of the same face."""
    def __init__(self):
        self.last = None
        self.previous = None
        self.count = 0
        self.first = None

    def update(self, t, pixels, entrance_ahead_m=None, next_entrance_ahead_m=None):
        if not math.isfinite(t):
            self.__init__()
            return False
        if self.last is not None and t<=self.last:
            if t<self.last:
                self.__init__()
            return False
        sign=find_unsigned_sign(pixels,entrance_ahead_m,next_entrance_ahead_m)
        continuous=False
        if sign is not None and self.previous is not None and t-self.last<=.35:
            distance=math.hypot(sign.center_x-self.previous.center_x,
                                sign.center_y-self.previous.center_y)
            ratio=sign.width/self.previous.width
            continuous=.74<=ratio<=1.37 and distance<=2.+.39*sign.width
        self.count = self.count+1 if continuous else int(sign is not None)
        if not continuous:
            self.first=t
        self.previous,self.last=sign,t
        return self.count>=3 and t-self.first>=.14

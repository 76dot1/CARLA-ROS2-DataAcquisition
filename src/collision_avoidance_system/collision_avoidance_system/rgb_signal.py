"""Read a horizontal traffic head from the ego camera's original BGR pixels."""
from dataclasses import dataclass
from math import isfinite

import cv2
import numpy as np


@dataclass(frozen=True)
class LampReading:
    through: str
    left: bool = False
    red_amber: bool = False


# The housing, cell spacing and dark gaps between the lenses are visible even
# when only one lamp is lit. Sample each cell in its own projected coordinates.
_axis = np.linspace(-.45, .45, 13, dtype=np.float32)
_x, _y = np.meshgrid(_axis, _axis)
_core = _x**2 + _y**2 <= .30**2
_middle = _x**2 + _y**2 <= .18**2
_gaps = (abs(_x) >= .375) & (abs(_y) >= .225)


def read_signal(bgr, centers):
    """Decode the observed R/Y/left/G slots at a four-cell head, or return None.

    centers are image-plane locations, including the positions of unused
    slots. They select the facing approach but contain no lamp state.
    """
    if bgr is None or centers is None:
        return None
    pixels = np.asarray(bgr)
    centers = np.asarray(centers, dtype=np.float32)
    if (pixels.ndim != 3 or pixels.shape[2] not in (3, 4) or pixels.dtype != np.uint8
            or centers.shape != (4, 2) or not np.isfinite(centers).all()):
        return None
    # Refuse a backside, edge-on, extremely skewed or unresolved head.
    steps = np.diff(centers, axis=0)
    pitch = np.linalg.norm(steps, axis=1)
    if (min(pitch) < 3. or max(pitch) > 1.5 * min(pitch)
            or np.any(steps[:, 0] < .88 * pitch)):
        return None
    tangent = np.gradient(centers, axis=0)
    normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    samples = (centers[:, None, None, :] + tangent[:, None, None, :] * _x[..., None]
               + normal[:, None, None, :] * _y[..., None])
    x, y = samples[..., 0], samples[..., 1]
    h, w = pixels.shape[:2]
    if x.min() < 0 or y.min() < 0 or x.max() >= w - 1 or y.max() >= h - 1:
        return None
    cells = cv2.remap(pixels[:, :, :3], x.reshape(-1, 13), y.reshape(-1, 13),
                      cv2.INTER_LINEAR).reshape(4, 13, 13, 3).astype(np.int16)
    blue, green, red = cells.transpose(3, 0, 1, 2)
    bright = cells.max(axis=3)
    chroma = bright - cells.min(axis=3)
    # Require dark, relatively neutral backing in every slot. A coloured
    # road sign, foliage or an occluding vehicle must not authorize entry.
    dark = (bright < 140) & (chroma < 64)
    if np.any(dark[:, _gaps].mean(axis=1) < .55):
        return None
    red_lit = (red >= 100) & (green < .48 * red) & (red > blue + 35)
    amber_lit = ((red >= 105) & (green >= .48 * red) & (green <= 1.12 * red)
                 & (green > blue + 36))
    green_lit = (green >= 100) & (green > red + 40) & (green > blue + 26)
    masks = np.stack((red_lit, amber_lit, green_lit), axis=-1)
    strong = ((masks[:, _core].mean(axis=1) >= .12)
              & (masks[:, _middle].mean(axis=1) >= .16))
    lit = []
    for slot, color in enumerate((0, 1, 2, 2)):
        if np.any(np.delete(strong[slot], color)):
            return None
        lit.append(bool(strong[slot, color]))
        if not lit[-1] and dark[slot, _core].mean() < .65:
            return None  # washed out, partially covered or changing exposure
    red_on, amber_on, left, through = lit
    if red_on and not through and not (amber_on and left):
        return LampReading('red', left, amber_on)
    if not red_on and amber_on and not (through or left):
        return LampReading('amber')
    if not (red_on or amber_on) and through:
        return LampReading('green', left)
    return None


def find_signal(pixels):
    """Locate a forward-facing four-cell head above the driving corridor.

    Image rows through the matte black shell run across its entire width.
    Vote across rows so a lamp, mast or skyline touching one edge doesn't
    merge the whole head with the background.
    """
    height, width = pixels.shape[:2]
    roi = pixels[:height // 2, width // 5:width - width // 5, :3]
    boxes = set()
    # The black casing can merge into a dark facade. A second threshold
    # separates black housing pixels from the dark gray glass behind them.
    for cutoff in (47, 16, 5):
        dark = cv2.inRange(roi, (0, 0, 0), (cutoff,)*3)
        boxes.update(_housing_boxes(dark, width))
    candidates = []
    for x, y, w, h in sorted(boxes, key=lambda b: -b[2]):
        if x <= width//5 or x+w >= width-width//5 or y <= 0:
            continue  # the search window clipped the apparent housing
        cx, cy = x+(w-1)*.5, y+(h-1)*.5
        rise = height*.5-cy
        # For a level front camera, image displacement relative to the
        # horizon scales with distance, as does the shell's apparent width.
        # The 5.4 m mast and 2 m camera put the head about one
        # housing width above the horizon. Allow pitch and surface grade.
        if not (.58*w < rise < 1.48*w and abs(cx-width*.5) <= 1.35*rise):
            continue
        # Ratio of apparent shell width (including its rounded ends) to cell pitch.
        pitch = w / 5.45
        centers = [(cx+(slot-1.5)*pitch,cy) for slot in range(4)]
        reading = read_signal(pixels, centers)
        group = next((g for g in candidates if abs(cx-g[0])<w*.25 and abs(cy-g[1])<h*.45),None)
        if group is None:
            group = [cx,cy,(x,y,w,h),set()]
            candidates.append(group)
        if reading is not None:
            group[3].add(reading)
    if len(candidates) != 1:
        return None, None
    readings = candidates[0][3]
    return (next(iter(readings)) if len(readings)==1 else None), candidates[0][2]


def _housing_boxes(dark, width):
    boxes = set()
    contours, _ = cv2.findContours(dark, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    for contour in contours:
        x, y, w, h = cv2.boundingRect(contour)
        if not (14 <= w <= width * .22 and 2.7 <= w / h <= 5.8):
            continue
        if cv2.countNonZero(dark[y:y+h, x:x+w]) < w*h*.60:
            continue
        boxes.add((x+width//5, y, w, h))
    # Against a dark building the shell contour can include the building.
    # The repeated top/bottom shell rows still have sharply bounded dark runs.
    mask = dark > 0
    rows, starts = np.nonzero(np.diff(mask, axis=1, prepend=False) & mask)
    _, ends = np.nonzero(np.diff(mask, axis=1, append=False) & mask)
    lengths = ends - starts + 1
    usable = (lengths >= 14) & (lengths < width * .22)
    runs = {}
    for y, x, w in zip(rows[usable], starts[usable], lengths[usable]):
        group = runs.setdefault((int(x), int(w)), [])
        group.append(int(y))
    for (x, w), group in runs.items():
        for i, top in enumerate(group):
            for bottom in group[i+1:]:
                h = bottom - top + 1
                if h > w / 3.0:
                    break
                if h < w / 4.6 or (top > 0 and dark[top-1, x:x+w].mean() > 185):
                    continue
                if bottom+1 >= len(dark) or dark[bottom+1, x:x+w].mean() > 185:
                    continue
                boxes.add((x+width//5, top, w, h))
    return boxes


class SignalTracker:
    """Require two distinct recent exposures for movement authority."""
    MAX_AGE = .35

    def __init__(self):
        self.samples = {}

    def update(self, key, frame, stamp, now, reading):
        if (reading is None or stamp is None or now is None or frame is None
                or not isfinite(stamp) or not isfinite(now) or not -.05 <= now - stamp <= self.MAX_AGE):
            self.samples.pop(key, None)
            return None
        previous = self.samples.get(key)
        confirmed = False
        if previous is not None:
            old_frame, old_stamp, old_reading, old_confirmed = previous
            if old_frame == frame:
                if stamp != old_stamp or reading != old_reading:
                    self.samples.pop(key, None)
                    return None
                return reading if old_confirmed else None
            if frame < old_frame or stamp <= old_stamp:
                self.samples.pop(key, None)
                return None
            confirmed = stamp - old_stamp <= self.MAX_AGE and reading == old_reading
        if not reading.left and reading.through != 'green':
            confirmed = True
        self.samples[key] = (frame, stamp, reading, confirmed)
        return reading if confirmed else None

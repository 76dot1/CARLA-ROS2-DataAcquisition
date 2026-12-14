"""Find and track a signal housing in original front RGB exposures."""
from collections import deque
import numpy as np

from .rgb_signal import SignalTracker, find_signal


class FrontSignalCamera:
    def __init__(self, sensor):
        self.sensor = sensor
        self.detections = {}
        self.frames = deque(maxlen=4)
        self.reason = 'no image'
        # Only pixel data and capture sequence/timestamps enter the detector.
        sensor.listen(self.frames.append)

    def close(self):
        if self.sensor.is_alive and self.sensor.is_listening:
            self.sensor.stop()
        self.frames.clear()

    def observe(self, now):
        # The simulator can advance during route matching. Use the newest
        # exposures available at the decision tick, never a future frame.
        frames = [image for image in tuple(self.frames) if image.timestamp <= now + 1e-5][-2:]
        if not frames:
            self.reason = 'no RGB image for this tick'
            return None
        age = now - frames[-1].timestamp
        if age > SignalTracker.MAX_AGE:
            self.reason = f'stale RGB ({age:.2f}s)'
            return None
        tracker = SignalTracker()
        confirmed = None
        previous_box = None
        for image in frames:
            if image.frame not in self.detections:
                pixels = np.frombuffer(image.raw_data, np.uint8).reshape(image.height, image.width, 4)
                self.detections[image.frame] = find_signal(pixels)
            reading, box = self.detections[image.frame]
            if box and previous_box:
                x, y, w, h = box
                px, py, pw, ph = previous_box
                if min(x+w, px+pw) <= max(x, px) or min(y+h, py+ph) <= max(y, py):
                    tracker = SignalTracker()
            previous_box = box
            self.reason = 'awaiting confirmation' if reading else 'no unambiguous head in forward RGB'
            confirmed = tracker.update('front', image.frame, image.timestamp, image.timestamp, reading)
        self.detections = {im.frame: self.detections[im.frame] for im in frames}
        if confirmed is not None:
            self.reason = 'observed'
        return confirmed

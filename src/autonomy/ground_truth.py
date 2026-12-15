"""Evaluation-only sink. Deliberately not an EgoState/control provider."""
from dataclasses import dataclass

from .types import Point, Stamp, Source, finite


@dataclass(frozen=True)
class GroundTruthSample:
    position: Point
    speed_mps: float
    yaw_rad: float
    stamp: Stamp

    def __post_init__(self):
        if (not isinstance(self.position, Point) or not self.position.valid()
                or not finite(self.speed_mps) or self.speed_mps < 0 or not finite(self.yaw_rad)
                or not isinstance(self.stamp, Stamp) or self.stamp.source is not Source.GROUND_TRUTH
                or self.stamp.valid is not True or type(self.stamp.frame) is not int or self.stamp.frame < 0
                or not finite(self.stamp.timestamp_s) or self.stamp.timestamp_s < 0):
            raise ValueError('Invalid evaluation truth')


class GroundTruthObserver:
    """Stores a supplied truth record; future adapter acquisition is NOT implemented."""
    def __init__(self):
        self.latest_truth = None

    def record_truth(self, sample: GroundTruthSample):
        if type(sample) is not GroundTruthSample:
            raise TypeError('GroundTruthSample required')
        if self.latest_truth and (sample.stamp.frame <= self.latest_truth.stamp.frame
                                 or sample.stamp.timestamp_s <= self.latest_truth.stamp.timestamp_s):
            raise ValueError('Truth record not increasing')
        self.latest_truth = sample

"""Optional RF-DETR output boundary; core imports never require ML packages.

An injected predictor consumes the unchanged RGB DetectorImage and returns
supervision-like xyxy/confidence/class_id arrays in ORIGINAL image pixels.
RF-DETR's own predict() already restores original coordinates. No rescale,
clipping, NMS, filtering, IO or model download occurs here. B3A validates the
converted batch before exposing any VehicleCandidate.
"""
from typing import Callable, Mapping

from .m3_vehicle_detection import DetectionBatch, DetectorImage, DetectorMetadata, RawDetection


def _list(value):
    converted = value.tolist() if callable(getattr(value, 'tolist', None)) else value
    if type(converted) not in (list, tuple):
        raise ValueError('INVALID_RFDETR_ARRAY')
    return converted


class RFDetrVehicleBackend:
    def __init__(self, predictor: Callable, metadata: DetectorMetadata,
                 class_names: Mapping[int, str]):
        if (not callable(predictor) or type(metadata) is not DetectorMetadata
                or not class_names or any(type(k) is not int or k < 0
                    or type(v) is not str or not v.strip() for k, v in class_names.items())):
            raise ValueError('INVALID_RFDETR_CONFIGURATION')
        self.metadata = metadata
        self._predictor = predictor
        self._class_names = dict(class_names)

    def detect(self, image_input: DetectorImage) -> DetectionBatch:
        if type(image_input) is not DetectorImage or image_input.channel_order != 'RGB':
            raise ValueError('RFDETR_REQUIRES_RGB')
        output = self._predictor(image_input)
        boxes = _list(output.xyxy)
        scores = _list(output.confidence)
        ids = _list(output.class_id)
        if not len(boxes) == len(scores) == len(ids):
            raise ValueError('RFDETR_ARRAY_LENGTH_MISMATCH')
        detections = []
        for box, score, class_id in zip(boxes, scores, ids):
            if type(class_id) is not int or class_id not in self._class_names:
                raise ValueError('UNKNOWN_RFDETR_CLASS_ID')
            # Numeric/bounds/area/confidence checks remain canonical in B3A.
            detections.append(RawDetection(tuple(_list(box)),
                self._class_names[class_id], score, class_id))
        return DetectionBatch('SUCCESS', image_input.origin, self.metadata, tuple(detections), True)

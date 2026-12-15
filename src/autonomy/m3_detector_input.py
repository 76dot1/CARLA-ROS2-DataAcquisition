"""Explicit per-run Nano input shape; model/camera defaults stay unchanged."""


class DetectorInput:
    def __init__(self, model, torch, resolution=384):
        if type(resolution) is not int or resolution not in (384, 512):
            raise ValueError('Only default384 or approved512 input is supported')
        self.model = model
        self.torch = torch
        self.resolution = resolution
        self.record = dict(default_resolution=384, model_construction_resolution=384,
                           requested_resolution=resolution, applied_shape=None,
                           dtype=None, forward_calls=0, original_bbox_size=None)
        model.model.model.register_forward_pre_hook(self._forward)
        model.model.postprocess.register_forward_pre_hook(self._post, with_kwargs=True)

    def _forward(self, module, args):
        tensor = args[0]
        if hasattr(tensor, 'tensors'):
            tensor = tensor.tensors
        shape = list(tensor.shape)
        if shape != [1, 3, self.resolution, self.resolution] or tensor.dtype != self.torch.float32:
            raise RuntimeError('Detector actual input shape/FP32 mismatch; no fallback')
        self.record.update(applied_shape=shape, dtype='float32',
                           forward_calls=self.record['forward_calls'] + 1)

    def _post(self, module, args, kwargs):
        # target_sizes is created by RF-DETR on the original image device.
        # Do not copy a GPU tensor here: that would introduce a new synchronization.
        if tuple(kwargs['target_sizes'].shape) != (1, 2):
            raise RuntimeError('Detector original-size batch mismatch')

    def predict(self, array):
        if tuple(array.shape) != (720, 1280, 3):
            raise RuntimeError('Expected original 1280x720 RGB; no rescaling here')
        self.record['original_bbox_size'] = [1280, 720]
        options = dict(threshold=.05, include_source_image=False)
        if self.resolution != 384:
            options['shape'] = (self.resolution, self.resolution)
        return self.model.predict(array, **options)

class _Obj:
    def __init__(self, *a, **k):
        self.a, self.k = a, k
        for n, v in zip(('x', 'y', 'z'), a):
            setattr(self, n, v)
        for n, v in k.items():
            setattr(self, n, v)
Location = Transform = Rotation = Vector3D = WalkerControl = VehicleControl = Color = _Obj
class LaneType:
    Driving, Shoulder, Any = 1, 2, 3
class VehicleLightState:
    NONE, Position, LowBeam, LeftBlinker, RightBlinker = 0, 1, 2, 4, 8
    def __new__(cls, v): return v

"""C6 test-only packet boundary. Localization and normal adapters are unchanged."""
from dataclasses import asdict

from .m2_control_adapter import M2ControlAdapter

FAULT_CYCLE = 101  # One-based collection cycle, frozen before actual trial.


class GnssPacketDrop:
    """Remove exactly one received GNSS packet from the provider input, not raw log."""
    def __init__(self):
        self.cycles = 0
        self.event = None

    def deliver(self, clock, gnss, imu, raw):
        self.cycles += 1
        if self.cycles != FAULT_CYCLE:
            return gnss, imu, raw
        if raw['collector_violation'] or gnss is None or imu is None:
            raise ValueError('Natural input fault precedes scheduled injection')
        self.event = dict(kind='DROP_GNSS_PROVIDER_PACKET_ONCE', cycle=self.cycles,
                          frame=clock.frame, timestamp_s=clock.timestamp_s,
                          dropped_measurement=asdict(gnss), delivered_gnss=None,
                          imu_frame=imu.stamp.frame,
                          boundary='after raw collection, before provider.update')
        return None, imu, dict(raw, fault_injection=self.event)


class SensorLossAdapter(M2ControlAdapter):
    def __init__(self, folder):
        super().__init__(folder, profile='N0', seed=2042)
        self.injection = GnssPacketDrop()

    def advance_sensors(self):
        clock, gnss, imu, raw = super().advance_sensors()
        gnss, imu, raw = self.injection.deliver(clock, gnss, imu, raw)
        return clock, gnss, imu, raw

    def applied_control_snapshot(self):
        """Read after a physics tick; actor handles remain inside the adapter."""
        self._require_vehicle()
        value = self._vehicle.get_control()
        return dict(steer=value.steer, throttle=value.throttle, brake=value.brake)

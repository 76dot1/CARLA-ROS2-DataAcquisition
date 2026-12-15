"""M3 tick-request spacing; no missed-deadline catch-up or simulation restamping."""
import time


class TickPacer:
    def __init__(self, *, clock=time.monotonic_ns, sleep=time.sleep):
        self.clock = clock
        self.sleep = sleep
        self.previous = None

    def request(self, tick):
        entered = self.clock()
        now = entered
        if self.previous is not None and now < self.previous:
            raise RuntimeError('Monotonic clock moved backwards')
        while self.previous is not None and now - self.previous < 50_000_000:
            self.sleep((50_000_000 - (now - self.previous)) / 1e9)
            later = self.clock()
            if later < now:
                raise RuntimeError('Monotonic clock moved backwards')
            now = later
        started = self.clock()
        interval = None if self.previous is None else started - self.previous
        self.previous = started  # Reanchor every actual request, including after a stall.
        frame = tick()
        returned = self.clock()
        return frame, dict(request_monotonic_ns=started, return_monotonic_ns=returned,
            previous_request_interval_ns=interval, pacer_wait_ns=started-entered,
            period_ns=50_000_000, policy='NO_CATCH_UP')

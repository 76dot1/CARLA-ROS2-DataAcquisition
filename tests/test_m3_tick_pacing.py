"""Fake nanosecond clock: no CARLA, inference or real sleeping."""
import unittest
from types import SimpleNamespace
from autonomy.m3_tick_pacing import TickPacer
from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter

class Clock:
    def __init__(self): self.now=0; self.waits=[]; self.requests=[]
    def read(self): return self.now
    def sleep(self,s): self.waits.append(s); self.now+=round(s*1e9)
    def tick(self,*args): self.requests.append(self.now); return len(self.requests)

class PacingTests(unittest.TestCase):
    def setUp(self):
        self.c=Clock(); self.p=TickPacer(clock=self.c.read,sleep=self.c.sleep)
    def request(self): return self.p.request(self.c.tick)[1]
    def test_first_immediate(self):
        r=self.request();self.assertEqual(0,r['pacer_wait_ns']);self.assertIsNone(r['previous_request_interval_ns'])
    def test_twenty_ms_waits_thirty(self):
        self.request();self.c.now+=20_000_000;r=self.request()
        self.assertEqual(30_000_000,r['pacer_wait_ns']);self.assertEqual(50_000_000,r['previous_request_interval_ns'])
    def test_exact_fifty_no_wait(self):
        self.request();self.c.now+=50_000_000;self.assertEqual(0,self.request()['pacer_wait_ns'])
    def test_stall_reanchors_no_burst(self):
        self.request();self.c.now+=200_000_000
        self.assertEqual(0,self.request()['pacer_wait_ns'])
        self.assertEqual(50_000_000,self.request()['pacer_wait_ns'])
        self.assertEqual([0,200_000_000,250_000_000],self.c.requests)
    def test_short_sleeps_rechecked(self):
        def short(s): self.c.now+=max(1,round(s*1e9)//2)
        self.p.sleep=short;self.request();self.assertGreaterEqual(self.request()['previous_request_interval_ns'],50_000_000)
    def test_backwards_clock_rejected(self):
        self.request();self.c.now=-1
        with self.assertRaises(RuntimeError):self.request()
    def test_rpc_duration_not_extra_sleep(self):
        def slow(): self.c.tick();self.c.now+=80_000_000;return 1
        _,r=self.p.request(slow)
        self.assertEqual(80_000_000,r['return_monotonic_ns']-r['request_monotonic_ns'])
        self.assertEqual(0,self.request()['pacer_wait_ns'])
    def test_adapter_boundary_enabled_and_disabled(self):
        a=M3DetectorAdapter.__new__(M3DetectorAdapter);a._world=SimpleNamespace(tick=self.c.tick);a.tick_pacer=self.p
        a._request_tick();a._request_tick()
        self.assertEqual([0,50_000_000],self.c.requests)
        self.assertEqual(50_000_000,a.exact_tick_timing['previous_request_interval_ns'])
        a.tick_pacer=None;a._request_tick()
        self.assertEqual([0,50_000_000,50_000_000],self.c.requests)

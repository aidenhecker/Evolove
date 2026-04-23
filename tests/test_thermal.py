"""Thermal meter — Landauer arithmetic + tick accumulation."""
from __future__ import annotations

import math
import time

from omnitron.thermal import (
    BITS_PER_TOKEN_APPROX,
    BOLTZMANN_K,
    LANDAUER_J_PER_BIT,
    ROOM_TEMP_K,
    ThermalMeter,
)


class TestLandauerConstants:
    def test_landauer_bound(self):
        expected = BOLTZMANN_K * ROOM_TEMP_K * math.log(2)
        assert LANDAUER_J_PER_BIT == expected
        # Sanity: at room temperature this should be around 2.87e-21 J
        assert 2.8e-21 < LANDAUER_J_PER_BIT < 2.95e-21


class TestMeter:
    def test_initial_zero(self):
        m = ThermalMeter()
        assert m.token_count == 0
        assert m.joules() == 0.0
        assert m.picojoules() == 0.0

    def test_tick_accumulates(self):
        m = ThermalMeter()
        m.tick()
        m.tick(n=3)
        assert m.token_count == 4

    def test_joules_scales_with_tokens(self):
        m = ThermalMeter(bits_per_token=BITS_PER_TOKEN_APPROX)
        m.tick(n=100)
        expected = 100 * BITS_PER_TOKEN_APPROX * LANDAUER_J_PER_BIT
        assert m.joules() == expected
        assert m.picojoules() == expected * 1e12

    def test_reset(self):
        m = ThermalMeter()
        m.tick(n=50)
        assert m.token_count == 50
        m.reset()
        assert m.token_count == 0

    def test_wall_seconds_monotonic(self):
        m = ThermalMeter()
        t0 = m.wall_seconds()
        time.sleep(0.05)
        t1 = m.wall_seconds()
        assert t1 > t0

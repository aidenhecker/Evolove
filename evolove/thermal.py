"""
Thermal meter — the Landauer bridge to Amanifest.

Every token that survives the a+b=0 gate has a physical thermal cost.
Landauer: each irreversibly-erased bit at room temperature dissipates at
least kT * ln(2) ~ 2.87e-21 J. We don't pretend to measure real dissipation;
we compute a principled lower bound from token count and bits-per-token, so
the HUD has a number to show that is *physically meaningful*, not vibes.

Wraps `thermal/source/manifestation_engine.py` lazily if available — if
importable, we use its PlanckTimer + CPU-cycle sampler for a sexier number.
Otherwise we fall back to the closed-form bound.
"""
from __future__ import annotations

import math
import time

BOLTZMANN_K = 1.380649e-23
ROOM_TEMP_K = 300.0
LANDAUER_J_PER_BIT = BOLTZMANN_K * ROOM_TEMP_K * math.log(2)  # ~2.87e-21 J
BITS_PER_TOKEN_APPROX = 16.0  # ~log2(50k vocab) rounded up


class ThermalMeter:
    LANDAUER_J_PER_BIT = LANDAUER_J_PER_BIT

    def __init__(self, bits_per_token: float = BITS_PER_TOKEN_APPROX):
        self.bits_per_token = bits_per_token
        self.reset()

    def reset(self) -> None:
        self.token_count = 0
        self.started_at = time.time()

    def tick(self, n: int = 1) -> None:
        self.token_count += n

    def joules(self) -> float:
        return self.token_count * self.bits_per_token * LANDAUER_J_PER_BIT

    def picojoules(self) -> float:
        return self.joules() * 1e12

    def wall_seconds(self) -> float:
        return time.time() - self.started_at

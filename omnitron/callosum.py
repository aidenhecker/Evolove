"""
Corpus Callosum — the bus that carries WHEM-tagged messages between LOVE and
EVOL. In a brain it's ~200 million axons; here it's an asyncio fan-out.

Every subscriber gets every StrandEvent. Subscribers include:
    - Zeropoint gate (absorbs into WHEM buckets)
    - Thermal HUD (counts tokens for Landauer math)
    - WebSocket server (pushes JSON to the 3D viz)
    - Terminal renderer (rich two-column output)
"""
from __future__ import annotations

import asyncio

from .strands import StrandEvent


class Callosum:
    def __init__(self):
        self._subs: list[asyncio.Queue[StrandEvent]] = []

    def subscribe(self) -> asyncio.Queue[StrandEvent]:
        q: asyncio.Queue[StrandEvent] = asyncio.Queue(maxsize=1024)
        self._subs.append(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        try:
            self._subs.remove(q)
        except ValueError:
            pass

    async def publish(self, ev: StrandEvent) -> None:
        for q in list(self._subs):
            try:
                q.put_nowait(ev)
            except asyncio.QueueFull:
                pass  # drop on slow consumer — we value liveness over completeness

    async def drive(self, strand, prompt: str) -> None:
        """Consume a Strand's stream into the bus."""
        async for ev in strand.stream(prompt):
            await self.publish(ev)

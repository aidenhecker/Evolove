"""
Corpus Callosum — the bus that carries WHEM-tagged envelopes between LOVE and
EVOL. In a brain it's ~200 million axons; here it's an asyncio fan-out of
plain dicts (the public port-7777 WS envelope shape).

Subscribers include:
    - Thermal HUD (counts tokens for Landauer math)
    - WebSocket server (pushes JSON to the 3D viz)
    - Terminal renderer (rich two-column output)

The Zeropoint gate does NOT subscribe via Callosum — server.py absorbs
StrandEvents into it directly inside the `pump` coroutine, before wrapping
them into {type:"token", ...} envelopes for the bus.
"""
from __future__ import annotations

import asyncio
from typing import Any


Envelope = dict[str, Any]


class Callosum:
    def __init__(self):
        self._subs: list[asyncio.Queue[Envelope]] = []

    def subscribe(self) -> asyncio.Queue[Envelope]:
        q: asyncio.Queue[Envelope] = asyncio.Queue(maxsize=1024)
        self._subs.append(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        try:
            self._subs.remove(q)
        except ValueError:
            pass

    async def publish(self, envelope: Envelope) -> None:
        for q in list(self._subs):
            try:
                q.put_nowait(envelope)
            except asyncio.QueueFull:
                pass  # drop on slow consumer — we value liveness over completeness

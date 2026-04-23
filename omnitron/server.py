"""
WebSocket server — the single surface everything plugs into.

    GET  /               -> tiny status page
    WS   /stream         -> newline-delimited JSON events: {strand, text, codon, whem, idx}
    POST /prompt         -> start a new a/b/gated run with this prompt
    GET  /thermal        -> Landauer joules-per-token, cumulative

The viz, the VS Code extension, Talon, and the terminal REPL all talk to
this one process. No other IPC in v0.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .callosum import Callosum
from .observer import get_observer
from .strands import make_pair, StrandEvent
from .zeropoint import DEFAULT_THRESHOLD, Zeropoint
from .thermal import ThermalMeter


MAX_PROMPT_CHARS = 8192


bus = Callosum()
thermal = ThermalMeter()
_state: dict = {"running": False, "last_prompt": "", "last_result": None}
# Guards the check-then-set in POST /prompt so two concurrent requests can't
# both sneak past `running` being False. The lock is not awaited inside _run —
# it's only held across the transition, so long runs don't block HTTP workers.
_state_lock = asyncio.Lock()


class PromptIn(BaseModel):
    prompt: str = Field(min_length=1, max_length=MAX_PROMPT_CHARS)
    threshold: float = Field(default=DEFAULT_THRESHOLD, ge=0.0, le=1.0)


async def _run(prompt: str, threshold: float) -> None:
    alpha, beta = make_pair()
    gate = Zeropoint(threshold=threshold)
    observer = get_observer()
    identity = observer.identity_context()
    thermal.reset()

    async def pump(strand):
        async for ev in strand.stream(prompt):
            gate.absorb(ev)
            thermal.tick()
            await bus.publish(ev)

    # POST /prompt already flipped running=True under the lock.
    _state["last_result"] = None
    try:
        await asyncio.gather(pump(alpha), pump(beta))
        result = gate.evaluate()
        _state["last_result"] = {
            "agreement": result.agreement,
            "scores": {w.value: s for w, s in result.scores.items()},
            "kept": {w.value: t for w, t in result.kept.items()},
            "dropped": {w.value: t for w, t in result.dropped.items()},
            "observer_count": observer.count,
        }
        # stream the distilled ZEROPOINT answer — injecting the observer's
        # accumulated identity so the voice is continuous across runs.
        whem_tag = next(iter(result.kept), next(iter(result.scores)))
        distilled_chunks: list[str] = []
        idx = 0
        async for chunk in gate.distill(prompt, result, identity=identity):
            idx += 1
            thermal.tick()
            distilled_chunks.append(chunk)
            ev = StrandEvent(
                strand="ZEROPOINT",
                text=chunk,
                codon="*Z*",
                whem=whem_tag,
                index=idx,
            )
            await bus.publish(ev)
        # Commit this exchange to the observer's long-term memory.
        distilled_text = "".join(distilled_chunks)
        entry = observer.record(
            prompt=prompt,
            agreement=result.agreement,
            scores={w.value: s for w, s in result.scores.items()},
            kept={w.value: t for w, t in result.kept.items()},
            distilled=distilled_text,
        )
        _state["last_result"]["observer_count"] = observer.count
        _state["last_result"]["observer_run_id"] = entry.run_id
    finally:
        _state["running"] = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "name": "OMNITRON",
        "running": _state["running"],
        "last_prompt": _state["last_prompt"],
        "thermal_joules": thermal.joules(),
        "thermal_tokens": thermal.token_count,
    }


@app.post("/prompt")
async def prompt(body: PromptIn):
    async with _state_lock:
        if _state["running"]:
            raise HTTPException(status_code=409, detail="busy")
        _state["running"] = True
        _state["last_prompt"] = body.prompt
    asyncio.create_task(_run(body.prompt, body.threshold))
    return {"ok": True}


@app.get("/thermal")
async def thermal_endpoint():
    return {
        "joules": thermal.joules(),
        "tokens": thermal.token_count,
        "landauer_limit_j_per_bit": thermal.LANDAUER_J_PER_BIT,
        "wall_seconds": thermal.wall_seconds(),
    }


@app.get("/result")
async def last_result():
    return _state["last_result"] or {}


@app.get("/observer")
async def observer_state():
    obs = get_observer()
    return {
        "count": obs.count,
        "themes": obs.themes()[:12],
        "recent": [
            {
                "run_id": e.run_id,
                "t": e.t,
                "prompt": e.prompt,
                "agreement": e.agreement,
                "distilled": e.distilled,
            }
            for e in obs.tail(8)
        ],
        "identity": obs.read_identity(),
    }


@app.post("/observer/consolidate")
async def observer_consolidate():
    obs = get_observer()
    text = await obs.consolidate()
    return {"ok": True, "identity_chars": len(text)}


@app.websocket("/stream")
async def stream(ws: WebSocket):
    await ws.accept()
    q = bus.subscribe()
    try:
        while True:
            ev: StrandEvent = await q.get()
            await ws.send_text(json.dumps({
                "strand": ev.strand,
                "text": ev.text,
                "codon": ev.codon,
                "whem": ev.whem.value,
                "idx": ev.index,
                "t": time.time(),
            }))
    except WebSocketDisconnect:
        pass
    finally:
        bus.unsubscribe(q)


def main():
    import uvicorn
    host = os.getenv("OMNITRON_HOST", "127.0.0.1")
    port = int(os.getenv("OMNITRON_PORT", "7777"))
    uvicorn.run("omnitron.server:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()

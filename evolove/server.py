"""
EVOLOVE public port 7777 contract.

One process. All clients (viz, editor, Talon, CLI) use this surface.

    GET  /                    static helix viz (HTML)
    GET  /status              machine-readable status + counters
    POST /prompt              body: {text: str, threshold?: float}  (alias: prompt)
    GET  /result              last completed run (agreement, scores, kept, distilled, shape)
    GET  /chromosome          last run as narrative-complete anatomy (.to_summary())
    GET  /thermal             {pj, bits, kt_ln2, tokens, wall_seconds}
    GET  /observe             observer snapshot {count, themes, shapes, recent, identity}
    POST /consolidate         rewrite identity.md, returns the markdown

    WS   /stream              typed JSON events, one per line:
        {type: "token",      strand: "love"|"evol", text, whem, idx}
        {type: "distill",    text, idx}                   (ZEROPOINT chunks)
        {type: "score",      whem, jaccard, pass, angle_deg}     (per bucket at gate time)
        {type: "phase",      alpha, beta, sum, cosine, magnitude, sum_angle_deg, agreement}
        {type: "thermal",    pj, bits, tokens}
        {type: "observer",   count, themes}
        {type: "chromosome", ... full to_summary()}       (one per run, end-of-run)
        {type: "run",        phase: "start"|"end", agreement?: float}

Backwards aliases kept: GET /observer, POST /observer/consolidate, legacy
event shape still available to WS clients that send a `?v=0` query string.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .callosum import Callosum
from .chromosome import Chromosome
from .observer import get_observer
from .strands import make_pair
from .zeropoint import DEFAULT_THRESHOLD, Zeropoint
from .thermal import ThermalMeter


MAX_PROMPT_CHARS = 8192


bus = Callosum()
thermal = ThermalMeter()
_state: dict = {"running": False, "last_prompt": "", "last_result": None, "last_chromosome": None}
# Guards the check-then-set in POST /prompt so two concurrent requests can't
# both sneak past `running` being False. The lock is not awaited inside _run —
# it's only held across the transition, so long runs don't block HTTP workers.
_state_lock = asyncio.Lock()


class PromptIn(BaseModel):
    # Canonical field name is `text`. `prompt` kept as a Pydantic alias so
    # older viz/curl snippets still land — but the doc, README, and install
    # quickstart all show `text`.
    text: str = Field(min_length=1, max_length=MAX_PROMPT_CHARS, alias="prompt")
    threshold: float = Field(default=DEFAULT_THRESHOLD, ge=0.0, le=1.0)

    model_config = {"populate_by_name": True}


# Wire-layer strand naming. Internal code uses "LOVE"/"EVOL"/"ZEROPOINT"
# (grep-friendly); the public WS envelope uses lowercase per CLAUDE.md.
_WIRE_STRAND = {"LOVE": "love", "EVOL": "evol", "ZEROPOINT": "zeropoint"}

# Emit a thermal envelope every N token-ticks to keep the HUD responsive
# without spamming the WS (tokens can arrive >100/s on hot runs).
THERMAL_EMIT_EVERY = 10


async def _run(prompt: str, threshold: float) -> None:
    alpha, beta = make_pair()
    gate = Zeropoint(threshold=threshold)
    observer = get_observer()
    identity = observer.identity_context()
    thermal.reset()

    async def emit_thermal() -> None:
        await bus.publish({
            "type": "thermal",
            "pj": thermal.joules() * 1e12,
            "bits": thermal.token_count * thermal.bits_per_token,
            "tokens": thermal.token_count,
        })

    async def pump(strand):
        async for ev in strand.stream(prompt):
            gate.absorb(ev)
            thermal.tick()
            await bus.publish({
                "type": "token",
                "strand": _WIRE_STRAND.get(ev.strand, ev.strand.lower()),
                "text": ev.text,
                "whem": ev.whem.value,
                "idx": ev.index,
                "codon": ev.codon,
            })
            if thermal.token_count % THERMAL_EMIT_EVERY == 0:
                await emit_thermal()

    # POST /prompt already flipped running=True under the lock.
    _state["last_result"] = None
    _state["last_chromosome"] = None
    t_start = time.time()
    await bus.publish({"type": "run", "phase": "start", "prompt": prompt})

    try:
        await asyncio.gather(pump(alpha), pump(beta))
        result = gate.evaluate()

        # Emit one score envelope per WHEM bucket — phase + lexical together.
        # The viz reads these to colour the per-bucket sectors of the chromosome.
        from .zeropoint import WHEM_ANGLES
        import math as _math
        for w, s in result.scores.items():
            await bus.publish({
                "type": "score",
                "whem": w.value,
                "jaccard": s,
                "pass": s >= threshold,
                "angle_deg": _math.degrees(WHEM_ANGLES[w]),
            })

        # Emit the phase envelope — the sum-of-angles gate made visible.
        # α and β are 2D vectors on the WHEM compass; their sum is the
        # surviving thought's direction; cos(arg α − arg β) is the scalar
        # the gate answers with.
        await bus.publish({
            "type": "phase",
            "alpha":   {"x": result.alpha_vector[0], "y": result.alpha_vector[1]},
            "beta":    {"x": result.beta_vector[0],  "y": result.beta_vector[1]},
            "sum":     {"x": result.sum_vector[0],   "y": result.sum_vector[1]},
            "cosine": result.phase_cosine,
            "magnitude": result.phase_magnitude,
            "sum_angle_deg": result.phase_angle_deg,
            "agreement": result.agreement,
        })

        # Persist gate state to /result before distill starts so HTTP pollers
        # can see agreement+scores while ZEROPOINT is still streaming.
        _state["last_result"] = {
            # public (CLAUDE.md) keys
            "love": result.alpha_buf,
            "evol": result.beta_buf,
            "scores": {w.value: s for w, s in result.scores.items()},
            "distill": "",
            "thermal_pj": thermal.joules() * 1e12,
            # phase — the sum-of-angles signal (new primary metric)
            "phase": {
                "alpha":   {"x": result.alpha_vector[0], "y": result.alpha_vector[1]},
                "beta":    {"x": result.beta_vector[0],  "y": result.beta_vector[1]},
                "sum":     {"x": result.sum_vector[0],   "y": result.sum_vector[1]},
                "cosine":    result.phase_cosine,
                "magnitude": result.phase_magnitude,
                "sum_angle_deg": result.phase_angle_deg,
            },
            # legacy/supporting keys
            "agreement": result.agreement,
            "overall_jaccard": result.overall,
            "kept":    {w.value: t for w, t in result.kept.items()},
            "dropped": {w.value: t for w, t in result.dropped.items()},
            "observer_count": observer.count,
        }

        # Stream distilled ZEROPOINT answer — identity injected from observer.
        distilled_chunks: list[str] = []
        idx = 0
        async for chunk in gate.distill(prompt, result, identity=identity):
            idx += 1
            thermal.tick()
            distilled_chunks.append(chunk)
            await bus.publish({
                "type": "distill",
                "text": chunk,
                "idx": idx,
            })
            if thermal.token_count % THERMAL_EMIT_EVERY == 0:
                await emit_thermal()

        # Final thermal reading for this run.
        await emit_thermal()

        # Freeze the run as a Chromosome. We ask the observer for its
        # upcoming run_id first so the Chromosome is built exactly once,
        # with the real id baked in, and the observer records against
        # the canonical shape it produced.
        distilled_text = "".join(distilled_chunks)
        t_end = time.time()
        chromo = Chromosome.from_run(
            prompt=prompt,
            love_buf=result.alpha_buf,
            evol_buf=result.beta_buf,
            love_tokens=getattr(alpha, "_idx", 0),
            evol_tokens=getattr(beta, "_idx", 0),
            gate=result,
            threshold=threshold,
            distilled=distilled_text,
            t_start=t_start,
            t_end=t_end,
            run_id=observer.next_run_id,
            thermal_pj=thermal.joules() * 1e12,
        )
        entry = observer.record(
            prompt=prompt,
            agreement=result.agreement,
            scores={w.value: s for w, s in result.scores.items()},
            kept={w.value: t for w, t in result.kept.items()},
            distilled=distilled_text,
            shape=chromo.shape,
        )
        assert entry.run_id == chromo.run_id, \
            "observer.next_run_id drift — another thread recorded in between"
        _state["last_chromosome"] = chromo
        _state["last_result"]["distill"] = distilled_text
        _state["last_result"]["thermal_pj"] = thermal.joules() * 1e12
        _state["last_result"]["observer_count"] = observer.count
        _state["last_result"]["observer_run_id"] = entry.run_id
        _state["last_result"]["shape"] = chromo.shape

        await bus.publish({
            "type": "observer",
            "count": observer.count,
            "themes": [w for w, _ in observer.themes()[:8]],
        })
        # One envelope that carries the whole run as a chromosome. Clients
        # that want the complete anatomy can subscribe to this instead of
        # reassembling tokens/scores/phase/distill themselves.
        await bus.publish({
            "type": "chromosome",
            **chromo.to_summary(),
        })
        await bus.publish({
            "type": "run",
            "phase": "end",
            "agreement": result.agreement,
        })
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


@app.get("/status")
async def status():
    """Machine-readable status. Browsers hitting `/` get the helix viz via
    StaticFiles; programs poll `/status` instead."""
    return {
        "name": "EVOLOVE",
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
        _state["last_prompt"] = body.text
    asyncio.create_task(_run(body.text, body.threshold))
    return {"ok": True}


@app.get("/thermal")
async def thermal_endpoint():
    j = thermal.joules()
    bits = thermal.token_count * thermal.bits_per_token
    return {
        # public (CLAUDE.md) keys
        "pj": j * 1e12,
        "bits": bits,
        "kt_ln2": thermal.LANDAUER_J_PER_BIT,
        # context
        "tokens": thermal.token_count,
        "wall_seconds": thermal.wall_seconds(),
        # legacy (viz + extension still read these)
        "joules": j,
        "landauer_limit_j_per_bit": thermal.LANDAUER_J_PER_BIT,
    }


@app.get("/result")
async def last_result():
    return _state["last_result"] or {}


@app.get("/chromosome")
async def last_chromosome():
    """Most recent run as a narrative-complete chromosome summary.

    Shape fields:
        shape        4-char TACG signature — e.g. "T.C." if only W and E
                     buckets survived the gate.
        agreement    mean of non-zero jaccard scores, [0, 1].
        kept         dict of WHEM -> joined surviving text per bucket.
        dropped_whem list of WHEM bucket letters that did NOT survive.
        love_tokens  α-strand token count.
        evol_tokens  β-strand token count.
        long_arm     the ZEROPOINT distilled answer (the centromere's
                     synthesis of the kept buckets).
        duration_s   wall time telomere-to-telomere.
        thermal_pj   Landauer lower bound (picojoules).
    """
    chromo = _state.get("last_chromosome")
    if chromo is None:
        return {}
    return chromo.to_summary()


async def _observer_state() -> dict:
    obs = get_observer()
    return {
        "count": obs.count,
        "themes": obs.themes()[:12],
        "shapes": obs.shape_frequency()[:12],   # TACG anatomy histogram
        "recent": [
            {
                "run_id": e.run_id,
                "t": e.t,
                "prompt": e.prompt,
                "agreement": e.agreement,
                "shape": e.shape,
                "distilled": e.distilled,
            }
            for e in obs.tail(8)
        ],
        "identity": obs.read_identity(),
    }


async def _observer_consolidate() -> dict:
    obs = get_observer()
    text = await obs.consolidate()
    return {"ok": True, "identity_chars": len(text)}


# Primary routes per module docstring / CLAUDE.md contract.
@app.get("/observe")
async def observe_state():
    return await _observer_state()


@app.post("/consolidate")
async def consolidate():
    return await _observer_consolidate()


# Backwards aliases — remove once VS Code extension + Talon + viz migrate.
@app.get("/observer")
async def observer_state_legacy():
    return await _observer_state()


@app.post("/observer/consolidate")
async def observer_consolidate_legacy():
    return await _observer_consolidate()


def _legacy_flatten(env: dict) -> dict | None:
    """Re-render a typed envelope into the pre-cutover flat shape.

    Only `token` and `distill` envelopes had visible wire equivalents in v0;
    the rest (run/score/thermal/observer) never existed and are dropped.
    Used exclusively by WS clients that opt in via `?v=0`.
    """
    t = env.get("type")
    if t == "token":
        strand_up = env["strand"].upper()
        return {
            "strand": strand_up,
            "text": env.get("text", ""),
            "codon": env.get("codon", ""),
            "whem": env.get("whem", "M"),
            "idx": env.get("idx", 0),
            "t": time.time(),
        }
    if t == "distill":
        return {
            "strand": "ZEROPOINT",
            "text": env.get("text", ""),
            "codon": "*Z*",
            "whem": "M",
            "idx": env.get("idx", 0),
            "t": time.time(),
        }
    return None


@app.websocket("/stream")
async def stream(ws: WebSocket):
    await ws.accept()
    legacy = ws.query_params.get("v") == "0"
    q = bus.subscribe()
    try:
        while True:
            env = await q.get()
            if legacy:
                flat = _legacy_flatten(env)
                if flat is None:
                    continue
                await ws.send_text(json.dumps(flat))
            else:
                # Typed envelope — add a server timestamp for any consumer
                # that wants it, then emit as-is.
                env_out = dict(env)
                env_out.setdefault("t", time.time())
                await ws.send_text(json.dumps(env_out))
    except WebSocketDisconnect:
        pass
    finally:
        bus.unsubscribe(q)


# Mount viz LAST so API routes match first. `index.html` at `/`, JS/CSS/JSON
# siblings served from the same mount. Bundled inside the wheel via
# [tool.setuptools.package-data] — works after `pipx install` with no repo
# clone. Falls back to the repo layout for `PYTHONPATH=.` dev.
_VIZ_DIR = Path(__file__).parent / "visual"
if _VIZ_DIR.is_dir() and any(_VIZ_DIR.glob("*.html")):
    app.mount("/", StaticFiles(directory=str(_VIZ_DIR), html=True), name="viz")


def main():
    import uvicorn
    # Accept both EVOLOVE_* and OMNITRON_* env vars during the brand rollover.
    host = os.getenv("EVOLOVE_HOST", os.getenv("OMNITRON_HOST", "127.0.0.1"))
    port = int(os.getenv("EVOLOVE_PORT", os.getenv("OMNITRON_PORT", "7777")))
    uvicorn.run("evolove.server:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()

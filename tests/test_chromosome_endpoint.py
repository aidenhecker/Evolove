"""GET /chromosome — the last run as a narrative-complete anatomy."""
from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
import pytest

import evolove.observer as observer_mod
from evolove.server import _state, app


@pytest.fixture(autouse=True)
def _isolated_observer(tmp_path: Path, monkeypatch):
    """Point the observer singleton at a throwaway log for each test."""
    monkeypatch.setattr(observer_mod, "_observer", None)
    monkeypatch.setattr(observer_mod, "DEFAULT_LOG", tmp_path / "observer.jsonl")
    monkeypatch.setattr(observer_mod, "DEFAULT_IDENTITY", tmp_path / "id.md")
    yield
    monkeypatch.setattr(observer_mod, "_observer", None)


@pytest.fixture(autouse=True)
def _reset_state():
    _state["running"] = False
    _state["last_prompt"] = ""
    _state["last_result"] = None
    _state["last_chromosome"] = None
    yield
    _state["running"] = False


async def _wait_for_idle(timeout: float = 15.0) -> None:
    deadline = asyncio.get_event_loop().time() + timeout
    while _state["running"] and asyncio.get_event_loop().time() < deadline:
        await asyncio.sleep(0.1)
    if _state["running"]:
        raise TimeoutError(f"server still running after {timeout}s")


def test_chromosome_empty_before_any_run():
    async def go():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
            r = await c.get("/chromosome")
            assert r.status_code == 200
            assert r.json() == {}
    asyncio.run(go())


def test_chromosome_populated_after_one_run():
    async def go():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
            r = await c.post("/prompt", json={"text": "anatomy smoke"})
            assert r.status_code == 200
            await _wait_for_idle()

            r = await c.get("/chromosome")
            assert r.status_code == 200
            body = r.json()

        # Narrative-complete summary: every anatomical key present.
        for key in (
            "run_id", "prompt", "shape", "agreement", "threshold",
            "love_tokens", "evol_tokens", "kept", "dropped_whem",
            "long_arm", "duration_s", "thermal_pj",
        ):
            assert key in body, f"missing anatomy key: {key}"

        # Shape is a 4-char TACG/dot signature
        assert isinstance(body["shape"], str)
        assert len(body["shape"]) == 4
        for ch in body["shape"]:
            assert ch in "TACG.", f"invalid shape char: {ch!r}"

        # Prompt round-trips, run_id is positive
        assert body["prompt"] == "anatomy smoke"
        assert body["run_id"] >= 1

        # Offline strands produce tokens
        assert body["love_tokens"] > 0
        assert body["evol_tokens"] > 0

    asyncio.run(go())


def test_chromosome_envelope_emitted_on_bus():
    """One `chromosome` envelope lands on the bus per run — the single
    message that carries the full anatomy for WS clients that don't want
    to reassemble tokens/scores/phase/distill themselves."""
    from evolove.server import bus

    async def go():
        q = bus.subscribe()
        try:
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
                r = await c.post("/prompt", json={"text": "envelope check"})
                assert r.status_code == 200
                await _wait_for_idle()

            # Drain everything the run published, keep the chromosome events.
            chromo_envelopes = []
            while not q.empty():
                env = q.get_nowait()
                if env.get("type") == "chromosome":
                    chromo_envelopes.append(env)

            assert len(chromo_envelopes) == 1, \
                f"expected 1 chromosome envelope, got {len(chromo_envelopes)}"
            env = chromo_envelopes[0]
            # Envelope should carry the full to_summary() fields
            for key in ("shape", "agreement", "run_id", "long_arm",
                        "love_tokens", "evol_tokens"):
                assert key in env
        finally:
            bus.unsubscribe(q)

    asyncio.run(go())

"""
Integration: POST /prompt through the server, confirm the run lands in
the observer log, then re-instantiate the observer from the same path
and confirm it's still there.

Proves the full path: server._run -> Zeropoint.evaluate -> Observer.record
-> observer.jsonl on disk -> Observer(log_path=...) on reload.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
import pytest

import evolove.observer as observer_mod
from evolove.observer import Observer
from evolove.server import _state, app


@pytest.fixture
def isolated_observer(tmp_path: Path, monkeypatch):
    """Point the singleton observer at a tmp log file for this test."""
    log = tmp_path / "observer.jsonl"
    ident = tmp_path / "identity.md"
    # Blow away the singleton so get_observer() returns a fresh one bound to tmp paths
    monkeypatch.setattr(observer_mod, "_observer", None)
    monkeypatch.setattr(observer_mod, "DEFAULT_LOG", log)
    monkeypatch.setattr(observer_mod, "DEFAULT_IDENTITY", ident)
    yield log, ident
    # Reset the singleton after the test so other tests don't read our tmp log
    monkeypatch.setattr(observer_mod, "_observer", None)


@pytest.fixture(autouse=True)
def _reset_state():
    _state["running"] = False
    _state["last_prompt"] = ""
    _state["last_result"] = None
    yield
    _state["running"] = False


async def _wait_for_idle(timeout: float = 15.0) -> None:
    """Poll until the server reports it's no longer running, or timeout."""
    deadline = asyncio.get_event_loop().time() + timeout
    while _state["running"] and asyncio.get_event_loop().time() < deadline:
        await asyncio.sleep(0.1)
    if _state["running"]:
        raise TimeoutError(f"server still running after {timeout}s")


def test_prompt_run_persists_to_observer_log(isolated_observer):
    log_path, _identity_path = isolated_observer

    async def go():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
            r = await c.post("/prompt", json={"text": "integration smoke"})
            assert r.status_code == 200
            await _wait_for_idle()
            assert _state["last_result"] is not None

    asyncio.run(go())

    # The log file should now exist and contain exactly one JSONL record
    assert log_path.exists(), "observer log not created"
    lines = log_path.read_text().strip().splitlines()
    assert len(lines) == 1, f"expected 1 record, got {len(lines)}: {lines}"

    # A fresh Observer pointed at the same path reads back the run
    reloaded = Observer(log_path=log_path, identity_path=log_path.parent / "identity.md")
    assert reloaded.count == 1
    entry = reloaded._entries[0]
    assert entry.prompt == "integration smoke"
    assert entry.run_id == 1
    # Offline-mode distill emits "[offline zeropoint]"
    assert "offline zeropoint" in entry.distilled


def test_two_runs_append_to_same_log(isolated_observer):
    log_path, _ = isolated_observer

    async def go():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
            for i in range(2):
                r = await c.post("/prompt", json={"text": f"run-{i}"})
                assert r.status_code == 200, f"run {i}: {r.text}"
                await _wait_for_idle()

    asyncio.run(go())

    # Two JSONL records, monotonically increasing run_id
    reloaded = Observer(log_path=log_path, identity_path=log_path.parent / "identity.md")
    assert reloaded.count == 2
    assert [e.prompt for e in reloaded._entries] == ["run-0", "run-1"]
    assert reloaded._entries[1].run_id > reloaded._entries[0].run_id

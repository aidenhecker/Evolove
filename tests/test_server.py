"""Server — PromptIn validation, endpoint status codes, TOCTOU race resistance."""
from __future__ import annotations

import asyncio

import httpx
import pytest
from pydantic import ValidationError

from evolove.server import MAX_PROMPT_CHARS, PromptIn, _state, app


class TestPromptInValidation:
    def test_happy_path_canonical_field(self):
        p = PromptIn(text="hello")
        assert p.text == "hello"
        assert p.threshold == 0.15  # tracks DEFAULT_THRESHOLD

    def test_happy_path_legacy_alias(self):
        # "prompt" is the Pydantic alias kept for older clients.
        p = PromptIn(prompt="hello")
        assert p.text == "hello"

    def test_empty_rejected(self):
        with pytest.raises(ValidationError):
            PromptIn(text="")

    def test_oversize_rejected(self):
        with pytest.raises(ValidationError):
            PromptIn(text="x" * (MAX_PROMPT_CHARS + 1))

    def test_boundary_accepted(self):
        p = PromptIn(text="x" * MAX_PROMPT_CHARS)
        assert len(p.text) == MAX_PROMPT_CHARS

    def test_threshold_out_of_range(self):
        with pytest.raises(ValidationError):
            PromptIn(text="ok", threshold=1.5)
        with pytest.raises(ValidationError):
            PromptIn(text="ok", threshold=-0.1)

    def test_threshold_boundary(self):
        assert PromptIn(text="ok", threshold=0.0).threshold == 0.0
        assert PromptIn(text="ok", threshold=1.0).threshold == 1.0


@pytest.fixture(autouse=True)
def _reset_state():
    """Ensure state is clean before each test."""
    _state["running"] = False
    _state["last_prompt"] = ""
    _state["last_result"] = None
    yield
    _state["running"] = False


async def _client():
    transport = httpx.ASGITransport(app=app)
    return httpx.AsyncClient(transport=transport, base_url="http://test")


class TestRootEndpoints:
    def test_status(self):
        # `/` was remapped to the static viz; the JSON status lives at /status.
        async def go():
            async with await _client() as c:
                r = await c.get("/status")
                assert r.status_code == 200
                data = r.json()
                assert data["name"] == "EVOLOVE"
                assert data["running"] is False
        asyncio.run(go())

    def test_root_serves_html_viz(self):
        async def go():
            async with await _client() as c:
                r = await c.get("/")
                assert r.status_code == 200
                assert "text/html" in r.headers.get("content-type", "")
                assert b"<!doctype html>" in r.content.lower()[:200]
        asyncio.run(go())

    def test_result_empty_when_no_runs(self):
        async def go():
            async with await _client() as c:
                r = await c.get("/result")
                assert r.status_code == 200
                assert r.json() == {}
        asyncio.run(go())

    def test_thermal_endpoint(self):
        async def go():
            async with await _client() as c:
                r = await c.get("/thermal")
                assert r.status_code == 200
                data = r.json()
                assert "joules" in data
                assert "tokens" in data
                assert "landauer_limit_j_per_bit" in data
        asyncio.run(go())

    def test_observe_primary_and_legacy_return_same(self):
        """Both /observe (primary) and /observer (legacy alias) work."""
        async def go():
            async with await _client() as c:
                primary = await c.get("/observe")
                legacy = await c.get("/observer")
                assert primary.status_code == 200
                assert legacy.status_code == 200
                # Same keys present in both
                assert set(primary.json().keys()) == set(legacy.json().keys())
        asyncio.run(go())


class TestPromptEndpoint:
    def test_busy_returns_409(self):
        _state["running"] = True

        async def go():
            async with await _client() as c:
                r = await c.post("/prompt", json={"text": "x"})
                assert r.status_code == 409
                assert r.json()["detail"] == "busy"
        asyncio.run(go())

    def test_invalid_prompt_returns_422(self):
        async def go():
            async with await _client() as c:
                r = await c.post("/prompt", json={"text": ""})
                assert r.status_code == 422
        asyncio.run(go())

    def test_accepts_legacy_prompt_alias_in_json(self):
        """JSON body using {"prompt": ...} still works."""
        async def go():
            async with await _client() as c:
                r = await c.post("/prompt", json={"prompt": "hi"})
                assert r.status_code == 200
                await asyncio.sleep(3.0)  # drain
        asyncio.run(go())


class TestTOCTOU:
    def test_only_one_concurrent_wins(self):
        """N concurrent POST /prompt must produce exactly 1 200 + (N-1) 409."""
        async def go():
            async with await _client() as c:
                tasks = [c.post("/prompt", json={"text": f"q{i}"}) for i in range(6)]
                results = await asyncio.gather(*tasks)
                codes = [r.status_code for r in results]
                oks = codes.count(200)
                busies = codes.count(409)
                assert oks == 1, f"expected 1 ok, got {oks}: {codes}"
                assert busies == 5, f"expected 5 busy, got {busies}: {codes}"
                # Drain the background _run task (offline stream ~2.5s)
                await asyncio.sleep(3.5)
        asyncio.run(go())

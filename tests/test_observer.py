"""Observer — persistent ZEROPOINT memory: record, read, recall, themes."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from evolove.observer import MAX_INJECTED_CHARS, Entry, Observer


@pytest.fixture
def obs(tmp_path: Path) -> Observer:
    """A fresh Observer with log paths isolated to tmp_path."""
    return Observer(
        log_path=tmp_path / "observer.jsonl",
        identity_path=tmp_path / "identity.md",
    )


class TestEntryJSON:
    def test_round_trip(self):
        e = Entry(
            t=1234.5,
            prompt="test prompt",
            agreement=0.42,
            scores={"W": 0.9, "E": 0.3},
            kept={"W": "kept text"},
            distilled="distilled output",
            run_id=7,
        )
        j = e.to_json()
        parsed = Entry.from_json(j)
        assert parsed.run_id == 7
        assert parsed.prompt == "test prompt"
        assert parsed.agreement == 0.42
        assert parsed.scores == {"W": 0.9, "E": 0.3}
        assert parsed.kept == {"W": "kept text"}
        assert parsed.distilled == "distilled output"

    def test_scores_rounded(self):
        # to_json rounds floats for compactness
        e = Entry(t=0, prompt="p", agreement=0.123456, scores={"W": 0.987654},
                  kept={}, distilled="")
        data = json.loads(e.to_json())
        assert data["agreement"] == 0.123
        assert data["scores"]["W"] == 0.988


class TestRecord:
    def test_record_persists(self, obs: Observer):
        assert obs.count == 0
        e = obs.record(
            prompt="Q?",
            agreement=0.5,
            scores={"W": 0.5},
            kept={"W": "answer"},
            distilled="distilled",
        )
        assert obs.count == 1
        assert e.run_id == 1
        assert obs.log_path.exists()
        lines = obs.log_path.read_text().strip().splitlines()
        assert len(lines) == 1

    def test_run_id_monotonic(self, obs: Observer):
        e1 = obs.record("a", 0.1, {"W": 0.1}, {}, "one")
        e2 = obs.record("b", 0.2, {"W": 0.2}, {}, "two")
        assert e2.run_id == e1.run_id + 1

    def test_persists_across_instances(self, tmp_path: Path):
        log = tmp_path / "obs.jsonl"
        ident = tmp_path / "id.md"
        o1 = Observer(log_path=log, identity_path=ident)
        o1.record("first", 0.3, {"W": 0.3}, {"W": "kept"}, "distill")
        o1.record("second", 0.7, {"E": 0.7}, {"E": "kept2"}, "distill2")
        # Reopen
        o2 = Observer(log_path=log, identity_path=ident)
        assert o2.count == 2
        assert o2._next_run_id == 3
        assert o2._entries[0].prompt == "first"

    def test_field_truncation(self, obs: Observer):
        huge = "x" * 10_000
        obs.record(prompt=huge, agreement=0.1, scores={}, kept={"W": huge},
                   distilled=huge)
        e = obs._entries[-1]
        assert len(e.prompt) <= 400
        assert len(e.kept["W"]) <= 600
        assert len(e.distilled) <= 1200


class TestRetrieval:
    def test_tail(self, obs: Observer):
        for i in range(5):
            obs.record(f"q{i}", 0.1 * i, {}, {}, f"d{i}")
        tail = obs.tail(3)
        assert len(tail) == 3
        assert [e.prompt for e in tail] == ["q2", "q3", "q4"]

    def test_top_by_agreement(self, obs: Observer):
        obs.record("low", 0.1, {}, {}, "d1")
        obs.record("high", 0.9, {}, {}, "d2")
        obs.record("mid", 0.5, {}, {}, "d3")
        top = obs.top(2)
        assert [e.prompt for e in top] == ["high", "mid"]

    def test_themes_empty_on_fresh(self, obs: Observer):
        assert obs.themes() == []

    def test_themes_counts_recurring_words(self, obs: Observer):
        obs.record("q", 0.5, {}, {"W": "evolove palindrome evolove"}, "")
        obs.record("q2", 0.5, {}, {"W": "evolove anti-parallel"}, "")
        themes = dict(obs.themes())
        assert themes.get("evolove", 0) >= 2


class TestShapeFrequency:
    def test_empty_log_returns_empty(self, obs: Observer):
        assert obs.shape_frequency() == []

    def test_counts_shapes(self, obs: Observer):
        obs.record("q1", 0.5, {}, {}, "d1", shape="T.C.")
        obs.record("q2", 0.5, {}, {}, "d2", shape="T.C.")
        obs.record("q3", 0.5, {}, {}, "d3", shape="TACG")
        freq = dict(obs.shape_frequency())
        assert freq["T.C."] == 2
        assert freq["TACG"] == 1

    def test_skips_legacy_entries_without_shape(self, obs: Observer):
        obs.record("q1", 0.5, {}, {}, "d1")  # no shape — legacy
        obs.record("q2", 0.5, {}, {}, "d2", shape="T...")
        freq = dict(obs.shape_frequency())
        assert freq == {"T...": 1}

    def test_shape_field_persists_round_trip(self, tmp_path: Path):
        log = tmp_path / "obs.jsonl"
        ident = tmp_path / "id.md"
        o1 = Observer(log_path=log, identity_path=ident)
        o1.record("q", 0.8, {}, {}, "d", shape="T.CG")
        # Reopen from disk
        o2 = Observer(log_path=log, identity_path=ident)
        assert o2._entries[0].shape == "T.CG"

    def test_entry_shape_defaults_to_empty_string(self):
        # Legacy entries loaded without a shape field must not blow up
        e = Entry.from_json('{"t": 0, "run_id": 1, "prompt": "p", '
                            '"agreement": 0.5, "scores": {}, "kept": {}, '
                            '"distilled": "d"}')
        assert e.shape == ""


class TestIdentityContext:
    def test_empty_returns_empty(self, obs: Observer):
        assert obs.identity_context() == ""

    def test_populated_mentions_count(self, obs: Observer):
        obs.record("q", 0.5, {}, {"W": "kept"}, "distilled output")
        ctx = obs.identity_context()
        assert "1 prior" in ctx
        assert "run 1" in ctx

    def test_never_exceeds_max(self, obs: Observer):
        for i in range(50):
            obs.record(f"q{i}", 0.5, {}, {"W": f"word{i} " * 30}, f"distilled {i} " * 30)
        ctx = obs.identity_context()
        assert len(ctx) <= MAX_INJECTED_CHARS

    def test_dominant_anatomy_appears_when_shapes_recorded(self, obs: Observer):
        """The observer's identity line reports TACG shape frequency."""
        obs.record("q1", 0.5, {}, {"W": "x"}, "d1", shape="T.C.")
        obs.record("q2", 0.5, {}, {"W": "y"}, "d2", shape="T.C.")
        obs.record("q3", 0.5, {}, {"W": "z"}, "d3", shape="TACG")
        ctx = obs.identity_context()
        assert "Dominant anatomy:" in ctx
        assert "T.C.×2" in ctx
        assert "TACG×1" in ctx

    def test_dominant_anatomy_is_quiet_when_no_shapes(self, obs: Observer):
        """Legacy-only entries (no shape field) → observer doesn't fake anatomy."""
        obs.record("q", 0.5, {}, {"W": "kept"}, "distilled")  # no shape
        ctx = obs.identity_context()
        assert "no anatomy recorded yet" in ctx


class TestConsolidateOffline:
    def test_empty_offline(self, obs: Observer):
        # Force offline by nulling the client trigger
        import asyncio
        text = asyncio.run(obs.consolidate())
        assert "have not yet witnessed" in text
        assert obs.identity_path.exists()

    def test_populated_offline(self, obs: Observer, monkeypatch):
        import asyncio
        # Force offline path by unsetting the API key
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        obs.record("q", 0.7, {}, {"W": "kept text"}, "distilled output")
        text = asyncio.run(obs.consolidate())
        assert "OBSERVER" in text
        assert "1 exchanges" in text

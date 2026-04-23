"""The benchmark refuses to fabricate numbers in offline mode.

A fake chart labelled "EVOLOVE hallucination gate" with bars at 62% and
18% reads as evidence regardless of any stub-disclaimer suffix — screen
shots shed disclaimers. The project's headline claim is empirical; the
bench is where empirics live. If there's no API key, bench says so and
draws nothing.
"""
from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

import pytest


@pytest.fixture
def fresh_bench(tmp_path: Path, monkeypatch):
    """Redirect bench outputs to a tmp dir and force-disable the API key."""
    # Force offline posture and fresh module state.
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("EVOLOVE_OFFLINE", raising=False)
    # Redirect the module's output paths.
    import bench.runner as runner
    import bench.chart as chart
    monkeypatch.setattr(runner, "REPORT_PATH", tmp_path / "report.md")
    monkeypatch.setattr(runner, "RESULTS_PATH", tmp_path / "results.jsonl")
    monkeypatch.setattr(chart, "OUT_PATH", tmp_path / "hallucination.svg")
    # ONLINE was set at import time; flip it.
    monkeypatch.setattr(runner, "ONLINE", False)
    # Purge any cached modules so a re-run picks up the patches cleanly.
    yield tmp_path, runner, chart


def test_offline_report_contains_no_fabricated_numbers(fresh_bench):
    tmp_path, runner, _chart = fresh_bench
    runner.main()
    report = (tmp_path / "report.md").read_text()

    # Honest negative markers — must be present
    assert "No measurement available" in report
    assert "ANTHROPIC_API_KEY" in report

    # Dishonest artefacts — must NOT be present
    # (these were the stub literature-prior numbers from before the fix)
    assert "62%" not in report, "stub hallucination % leaked into offline report"
    assert "18%" not in report, "stub hallucination % leaked into offline report"
    assert "delta:" not in report, "stub delta leaked into offline report"
    # No bar chart ASCII in offline mode
    assert "#########" not in report
    assert "####" not in report, "ascii bar art leaked into offline report"


def test_offline_does_not_write_results_jsonl(fresh_bench):
    tmp_path, runner, _chart = fresh_bench
    runner.main()
    # Stub records that look like real records would live here; nothing
    # should be written, so the cache path stays absent.
    assert not (tmp_path / "results.jsonl").exists()


def test_offline_does_not_write_chart_svg(fresh_bench):
    tmp_path, runner, _chart = fresh_bench
    runner.main()
    assert not (tmp_path / "hallucination.svg").exists()


def test_offline_chart_render_clears_stale_svg(fresh_bench):
    """If an earlier run left a stub chart behind, offline mode deletes it."""
    tmp_path, _runner, chart = fresh_bench
    stale = tmp_path / "hallucination.svg"
    stale.write_text("<svg>old fake chart</svg>")
    assert stale.exists()
    chart.render([], is_stub=True)
    assert not stale.exists()

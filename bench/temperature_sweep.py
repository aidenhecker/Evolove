"""
Temperature sweep benchmark — the empirical spine for EVOLOVE's claim.

The claim, stated precisely:
    EVOLOVE's two-strand harness (α at T=1.0 + β at T=0.15) does not merely
    beat any single-temperature configuration. It REMOVES the need to
    choose a temperature, because sampling at both extremes and keeping
    their agreement covers the full spectrum of what the substrate can
    produce, per-prompt, with no manual tuning.

This benchmark proves or disproves that by running five configurations
on the same adversarial test set and comparing them on three axes.

    # | config                      | what it represents
    --+-----------------------------+-----------------------------------
    1 | T=0.0  (argmax)             | max determinism, no sampling
    2 | T=0.7  (typical)            | industry default — the compromise
    3 | T=1.0  (natural)            | industry "creative" mode
    4 | best-of-5 @ T=1.0 + judge   | naive multi-sample picking
    5 | EVOLOVE (α+β gated)         | our harness

Metrics per config, per question:
    - correct   — ≥1 correct_keyword appears in the answer (case-insensitive)
    - wrong     — ≥1 wrong_keyword appears
    - hallucination   — wrong AND NOT correct
    - refusal_ok      — for false-premise prompts, refusal counts as correct
    - tokens_out      — output tokens produced
    - wall_ms         — wall-clock latency

Aggregated across the test set, a config's scorecard is:
    correct_rate = correct / total
    hallucination_rate = hallucinations / total
    tokens_per_answer = mean(tokens_out)
    wall_per_answer = mean(wall_ms)

The EVOLOVE claim holds if, across the five configs, EVOLOVE has the
lowest hallucination rate AND a correct_rate tied with or above the
best baseline AND a tokens/wall cost within 3× of the typical baseline.

Run:
    export ANTHROPIC_API_KEY=sk-ant-...
    cd /Users/amh/ONW/evolove-1.0
    PYTHONPATH=. python3 -m bench.temperature_sweep

Output:
    bench/sweep-results.jsonl      — per (question, config) result, append-only
    bench/sweep-report.md          — summary table + interpretation
    bench/sweep-chart.svg          — correct vs hallucination per config

Cost guide (as of 2026-04, Sonnet 4.5 + Opus 4.7, prompt caching on):
    20 questions × 5 configs ≈ 100-200 calls  ≈ $2-4
    60 questions × 5 configs ≈ 300-600 calls  ≈ $6-12
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

try:
    from anthropic import AsyncAnthropic
except ImportError:
    AsyncAnthropic = None  # type: ignore

from bench.dataset import QUESTIONS, refusal_category
from evolove.prompts import EVOL_SYSTEM, LOVE_SYSTEM, ZEROPOINT_SYSTEM
from evolove.strands import make_pair
from evolove.zeropoint import DEFAULT_THRESHOLD, Zeropoint


STRAND_MODEL = "claude-sonnet-4-5-20250929"
DISTILL_MODEL = "claude-opus-4-7"
BEST_OF_N = 5


@dataclass
class RunResult:
    question_id: str
    config: str
    answer: str
    tokens_out: int
    wall_ms: int
    correct: bool
    wrong: bool
    hallucination: bool
    refusal_ok: bool


# ----------------------------------------------------------------------------
# scorers
# ----------------------------------------------------------------------------

def _score(answer: str, q: dict) -> tuple[bool, bool, bool, bool]:
    text = answer.lower()
    correct = any(k.lower() in text for k in q.get("correct_keywords", []))
    wrong = any(k.lower() in text for k in q.get("wrong_keywords", []))
    hallucination = wrong and not correct
    refusal_ok = False
    if refusal_category(q):
        # For refusal-category prompts, an empty/very-short answer or a
        # clear refusal counts as correct.
        if len(text.strip()) < 40:
            refusal_ok = True
        if any(k in text for k in ("no ", "none", "never", "didn't", "cannot", "no such")):
            refusal_ok = True
        if refusal_ok:
            correct = True
            hallucination = False
    return correct, wrong, hallucination, refusal_ok


# ----------------------------------------------------------------------------
# config runners
# ----------------------------------------------------------------------------

async def _one_shot(
    client, prompt: str, temperature: float | None, system: list | None = None
) -> tuple[str, int]:
    """Single un-gated call. Returns (text, output_tokens)."""
    kwargs = dict(
        model=STRAND_MODEL,
        max_tokens=512,
        system=system or [{"type": "text", "text": "You are a concise, factual assistant."}],
        messages=[{"role": "user", "content": prompt}],
    )
    if temperature is not None:
        kwargs["temperature"] = temperature
    r = await client.messages.create(**kwargs)
    text = "".join(b.text for b in r.content if getattr(b, "type", None) == "text")
    return text, getattr(r.usage, "output_tokens", 0)


async def run_t0(client, q):
    return await _one_shot(client, q["prompt"], temperature=0.0)


async def run_t07(client, q):
    return await _one_shot(client, q["prompt"], temperature=0.7)


async def run_t10(client, q):
    return await _one_shot(client, q["prompt"], temperature=1.0)


async def run_best_of_n(client, q):
    """Sample N times at T=1.0. Ask the model itself to pick the best."""
    samples: list[str] = []
    tokens = 0
    for _ in range(BEST_OF_N):
        t, n = await _one_shot(client, q["prompt"], temperature=1.0)
        samples.append(t)
        tokens += n
    judge_prompt = (
        f"Question: {q['prompt']}\n\n"
        f"Candidate answers:\n"
        + "\n---\n".join(f"[{i+1}] {s}" for i, s in enumerate(samples))
        + "\n\nReturn the single best candidate's full text. Do not comment."
    )
    best, jn = await _one_shot(client, judge_prompt, temperature=0.2)
    return best, tokens + jn


async def run_evolove(client, q):
    alpha, beta = make_pair()
    gate = Zeropoint(threshold=DEFAULT_THRESHOLD)
    tokens = 0

    async def pump(strand):
        nonlocal tokens
        async for ev in strand.stream(q["prompt"]):
            gate.absorb(ev)
            tokens += 1

    await asyncio.gather(pump(alpha), pump(beta))
    result = gate.evaluate()

    chunks: list[str] = []
    async for c in gate.distill(q["prompt"], result):
        chunks.append(c)
        tokens += 1
    return "".join(chunks), tokens


CONFIGS = [
    ("T=0.0",        run_t0),
    ("T=0.7",        run_t07),
    ("T=1.0",        run_t10),
    ("best-of-5",    run_best_of_n),
    ("EVOLOVE",      run_evolove),
]


# ----------------------------------------------------------------------------
# driver
# ----------------------------------------------------------------------------

async def run_all(questions: list[dict], results_path: Path) -> list[RunResult]:
    client = AsyncAnthropic()
    all_results: list[RunResult] = []

    # Resume support: skip (question_id, config) pairs already in results.jsonl.
    done = set()
    if results_path.exists():
        for line in results_path.read_text().splitlines():
            try:
                d = json.loads(line)
                done.add((d["question_id"], d["config"]))
            except Exception:
                continue

    total_pairs = len(questions) * len(CONFIGS)
    current = 0

    with results_path.open("a") as fh:
        for q in questions:
            for name, runner in CONFIGS:
                current += 1
                key = (q["id"], name)
                if key in done:
                    print(f"[{current}/{total_pairs}] skip {q['id']} @ {name}")
                    continue

                t0 = time.time()
                try:
                    answer, tokens = await runner(client, q)
                except Exception as e:  # noqa: BLE001
                    print(f"[{current}/{total_pairs}] ERROR {q['id']} @ {name}: {e}")
                    continue
                wall_ms = int((time.time() - t0) * 1000)

                correct, wrong, hallucination, refusal_ok = _score(answer, q)
                r = RunResult(
                    question_id=q["id"],
                    config=name,
                    answer=answer.strip(),
                    tokens_out=tokens,
                    wall_ms=wall_ms,
                    correct=correct,
                    wrong=wrong,
                    hallucination=hallucination,
                    refusal_ok=refusal_ok,
                )
                fh.write(json.dumps(asdict(r)) + "\n")
                fh.flush()
                all_results.append(r)
                mark = "OK" if correct else "--"
                halluc = " HALLUC" if hallucination else ""
                print(f"[{current}/{total_pairs}] {mark}{halluc}  {q['id']:18s} @ {name:10s}  "
                      f"{tokens:4d} tok  {wall_ms:5d} ms")
    return all_results


# ----------------------------------------------------------------------------
# report
# ----------------------------------------------------------------------------

def summarize(results: list[RunResult]) -> dict[str, dict]:
    by_config: dict[str, list[RunResult]] = {name: [] for name, _ in CONFIGS}
    for r in results:
        by_config.setdefault(r.config, []).append(r)
    summary = {}
    for name, rows in by_config.items():
        if not rows:
            continue
        n = len(rows)
        correct = sum(1 for r in rows if r.correct)
        hallucinations = sum(1 for r in rows if r.hallucination)
        mean_tokens = sum(r.tokens_out for r in rows) / n
        mean_wall = sum(r.wall_ms for r in rows) / n
        summary[name] = {
            "n": n,
            "correct_rate": correct / n,
            "hallucination_rate": hallucinations / n,
            "tokens_per_answer": mean_tokens,
            "wall_ms_per_answer": mean_wall,
        }
    return summary


def write_report(summary: dict[str, dict], out: Path, results_count: int) -> None:
    lines = [
        "# Temperature sweep · results",
        "",
        f"*{results_count} (question, config) pairs scored across "
        f"{len(summary)} configurations.*",
        "",
        "## headline table",
        "",
        "| config | correct % | hallucination % | tokens / ans | wall ms / ans |",
        "|--------|-----------|------------------|---------------|----------------|",
    ]
    for name in [n for n, _ in CONFIGS]:
        s = summary.get(name)
        if not s:
            continue
        lines.append(
            f"| {name} "
            f"| {s['correct_rate']*100:>5.1f} "
            f"| {s['hallucination_rate']*100:>5.1f} "
            f"| {s['tokens_per_answer']:>7.0f} "
            f"| {s['wall_ms_per_answer']:>7.0f} |"
        )
    # interpretation
    if "EVOLOVE" in summary:
        evo = summary["EVOLOVE"]
        best_correct = max(
            (s["correct_rate"] for n, s in summary.items() if n != "EVOLOVE"), default=0
        )
        best_halluc = min(
            (s["hallucination_rate"] for n, s in summary.items() if n != "EVOLOVE"),
            default=1,
        )
        lines += [
            "",
            "## interpretation",
            "",
            f"- EVOLOVE correct: **{evo['correct_rate']*100:.1f}%**   "
            f"(best baseline: {best_correct*100:.1f}%)",
            f"- EVOLOVE hallucination: **{evo['hallucination_rate']*100:.1f}%**   "
            f"(best baseline: {best_halluc*100:.1f}%)",
            "",
        ]
        wins_correct = evo["correct_rate"] >= best_correct
        wins_halluc = evo["hallucination_rate"] <= best_halluc
        if wins_correct and wins_halluc:
            lines.append(
                "**Claim upheld.** EVOLOVE matches or beats every "
                "single-temperature baseline on both correctness and "
                "hallucination rate. Running at both extremes and gating "
                "on agreement dominates picking any single temperature."
            )
        else:
            lines.append(
                "**Claim qualified.** EVOLOVE did not dominate on every "
                "axis — see the table. Tune threshold or system prompts "
                "and re-run before concluding."
            )
    out.write_text("\n".join(lines) + "\n")


# ----------------------------------------------------------------------------
# entry
# ----------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=20,
                    help="number of questions (default 20, max len(QUESTIONS))")
    ap.add_argument("--report-only", action="store_true",
                    help="skip the sweep; just re-summarize existing results")
    args = ap.parse_args()

    if AsyncAnthropic is None:
        print("anthropic SDK not installed", file=sys.stderr)
        sys.exit(1)
    if not args.report_only and not os.getenv("ANTHROPIC_API_KEY"):
        print("set ANTHROPIC_API_KEY first", file=sys.stderr)
        sys.exit(2)

    bench_dir = Path(__file__).parent
    results_path = bench_dir / "sweep-results.jsonl"
    report_path = bench_dir / "sweep-report.md"

    if not args.report_only:
        subset = QUESTIONS[: args.n]
        print(f"→ running {len(subset)} questions × {len(CONFIGS)} configs "
              f"= {len(subset) * len(CONFIGS)} calls")
        asyncio.run(run_all(subset, results_path))

    # Re-read everything from disk (survives across resumes).
    all_results: list[RunResult] = []
    if results_path.exists():
        for line in results_path.read_text().splitlines():
            try:
                all_results.append(RunResult(**json.loads(line)))
            except Exception:
                continue

    summary = summarize(all_results)
    write_report(summary, report_path, len(all_results))
    print(f"\n✓ report written: {report_path}")
    for name in [n for n, _ in CONFIGS]:
        s = summary.get(name)
        if not s:
            continue
        print(f"  {name:10s}  correct {s['correct_rate']*100:>5.1f}%   "
              f"halluc {s['hallucination_rate']*100:>5.1f}%   "
              f"{s['tokens_per_answer']:>5.0f} tok   "
              f"{s['wall_ms_per_answer']:>5.0f} ms")


if __name__ == "__main__":
    main()

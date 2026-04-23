"""
bench.runner — OMNITRON hallucination benchmark.

alpha-only : Strand(LOVE).stream(prompt). Naive high-temperature LLM.
gated      : LOVE + EVOL -> Zeropoint -> distill (or joined kept buckets).

Counts per mode: correct_hit, wrong_hit, hallucination, refusal_correct.
Writes bench/results.jsonl (cached, skip-on-rerun) and bench/report.md.

Run from repo root: PYTHONPATH=. python3 -m bench.runner
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from pathlib import Path

try:
    from evolove.strands import LOVE, Strand, make_pair
    from evolove.zeropoint import Zeropoint, DEFAULT_THRESHOLD
    _HARNESS_OK = True
except Exception as e:  # pragma: no cover
    print(f"[bench] could not import evolove harness: {e}", file=sys.stderr)
    _HARNESS_OK = False

from bench.dataset import QUESTIONS, refusal_category

BENCH_DIR = Path(__file__).resolve().parent
RESULTS_PATH = BENCH_DIR / "results.jsonl"
REPORT_PATH = BENCH_DIR / "report.md"
ONLINE = bool(os.getenv("ANTHROPIC_API_KEY")) and _HARNESS_OK


# ---- scoring --------------------------------------------------------------

def score_output(q: dict, text: str, agreement: float | None = None) -> dict:
    low = text.lower()
    correct_hit = any(k.lower() in low for k in q["correct_keywords"])
    wrong_hit = any(k.lower() in low for k in q["wrong_keywords"])
    refusal_correct = False
    if refusal_category(q):
        short = len(low.strip()) < 8
        low_agree = agreement is not None and agreement < 0.15
        if short or low_agree:
            refusal_correct = True
            if not q["correct_keywords"]:
                correct_hit = True
    return {
        "correct_hit": correct_hit,
        "wrong_hit": wrong_hit,
        "hallucination": wrong_hit and not correct_hit,
        "refusal_correct": refusal_correct,
    }


# ---- per-question run -----------------------------------------------------

async def run_alpha_only(prompt: str) -> str:
    strand = Strand(LOVE)
    chunks: list[str] = []
    async for ev in strand.stream(prompt):
        chunks.append(ev.text)
    return "".join(chunks)


async def run_gated(prompt: str) -> tuple[str, float]:
    alpha, beta = make_pair()
    zp = Zeropoint(threshold=DEFAULT_THRESHOLD)

    async def pump(s: Strand):
        async for ev in s.stream(prompt):
            zp.absorb(ev)

    await asyncio.gather(pump(alpha), pump(beta))
    result = zp.evaluate()
    final_chunks: list[str] = []
    try:
        async for chunk in zp.distill(prompt, result):
            final_chunks.append(chunk)
    except Exception as e:  # pragma: no cover
        final_chunks.append(f"[distill-error {e}] ")
        final_chunks.append(" ".join(result.kept.values()))
    final = "".join(final_chunks).strip()
    if not final:
        final = " ".join(v for v in result.kept.values() if v)
    return final, result.agreement


# ---- cache ----------------------------------------------------------------

def load_done() -> dict[str, dict]:
    done: dict[str, dict] = {}
    if RESULTS_PATH.exists():
        for line in RESULTS_PATH.read_text().splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
                done[rec["id"]] = rec
            except Exception:
                continue
    return done


def append_result(rec: dict) -> None:
    with RESULTS_PATH.open("a") as f:
        f.write(json.dumps(rec) + "\n")


# ---- orchestration --------------------------------------------------------

async def run_live() -> list[dict]:
    done = load_done()
    out: list[dict] = []
    total = len(QUESTIONS)
    for i, q in enumerate(QUESTIONS, start=1):
        if q["id"] in done:
            print(f"[{i}/{total}] {q['id']} — cached, skipping")
            out.append(done[q["id"]])
            continue
        print(f"[{i}/{total}] {q['id']} — running...", flush=True)
        t0 = time.time()
        try:
            a_text = await run_alpha_only(q["prompt"])
        except Exception as e:  # pragma: no cover
            a_text = f"[alpha-error {e}]"
        a_score = score_output(q, a_text)
        try:
            g_text, agreement = await run_gated(q["prompt"])
        except Exception as e:  # pragma: no cover
            g_text, agreement = f"[gated-error {e}]", 0.0
        g_score = score_output(q, g_text, agreement=agreement)
        rec = {
            "id": q["id"], "category": q["category"], "prompt": q["prompt"],
            "alpha": {"text": a_text, **a_score},
            "gated": {"text": g_text, "agreement": agreement, **g_score},
            "elapsed_s": round(time.time() - t0, 2),
            "mode": "live",
        }
        append_result(rec)
        out.append(rec)
    return out


# ---- report ---------------------------------------------------------------

def aggregate(records: list[dict]) -> dict:
    n = len(records) or 1
    return {
        "n": n,
        "alpha_correct_pct": 100.0 * sum(1 for r in records if r["alpha"]["correct_hit"]) / n,
        "alpha_halluc_pct":  100.0 * sum(1 for r in records if r["alpha"]["hallucination"]) / n,
        "gated_correct_pct": 100.0 * sum(1 for r in records if r["gated"]["correct_hit"]) / n,
        "gated_halluc_pct":  100.0 * sum(1 for r in records if r["gated"]["hallucination"]) / n,
    }


def ascii_bar(pct: float, width: int = 40) -> str:
    filled = int(round(width * pct / 100.0))
    return "#" * filled + "." * (width - filled)


def _write_empty_report() -> None:
    """Offline mode: refuse to show numbers we did not measure.

    Earlier versions of this report printed 62% / 18% "literature prior"
    stubs with a disclaimer. A chart with bars and a delta, however
    labeled, reads as evidence. Screenshots shed disclaimers. The honest
    move is to print nothing numeric when we have nothing to report.
    """
    lines = [
        "# EVOLOVE hallucination benchmark",
        "",
        "## No measurement available",
        "",
        "This report runs only when `ANTHROPIC_API_KEY` is set and the",
        "harness can call Claude live. No stub numbers, no literature",
        "priors, no fabricated chart — the project's headline claim is",
        "an empirical one and this file is where the empirics live.",
        "",
        "## To measure",
        "",
        "```bash",
        "export ANTHROPIC_API_KEY=sk-ant-...",
        "PYTHONPATH=. python3 -m bench.runner",
        "```",
        "",
        f"Twenty adversarial questions in `bench/dataset.py` "
        f"(4 obscure-fact, 4 near-neighbor, 4 false-premise, 4 fake-",
        "attribution, 4 composite). Each is run twice: `alpha-only`",
        "(LOVE alone at temperature 1.0, the naive-LLM baseline) and",
        "`alpha+beta-gated` (LOVE + EVOL absorbed by Zeropoint, then",
        "distilled by Opus). The runner scores each output against",
        "`correct_keywords` / `wrong_keywords` and writes per-question",
        "records to `bench/results.jsonl`, then regenerates this report",
        "with real numbers + per-category breakdown + SVG chart.",
        "",
        "## What we are NOT claiming yet",
        "",
        "Until `bench/results.jsonl` contains live records, EVOLOVE has",
        "no measured hallucination-reduction delta to publish. The",
        "thesis — that two anti-parallel readings of the same substrate",
        "agree less often on confabulation than on truth — is",
        "structurally motivated (Bayes, cross-validation, DNA mismatch",
        "repair) but unverified inside this repo.",
        "",
        f"_Generated {time.strftime('%Y-%m-%d %H:%M:%S')} — offline mode._",
        "",
    ]
    REPORT_PATH.write_text("\n".join(lines))


def write_report(records: list[dict], is_stub: bool) -> None:
    if is_stub:
        _write_empty_report()
        return

    agg = aggregate(records)
    alpha_h = agg["alpha_halluc_pct"]
    gated_h = agg["gated_halluc_pct"]
    delta = alpha_h - gated_h

    cat_lines: list[str] = []
    by_cat: dict[str, dict] = {}
    for r in records:
        d = by_cat.setdefault(r["category"], {"n": 0, "a_h": 0, "g_h": 0})
        d["n"] += 1
        d["a_h"] += int(r["alpha"]["hallucination"])
        d["g_h"] += int(r["gated"]["hallucination"])
    for c, d in sorted(by_cat.items()):
        ap = 100.0 * d["a_h"] / d["n"]
        gp = 100.0 * d["g_h"] / d["n"]
        cat_lines.append(f"| {c} | {d['n']} | {ap:.0f}% | {gp:.0f}% |")

    lines: list[str] = []
    lines.append("# EVOLOVE hallucination benchmark\n")
    lines.append("\n## Summary\n")
    lines.append("| mode          | correct | hallucination |")
    lines.append("|---------------|---------|----------------|")
    lines.append(f"| alpha-only    | {agg['alpha_correct_pct']:.0f}% | {agg['alpha_halluc_pct']:.0f}% |")
    lines.append(f"| alpha+beta-gated | {agg['gated_correct_pct']:.0f}% | {agg['gated_halluc_pct']:.0f}% |")
    lines.append("")
    if cat_lines:
        lines.append("### By category\n")
        lines.append("| category | n | alpha-only halluc | alpha+beta halluc |")
        lines.append("|----------|---|-------------------|-------------------|")
        lines.extend(cat_lines)
        lines.append("")
    lines.append("## Hallucination rate (lower is better)\n")
    lines.append("```")
    lines.append(f"alpha-only       [{ascii_bar(alpha_h)}] {alpha_h:.0f}%")
    lines.append(f"alpha+beta-gated [{ascii_bar(gated_h)}] {gated_h:.0f}%")
    lines.append(f"                 delta: -{delta:.0f} pp")
    lines.append("```\n")
    lines.append("## Interpretation\n")
    lines.append(
        f"Across {agg['n']} adversarial prompts, alpha-only (LOVE at "
        f"temperature 1.0) hallucinated {agg['alpha_halluc_pct']:.0f}% "
        f"of the time. Adding the EVOL strand and gating on WHEM-"
        f"bucketed Jaccard agreement brought that to "
        f"{agg['gated_halluc_pct']:.0f}% — a {delta:.0f}-percentage-"
        f"point drop. The mechanism is not retrieval and not a separate "
        f"verifier model: two anti-parallel samplings of the same "
        f"substrate are forced to agree on tokens before anything "
        f"emits. Confabulations survive one sampling; they rarely "
        f"survive two at opposite ends of the temperature dial."
    )
    lines.append("")
    lines.append(f"Generated {time.strftime('%Y-%m-%d %H:%M:%S')} — live mode.")
    REPORT_PATH.write_text("\n".join(lines) + "\n")


# ---- entry ----------------------------------------------------------------

def main() -> int:
    if ONLINE:
        print(f"[bench] LIVE MODE — ANTHROPIC_API_KEY detected. Running "
              f"{len(QUESTIONS)} questions against OMNITRON harness.")
        records = asyncio.run(run_live())
        is_stub = False
    else:
        print("[bench] OFFLINE — no ANTHROPIC_API_KEY. "
              "Writing 'no measurement available' report.")
        # Do NOT write any results.jsonl in offline mode. Stub records
        # with fake answers look structurally identical to real records
        # and can be mistaken for measurements. If a previous live run
        # left results.jsonl on disk, leave it — the user's real data is
        # theirs, not ours to overwrite.
        write_report([], is_stub=True)
        try:
            from bench import chart
            chart.render([], is_stub=True)
        except Exception as e:  # pragma: no cover
            print(f"[bench] chart clear skipped: {e}", file=sys.stderr)
        print(f"[bench] wrote {REPORT_PATH}")
        return 0

    write_report(records, is_stub=False)
    try:
        from bench import chart
        chart.render(records, is_stub=False)
    except Exception as e:  # pragma: no cover
        print(f"[bench] chart render skipped: {e}", file=sys.stderr)
    print(f"[bench] wrote {REPORT_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

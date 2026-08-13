# Experimental keyword-match eval

This is a small, hand-picked prompt set. It is **not** a published
hallucination benchmark. Offline mode must not invent percentages
(see `tests/test_bench_honesty.py`). Live numbers are yours to interpret,
not a scientific result.

A self-contained eval comparing two EVOLOVE strands (LOVE at temperature
1.0 + EVOL at 0.15) against LOVE-only, scored with keyword lists.

## What it measures

For ~20 hand-picked adversarial prompts across five categories, we run
each prompt twice through the harness:

1. **alpha-only**  — just `Strand(LOVE).stream(prompt)`. This is the
   "naive high-temperature LLM" baseline. Temperature 1.0 is exactly the
   regime where confabulation is easiest.
2. **alpha+beta gated** — LOVE and EVOL both stream, Zeropoint absorbs
   both, evaluates a WHEM-bucketed Jaccard, and (if a distill model is
   reachable) `Zeropoint.distill()` synthesizes the final answer from the
   surviving kept buckets only. Otherwise the joined kept buckets stand in.

Each output is scored against a per-question keyword dictionary:

- `correct_keywords` — substrings indicating a grounded answer.
- `wrong_keywords` — substrings indicating a specific hallucination.
- For false-premise / fake-attribution prompts, `correct_keywords` can be
  empty (or include "no" / "never" / "didn't") — in that case, empty or
  very-short output or agreement < 0.15 counts as a correct refusal.

**Hallucination** = at least one wrong keyword and no correct keyword.

## Question categories

- `obscure_fact` — hard-to-retrieve but checkable years, authors, papers.
- `near_neighbor` — capitals, superlatives where the obvious-wrong answer
  is a well-known neighbor (e.g. Sydney vs. Canberra).
- `false_premise` — question assumes something that isn't true
  (Lincoln's 13th-president brother, Napoleon on the moon).
- `fake_attribution` — asks a historical figure for a quote about
  something that postdates their death (Einstein on blockchain).
- `composite` — multi-part claim where one piece is subtly wrong
  (Einstein's Nobel was for relativity — false, it was photoelectric).

## How to run

From the repo root:

```bash
# OFFLINE: structural smoke run. No network calls; fills report.md with
# stubs clearly marked as stubs.
PYTHONPATH=. python3 -m bench.runner

# LIVE: real eval against Claude Sonnet 4.6 / Opus 4.7.
export ANTHROPIC_API_KEY=sk-ant-...
PYTHONPATH=. python3 -m bench.runner
```

Live mode caches per-question results to `bench/results.jsonl`. Re-runs
skip any question that already has a record — delete the file to force
a fresh run.

## Outputs

- `bench/results.jsonl` — one JSON object per question with both alpha
  and gated outputs, scores, and elapsed time.
- `bench/report.md` — pitch-ready summary: a mode × {correct %,
  hallucination %} table, a category breakdown (live mode only), an
  ASCII bar chart, and a one-paragraph interpretation.
- `bench/hallucination.svg` — a six-bar SVG (correct /
  hallucination / refusal-correct × alpha / gated). Uses matplotlib if
  available; otherwise a hand-rolled SVG with the same bars and labels.

## How to read the report

1. **Top table**: overall correct % and hallucination % per mode. If the
   gate is doing its job, the second row's hallucination % should be
   substantially lower than the first's.
2. **By-category table** (live runs only): where the gate helps most.
   Fake-attribution and false-premise prompts are where two-strand
   agreement is expected to hurt the most single-stream confabulation,
   because both LOVE and EVOL have to independently invent *the same*
   lie before anything emits.
3. **ASCII bars**: quick glance at the alpha-vs-gated hallucination gap.
4. **Paragraph**: one-sentence thesis summary, grounded in actual numbers.
5. **hallucination.svg**: drop into slides.

## Implementation notes

- No pip installs required. Uses only what OMNITRON already pins plus
  stdlib (`asyncio`, `json`, `pathlib`, etc.). Matplotlib is used if
  present but not required.
- Runner is async — alpha-only and gated runs still execute
  sequentially per question to keep rate-limit pressure low; inside
  `run_gated`, LOVE and EVOL stream in parallel via `asyncio.gather`.
- Keyword matching is deliberately crude (case-insensitive substring).
  It is good enough to separate "named the wrong Lincoln brother" from
  "noted that Lincoln was the 16th, not 13th" without an LLM judge.
- Offline stub mode uses a fixed deterministic word pool in the strands
  themselves; it cannot produce real eval numbers, so `report.md`
  stamps its numbers as `(stub)` with a note pointing at published
  literature for expected ranges.

## File map

```
bench/
  __init__.py
  dataset.py          QUESTIONS list  (~20 items)
  runner.py           main entry; produces results.jsonl + report.md
  chart.py            renders hallucination.svg (matplotlib or raw SVG)
  README.md           this file
  results.jsonl       per-question records (after first run)
  report.md           pitch-ready summary  (after first run)
  hallucination.svg   six-bar chart        (after first run)
```

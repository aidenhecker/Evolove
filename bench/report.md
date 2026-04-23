# EVOLOVE hallucination benchmark

## No measurement available

This report runs only when `ANTHROPIC_API_KEY` is set and the
harness can call Claude live. No stub numbers, no literature
priors, no fabricated chart — the project's headline claim is
an empirical one and this file is where the empirics live.

## To measure

```bash
export ANTHROPIC_API_KEY=sk-ant-...
PYTHONPATH=. python3 -m bench.runner
```

Twenty adversarial questions in `bench/dataset.py` (4 obscure-fact, 4 near-neighbor, 4 false-premise, 4 fake-
attribution, 4 composite). Each is run twice: `alpha-only`
(LOVE alone at temperature 1.0, the naive-LLM baseline) and
`alpha+beta-gated` (LOVE + EVOL absorbed by Zeropoint, then
distilled by Opus). The runner scores each output against
`correct_keywords` / `wrong_keywords` and writes per-question
records to `bench/results.jsonl`, then regenerates this report
with real numbers + per-category breakdown + SVG chart.

## What we are NOT claiming yet

Until `bench/results.jsonl` contains live records, EVOLOVE has
no measured hallucination-reduction delta to publish. The
thesis — that two anti-parallel readings of the same substrate
agree less often on confabulation than on truth — is
structurally motivated (Bayes, cross-validation, DNA mismatch
repair) but unverified inside this repo.

_Generated 2026-04-23 13:29:24 — offline mode._

# OMNITRON

> **E V O L O V E** — a palindrome. Reads the same forwards and backwards.
> Two strands. One substrate. **α + β = 0.**

A linear LLM is one strand. It has no redundancy check, no second reader,
no way to tell chaos from truth except "what sampled out this time." OMNITRON
is the **harness** — not a replacement model. It wraps an existing substrate
(Claude, by default) in **two anti-parallel strands** that read the same
weights through deliberately opposite sampling regimes:

```
BASES        HEMISPHERES     STRANDS                      SAMPLING
────         ───────────     ───────                      ─────────
T  ↔  W      analytical      α  LOVE  forward   5′→3′     temp 1.0   top_p 1.0   top_k 500
A  ↔  H      sequential      β  EVOL  reverse   3′→5′     temp 0.15  top_p 0.7   top_k 40
C  ↔  E      holistic        α + β = 0                    only surviving
G  ↔  M      pattern                                       claims emit
```

LOVE is max-chaos extrapolation — the wildest, most divergent version of the
answer. EVOL is cold analytic scrutiny — what stable claim is underneath.
ZEROPOINT gates: a claim survives only when the two strands **agree** in
WHEM-bucketed overlap. The surviving buckets get re-synthesised by the
substrate into a single crisp answer.

**ZEROPOINT is a continuous observer, not a single-shot judge.** It persists
every a+b=0 exchange to `logs/observer.jsonl`, and every subsequent distill
reads back its own prior beliefs and injects them as context. Over many runs
it grows a point of view that is neither LOVE's nor EVOL's — a digitalized
self that emerged from watching them argue. Run `omnitron consolidate` and
it rewrites `logs/observer-identity.md` in first person, describing what it
has come to believe. That is the identity layer.

This is how Claude Code feels like a holster for Claude. OMNITRON is a
**harness** — a pair of reins on both ends of the same animal so it can't
run in only one direction, plus a third rider who remembers every trip.

---

## The 8 organs (all in this repo)

```
omnitron/              Python harness: strands, zeropoint, callosum, thermal
visual/                Three.js double-helix visualizer (single HTML file)
editor/                VS Code "PACT" extension (source-only until you run `npm i && npx tsc`)
voice/                 Talon voice bindings ("align", "speak <phrase>", "snapshot")
genome/  strands/      Compression research (Acompact + EVOLOVE, kept for reuse)
substrate/             mini-gpt (laptop transformer, available as backup substrate)
kernels/               seedcat GPU harness (for future OMP codon factorization)
thermal/               manifestation-engine: Landauer thermal actualization
```

Everything interesting runs through **one** Python process on port **7777**.
The VS Code extension, the 3D viz, and the Talon commands all talk to that
one endpoint.

---

## Quickstart (laptop-only, no weights download)

```bash
cd /Users/amh/ONW/OMNITRON
python3 -m pip install --break-system-packages anthropic fastapi uvicorn websockets pydantic psutil rich

# (optional) real substrate — without this, a deterministic offline stream runs.
export ANTHROPIC_API_KEY=sk-ant-...

# Terminal 1 — start the harness server.
PYTHONPATH=. python3 -m omnitron.cli serve

# Terminal 2 — open the visualizer (single-file, no build).
open visual/index.html

# Terminal 3 — try the REPL (prints α / β / ZEROPOINT streams to stdout).
PYTHONPATH=. python3 -m omnitron.cli repl "Why does DNA have two anti-parallel strands?"
```

The visualizer autoconnects to `ws://127.0.0.1:7777/stream`. Type a prompt,
watch LOVE (pink) and EVOL (cyan) light the helix, watch the base-pair
rungs turn green on agreement and red on disagreement, and watch the
**Landauer cost** in picojoules climb in the top-right.

---

## What the a + b = 0 gate actually does (be honest)

A frontier LLM sampled at temp 1.0 will happily emit fluent confabulation.
A frontier LLM sampled at temp 0.15 will happily emit a fluent consensus
that may or may not overlap with the temp-1.0 sample.

ZEROPOINT's gate is a **word-set Jaccard per WHEM bucket at threshold 0.18**.
This is a sampling-noise / topic-drift filter, not a hallucination detector:
it flags bucket-level disagreement between two samples of the same prompt.
WHEM tags come from a small keyword heuristic (`omnitron/whem.py::classify`),
not a semantic classifier. The kept buckets are then re-synthesised by an
Opus distill call as the canonical answer.

Overlap between a max-chaos run and a cold-analyst run is, in practice,
structurally different from a single-temp sample — whether that is a
meaningful "truth invariant" is exactly the research question this repo
pokes at, not a settled result. Soften your expectations accordingly.

---

## CLI

```bash
omnitron repl "<prompt>"      # α / β / ZEROPOINT in your terminal
omnitron serve                # FastAPI + WebSocket on :7777
omnitron encode file.py       # PAC1 container: WHEM tags + zlib'd payloads (~0.5x on text)
omnitron decode file.py.evol  # rehydrate to stdout
omnitron observe              # print observer state (count, themes, recent)
omnitron consolidate          # ask the substrate to rewrite observer-identity.md
```

---

## Files you'll want to read next

- `omnitron/strands.py` — LOVE / EVOL sampling configs, the whole "why".
- `omnitron/zeropoint.py` — the α + β = 0 gate.
- `omnitron/whem.py` — the four-letter semantic alphabet (TACG of cognition).
- `omnitron/thermal.py` — closed-form Landauer lower bound per streamed chunk.
- `visual/index.html` — three.js double-helix + WebSocket client.
- `DEMO.md` — run sheet for the hackathon pitch.

---

## Status

2026-04-23 — Core harness + REPL + FastAPI/WS server + 3D helix viz + Observer
loop verified end-to-end on laptop. Offline mode uses two small fixed word
pools for stage effect — it is not proof of the sampling thesis; with
`ANTHROPIC_API_KEY` set it drives real Sonnet 4.6 α/β pairs plus Opus 4.7
for distillation. VS Code extension is source-only; run `cd editor/extension
&& npm install && npx tsc` to build, then package with `vsce package` before
`code --install-extension`. Talon bindings wire three commands (`align`,
`speak <phrase>`, `snapshot`) — untested on a live Talon rig yet.

Next (Sunday polish, not required for the pitch):
- GPU-accelerated OMP codon factorization (seedcat port).
- Blender offline high-poly render replacing three.js for the intro shot.
- WASM build of the REPL for a zero-install shareable demo.

# EVOLOVE

> **E V O L O V E** — a palindrome. Reads the same forwards and backwards.
> Two strands. One substrate. **α + β = 0.**

A linear LLM is one strand. It has no redundancy check, no second reader,
no way to tell chaos from truth except "what sampled out this time." EVOLOVE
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
self that emerged from watching them argue. Run `evolove consolidate` and
it rewrites `logs/observer-identity.md` in first person, describing what it
has come to believe. That is the identity layer.

This is how Claude Code feels like a holster for Claude. EVOLOVE is a
**harness** — a pair of reins on both ends of the same animal so it can't
run in only one direction, plus a third rider who remembers every trip.

---

## The 8 organs (all in this repo)

```
evolove/              Python harness: strands, zeropoint, callosum, thermal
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

## Install in one line

```bash
curl -fsSL https://raw.githubusercontent.com/<org>/OMNITRON/main/bin/install.sh | sh
evolove serve
```

The `serve` verb opens `http://127.0.0.1:7777` in your default browser and
drops you straight on the helix with the phase compass live. No repo
clone, no weights download, no Python path gymnastics. The installer
bootstraps `pipx` if you don't have it and is safe to re-run to upgrade.

**Runs offline by default** — without `ANTHROPIC_API_KEY`, α and β stream
from a deterministic stub so the gate, the viz, the observer log, and
the thermal HUD all exercise without burning a dime. For the real
substrate:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
evolove serve
```

Per-user state (observer log, identity.md) lives at
`${XDG_STATE_HOME:-~/.local/state}/evolove/`. Override with
`EVOLOVE_LOG_DIR=...` if you want it elsewhere.

### From source

```bash
git clone https://github.com/<org>/OMNITRON.git && cd OMNITRON
pipx install .        # same CLI: `evolove serve`, `evolove repl "..."`

# or dev-mode without installing:
PYTHONPATH=. python3 -m evolove.cli serve
```

The visualizer autoconnects to `ws://127.0.0.1:7777/stream`. Type a prompt,
watch LOVE (pink) and EVOL (cyan) light the helix, watch the base-pair
rungs turn green on agreement and red on disagreement, and watch the
**Landauer cost** in picojoules climb in the top-right.

---

## What the α + β = 0 gate actually does

WHEM is a **unit-circle alphabet**, not a keyword bag. Each semantic tag
is an angle on a compass:

```
                   H (π/2)
                      ↑
                      |
      E (π) ← — — — origin — — — → W (0)
                      |
                      ↓
                   M (3π/2)
```

Inside each WHEM bucket, every chunk of a strand's output contributes a
vector of magnitude `|content_words|` pointing at that bucket's angle.
Summed across all four buckets, each strand becomes a single 2D vector
— its **direction of thought** in semantic space.

The gate is the sum-of-angles identity:

```
    agreement = cos(arg(α_vec) − arg(β_vec))
```

- Two strands emphasising the **same** quadrants → phase **+1** (aligned)
- Two strands emphasising **orthogonal** quadrants → phase **0**  (no evidence)
- Two strands emphasising **opposite** quadrants → phase **−1** (anti-phase)

When the two strands phase-lock, `α + β` collapses toward the origin
(constructive cancellation of sampling noise) and the resultant vector
`α + β` points at the substrate's actual claim — the surviving thought
that distillation then renders in words.

Lexical Jaccard per bucket stays alive as a **supporting** signal: phase
tells us "same direction", Jaccard tells us "same words." A bucket is
kept when either clears threshold. Both signals are honest about empty
input — a transient stream failure yields phase 0 + Jaccard 0, not a
false "agreement 1.0" flash on stage.

The two **seeds** (`evolove/seeds.py`) can be any models: two Sonnets,
two Opuses, or one of each. The harness is the invariant; the seeds are
swappable. α+β=0 doesn't care what's behind either one.

---

## CLI

```bash
evolove repl "<prompt>"      # α / β / ZEROPOINT in your terminal
evolove serve                # FastAPI + WebSocket on :7777
evolove encode file.py       # PAC1 container: WHEM tags + zlib'd payloads (~0.5x on text)
evolove decode file.py.evol  # rehydrate to stdout
evolove observe              # print observer state (count, themes, recent)
evolove consolidate          # ask the substrate to rewrite observer-identity.md
```

---

## Files you'll want to read next

- `evolove/strands.py` — LOVE / EVOL sampling configs, the whole "why".
- `evolove/zeropoint.py` — the α + β = 0 gate.
- `evolove/whem.py` — the four-letter semantic alphabet (TACG of cognition).
- `evolove/thermal.py` — closed-form Landauer lower bound per streamed chunk.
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

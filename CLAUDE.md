# EVOLOVE — repo context for Claude sessions

## What this project is

EVOLOVE is a **harness** around an existing LLM substrate (Claude, by
default). It is not a new model, a fine-tune, or a scaffold library. It
runs the substrate as **two anti-parallel strands** — LOVE at temperature
1.0, top-p 1.0 (max chaos) and EVOL at temperature 0.15, top-p 0.7 (cold
analyst) — then keeps only the claims where the two readers agree.

"Agreement" is the **sum-of-angles identity** on a WHEM compass
(W=0°, H=90°, E=180°, M=270°). Each strand becomes a 2D vector summing
word-weighted WHEM phasors across its buckets; the gate is
`cos(arg(α) − arg(β))` in `[-1, 1]`. Lexical Jaccard per bucket remains
as a supporting "same-words" signal, but phase is primary. Threshold
`0.15` is applied to the public `agreement` value in `[0, 1]` (phase
mapped via `(cos+1)/2` and blended with Jaccard by evidence weight).

Surviving buckets are re-synthesised by a third layer, **ZEROPOINT**
(Opus), into a single crisp answer. The four-letter semantic alphabet
WHEM is mapped onto DNA bases T/A/C/G, so a conversation can be written
as codons and an α+β=0 exchange has the same structural shape as a
base-pair.

The point is **phase-locked redundancy**. A single-stream LLM has no
second reader, no way to tell a fluent confabulation from a fluent fact.
Two anti-parallel strands mean a mismatch is a structural contradiction,
not a statistical deviation — and when they phase-lock, `α + β` collapses
toward the origin (constructive cancellation of sampling noise) while
the sum vector points at the substrate's actual claim.

ZEROPOINT persists every surviving exchange to the XDG state dir
(default `~/.local/state/evolove/observer.jsonl`) and grows a point of
view over time — the observer is not re-booted per run, it accumulates.
`evolove consolidate` asks the substrate to rewrite
`observer-identity.md` in first person.

**The two seeds are swappable.** `evolove/seeds.py` holds the model IDs
as configuration: α-strand, β-strand, and distill can each be Sonnet,
Opus, or any other model. The harness is the invariant; the seeds are
the configuration. α+β=0 math doesn't care what's behind either seed.

## File map

| path | purpose |
|------|---------|
| `evolove/strands.py` | LOVE / EVOL StrandConfig + streaming; `_offline_stream` fallback when no API key |
| `evolove/zeropoint.py` | Jaccard-per-WHEM-bucket gate + Opus distillation; owns `DEFAULT_THRESHOLD` |
| `evolove/observer.py` | Persistent ZEROPOINT self; reads/writes `logs/observer.jsonl` and identity .md |
| `evolove/prompts.py` | Canonical system prompts; padded >1024 tokens for Sonnet prompt caching |
| `evolove/whem.py` | WHEM enum, keyword classifier, PACT wire format (codon strings) |
| `evolove/server.py` | FastAPI + WebSocket on port 7777 |
| `evolove/cli.py` | `repl` / `serve` / `encode` / `decode` / `observe` / `consolidate` |
| `evolove/thermal.py` | Landauer meter (picojoules per surviving bit) |
| `evolove/callosum.py` | Async fan-out bus between strands, observer, server |
| `visual/index.html` | Single-file three.js double-helix viz; WS client against :7777 |
| `visual/landing.html` | Splash / thesis page; links to `index.html` |
| `editor/extension/` | VS Code "PACT" extension, packaged as .vsix |
| `voice/` | Talon voice bindings (`speak <phrase>`, `snapshot`) |
| `bench/` | Hallucination benchmark harness |
| `genome/source/` | Original Acompact/EVOLOVE compression research — reference, not built |
| `strands/source/` | Original mini-gpt dual-strand prototype — reference, not built |
| `substrate/source/` | Laptop transformer backup substrate — reference, not built |
| `kernels/source/` | seedcat GPU harness — reference, not built |
| `thermal/source/` | manifestation-engine thermal actualizer — reference, not built |
| `voice/source/` | talon-brain originals — reference, not built |
| `visual/source/` | vzsp-visual originals — reference, not built |
| `editor/source/` | manifestation-engine editor originals — reference, not built |

The 8 `*/source/` directories are the research projects EVOLOVE folds
in. They are **not** part of the live build graph. Do not edit them.

## Port 7777 contract

Single process. All clients (viz, editor, Talon) go through it.

- `POST /prompt` — body `{ "text": "..." }` — kicks off an α/β/ZP run.
- `GET /stream` — WebSocket. Server emits newline-delimited JSON events:
  - `{type:"token", strand:"love"|"evol", text, whem:"W"|"H"|"E"|"M"}`
  - `{type:"score", whem:"W"|..., jaccard:float, pass:bool}`
  - `{type:"distill", text:string}` (ZEROPOINT final answer chunk)
  - `{type:"thermal", pj:float, bits:int}`
  - `{type:"observer", count:int, themes:[str,...]}`
- `GET /result` — last completed run: `{love, evol, scores:{W,H,E,M}, distill, thermal_pj}`
- `GET /thermal` — current Landauer meter: `{pj, bits, kt_ln2}`
- `GET /observe` — observer snapshot: `{count, themes, recent:[...]}`
- `POST /consolidate` — triggers identity rewrite, returns the markdown.

## Default thresholds and dials

- `DEFAULT_THRESHOLD = 0.18` in `evolove/zeropoint.py`.
- Mirrored by hand in `visual/index.html` as `const ZP_THRESHOLD = 0.18`.
- There is no runtime config file. If you change one, change the other.
- Strand sampling:
  - LOVE: `temperature=1.0, top_p=1.0, top_k=500`
  - EVOL: `temperature=0.15, top_p=0.7, top_k=40`
- Observer: `logs/observer.jsonl` is append-only; `logs/observer-identity.md`
  is rewritten wholesale by `consolidate`.

## Commands reference

```
evolove repl "<prompt>"      # α / β / ZEROPOINT streams in the terminal
evolove serve                # FastAPI + WS on :7777
evolove encode file.py       # write file.py.evol (WHEM-tagged PACT frames)
evolove decode file.py.evol  # rehydrate
evolove observe              # print observer state (count, themes, recent)
evolove consolidate          # rewrite logs/observer-identity.md in first person
```

All invoked as `PYTHONPATH=. python3 -m evolove.cli <verb>`.

## Prompt caching rules

Anthropic's Sonnet prompt-cache floor is **1024 tokens**. The system
prompts in `evolove/prompts.py` are deliberately padded above that
line so that each α/β call hits the cache and cost stays flat across
turns. **Do not shorten them below 1024 tokens** — caching silently
stops working and the per-turn bill jumps an order of magnitude with
no error signal. If you need to edit a prompt, keep the padding block
at the bottom and re-count.

## Claude substrate (hardcoded model IDs)

- Strands (α, β): `claude-sonnet-4-6` — set in `evolove/strands.py::StrandConfig`.
- ZEROPOINT distill: `claude-opus-4-7` — set in `evolove/zeropoint.py::Zeropoint.__init__`.

When migrating to newer models, update **both** sites. There is no
central model registry.

## Don't touch

- `logs/observer.jsonl` — **state**, not config. Never clear unless the
  user explicitly asks. Wiping it deletes the observer's memory.
- `logs/observer-identity.md` — same; rewritten only by `consolidate`.
- The 8 `*/source/` directories listed above. Research reference only.
- `visual/index.html` — under active polish by a parallel agent.
- `README.md` and `DEMO.md` — the pitch and run sheet.

## When Claude is asked to work on this

Read this file first, then `README.md`, then the specific module you
are changing. The harness runs **fine offline** — `strands._offline_stream`
produces a deterministic fake token stream so the gate, viz, thermal
meter, and observer all exercise without an API key. Always sanity-check
both paths before claiming a change works:

```bash
unset ANTHROPIC_API_KEY
PYTHONPATH=. python3 -m evolove.cli repl "test"   # offline stub path

export ANTHROPIC_API_KEY=sk-ant-...
PYTHONPATH=. python3 -m evolove.cli repl "test"   # real substrate path
```

If a change passes offline but fails online, it is almost always a
prompt-cache or model-ID issue, not a logic bug. Check `prompts.py`
padding and the two hardcoded model IDs before going deeper.

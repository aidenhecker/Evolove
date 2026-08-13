# EVOLOVE

A Python **LLM evaluation harness**. It runs one prompt through two
sampling settings, scores how much the two answers overlap, and keeps
the overlapping claims. Optional third pass: rewrite those kept claims
into one answer.

It is **not** a new model, a kernel, or a published ML result. It is a
small local tool with a CLI, a test suite, and a FastAPI + WebSocket
demo. Offline it uses a deterministic stub. With an Anthropic key it
calls Claude.

The name is a palindrome (`EVOL` / `LOVE`). The biology metaphors in
`docs/` and `MISSION.md` are the project's story layer. This README is
the software description.

Built by **Aiden Hecker** with **Claude Code** (Anthropic API). That
co-build is documented in `CONTRIBUTORS.md` and is intentional.

---

## What it does

1. **Strand A (`LOVE`)** samples the same model hot: temperature `1.0`,
   `top_p=1.0`, `top_k=500`.
2. **Strand B (`EVOL`)** samples it cold: temperature `0.15`,
   `top_p=0.7`, `top_k=40`.
3. **Gate (`zeropoint`)** buckets each stream with a tiny keyword
   classifier (`W` / `H` / `E` / `M`), then scores agreement with
   per-bucket Jaccard plus a simple 2-D "phase" mix. Buckets under the
   threshold are dropped.
4. **Optional distill** asks the model to write one answer from what
   survived.

That is a **consistency filter**, not a proof that "phase-locked
thought" removes hallucination. Two samples can agree and still be
wrong. The offline stub is for wiring and UI, not evidence.

Default models (when `ANTHROPIC_API_KEY` is set) live in
`evolove/seeds.py`. Swap them there.

---

## Install

Python 3.10+. From a clone of this repo:

```bash
python -m pip install -e ".[dev]"
```

Or without installing the package:

```bash
python -m pip install -e ".[dev]"
# same as:
PYTHONPATH=. python -m evolove.cli --help
```

On Windows PowerShell, set `PYTHONPATH` for the current session if you
skip the editable install:

```powershell
$env:PYTHONPATH = "."
python -m evolove.cli --help
```

`bin/install.sh` is a pipx helper for Unix. Point `EVOLOVE_REPO` at
this GitHub repo after it exists (`owner/evolove`).

---

## Run

```bash
# interactive TUI
evolove

# one prompt through both strands + gate
evolove repl "Why is the sky blue?"

# FastAPI + WebSocket demo on http://127.0.0.1:7777
evolove serve
```

Without an API key, `serve` and `repl` use the offline stub. Set
`EVOLOVE_NO_BROWSER=1` if you do not want `serve` to open a browser.

Live Claude (your key, your bill):

```bash
# Unix
export ANTHROPIC_API_KEY=sk-ant-...

# Windows PowerShell
$env:ANTHROPIC_API_KEY = "sk-ant-..."

evolove serve
```

Do not put the key in the repo. Use a local `.env` (gitignored) or the
environment.

Other verbs:

```bash
evolove encode path/to/file.txt   # tagged + zlib sidecar (.evol)
evolove decode path/to/file.txt.evol
evolove observe                   # local observer log summary
evolove consolidate               # rewrite observer-identity.md (needs API)
evolove seeds                     # print configured model ids
evolove chromosome                # last run as a small ASCII sketch
```

`encode` / `decode` are a small tagged container (WHEM byte + length +
zlib payload). They are **not** a measured compression research result.

State (observer log, identity file) is
`EVOLOVE_LOG_DIR` if set, else `$XDG_STATE_HOME/evolove`, else
`~/.local/state/evolove` (including on Windows unless you override).

---

## Tests

```bash
python -m pip install -e ".[dev]"
pytest
```

CI (`.github/workflows/ci.yml`) runs the same suite on Python 3.10–3.12
and a short offline `repl` smoke.

The `bench/` package is an **experimental** keyword-match eval
(`PYTHONPATH=. python -m bench.runner`). Offline mode writes *no*
hallucination percentages. Live numbers from a small hand-picked set
are not a paper and should not be quoted as one.

---

## Layout

```
evolove/          harness: strands, gate, server, CLI, TUI, viz HTML
tests/            pytest suite
bench/            optional keyword-match eval (honest offline = no numbers)
bin/              Unix pipx installer
docs/             longer notes, including the poetic / film layer
MISSION.md        project mission essay (not a methods paper)
editor/           VS Code "PACT" extension source
voice/            Talon bindings (lightly tested)
```

Sibling research trees (`genome/source`, `strands/source`, …) may exist
on disk. They are gitignored and are **not** this package.

---

## What this is not

- Not "the first AI kernel."
- Not a claim that dual sampling solves hallucination.
- Not a 1:9548 (or similar) compression scientific result.
- Not production ML research. No trained weights ship here.

If you want the story version, start at `MISSION.md` and `docs/VISION.md`.
Those files stay in the repo; they are creative framing, not the
spec.

---

## Related: Vacuum Zero-Sum Principle

The same **α + β = 0** motif shows up in a separate note by the author,
the Vacuum Zero-Sum Principle (VZSP): a proposed algebraic constraint
on speculative vacuum couplings. That write-up is **not** this software
and is **not** a solved theory of quantum mechanics. It is the idea
Evolove borrowed the gate notation from.

- X: [The Vacuum Zero-Sum Principle (VZSP)](https://x.com/AidenHecker/status/2028810254830493811)
- Note: [zenodo.org/records/18848546](https://zenodo.org/records/18848546)

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Software is Apache-2.0
(`LICENSE`). Some film/docs files are reserved (`LICENSE-CREATIVE.md`).
Authorship and the Claude Code credit: `NOTICE`, `CONTRIBUTORS.md`.

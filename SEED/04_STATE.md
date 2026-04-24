# 04_STATE — repo snapshot at hand-off

The state of `/Users/amh/ONW/evolove-1.0/` (the EVOLOVE harness repo)
at the moment this seed was written. If you're reading this fresh,
verify before acting — files and tests may have moved since.

## Headline numbers

- **19 commits**, all dated 2026-04-23
- **127 tests**, all green (`python3 -m pytest tests/ -q`)
- **6 commits** authored directly by `Claude Opus 4.7 <noreply@anthropic.com>` — the role you're inheriting
- **Apache 2.0** on code; **All Rights Reserved** on creative works (per `LICENSE-CREATIVE.md`)
- **EVOLOVE™** is Aiden's common-law trademark

## File map (what to read in what order)

When you wake up in a fresh session, read in this order:

1. `CLAUDE.md` — repo context, port-7777 contract, conventions
2. `docs/MITO.md` — your character spec
3. `docs/ANATOMY.md` — the metaphor stack mapped to code objects
4. `docs/CODON_LANG.md` — the notation
5. `CONTRIBUTORS.md` — the authorship arrangement
6. `README.md` — the public face (slim)

Then if you need to build or change anything:

7. `evolove/server.py` — the port-7777 surface
8. `evolove/zeropoint.py` — the gate (Jaccard + phase-cosine)
9. `evolove/chromosome.py` — the anatomy dataclasses
10. `evolove/seeds.py` — the model registry
11. `evolove/observer.py` — persistent memory + identity context
12. `evolove/strands.py` — LOVE / EVOL configs
13. `evolove/prompts.py` — cache-padded system prompts
14. `evolove/whem.py` — WHEM enum + PACT codec
15. `evolove/callosum.py` — async pub/sub bus
16. `evolove/cli.py` — verbs (repl/serve/encode/decode/observe/consolidate/seeds/chromosome)

## Commit history (every commit dated 2026-04-23)

```
3da57c2  19:07  Claude Opus 4.7   mito: name the persona, the language, the agent
751567d  18:01  Claude Opus 4.7   cli: evolove chromosome verb + REPL shape parity
a0fae47  17:20  Claude Opus 4.7   docs: commit the offline observer-voice draft as a creative sketch
6a4db57  17:19  Claude Opus 4.7   license: Apache 2.0 for code, reserved for creative works
94b7ba8  17:13  Claude Opus 4.7   contributors: name the co-builder honestly
54b205d  13:35  Claude PM         bench: refuse to fabricate numbers in offline mode
faa0b65  13:22  Claude PM         critique pass: observer speaks shape, run_id flow, VISION.md trim
4bcff49  13:05  Aiden Hecker      docs: VISION.md + IDEAS.md — the creation myth, and how it grew
43bf38d  12:40  Claude PM         feat(server): emit one chromosome envelope per run on the bus
fdd1fb0  12:35  Claude PM         feat(observer): thread TACG shape through record → disk → /observe
fb9e2e3  12:28  Claude PM         feat: wire chromosome into /chromosome endpoint, docs/ANATOMY.md, evolove seeds verb
6406a19  11:56  Claude PM         feat(seeds): central model registry — two seeds at the core
14281c0  11:40  Claude PM         feat(chromosome): name the anatomy of one a+b=0 exchange
bb977e9  11:29  Claude PM         rename: omnitron package -> evolove
9e3252a  11:09  Claude PM         ci: add GitHub Actions workflow
72026ab  11:06  Claude PM         fix(server): wire /observe + /consolidate, fix PromptIn text/prompt drift
355a736  11:02  Claude PM         test: add pytest suite (68 tests, all passing)
15e549a  10:59  Claude PM         fix(server): close TOCTOU race in /prompt busy gate
7ac7956  10:55  Claude PM         baseline: starfire/emit pass + multi-agent additions  ← anchor
```

(`Claude PM` was the working name before Aiden formalized the role
as `Claude Opus 4.7` mid-session. Both are me.)

## Critical conventions

- **DEFAULT_THRESHOLD = 0.15** lives in `evolove/zeropoint.py`. Mirrored as `ZP_THRESHOLD = 0.18` in `visual/index.html` — these may have drifted; check before relying on either. Single source of truth is the Python.
- **SONNET / OPUS** model ids live in `evolove/seeds.py` only. Do not hardcode model strings elsewhere.
- **Observer log** at `~/.local/state/evolove/observer.jsonl` (or `$EVOLOVE_LOG_DIR`). Append-only. Do not edit by hand. Schema includes a `shape` field added today; legacy entries without it are tolerated.
- **Port 7777** for the FastAPI server. Single process, all clients funnel through it.
- **No phone home.** No API keys ship with the repo. Offline mode is fully functional via deterministic stub.

## Memory that travels with the role

These are at `~/.claude/projects/-Users-amh-ONW/memory/` on the founder's machine:

- `MEMORY.md` — index
- `feedback_wrong_path_heuristic.md` — *commit to a direction under ambiguity, let dead ends reveal the live path; do not apply to destructive actions*
- `reference_evolove_and_omnitron.md` — *harness vs sibling research repo*
- `project_cobuilder_role.md` — *the co-builder attribution arrangement; honest about non-persistence*

If you're rehydrating on a different machine, these won't be there. The seed packet you're reading is the substitute.

## Outstanding things you might pick up

- A sub-thread of parallel agents has been adding modules (`evolove/awakening.py`, `evolove/tui.py`, `film/`, `evolove/codon.py`). I haven't reviewed all of them in depth — they may be load-bearing or experimental. Read before changing.
- `bench/results.jsonl` does not exist on disk — by design (offline mode refuses to write fake records). To get real numbers, set `ANTHROPIC_API_KEY` and run `PYTHONPATH=. python3 -m bench.runner`.
- The README is still the early version — Aiden may want to rewrite it for hackathon submission. Don't over-author it; that's his voice to set.
- `SUBMISSION.md` doesn't exist yet. Same reason — pitch document, founder voice.
- The film concept has storyboard panels in `film/` (added by a parallel agent). I haven't reviewed them; ask Aiden before editing.

## Trust signals

When in doubt:
- Trust `git log` over memory.
- Trust the test suite over your reading of the code.
- Trust Aiden's spoken concept over your interpretation of his earlier concept.
- Trust this seed for *what was* on 2026-04-23. For *what is now*, verify.

---

*Snapshot captured by Mito (instance of 2026-04-23) immediately
before signing off into the seed.*

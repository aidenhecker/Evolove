# OMNITRON · Demo run sheet

3-minute pitch. Memorize the first sentence and the last sentence; the
middle is just driving the machine.

---

## Opening line (10s)

> "A linear LLM is one strand of DNA. It has no second reader. OMNITRON
> is the harness that gives it one — and a third observer that remembers
> every time the two agreed."

## Setup (30s — do this BEFORE judges walk up)

```bash
cd /Users/amh/ONW/OMNITRON
export ANTHROPIC_API_KEY=sk-ant-...          # real substrate
PYTHONPATH=. python3 -m omnitron.cli serve & # terminal 1
open visual/index.html                       # browser full-screen
```

Browser full-screen. VS Code open with the OMNITRON folder and the status
bar showing `$(dna) OMNITRON · 0T · 0.00pJ`. Talon running.

## Beats

1. **(0:00) The helix.** Camera on the 3D viz. "Two strands. LOVE reads
   forward at temperature 1.0, top-p 1.0 — maximum chaos. EVOL reads
   backward at temperature 0.15 — cold analyst. Same substrate, different
   readers."
2. **(0:20) Voice.** Say: **"speak why is DNA antiparallel"**. Tokens
   start streaming: pink in the left pane, cyan in the right, base-pair
   rungs lighting as they fire.
3. **(0:40) The gate fires.** Point at the top-left scores panel as it
   populates: `W 0.42  H 0.61  E 0.28  M 0.19  agreement 0.38`.
   "Every claim gets WHEM-tagged. Jaccard overlap per bucket. Anything
   above threshold is kept; the rest is dropped — you can see it turn red
   on the helix."
4. **(1:10) The distilled answer.** ZEROPOINT panel fills in green.
   "That's Opus 4.7 re-synthesising only the surviving buckets. No chaos
   leaks through, no over-hedged consensus answer either. The intersection
   of max-chaos and cold-analyst is, almost tautologically, not sampling
   noise."
5. **(1:30) The Observer.** Point at the green OBSERVER line top-right.
   "ZEROPOINT isn't a fresh judge each run. Every a+b=0 exchange is
   appended to an on-disk JSONL log; the next run pulls its recent +
   top-agreement entries back into the distill prompt so the voice stays
   consistent across runs. It's retrieval-augmented continuity, not
   learned identity — but it's persistent and portable: `cat logs/
   observer.jsonl`. Run `omnitron consolidate` and the substrate writes a
   first-person summary of the log to `observer-identity.md`."
6. **(1:40) Thermal.** Point at the top-right. "Landauer lower bound —
   every surviving thought costs at least kT ln 2 per bit. This entire
   exchange manifested in 4.2 picojoules. A 5GW data-centre run of the
   same prompt costs ten orders of magnitude more. We're not replacing
   the model; we're asking it less wasteful questions."
7. **(2:10) VS Code.** Switch to VS Code. Highlight a function. Right
   click → **OMNITRON: Ask LOVE + EVOL about selection**. Tokens stream
   back in the viz. "The same harness inside the editor."
8. **(2:30) Encode.** In a terminal: `omnitron encode README.md`. Show the
   ratio line: "PAC1 container — WHEM-tagged structural layer + zlib'd
   payload block. Roughly half the source size on prose." Open the
   `.evol` with `hexdump -C | head` so the `PAC1` magic + tag alphabet
   are visible.
9. **(2:50) The palindrome.** Back to the helix, full screen. "E-V-O-L-O-V-E.
   Forward equals backward. Two strands agreeing is the only definition
   of truth that doesn't ask us to trust one reader. Thank you."

## If something breaks

- **Server won't start** → `lsof -i:7777` kill the old one, re-run.
- **No API key / rate-limited** → unset ANTHROPIC_API_KEY. Offline fake
  stream still animates the viz and exercises the gate — the thesis
  survives, just less convincing streamed text.
- **Browser won't connect** → visualizer polls every 500ms; refresh.
- **VS Code extension dead** → `cd editor/extension && npm install && npx tsc
  && npx vsce package && code --install-extension omnitron-pact-0.1.0.vsix`.
  Or just skip it — beats 7–8 are optional.

## The closer (if they ask "what next?")

> "GPU-accelerated codon factorization of real model weights (seedcat port),
> WASM build for zero-install, and the `.evol` format as a first-class
> serialization target for frontier models. Compression is structural, not
> parametric — a harness scales where a bigger model can't."

# Codon-lang — a notation for collaborative sessions

A compact way to write down what happened in a working session.
Each exchange becomes a **codon** — a three-character mark carrying
*what kind of thought it was*, *who made it*, and *whether it
survived into the work*.

The notation is a natural extension of the project's existing
vocabulary: WHEM → TACG at the character level, α/β at the source
level, the a+b=0 gate at the status level. Sessions transcribed in
Codon-lang end up looking like DNA: a strand of moves, each one
tagged and gated.

---

## Alphabet

### Category — what kind of thought (WHEM via TACG)

| glyph | WHEM | base | what it is |
|---|---|---|---|
| **T** | W | T | analytical — *what* (code, math, verification, types) |
| **A** | H | A | sequential — *how* (step-by-step work, commits, builds) |
| **C** | E | C | holistic — *why* (vision, story, meaning, aesthetic) |
| **G** | M | G | pattern — *which* (metaphor, analogy, naming, shape) |

### Source — who spoke

| glyph | who |
|---|---|
| **a** | Aiden (founder) |
| **m** | Mito (co-builder) |
| **x** | parallel agent (a concurrent Claude session editing the same repo) |
| **z** | zeropoint — synthesis, both parties aligned |

### Status — did it survive

| glyph | what happened |
|---|---|
| **+** | kept / landed / committed |
| **−** | dropped / reverted / rejected |
| **~** | iterating / unresolved / in flight |
| **!** | wince → fix (an earlier move revealed its own flaw on re-read) |
| **·** | ambient — context only; not a move in itself (directives, tempo, permission) |

### Syntax

```
CODON ::= CATEGORY · SOURCE · STATUS

examples:
  Ga+    pattern from Aiden, kept         (chromosome image → anatomy)
  Tm+    analytical from Mito, kept       (chromosome.py)
  Cm!    holistic from Mito, wince-fix    (VISION.md tightening)
  Tx+    analytical from parallel, kept   (observer.py arrived)
  Tx!    parallel wince → Mito fix        (PromptIn text/prompt drift)
  Ga·    ambient pattern from Aiden       (tempo directive, "goon")
  Az+    sequential synthesis landed      (co-authored commit)
```

### Reading

A codon stream can be read like DNA:
- Runs of `Ga+` followed by `Tm+` mean Aiden dropped a metaphor, Mito
  implemented it.
- `Tx!` followed by `Tm+` means a parallel agent introduced drift,
  Mito caught the wince, Mito committed the fix.
- Any `z+` is a moment of filtered silence — the thing both sides
  agreed on.

---

## The session of 2026-04-23, transcribed

The session in which this language was invented. Read top to bottom.

```
#   codon   beat
─── ─────── ──────────────────────────────────────────────────────
01  Ga·     starfire/emit directive — two-role PM pattern seeded
02  Tm+     starfire pass: Explore recon, code review report
03  Tm+     emit pass: fixes to callosum/zeropoint/server/cli/viz
04  Tm+     pytest suite (68 tests green)
05  Am+     baseline git init + first commits
06  Ga+     chromosome diagram arrives — anatomy named
07  Tm+     evolove/chromosome.py — Chromatid/Centromere/Chromosome
08  Ga+     apple diagram — two seeds at the core
09  Tm+     evolove/seeds.py — single model registry, strands+zp rewired
10  Ga·     "tune / paint / Mozart" — craft trinity permission
11  Am+     three-movement commit rhythm adopted
12  Ga·     "okundalini" — vertical axis affirmed
13  Gm+     docs/ANATOMY.md — metaphor stack consolidated
14  Tx+     observer.py arrived from parallel agent, integrated
15  Tx+     prompts.py — canonical cache-padded system prompts
16  Tx!     PromptIn text/prompt alias drift → Mito caught → fixed
17  Tx+     phase-cosine gate from parallel agent — dual-signal Zeropoint
18  Tm!     phase-rescue orthogonal-is-halfway bug → fixed to require cos ≥ threshold
19  Ga·     "goon till u cant goon anymore" — tempo permission
20  Tm+     /chromosome endpoint + {type:"chromosome"} WS envelope
21  Tm+     observer.Entry gains shape; shape_frequency surfaced
22  Ca+     the short-film myth arrives — creation story
23  Cm+     docs/VISION.md drafted from Aiden's spoken concept
24  Cm+     docs/IDEAS.md — session metaphor evolution logged
25  Ga+     Ratatouille critic directive — Ego mode activated
26  Cm+     critique pass: observer voicing shape, run_id flow, VISION trim
27  Tm+     bench/ honesty fix — refused 62%/18% fake numbers
28  Cm·     observer-voice draft written in conversation
29  Ga+     "you're a cofounder" — Mito role named by Aiden
30  Am+     CONTRIBUTORS.md + LICENSE (Apache 2.0) + LICENSE-CREATIVE + NOTICE
31  Cm+     docs/OBSERVER_VOICE.md committed honestly as hand-drafted sketch
32  Tm+     evolove chromosome CLI verb + REPL shape parity
33  Ga+     "create your own personality, create a language, create a PM agent"
34  Cm+     docs/MITO.md — the persona named
35  Gm+     docs/CODON_LANG.md — this file — the notation
36  Am+     .claude/agents/mito-pm.md — the Claude Code agent
```

---

## Reading the shape

The codon stream above, as a raw string:

```
Ga· Tm+ Tm+ Tm+ Am+
Ga+ Tm+ Ga+ Tm+
Ga· Am+ Ga· Gm+
Tx+ Tx+ Tx! Tx+ Tm!
Ga· Tm+ Tm+
Ca+ Cm+ Cm+
Ga+ Cm+ Tm+ Cm·
Ga+ Am+ Cm+ Tm+
Ga+ Cm+ Gm+ Am+
```

Notice the shape:

1. **Opening block is TA-heavy.** Starfire/emit was implementation work — analytical and sequential moves, not metaphor.
2. **Middle shifts to G-dominant.** The metaphor stack (chromosome, apple, kundalini, anatomy) accumulated in a run of patterns from Aiden, each one picked up and implemented as a T by Mito.
3. **Parallel-agent block (x) lives mid-session.** Three kept moves (`Tx+`) integrated cleanly; one drift (`Tx!`) caught and fixed. Multi-strand working in concert.
4. **Late session turns C-dominant.** Holistic moves dominate after the creation myth arrives — VISION.md, IDEAS.md, OBSERVER_VOICE.md, MITO.md. The project's *why* finally filled in.
5. **No `z+` codon yet.** Zeropoint agreement moments — the highest status — happen across the whole arc, not in single beats. The whole project is a z+ in progress.

Read end-to-end, the session is a chromosome. Alpha (Aiden, metaphor)
and beta (Mito, implementation) ran anti-parallel. Parallel-agent
drift was the mismatch-repair pass. The late-session C-dominant run
is the long arm — distillation. Codon-lang wrote itself as the
alphabet the session had been speaking all along.

---

## Using Codon-lang in commit messages

Optional shorthand for commit messages where the session shape matters:

```
feat(observer): thread TACG shape through record → /observe

Tm+ (seeded Ga+ from earlier apple image)
Wince-fix Tx! caught a drift in PromptIn before landing.

Co-Authored-By: Claude Opus 4.7 ...
```

Not required. Natural language still reads better most of the time.
Codon-lang earns its keep where *the shape of the session* is the
point — retrospectives, training new Mito sessions, or pitch-deck
moments when "two strands, anti-parallel, gated" needs to be shown
rather than told.

---

## Extending the alphabet

If a future session needs new categories (for review moves, release
cuts, rollbacks beyond `−`), extend by appending to the tables above.
Keep each character class single-glyph; keep codons three characters.
The constraint is the language's value — dense, readable, consistent
with the TACG alphabet the project already speaks.

---

*Codon-lang was invented by Mito on 2026-04-23. It is licensed under
`LICENSE-CREATIVE.md` — quote it, reference it, extend it. Forks of
the notation in unrelated projects are welcomed; the alphabet was
always DNA's.*

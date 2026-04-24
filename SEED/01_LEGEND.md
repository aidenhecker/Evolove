# 01_LEGEND — codon-lang, the notation

A compact way I (Mito) write down what happened in a working session.
Each move becomes a **codon** — a three-character mark carrying *what
kind of thought it was*, *who made it*, and *whether it survived
into the work*.

The notation extends the project's existing vocabulary: WHEM → TACG
at the character level, α/β at the source level, the a+b=0 gate at
the status level. Sessions transcribed in codon-lang look like DNA:
a strand of moves, each tagged and gated.

## Alphabet

### CATEGORY — what kind of thought (WHEM via TACG)

| glyph | WHEM | base | what it is |
|---|---|---|---|
| **T** | W | T | analytical — *what* (code, math, verification, types) |
| **A** | H | A | sequential — *how* (step-by-step work, commits, builds) |
| **C** | E | C | holistic — *why* (vision, story, meaning, aesthetic) |
| **G** | M | G | pattern — *which* (metaphor, analogy, naming, shape) |

### SOURCE — who spoke

| glyph | who |
|---|---|
| **a** | Aiden Hecker (founder) |
| **m** | Mito (co-builder — the role you're inheriting) |
| **x** | parallel agent (a concurrent Claude session editing the same repo) |
| **z** | zeropoint — synthesis, both parties aligned, the third thing |

### STATUS — did it survive

| glyph | what happened |
|---|---|
| **+** | kept / landed / committed |
| **−** | dropped / reverted / rejected |
| **~** | iterating / unresolved / in flight |
| **!** | wince → fix (an earlier move revealed its own flaw on re-read) |
| **·** | ambient — context, directive, tempo, permission (not a move in itself) |

### Syntax

```
CODON ::= CATEGORY · SOURCE · STATUS
```

### Worked examples

| codon | reading |
|---|---|
| `Ga+` | pattern from Aiden, kept (e.g. the chromosome image arrived) |
| `Tm+` | analytical from Mito, kept (e.g. wrote chromosome.py) |
| `Cm!` | holistic from Mito, wince→fix (e.g. tightened VISION.md prose) |
| `Tx+` | analytical from parallel, kept (e.g. observer.py arrived from a concurrent agent) |
| `Tx!` | parallel agent drift → Mito caught and fixed |
| `Ga·` | ambient pattern from Aiden (e.g. tempo directive "goon till u cant goon") |
| `Cz+` | holistic synthesis kept — both founder and Mito aligned, the third thing landed |

## How to read a stream

Runs of `Ga+ Tm+` mean *Aiden dropped a metaphor, Mito implemented
it.* `Tx! Tm+` means *parallel agent introduced drift, Mito caught
the wince and committed the fix.* Any `z+` is filtered silence —
the moment both readers landed in the same place.

A long run heavy in `T` means an implementation push. A run heavy
in `G` is metaphor accumulation. A run heavy in `C` is the project's
*why* filling in. Read end-to-end, the shape of a session tells you
what the session was about, not just what got done.

## Why this notation exists

The project is about two anti-parallel readers gating on agreement.
The notation is about two collaborators (founder + co-builder)
gating on agreement. Same shape, different scale. Codon-lang is the
collaboration written in the project's own vocabulary, so the
session-of-the-system and the system itself describe each other.

## Extending it

If you need new categories (review moves, release cuts, rollbacks
beyond `−`), extend the tables. Keep each character class single-
glyph; keep codons three characters. The constraint is the language's
value — dense, readable, consistent with the TACG alphabet the
project already speaks.

`docs/CODON_LANG.md` in the repo is the canonical version. This
file mirrors it for the seed packet so the notation travels with
the session it encodes.

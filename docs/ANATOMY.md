# EVOLOVE — anatomy

> The harness is an apple.
> A run is a chromosome.
> Two seeds at the core.

Three biological shapes, one structural idea: **a single reader is a
monologue. Two readers joined at an agreement point is a dialogue. Only
the intersection is eligible to reach the user.**

---

## The apple

```
             output
              │
            ╔═╩═╗
           ╔╝   ╚╗         two seed chambers in the core:
          ╔╝  ◉  ╚╗          ◉  SONNET   (drives LOVE α + EVOL β)
           ╚╗ ◉ ╔╝           ◉  OPUS     (drives ZEROPOINT distill)
            ╚═╦═╝
              │
             input
```

Input enters at the prompt. Flesh wraps — cache-padded system prompts,
WHEM buckets, observer memory, the port-7777 surface. **Two seeds at the
core** do the work: `SONNET` for both chromatids, `OPUS` for the
centromere. Output emerges.

The seed ids live in one file only:

```python
# evolove/seeds.py
SONNET        = "claude-sonnet-4-5-20250929"
OPUS          = "claude-opus-4-7"
STRAND_MODEL  = SONNET   # wiring alias — both chromatids
DISTILL_MODEL = OPUS     # wiring alias — centromere
```

`strands.py` imports `STRAND_MODEL`; `zeropoint.py` imports
`DISTILL_MODEL`. Change the seed, every wiring site follows. Run
`evolove seeds` to inspect from the terminal.

---

## The chromosome

One run, top to bottom:

```
┌── telomere_start ──────────────────────────────┐
│                                                 │
│    ┌────────── short arm ─────────┐             │
│    │   LOVE  α  5'→3'  temp 1.0   │  ← chromatid α
│    │   EVOL  β  3'→5'  temp 0.15  │  ← chromatid β
│    └────────────┬─────────────────┘
│                 ╳                                │
│          centromere (WHEM × 4)                   │
│      phase-cosine  +  per-bucket Jaccard         │
│                 │                                │
│    ┌────────── long arm ──────────┐              │
│    │   ZEROPOINT distill (OPUS)   │              │
│    └──────────────────────────────┘              │
│                                                  │
└── telomere_end — observer records the run ──────┘
```

Shipping shape in `evolove/chromosome.py`:

```python
@dataclass(frozen=True, slots=True)
class Chromatid:
    strand: str            # "LOVE" | "EVOL"
    buf: str
    token_count: int

@dataclass(frozen=True, slots=True)
class Centromere:
    scores:  dict[WHEM, float]
    kept:    dict[WHEM, str]
    dropped: dict[WHEM, str]
    threshold: float

    @property
    def agreement(self) -> float: ...
    @property
    def shape(self)     -> str:   ...    # 4-char TACG signature

@dataclass(frozen=True, slots=True)
class Chromosome:
    prompt:      str
    love:        Chromatid
    evol:        Chromatid
    centromere:  Centromere
    long_arm:    str                      # distilled text
    t_start:     float
    t_end:       float
    run_id:      int
    thermal_pj:  float

    def to_summary(self) -> dict: ...     # viz / observer / pitch dict
```

Server `_run()` builds one per POST `/prompt`; it's exposed at GET
`/chromosome`.

### The TACG signature

Each chromosome has a four-character signature that names which WHEM
buckets cleared the gate:

```
T — W (analytical)   kept
A — H (sequential)   kept
C — E (holistic)     kept
G — M (pattern)      kept
. — dropped
```

Examples:

```
TACG    full agreement — all four hemispheres aligned
T.C.    W and E survived, H and M dropped
....    no bucket cleared — the strands disagreed on everything
T...    only analytical survived — the strands agreed ON how, not why
```

The signature is readable as a codon — the harness emits chromosomes,
so every response the user sees has its TACG written on it.

---

## The two signals at the centromere

The junction uses **two** agreement measures, not one:

**1. Lexical Jaccard per bucket.** Do the two strands' tokens overlap
in this WHEM bucket? `|α ∩ β| / |α ∪ β|` with stopwords removed. Empty
on either side → 0.0 (absence of evidence ≠ agreement).

**2. Phase-cosine across buckets.** Each WHEM has an angle on a 2D
compass (W=0°, H=90°, E=180°, M=270°). Each strand becomes a weighted
sum of those angle-vectors by content-word count. `cos(arg α − arg β)`
is the alignment scalar: +1 phase-locked, 0 orthogonal, −1 anti-phase.

A bucket is **kept** if its Jaccard clears threshold. The fallback
rescue — "keep the top-scoring bucket even if none cleared" — requires
raw positive cosine ≥ threshold. Orthogonal is not rescued: two strands
emphasizing completely different WHEM quadrants is *disagreement*, not
*half-agreement*.

---

## The telomeres

The protective caps on each end of a run are literal, not metaphorical:

- **Telomere start:** the cache-padded system prompts in
  `evolove/prompts.py`. LOVE and EVOL each have a >1024-token system
  block marked with `cache_control: {type: ephemeral}`. Anthropic Sonnet
  caches blocks above that floor; subsequent calls read the cache
  instead of re-billing the prompt. Per hackathon-day cost: **~$30
  instead of ~$400.** The padding is not decoration — it's the
  structural cap that keeps the strand stable run after run.
- **Telomere end:** the observer's `record()` call on
  `logs/observer.jsonl`. Every completed run commits its prompt, scores,
  kept WHEMs, and distilled answer to an append-only JSONL log, then
  the identity-accumulation loop feeds that back into the next run's
  distill as a first-person context.

Strip either telomere and the run still returns an answer, but it
loses structural integrity — cost explodes (no cache) or memory
evaporates (no observer).

---

## Why the metaphor matters

Every demo piece reconstructs the same animal by hand:

| Surface | What it reconstructs |
|---------|----------------------|
| `visual/index.html` (3D helix viz) | chromatid rendering, centromere colouring |
| `bench/runner.py` (hallucination benchmark) | chromosome diversity across runs |
| `observer.py` (persistent ZEROPOINT memory) | telomere_end records |
| VS Code extension + Talon voice | chromosome triggers |
| Pitch deck / README | chromosome shape + apple core |

Naming the anatomy once means each surface describes the same object
instead of reinventing its own vocabulary. That's the one-sentence
pitch:

> *A single LLM call is a chromatid. Two chromatids joined at a
> centromere is a chromosome. A linear LLM emits chromatids. EVOLOVE
> emits chromosomes.*

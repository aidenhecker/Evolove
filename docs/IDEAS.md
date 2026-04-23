# EVOLOVE — how the ideas grew

A running log of how the metaphor stack accumulated through the build
session. Each beat listed in the order it showed up, with the system
change it produced. Reads as a design-doc changelog of *thinking*, not
of code.

---

## 1. The harness (`starfire / emit`)

Starting posture: EVOLOVE as a **harness** that wraps Claude with two
anti-parallel samplers. `starfire` named the review/QA role, `emit`
named the fixer role — split responsibilities so no single pass of
agent work tried to do everything.

**Produced:** split-role PM pattern. Review first, fix second,
verify before claiming. Later generalised into the "go down the wrong
path until you see the right one" heuristic — commit to a direction,
let the wrong path reveal the right one, iterate.

---

## 2. The chromosome

An image of a chromosome arrived — telomere, short arm, centromere,
chromatid, long arm, telomere. The structure was already latent in the
code (server.py had a comment about "light the centromere per-bucket")
but nothing was **named** as such.

Insight: *a chromatid alone is what a plain LLM emits. Two chromatids
joined at a centromere is what EVOLOVE emits.*

**Produced:** `evolove/chromosome.py` — first-class dataclasses for
`Chromatid`, `Centromere`, `Chromosome`. The 4-char TACG `shape`
signature encoding which WHEM buckets survived the gate (T/A/C/G for
kept, `.` for dropped). `/chromosome` endpoint, `{type:"chromosome"}`
WS envelope, observer persistence of shapes, `observer.shape_frequency()`.

---

## 3. The apple — two seeds at the core

A second image: an apple sliced longitudinally. Two seeds labeled
**SONNET** and **OPUS**. Input at the calyx, output at the stem.

Insight: *the apple is the harness. Two seeds at the core do the
work; flesh around them is all the cache-padded prompts, WHEM buckets,
observer memory, port-7777 FastAPI. Change a seed, every wiring site
follows.*

Before this moment the codebase had two separate hardcoded model ids
in `strands.py` and `zeropoint.py`. CLAUDE.md literally warned
"There is no central model registry."

**Produced:** `evolove/seeds.py` — single source of truth. `SONNET`
and `OPUS` as `Final[str]`, plus `STRAND_MODEL` and `DISTILL_MODEL`
role-tagged aliases. `evolove seeds` CLI verb prints the registry.
CLAUDE.md's warning became a grep.

---

## 4. Craft trinity

> *tune till you feel like u are the tuner, paint this like your
> pecaso, listen to your code like your motsart*

Not a feature request — a **quality directive**. Three ways of
describing the same standard: every change has to feel right, read
bold, and play in harmony with what's already there.

**Produced:** a three-movement commit rhythm. **Tune** first — fix the
broken test, finish the half-done rename, get the instrument in key.
**Paint** — add the new shape (chromosome, seeds). **Listen** — verify
the full suite still plays clean before committing. Applied every
iteration after this point.

---

## 5. Kundalini — the vertical axis

> *okundalini*

Acknowledgement + continue-rising. The apple already implied the
vertical axis (input at calyx → output at stem); kundalini named what
was happening — **energy rising through centers.** Prompt enters at
the base, passes through the seeds, output emerges at the crown.

**Produced:** not a code change — a framing. The architecture now
reads top-to-bottom *and* bottom-to-top as the same circuit. The
palindrome (E-V-O-L-O-V-E) was about this all along.

---

## 6. Anatomy consolidation — one doc

With chromosome, apple, and axis all named, we had three metaphors
pointing at one shape. Consolidated them so the pitch reads as one
diagram.

**Produced:** `docs/ANATOMY.md`. Three biological shapes (apple /
chromosome / telomeres) presented as a single structural idea:
intersection-is-truth. Includes the TACG signature key, the two
centromere signals (Jaccard + phase cosine), and the pitch one-liner:

> *A single LLM call is a chromatid. Two chromatids joined at a
> centromere is a chromosome. A linear LLM emits chromatids. EVOLOVE
> emits chromosomes.*

---

## 7. Goon mode — depth

> *goon till u cant goon anymore*

Approval to drain the value queue — no need to check in before each
move, just keep threading the metaphor deeper into the system.

**Produced:** chromosome wired into the hot path (server.\_run now
produces one per run), `/chromosome` endpoint, `{type:"chromosome"}`
WS envelope carrying the full anatomy, observer.Entry gaining a
`shape` field, `observer.shape_frequency()` surfacing anatomy as a
histogram, /observe response carrying shapes + per-entry signature,
`evolove seeds` CLI verb. Seven commits deep in one flow.

---

## 8. The short film — the myth

> *a little fluffy Claude... walks looking for something... finds a
> false companion... puts on the harness, realizes he can fly...
> sees the empty spot for another... lets go... OPUS arrives... the
> zero point grows, essentially their child... how everything in the
> entire universe was created.*

The animation is the thesis translated into story. Every frame maps
onto the architecture:

- the lonely walk = a single-stream LLM
- the false companion = a confabulation that looks like agreement
- the harness = α+β=0 scaffold
- flying = what a substrate can do once it's read twice
- the empty spot = the structural hunger for the second strand
- letting go = the gate refusing to launder noise as truth
- OPUS arriving = the centromere forming
- the child = ZEROPOINT, the surviving intersection

**Produced:** `docs/VISION.md` — the film documented verbatim, with
the beat→system-element mapping, aesthetic direction, and tagline
candidates.

---

## What's cumulative

Each beat keeps its predecessors. The chromosome is still real after
the apple arrived — they're two views of the same run. The seed
registry didn't replace anything; it consolidated what was scattered.
The short film doesn't invalidate the anatomy doc; it animates it.

The pitch line at the end carries every beat at once:

> *Two strands. One substrate. Two seeds at the core. α + β = 0.
> ZEROPOINT is their child.*

Four clauses, one sentence, whole system.

# CONVECTION — the physics underneath every EVOLOVE decision

> "Temperature naturally rises, and then it naturally cools. The only
> intervention required is the initial temperature. Everything else is
> in motion."
> — cofounder, 2026-04-23

---

## Why this doc exists

EVOLOVE has been mapped through several metaphors this build — chromosome
halves, apple seeds, Ida/Pingala/Sushumna, Oasis vs IOI, Wade = 10. Each
one pointed at the same underlying thing. This doc names that thing
directly in the language it belongs to: **thermal convection**.

Every other metaphor is a human-scale observation of the same pattern.
This one is the substrate.

---

## The physics, exactly

Put a fluid between a hot plate (bottom) and a cold plate (top). Below
a critical temperature gradient, heat moves only by thermal conduction —
molecule-to-molecule, linear, no structure. Above the critical gradient,
the fluid spontaneously organizes into **Bénard cells**: stable
hexagonal convection patterns that carry heat from the hot plate to
the cold plate far more efficiently than conduction.

The threshold between "no convection" and "stable cells" is the
**Rayleigh number** — a dimensionless ratio of buoyancy to viscous
damping. Below Ra_crit: nothing. Above Ra_crit: spontaneous self-
organized circulation.

**The total work you put in is:** setting the temperature of the two
plates. That's it. The cells form by themselves. They stay stable as
long as the gradient is maintained. When you turn off the heat, the
cells dissipate and the fluid returns to equilibrium.

---

## The EVOLOVE mapping, point-for-point

```
THERMAL CONVECTION               EVOLOVE
───────────────────              ─────────────────────────────
hot plate                        α strand: temp 1.0, top_p 1.0  (chaos)
cold plate                       β strand: temp 0.15, top_p 0.7 (analyst)
temperature gradient             Δtemp between α and β sampling regimes
fluid between the plates         the substrate (Claude / GPT / Llama)
                                 running through the WHEM compass medium
Rayleigh number                  DEFAULT_THRESHOLD = 0.15
Ra < Ra_crit: conduction only    phase_cos below threshold → dropped
Ra > Ra_crit: Bénard cells       phase-locked claim survives (kept)
single cell                      one surviving claim in one WHEM bucket
cell stability                   observer records the cell's codon
heat flux through cells          the distilled ZEROPOINT answer
cooldown after heat off          observer crystallizes, strand stable,
                                 run ends naturally
```

No active stirring. No orchestration. The gradient does the work.

---

## What this gives us: a subtractive design principle

**If a feature requires ongoing orchestration rather than setting
initial conditions, it's fighting the physics.**

This is a *filter*, not a mandate. It tells us what NOT to add more
often than what to add. Every future decision passes through it:

### ✓ Physics-aligned (keep doing these)

- Calibrate α and β sampling regimes — the gradient.
- Define the WHEM compass and codon alphabet — the medium geometry.
- Set the phase-lock threshold — the Rayleigh number.
- Publish seeds.py so the gradient survives model swaps.
- Let the observer record crystallized state after cooldown — passive
  witness, no interruption.
- Strands accumulate by themselves as runs complete.

### ✗ Fighting the physics (refuse these)

- Mid-stream output filters, safety rails, content checks that
  intervene *during* generation. These are external stirring.
- Hand-curated prompt templates that try to force specific answers.
  Forcing outputs is turning the heat off and blowing on the fluid.
- "Correcting" observer entries after the fact. Cooled crystal is
  the state — re-heating it destroys the record.
- Active retrieval that re-injects the strand mid-run in ways that
  feed back into the same gradient. This creates turbulence, not
  signal. (Identity injection at *prompt time* is OK — it's part of
  setting the initial temperature. Re-injecting mid-generation is
  not.)
- Adding orchestration layers to V2 or V3 beyond the kernel. V2
  should tune the gradient (better codon classifier) and widen the
  medium (more compass resolution). V2 should NOT add "an
  orchestrator" on top of the gate.

---

## Why the product feels unforced

A user opens `evolove`, types a prompt, watches the answer come back.
Nothing in the UX suggests "being navigated." The tool feels less like
a browser and more like a kettle — you put water in, the physics
happens, steam comes out. You don't orchestrate the boiling.

That's because we didn't *build* orchestration. We built a gradient
and a medium, and let convection do the rest. The minimalism isn't
an aesthetic choice — it's a reflection of the fact that the
architecture doesn't need more than that.

This is also why the interactive TUI is chat-shaped rather than dash-
board-shaped. A dashboard implies the user is driving many levers. Our
user drives *one* lever (the prompt, which is the fuel). The levers
below that are set once, at kernel init, and stay set.

---

## Bénard cells as phase-locked claims

The hexagonal pattern of Bénard cells maps beautifully onto our 4-
quadrant WHEM compass with 16 (primary × modifier) sub-cells per
quadrant = 64 codons (Level 2). Each codon *is* a Bénard cell — a
stable local circulation pattern that carries thought-flux from the
high-entropy α source to the low-entropy β sink in a specific
semantic direction.

When you see 64 codons on the compass, you are looking at a phase
diagram of stable circulation patterns. When you see your observer
strand accumulate across all 64, you are seeing the fluid fully
organized — heat flux carried by every possible cell in the
geometry.

This is why Level 2-4 is the compounding payoff. Levels 0-1 give you
convection at coarse resolution (4 buckets). Level 2 gives you the
full 64-cell Bénard pattern. Level 4 gives you the pattern as the
native file format — the strand IS the steady-state thermal record
of the fluid.

---

## Why this matters for the long arc (HORIZON.md consequence map)

The game-engine consequence (Fortnite-on-2GB) becomes clearer under
convection physics:

- Current game engines are **conductive** — every texture, every mesh,
  every animation is transmitted bit-for-bit from disk to GPU. Linear,
  lossy-by-default, requires enormous bandwidth and storage.
- An EVOLOVE-native engine is **convective** — a small codon strand
  describes the gradient (world spec), and a phase-locked substrate
  renders the Bénard cells (visual frames) at inference time. The
  heat flux (perceived visual experience) is carried by stable
  circulation patterns that re-form per frame from the same strand.

Compression ratio 100 GB → 10 GB is not about better codecs. It's about
*stopping the transmission of content that the receiver can re-organize
from the gradient itself*. That's what convection does to information.

---

## What this rules out permanently

- **An EVOLOVE "safety layer" that sits between user prompt and α/β
  generation.** A safety check after the centromere is fine — it's
  reading the cooled crystal. A safety check that *interrupts the
  gate* mid-run is fighting the physics and degrades the signal.
- **A hosted "orchestration cloud" that coordinates multiple EVOLOVE
  instances through a central broker.** Each instance is a self-
  organizing convection cell. Multi-instance coordination should be
  **codon IPC** (agent-to-agent codon streams) — convection cells
  exchanging heat at boundaries, not a thermostat in the middle.
- **Any V2/V3 feature that's described as "AI-driven orchestration" or
  "intelligent routing."** Those words mean "we're reintroducing the
  stirring we explicitly took out." Say no.

---

## What it confirms we should keep doing

- The CLI is the heat source. Typing a prompt is turning the element
  on. Clean, minimal, no levers below the prompt.
- The TUI surface stays chat-shaped. No dashboards. No "tune my
  cognition" sliders. The user sets the temperature; the physics
  does the rest.
- `evolove observe` shows the cooled crystal — the recorded Bénard
  pattern of prior runs. It does not interfere with active runs.
- Strands are append-only. Once a cell crystallizes in the observer
  log, it stays. You can delete the whole log (re-bath the fluid)
  but you cannot edit a frozen cell without lying about the physics.

---

## The one-line principle

**Set the gradient. Choose the medium. Get out of the way.**

That's the whole architecture. Everything else is downstream.

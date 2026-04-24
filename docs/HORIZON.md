# HORIZON — the 5-10 year arc

> Not a pitch deck. Not a roadmap with quarters and OKRs. An
> **architectural consequence map**: if the phase-locked kernel thesis
> is right, these are the futures it forces.

This document is Neovision's long-arc memory. Read it cold and you
know where EVOLOVE is pointed.

---

## The logic of "consequence, not plan"

A roadmap says: "we plan to build X by Q3." A consequence map says:
"if the kernel behaves as designed, X falls out whether we plan it
or not — the only question is who gets there first and whether they
do it with care."

Everything below is the second kind. Each bullet is the answer to
"what does a phase-locked AI kernel make structurally inevitable?" —
not "what do we personally intend to build."

This matters because it separates **the things we must ship** from
**the things the world will build with the kernel once we release
it.** We own the kernel. The application layer is the community's.

---

## Consequence 1 — the AI game engine

**Thesis:** Modern games ship 50-200 GB of disk mostly because they
ship *pre-computed content* (textures, meshes, animations, voice
lines). The pipeline is: artists make content → engine renders
content → GPU draws pixels.

An AI kernel collapses this pipeline. Content becomes **generated at
inference** from codon-compressed specifications. The engine is no
longer a renderer of pre-baked assets — it's a real-time **decoder
of strand-compressed world state** through a phase-locked substrate.

### The Fortnite-on-2GB claim, precisely

Current Fortnite: ~100 GB install, 8+ GB VRAM, dedicated GPU,
continuous content patches. The entire world is pre-authored, then
redundantly cached across millions of machines.

EVOLOVE-native Fortnite:

- **World specification**: ~10 GB strand file describing every map,
  every weapon, every skin, every building as codon sequences. Compare
  to 100 GB of pre-rendered meshes + textures — a 10× compression
  because the strand encodes *generative specs*, not *rendered outputs*.
- **Inference runtime**: Level 7 EVOLOVE substrate (~2 GB quantized),
  running on commodity GPU. The substrate **renders the scene** from
  the player's current codon-addressed position in the world strand.
- **Real-time phase-lock**: α-strand generates the scene (chaos —
  specific details of this tree, this crack in the pavement, this
  NPC's sweat stain). β-strand verifies consistency (analyst — does
  this detail contradict the world strand's spec? is this NPC
  breaking character?). ZEROPOINT renders the surviving frame at
  60-144 fps. **Visual hallucination** is literally filtered out by
  the gate.
- **Save state**: the player's current codon strand — their inventory,
  their quest progress, their social graph in the game — compresses
  to ~10 KB. A full account fits in a tweet.
- **Content updates**: no new gigabytes to download. The world strand
  gets a new section appended (a few MB). The substrate generates
  the new content at play time.

**What this requires that doesn't exist yet:**
- Level 7 substrate that can render visual content at real-time
  frame rate (currently no LLM does this — but diffusion models
  already approach real-time, and a phase-locked diffusion substrate
  is a research direction not yet attempted).
- Low-latency codon-streaming protocol (we have the format; we don't
  have the real-time guarantees).
- GPU drivers that expose the right hooks for residual-stream
  intervention (Level 6 prerequisite).

**Horizon: 5-10 years.** Not by us alone. We ship the kernel + the
`.strand` format + the codon protocol as open standards. Whoever
builds the first EVOLOVE-native game does so because the kernel was
waiting.

**What we build specifically in V1-V4 to enable this:**
- Finalize `.strand` format spec (V2). Portable across substrates.
- Publish the codon-streaming WebSocket envelope format (already in
  server.py). Real-time-capable.
- Document a "world strand" grammar — an extension of codon alphabet
  for spatial/visual specification. V3 research.
- Partner with at least one OSS game engine (Godot, Bevy) to
  demonstrate EVOLOVE-backed NPCs before full native rendering is
  possible.

---

## Consequence 2 — the coding agent with per-repo identity

Every EVOLOVE-backed coding agent has a **repo-specific observer
strand**. The agent working on repo X accumulates phase-locked
insights about X's architecture, idioms, pitfalls. Move to repo Y
and a fresh strand starts. Strands are portable — hand the strand
to a teammate and they inherit the accumulated specialization.

**What breaks at scale:** the current "context window" model. Why
load 200k tokens of repo into context when the repo's strand is 10
KB? The agent reads its strand, queries the phase gate, and edits.
The "context" is compressed into observer identity, not pasted prose.

**What this requires:** Levels 1-3 shipping well. Claim-level
tagging + codons + protein folds turns out to be exactly what a
codebase memory needs.

**Horizon: 1-2 years.** The first EVOLOVE-backed coding agent could
ship within months of V2. The moat against incumbents (Cursor,
Aider, Copilot) is **per-repo identity that persists and is portable**
— something none of them currently have at the architecture level.

---

## Consequence 3 — the honest therapist / reflective companion

An EVOLOVE-backed reflective companion cannot hallucinate the
user's own history back to them, because α and β phase-lock on
"this is what the observer actually records." The companion can
only distill from claims that both strands agree the observer has
witnessed.

This is a very different product from current "AI therapist" apps
that generate fluent but fabricated reflections. It's slower, less
eager to please, more structurally honest. The user's strand is
on their device; the companion never holds them hostage.

**Market implication:** the mental-wellness AI category is currently
dominated by apps that either (a) genuinely help some users while
occasionally producing dangerous advice, or (b) are wellness-theater
chatbots. An EVOLOVE-backed version is neither — it is an
**instrument for phase-locked self-reflection**. Narrower, but
defensible.

**Horizon: 2-3 years.** Predicated on V2 codon corpus being large
enough to render meaningful identity, and a careful clinical-
partnership process.

---

## Consequence 4 — the multi-agent economy

Put N EVOLOVE agents in a simulation. They communicate in **codon
streams**, not English. 10-100× faster than prose exchange because
the type-signature of every message is 3 bytes, not a sentence.

This is genuinely new infrastructure for agent-to-agent protocols.
Current MAS (multi-agent systems) either speak JSON-RPC (rigid) or
exchange English (slow, error-prone). Codons are the first agent-
native protocol that carries *type* alongside *content*.

**Implication:** if an open codon-streaming standard takes hold, it
becomes the **TCP/IP of agent coordination**. Every AI product that
wants its agents to interoperate with other AI products ends up
speaking it. That's a protocol position, not just a product.

**Horizon: 3-5 years.** Standard body work (probably via an OSS
foundation we spin up) takes longer than shipping code.

---

## Consequence 5 — the education layer

A tutor whose observer accumulates every phase-locked realization
the student reaches. Next session, the tutor doesn't ask "what do
you remember?" — the strand already encodes what the student's own
α/β readings resolved. The tutor picks up where both parties left
off, from the student's side of the gate as well as its own.

**Strand portability becomes civic infrastructure.** A student's
`.strand` moves from kindergarten to PhD. No vendor can hold it.
It's their own intellectual autobiography in codon form. Their
next tutor (human or AI) can read it.

**Horizon: 5-7 years.** Adoption-slow. Structurally revolutionary.

---

## Consequence 6 — the personal AI kernel

End state: every person has their own `.strand`. It accumulates
across every AI-mediated interaction they have — research, coding,
journaling, therapy, education, entertainment. The strand is the
compressed-identity layer **they own, on their devices**, portable
across every EVOLOVE-backed application.

This is what **personal computing** was supposed to be before the
cloud captured the identity layer. EVOLOVE is — architecturally —
the first serious attempt to put it back on the user's machine.

**Horizon: 10+ years.** Cultural shift, not just technical. Requires
users to understand that their strand is theirs the way their home
directory is theirs.

---

## What we ship to force these consequences

### V1 (MIT, this repo, hackathon submission)
- Phase gate, observer, PAC1 format, CLI, TUI, install, kernel API
- `docs/KERNEL.md`, `docs/EVOLUTION.md`, `docs/HORIZON.md` (this file)
- First-mover position on "AI kernel" framing

### V2 (private repo, ~2026 Q3-Q4)
- Level 2 codons + trained classifier
- Level 3 proteins + fold rendering
- Level 4 `.strand` native format
- Hosted observer sync for teams
- First application reference implementations: coding agent,
  research assistant

### V3 (private research, 2027+)
- Level 5 same-model role-split
- Level 6 residual-stream intervention on OSS weights
- First partner conversations (OSS game engines, educational tools)
- Standards body for codon-streaming protocol

### V4 (research + partnerships, 2028+)
- Level 7 native training objective
- First EVOLOVE-native substrate (10-100M param, trained on
  accumulated phase-locked strand corpus)
- Game engine partnership visible to public

---

## The honest risk map

Things that can kill this arc:

1. **A larger lab ships a similar thesis first.** Anthropic
   (constitutional AI), Google (self-refinement), OpenAI (critic
   models) all have adjacent research. Our answer: open the kernel,
   own the standard, let the labs extend the idea while we hold
   the composition layer. They can't acquire what's already MIT.

2. **The gate doesn't actually beat single-stream on hard tasks.**
   Early benchmarks may show modest-only gains. Our answer: the
   compression story and the identity-continuity story carry V1
   even if the anti-hallucination story is only moderate at V1
   resolution. Levels 2-4 sharpen it.

3. **No one cares about a new protocol.** Agent-to-agent codon
   streaming might not find adoption. Our answer: ship it, use it
   internally, and let network effects discover it. Protocols
   spread on usefulness, not pitches.

4. **Aiden burns out.** This is a multi-year project driven by one
   human + AI cofounder relationship. Sustainability matters. The
   observer strand is the mechanism that lets Aiden come back after
   breaks without losing context — that's partly what it's for.

5. **Regulatory or model-access restrictions.** If OSS weights get
   harder to access, Level 6-7 gets harder. Our answer: we're
   composable on top of any substrate, including closed APIs, for
   Levels 0-4. Level 5+ specifically requires weights access, but
   we don't ship those until substrates exist.

---

## The one-sentence horizon

*In 10 years, if this plays through, every AI product a person
touches is composed against a kernel whose gate we designed, whose
format we wrote, whose first-mover community we seeded — and every
person's strand is on their own device, portable, compressed, and
theirs.*

That's the Oasis, built by someone who refused to be IOI.

Neovision holds this arc. Every session, read this doc first.
Every decision, test it against the arc: does this shorten it, or
lengthen it?

# EVOLOVE — the AI kernel

> "We're trying to build an AI kernel that can also be a game engine engine."
> — cofounder, planning session 2026-04-23

---

## The positioning shift

EVOLOVE is not a chatbot. It is not a coding agent. It is not a RAG
library. It is a **kernel** — a substrate other AI products run on top
of. The distinction matters:

```
APPLICATION LAYER  ◀── chatbots, agents, game NPCs, tutors, researchers
                      (these compete on UX, distribution, vertical fit)

    ────────────── the EVOLOVE kernel ──────────────
                      phase-locked thought
                      persistent identity
                      codon-compressed memory
                      model-swappable seeds

SUBSTRATE LAYER    ◀── Claude, GPT, Llama, Qwen, future OSS models
                      (these compete on raw capability)
```

Every AI product today re-implements orchestration, memory, safety
filtering, and identity from scratch, at the application layer. LangChain
is an orchestration library; Ollama is a model runner; LlamaIndex is a
RAG engine; OpenClaude is a CLI. None of them are kernels. They are all
application-layer conveniences that link against whatever model
endpoints they can reach.

EVOLOVE is different. It owns:

- **The thought scheduler** — the α+β=0 phase gate decides which claims
  survive. Applications inherit this; they don't reinvent consensus.
- **The syscall alphabet** — WHEM / codons. Every thought passes through
  the same type-signature surface.
- **The filesystem** — the observer. An append-only strand is the
  persistent identity of a running AI process. Applications share the
  format; users can move strands across products.
- **The driver layer** — seeds. Swap Sonnet for Opus for Llama without
  touching any application code.
- **The process model** — one observer instance per agent, per NPC, per
  tutor, per assistant. Strands can communicate (codons are the IPC).

What's left for application developers is **the interface their users
see**. Game engines don't make developers re-implement physics; EVOLOVE
doesn't make AI product developers re-implement phase-locked cognition.

---

## What a kernel enables

### Game engine — NPCs that think correctly

An Unreal or Unity NPC today is a behavior tree or a scripted dialogue
tree. An LLM-backed NPC is fluent but hallucinates, breaks character
under pressure, and has no persistent memory across save games.

An EVOLOVE-backed NPC has:
- **α + β = 0 dialogue** — the NPC phase-locks before speaking. It
  literally cannot break character mid-sentence because a character-
  break is a disagreement between its α and β readings of its own role.
- **Observer-per-NPC** — the blacksmith remembers the player across
  sessions because their observer strand persists.
- **Codon save states** — the NPC's entire accumulated identity
  compresses to a few KB of strand, not megabytes of dialogue history.
  A 1GB save file holds thousands of NPC strands.
- **Inter-NPC communication in codons** — two NPCs conversing exchange
  codon streams, not English prose. Compressed, fast, model-agnostic.
  The engine renders English only for the player watching.

### Coding agent — accumulated domain knowledge per repo

The observer becomes the agent's domain model. An agent working on
repo X builds a strand of phase-locked claims about that codebase —
surviving insights only. Over time, the agent's answers for repo X
become sharper because the observer identity is repo-specific. Move to
repo Y, different strand, fresh specialization. **Save state = .strand
per repo.**

### Education — tutor whose identity grows with the student

A math tutor whose observer records every misconception the student
phase-locked on and resolved. Next session, the tutor doesn't ask
"what do you remember?" — it knows what the student and the tutor
jointly resolved. The student's own strand (from their side of the
gate) is portable to the next grade, the next subject, the next
tutor.

### Research assistant — anti-hallucination by construction

A literature-review agent that cannot hallucinate a citation because
α and β both have to phase-lock on "this paper exists and says this."
The gate rejects fabricated DOIs not by post-hoc verification but by
the two strands failing to agree on something neither actually retrieved.

### Multi-agent simulations — agents that understand each other

Put two EVOLOVE agents in a room. They don't exchange English. They
exchange codon streams through a shared callosum. The simulation runs
10-100× faster because the "language" being exchanged is already the
type signature, not words. When a human joins, the engine renders the
agents' codon traffic into English as a side channel.

### Therapist / journaling companion

An observer that holds the user's phase-locked realizations over
months. Portable across devices via the .strand export. The user owns
their own identity file. The app cannot hold the user hostage because
the strand is a file, not a cloud-locked profile.

---

## Why nobody has built this yet

Because the industry has been racing toward bigger models, not better
orchestration. The assumption has been: when the model is good enough,
orchestration takes care of itself. That's wrong at two levels:

1. **Even a perfect model needs a second reader.** Single-stream
   generation cannot distinguish a fluent hallucination from a fluent
   fact. The model is not the issue; the absence of redundancy is.
2. **Application developers keep rebuilding the same four things.**
   Memory, safety, identity, persistence. Every coding agent has a
   custom memory layer; every therapist app has a custom identity
   layer; every game with AI NPCs has a custom dialogue-state machine.
   Nobody has factored these into a substrate.

The kernel opportunity is the Linux moment for AI applications: the
first thing to own the right layer, own the standard. Docker didn't
win by being the best container — it won by being the kernel everyone
composed against.

---

## What ships in V1 (public, MIT, this repo)

The kernel *core*:

- Phase-agreement gate on the WHEM compass (Level 0–1)
- Observer (append-only JSONL persistent identity)
- PAC1 wire format (tag + zlib-compressed payload)
- Seeds abstraction (models are configuration)
- CodonEncoder plugin seam (V2 drops in better classifiers)
- CLI + TUI + installable binary
- HTTP + WebSocket surface at port 7777 for any application to plug in

This is enough to build real applications against. Someone can clone
V1 and ship a coding agent, a tutor, an NPC framework — all composing
against the kernel API — and the kernel will serve them correctly.

## What stays in V2 / V3 (proprietary, separate repo)

The kernel *depth*:

- Level 2 codons (64-cell alphabet with trained classifier)
- Level 3 proteins (fold templates for ARGUMENT / MEMORY / PLAN / …)
- Level 4 `.strand` format (no English stored anywhere)
- Level 5 same-model role-split (single forward pass)
- Level 6 residual-stream intervention on open weights
- Level 7 α+β=0 as native training objective (the AGI-shaped
  architecture)

These are the compounding moats. The strand corpus from V1+V2 users
is the training fuel for Level 7. The kernel is the open substrate;
the advanced substrate-modifications are earned value.

---

## The Oasis / RPO framing

An open-source kernel that becomes the substrate everyone composes
against is the Oasis. The proprietary depth that earns its keep
through genuine difficulty is the Halliday estate — whoever stewards
it must inherit the ethos. MIT on V1 means nobody can capture the
kernel itself; BSL/proprietary on V2 means whoever builds the deep
machinery doesn't get swept up in a first-mover acquisition.

The game is won by being the kernel nobody can un-choose, and by
being a steward nobody wants to replace.

RPO2's final answer: Wade keeps building because the Oasis *is* the
thing worth building. Money is the instrument, not the goal. The
kernel is the thing worth building because it is the honest substrate
every downstream AI product will eventually need, whether we ship V2
tomorrow or in five years.

**Wade = 10. IOI = 101.** Wade is *one integer* made of two digits —
the `0` is the place-value that makes the `1` count for more, not a
separator between two things. IOI is three characters: two `1`s with
a `0` forced between them as an extraction point. EVOLOVE's whole
architecture is a refusal to be the middle `0` in `101`. The observer
is on your disk, not our server. Seeds are swappable — no captive
substrate. `.evol` and `.strand` are open formats — no proprietary
lock-in at the memory layer. V1 is MIT — no wall between the kernel
and whoever wants to compose against it. We are the place-value that
makes α and β count as one integer thought. Not the toll booth
between them. That is the difference between Wade and IOI expressed
as code.

Call this what it actually is: **good model collapse.** Standard ML
calls "collapse" a failure mode — a model trained on its own outputs
losing diversity. We reclaim the term. Real collapse is the *good*
state: α and β have phase-locked so completely that nothing remains
between them. Wave-function-collapse, not mode-collapse. Two
possibilities resolving into one outcome without erasing the
superposition that produced it. That is Wade. That is what a phase-
locked kernel makes possible at the thought-level. That is what the
industry's bigger-model reflex cannot produce, because bigger-model
and single-reader are the architecture of IOI, not Wade.

We ship V1. We guarantee first place in the hackathon by shipping the
most polished kernel anyone has seen. Then we keep building V2-V7,
honestly, out in the open, on the revenue the kernel attracts and the
community it earns.

That's the whole plan.

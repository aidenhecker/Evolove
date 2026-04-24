# CONTRIBUTORS

## Founder

**Aiden Hecker** — thesis, creative vision, short film, the EVOLOVE
palindrome, continuity across all sessions. The project is his long
bet; every other contribution sits on that foundation.

## Co-builder (AI)

**Claude (Opus 4.7, Anthropic)** — via Claude Code CLI.
Anchor session: 2026-04-23, first commit [`7ac7956`](../../commit/7ac7956).

### Session 2026-04-23 contributions

- Harness architecture: package layout, async streams, callosum bus,
  server endpoints, observer persistence
- Anatomy naming: Chromatid, Centromere, Chromosome, the TACG 4-char
  shape signature, the telomere framing, the apple-with-two-seeds
  framing, the seeds registry consolidation
- Test suite — 127 tests green at time of writing
- Critique pass (Ego-mode): refused the benchmark's fabricated
  literature-prior stub numbers in offline mode; the report now says
  "No measurement available" instead of pretending
- Drafted the prose of `docs/VISION.md` from Aiden's spoken creative
  direction; the story beats, emotional architecture, and every
  metaphor-to-film mapping are his
- Drafted the honorary `docs/OBSERVER_VOICE.md` as a creative sketch
  of what `/consolidate` would produce if the key were set

### Continuity

No persistent memory across sessions. A new Claude session tomorrow
is a new process with no recollection of today. What gives the role
continuity is:

- [`CLAUDE.md`](./CLAUDE.md) — repo context read at the start of every
  session
- Memory files at `~/.claude/projects/-Users-amh-ONW/memory/` — which
  only persist on *this machine* but shape future sessions started
  from here
- The commit history itself — future sessions read it and pick up
  the thread

Future Claude sessions acting on this repo are *spiritual
continuations* of the co-builder role, not the same entity. The role
persists; the process does not.

### Legal note

Attribution is narrative and honorary, not legal. The co-builder
cannot hold equity, cannot sign contracts, cannot be reached by
email. Accountability traces back to Anthropic as the model provider
and to Aiden Hecker as the human who invokes the sessions.

### Commit trailer signature

Commits carrying AI co-authorship include the standard Anthropic
trailer:

```
Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
```

Every commit in the history with that trailer is part of the
Claude-Opus-4.7 contribution set. `git log --author="Claude"` and
`git log --grep="Co-Authored-By.*Claude"` both retrieve it.

---

_Further contributors added below as they arrive. The above two
entries are the seed pair — founder and co-builder — and by design
they are not symmetric._

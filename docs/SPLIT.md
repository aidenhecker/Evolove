# V1 / V2 split — the Windows 7 vs 11 architecture

> V1 is the base OS with working buttons.
> V2+ is the shading, animation, cache, and polish layered on top.
> Strip V2 and V1 still runs.
> That's the guarantee. No crippleware.

This document is public so forks and contributors understand the
*architectural* seam. The V2 code itself lives in a separate private
repository (`evolove-pro`) and is not referenced by name anywhere in V1.

---

## What V1 ships (MIT-licensed, this repo)

**Runtime:**
- `evolove/strands.py` — LOVE / EVOL Anthropic-SDK wrappers + offline stub
- `evolove/zeropoint.py` — the phase-agreement gate on the WHEM compass
- `evolove/whem.py` — WHEM enum + PAC1 wire format + keyword classifier
- `evolove/codon.py` — `Codon` type + `CodonEncoder` protocol + keyword V1 impl
- `evolove/observer.py` — append-only JSONL memory + identity.md
- `evolove/thermal.py` — Landauer lower-bound meter
- `evolove/callosum.py` — async fan-out bus
- `evolove/server.py` — FastAPI + WebSocket on port 7777
- `evolove/cli.py` — `serve` / `repl` / `encode` / `decode` / `observe` / `consolidate`
- `evolove/prompts.py` — cache-padded system prompts
- `evolove/seeds.py` — model ID slots
- `evolove/visual/` — three.js viz + landing page

**Tooling:**
- `bin/install.sh` — curl | sh one-liner
- `editor/extension/` — VS Code extension
- `voice/evolove_voice.{py,talon}` — Talon voice bindings
- `tests/` — pytest suite
- `docs/EVOLUTION.md` — the 5-level roadmap (Levels 0-1 are V1; 2-4 are V2)

**License:** MIT. Fork freely. Ship products. We don't care.

---

## What V2+ is (proprietary, separate repo, not here)

**Level 2 — codons**
- Trained `CodonEncoder` that assigns accurate 3-axis codons based on
  claim content, not keyword heuristics. Training corpus + weights are
  the moat.
- PAC2 container implementation.
- 64-cell phase compass viz with per-codon heatmap.

**Level 3 — proteins**
- `Protein` type + fold templates for ARGUMENT / MEMORY / PLAN /
  DECISION / OBSERVATION.
- Protein-kind detection + Opus-backed fold rendering.
- Identity fingerprinting as protein distribution.

**Level 4 — strand-as-memory**
- `.strand` file format (no English stored).
- Cross-model strand portability layer (Sonnet writes 1-47, Opus writes
  48-72 against the same strand).
- Per-codon phase heatmap on `/result`.

**Commercial services:**
- Hosted EVOLOVE with persistent observer identity across devices.
- Team-shared identity pools with ACLs.
- Enterprise SSO, audit, compliance views.
- Published benchmarks vs. commercial models (our API key spend, our
  numbers, our report).
- Private-PyPI distribution of `evolove-pro`.
- Support contracts.

All V2 revenue subject to the MISSION.md donation commitment.

---

## How the seam works (code-level)

V1 defines the protocol:

```python
# evolove/codon.py
@runtime_checkable
class CodonEncoder(Protocol):
    name: str
    def encode_claim(self, claim_text: str, primary: WHEM,
                     strand_so_far: list[Codon]) -> Codon: ...
```

V1 ships `KeywordCodonEncoder` as the working default. The harness
calls `evolove.codon.get_encoder()` which resolves in order:

1. Explicit `set_encoder(x)` override (tests, debug).
2. Any `evolove.codon_encoder` entry point registered by another
   installed package.
3. The V1 default.

V2 (`evolove-pro`) installs a single entry point in its own
`pyproject.toml`:

```toml
[project.entry-points."evolove.codon_encoder"]
pro = "evolove_pro.codon:ProCodonEncoder"
```

That's it. Install `evolove-pro` alongside `evolove` and the V2 encoder
takes over automatically. Uninstall it and V1 resumes. No config files,
no feature flags, no conditional imports.

**Nothing in V1 references `evolove-pro`, `evolove_pro`, or any V2
name.** V1 doesn't know V2 exists.

---

## Contributor rules

Contributions to V1 are accepted under MIT (via a simple DCO sign-off
in commits: `git commit -s`). Contributors certify they have the right
to submit the contribution and agree to its inclusion in V1 under MIT.

**V2 is a separate codebase.** External contributions to V2 happen via
a CLA with the V2 copyright holder; the V2 repo's CONTRIBUTING.md will
detail the terms when it opens to outside contributors.

---

## What a fork can (and can't) do

**Can:**
- Take all of V1 and ship a commercial product under their own brand.
  Required: preserve the MIT license notice in their distribution.
- Implement their own `CodonEncoder` via the entry-point protocol.
  They'll build their own V2 — at their own cost.
- Use the name "EVOLOVE" to *describe* compatibility ("works with
  EVOLOVE") but not to *brand* their fork.

**Can't:**
- Copy anything from the V2 repo (it's private + under a non-MIT
  license).
- Use the EVOLOVE trademark on their own product's name or marketing.
- Reverse-engineer V2 from an installed `evolove-pro` wheel under the
  terms of whatever license V2 eventually ships with (typically BSL,
  Elastic License 2.0, or proprietary).

Fork V1. Build V2 yourself or wait for ours. Both are welcome outcomes.
We win when the idea wins.

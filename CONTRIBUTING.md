# Contributing to EVOLOVE

We accept contributions to V1 (this repo) under the terms below.

## DCO sign-off

Every commit must be signed off with `git commit -s`. That adds a
`Signed-off-by:` line certifying you have the right to submit the
contribution under the project's Apache-2.0 software license. This is
the Developer Certificate of Origin — https://developercertificate.org/
— the same mechanism the Linux kernel uses. No CLA, no paperwork, just
a sign-off. Creative files listed in `LICENSE-CREATIVE.md` stay reserved.

## What V1 accepts

- Bug fixes in `evolove/*.py`, `tests/*`, `bin/*`, `editor/*`, `voice/*`
- Performance improvements to existing modules
- New `CodonEncoder` implementations (contributed under Apache-2.0)
- Documentation improvements (README, DEMO, EVOLUTION, SPLIT, MISSION)
- Additional language / locale support in the classifier
- New WHEM quadrant labels in other languages

## What belongs in V2 (not this repo)

- Codon-level wire format (PAC2+)
- Protein fold templates and detection
- `.strand` file format
- Trained codon classifiers
- Hosted / cloud persistence
- Enterprise integrations

If you contribute something that sits on the V2 side of the seam, we
may graciously decline the PR or ask you to rebase it into an
independent `CodonEncoder` extension. Not a judgement on the work —
it's an architecture decision, documented in `docs/SPLIT.md`.

## PR checklist

- [ ] `git commit -s` sign-off on every commit
- [ ] `pytest` all green (`pip install -e ".[dev]"` first)
- [ ] Changes to `evolove/zeropoint.py::DEFAULT_THRESHOLD` are
      mirrored in `evolove/visual/index.html::ZP_THRESHOLD`
- [ ] Public API changes update `CLAUDE.md` Port 7777 Contract section
- [ ] New envelope types on the WS stream are added to
      `evolove/server.py` docstring

## Code style

- Python: stdlib-first, strict typing, short modules. Avoid adding
  dependencies without discussion — every new dep is a maintenance
  cost.
- JavaScript: vanilla in the single-file viz. No build step, no bundler.
- Shell: POSIX `sh`, not bash extensions. `sh -n` must pass.

## Ethos

- Simplicity over cleverness. The whole thesis is that structure beats
  parameters.
- Be honest in docs. Oversell rots faster than understatement.
- If a claim can be verified by running the code, prefer the code.

Thank you for contributing. V1 is small, and every well-reviewed PR
keeps it that way.

# Mission

> **Do more with less.** Frontier intelligence shouldn't require five-
> gigawatt data centers. The compression lives in *how we ask*, not in
> how big we build.

## The problem

A single GPT-scale training run emits on the order of 300 tonnes of CO₂.
Frontier-model inference at global scale runs into the gigawatts. The
industry's reflex is to scale up — more parameters, more FLOPs, more
concrete-and-silicon.

We think most of that is waste.

A single-stream LLM has no redundancy check. It generates fluent
answers, fluent confabulation, fluent hedging, all at the same
temperature, and the user has to tell the difference by hand. Every
regenerate-until-it-looks-right is a round of wasted compute.

## The thesis

**Phase-locked redundancy is cheaper than scale.** Running a substrate
in two anti-parallel readings (LOVE = chaos, EVOL = analyst) and keeping
only the claims where both agree costs ~2× the tokens of a single run,
but produces far less noise per surviving thought. A *conversation*
compressed through the α + β = 0 gate packs more truth per kilowatt-
hour than a bigger model producing raw prose.

Longer term: the WHEM compass + codon ladder (see `docs/EVOLUTION.md`)
stores *meaning*, not language. A 50-page conversation can live in a
few KB of codon strand instead of a few MB of token cache. That's a
structural win, not an incremental one.

## The commitment

EVOLOVE V1 is **MIT-licensed and free, forever.** No feature gating.

Any commercial V2 offering (hosted, enterprise, `evolove-pro` extension)
will commit a published percentage of gross revenue — **target: 10%
minimum, verifiable quarterly** — to one or both of:

1. **Organizations working on ML-workload efficiency research** —
   specifically, groups publishing on:
   - Model compression (distillation, quantization, sparse mixtures)
   - Inference efficiency (speculative decoding, KV-cache reuse, prompt caching)
   - Training-time energy reduction
2. **Climate organizations focused on data-center and cloud carbon
   accounting** — with preference for those publishing open datasets.

Candidate recipients under consideration (non-binding until V2 ships):
Clean Air Task Force, Green Software Foundation, Climate Change AI,
Carbon Plan, Lawrence Berkeley National Lab's Sustainable Computing
Initiative.

The donation amount and recipient(s) will be published in the V2
repository's `DONATIONS.md` and reported quarterly. If you buy V2,
you are paying for more efficient AI *and* for the people working to
make AI more efficient at large.

## What counts as "winning" here

If EVOLOVE V1 demonstrates that a phase-locked harness produces
measurably less hallucination and drift per token than a single-stream
baseline — and that a 2-codon compressed strand carries the same
semantic payload as a multi-KB prose log — then the scale argument
starts to weaken. Not "models should be smaller," but "we've been
throwing away the structural layer of meaning and paying for the loss
in silicon."

That's the fight. Do more with less.

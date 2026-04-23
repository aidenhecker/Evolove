"""
Zeropoint — the α + β = 0 gate, as a sum-of-angles identity.

The thesis, restated precisely:

    WHEM is a unit-circle alphabet, not a keyword bag. Each semantic tag
    is an angle on a compass:

                     H (π/2)
                        ↑
                        |
        E (π) ← — — — origin — — — → W (0)
                        |
                        ↓
                     M (3π/2)

    Inside a WHEM bucket, every chunk of a strand's output contributes a
    vector of magnitude |content_words| pointing at that bucket's angle.
    Summed across all four buckets, each strand becomes a single 2D
    vector — its **direction of thought** in semantic space.

    The α + β = 0 gate is not Jaccard. It is:

        agreement = cos(arg(α_vec) − arg(β_vec))

    The sum-of-angles identity says that when the two strands phase-lock,
    α + β collapses toward the origin (constructive cancellation of
    sampling noise) and the resultant vector α + β points at the
    substrate's actual claim — the "surviving thought" that distillation
    then renders in words.

    Two strands that emphasise the same semantic quadrants = phase +1.
    Two strands that emphasise orthogonal quadrants     = phase  0.
    Two strands that emphasise opposite quadrants       = phase −1.

Lexical Jaccard per bucket remains as a secondary signal (does their
vocabulary also overlap, not just their topic mix?). A bucket is KEPT
for distillation when either signal clears threshold — phase tells us
"same direction", Jaccard tells us "same words", and either is enough
to say the claim has withstood both readers.

        1. ALIGN.  Collect α buffer and β buffer into WHEM-bucketed sets.
        2. PHASE.  Compute α_vec, β_vec, sum_vec, phase_cosine.
        3. SCORE.  Per-bucket Jaccard, mixed with per-bucket phase weight.
        4. DISTILL. Opus synthesises an answer from the kept buckets,
                    informed by the observer's accumulated identity.
"""
from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from typing import AsyncIterator

try:
    from anthropic import AsyncAnthropic
except ImportError:
    AsyncAnthropic = None  # type: ignore

from .prompts import ZEROPOINT_SYSTEM
from .seeds import DISTILL_MODEL
from .strands import StrandEvent
from .whem import WHEM


WORD_RE = re.compile(r"[A-Za-z][A-Za-z\-']{2,}")

# Single source of truth for the α+β=0 gating threshold.
# CLI, server, and viz all reference this. Applied to the public
# `agreement` value which lives in [0, 1] regardless of whether the
# underlying signal is lexical Jaccard or phase cosine (mapped).
DEFAULT_THRESHOLD = 0.15

# -- WHEM compass ---------------------------------------------------------
# Each semantic tag gets a fixed angle on the unit circle. The ordering is
# load-bearing: W and E are anti-parallel (reason vs meaning — the two
# faces of "why"); H and M are anti-parallel (sequence vs recurrence — the
# two faces of "when"). A strand that fills only W and H points NE; a
# strand that fills only E and M points SW; their sum collapses to zero.
WHEM_ANGLES: dict[WHEM, float] = {
    WHEM.W: 0.0,               # analytical / what  → east (real axis)
    WHEM.H: math.pi / 2,       # sequential / how   → north (imaginary)
    WHEM.E: math.pi,           # holistic   / why   → west (negated reason)
    WHEM.M: 3 * math.pi / 2,   # pattern    / when  → south (recurrence)
}


def _strand_vector(buckets: dict[WHEM, list[str]]) -> tuple[float, float]:
    """Sum the WHEM phasors of a strand's buckets, weighted by content words.

    Each chunk contributes magnitude = |content words (post-stopwording)|
    at its bucket's compass angle. The resultant is the strand's
    **direction of thought** across the run — a single point on the plane
    that encodes which semantic quadrants it emphasised and how strongly.
    """
    x = y = 0.0
    for whem, chunks in buckets.items():
        theta = WHEM_ANGLES[whem]
        # Weight by content-word count across the bucket. Stopwords are
        # excluded so filler prose doesn't dominate the phasor.
        weight = sum(len(_words(c)) for c in chunks)
        if weight:
            x += weight * math.cos(theta)
            y += weight * math.sin(theta)
    return (x, y)


def _magnitude(v: tuple[float, float]) -> float:
    return math.hypot(v[0], v[1])


def _angle(v: tuple[float, float]) -> float:
    """Argument of v in radians, or 0.0 for a zero vector."""
    if v[0] == 0.0 and v[1] == 0.0:
        return 0.0
    return math.atan2(v[1], v[0])


def _cosine(v1: tuple[float, float], v2: tuple[float, float]) -> float:
    """cos(angle between v1 and v2), the phase-alignment scalar.

    +1.0  phase-locked (same quadrant emphasis, same direction)
     0.0  orthogonal    (no evidence either way — different topic mix)
    -1.0  anti-phase    (opposite quadrants — contradictory emphasis)

    Returns 0.0 if either vector is null so "no data" can't masquerade
    as agreement. This is the scalar that replaces word-overlap as the
    primary truth invariant.
    """
    m1, m2 = _magnitude(v1), _magnitude(v2)
    if m1 == 0.0 or m2 == 0.0:
        return 0.0
    return (v1[0] * v2[0] + v1[1] * v2[1]) / (m1 * m2)

# High-frequency English tokens that inflate Jaccard without carrying
# content. LOVE (chaos) and EVOL (analyst) both use them at saturation,
# so their overlap is ~1.0 for these alone and drowns out the substantive
# noun/verb agreement we actually care about. Hand-curated — short list
# is better than nltk both for latency and for keeping the gate auditable.
_STOPWORDS = frozenset("""
about above after again against all also among and any are because been
before being between both but can come could does doing done down during
each either else even every few for from further had has have having her
here hers him his how however into its itself just least less like made
make many may might more most much must nor not now off once only onto
other our ours out over own same she should some such than that the
their theirs them then there these they this those through thus too very
was way were what when where which while who whom why will with would
you your yours
""".split())


def _words(text: str) -> set[str]:
    return {
        w for w in (m.lower() for m in WORD_RE.findall(text))
        if w not in _STOPWORDS
    }


def _jaccard(a: set[str], b: set[str]) -> float:
    # Empty-both is NOT agreement — it's absence of evidence. A transient
    # API / stream failure that zeroes one or both buckets must not flash
    # a bright-green "agreement 1.0" on stage. Return 0.0 and let the
    # bucket be excluded from the agreement mean (see GateResult.agreement).
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


@dataclass
class GateResult:
    kept: dict[WHEM, str]                          # surviving text per bucket
    dropped: dict[WHEM, str]                       # text rejected by the gate
    scores: dict[WHEM, float]                      # Jaccard per bucket (lexical)
    alpha_buf: str
    beta_buf: str
    overall: float = 0.0                            # Jaccard over full buffers
    # Phase-agreement data — the primary signal now.
    alpha_vector: tuple[float, float] = (0.0, 0.0)
    beta_vector: tuple[float, float]  = (0.0, 0.0)
    sum_vector: tuple[float, float]   = (0.0, 0.0)
    phase_cosine: float = 0.0                       # cos(arg α − arg β), [-1, 1]
    phase_magnitude: float = 0.0                    # min(|α|, |β|) normalised

    @property
    def agreement(self) -> float:
        """Headline agreement in [0, 1].

        Primary signal is the phase cosine (mapped from [-1, 1] -> [0, 1])
        weighted by evidence magnitude — so "no data" can't score as
        high as "real alignment." Lexical Jaccard is mixed in at low
        weight as a supporting vocabulary-overlap term.
        """
        phase = (self.phase_cosine + 1.0) / 2.0   # [-1, 1] -> [0, 1]
        active = [s for s in self.scores.values() if s > 0]
        lex_bucket = sum(active) / len(active) if active else 0.0
        lex = 0.6 * self.overall + 0.4 * lex_bucket if (self.overall or lex_bucket) else 0.0
        # Magnitude-weighted blend: strong phase evidence dominates; when
        # there's little evidence, lexical overlap takes over.
        w = min(1.0, self.phase_magnitude)
        return w * phase + (1.0 - w) * lex

    @property
    def phase_angle_deg(self) -> float:
        """Angle of (α + β) in degrees — the direction of the surviving thought."""
        return math.degrees(_angle(self.sum_vector))


class Zeropoint:
    def __init__(self, threshold: float = DEFAULT_THRESHOLD, distill_model: str = DISTILL_MODEL):
        self.threshold = threshold
        self.distill_model = distill_model
        self.alpha_by_whem: dict[WHEM, list[str]] = {w: [] for w in WHEM}
        self.beta_by_whem: dict[WHEM, list[str]] = {w: [] for w in WHEM}
        self._client = (
            AsyncAnthropic() if AsyncAnthropic and os.getenv("ANTHROPIC_API_KEY") else None
        )

    def absorb(self, ev: StrandEvent) -> None:
        buckets = self.alpha_by_whem if ev.strand == "LOVE" else self.beta_by_whem
        buckets[ev.whem].append(ev.text)

    def evaluate(self) -> GateResult:
        # ---- 1. Phase pass — the sum-of-angles gate. ----
        alpha_vec = _strand_vector(self.alpha_by_whem)
        beta_vec = _strand_vector(self.beta_by_whem)
        sum_vec = (alpha_vec[0] + beta_vec[0], alpha_vec[1] + beta_vec[1])
        cos = _cosine(alpha_vec, beta_vec)
        a_mag = _magnitude(alpha_vec)
        b_mag = _magnitude(beta_vec)
        # Normalise evidence magnitude to [0, 1]: a run that produced only
        # a handful of content words has less gravity than one that produced
        # hundreds. Saturates at ~30 words per strand — past that the
        # agreement lives on the cosine, not the count.
        phase_mag = min(1.0, min(a_mag, b_mag) / 30.0) if (a_mag and b_mag) else 0.0

        # ---- 2. Lexical pass — Jaccard per bucket + overall. ----
        kept, dropped, scores = {}, {}, {}
        for w in WHEM:
            a_text = " ".join(self.alpha_by_whem[w])
            b_text = " ".join(self.beta_by_whem[w])
            score = _jaccard(_words(a_text), _words(b_text))
            scores[w] = score
            if score >= self.threshold:
                kept[w] = (a_text + " | " + b_text).strip()
            else:
                dropped[w] = (a_text + " | " + b_text).strip()
        alpha_buf = " ".join(t for lst in self.alpha_by_whem.values() for t in lst)
        beta_buf = " ".join(t for lst in self.beta_by_whem.values() for t in lst)
        overall = _jaccard(_words(alpha_buf), _words(beta_buf))

        # If overall agreement is strong but bucket-level kept is empty,
        # force the highest-scoring bucket into `kept` as a fallback so
        # distill has material. "Phase-strong" here means positive cosine
        # (same quadrant emphasis) above threshold — NOT rescaled-to-[0,1]
        # cosine, which would treat orthogonal (cos=0, completely different
        # topic mix) as a 0.5 signal and rescue it. Orthogonal is absence
        # of alignment, not presence.
        if not kept and (overall >= self.threshold or cos >= self.threshold):
            top_w = max(scores, key=scores.get) if scores else WHEM.W
            kept[top_w] = dropped.pop(
                top_w,
                (" ".join(self.alpha_by_whem[top_w]) + " | "
                 + " ".join(self.beta_by_whem[top_w])).strip(),
            )
            if not kept[top_w].strip(" |"):
                kept[top_w] = f"{alpha_buf} | {beta_buf}"

        return GateResult(
            kept=kept,
            dropped=dropped,
            scores=scores,
            alpha_buf=alpha_buf,
            beta_buf=beta_buf,
            overall=overall,
            alpha_vector=alpha_vec,
            beta_vector=beta_vec,
            sum_vector=sum_vec,
            phase_cosine=cos,
            phase_magnitude=phase_mag,
        )

    async def distill(
        self,
        prompt: str,
        result: GateResult,
        identity: str = "",
    ) -> AsyncIterator[str]:
        """Stream the final synthesized answer from the surviving buckets.

        `identity` is the observer's accumulated self-context — recent +
        high-agreement prior exchanges. Injected so ZEROPOINT speaks as a
        continuous entity across runs, not a fresh judge each time.
        """
        if self._client is None:
            yield f"[offline zeropoint] agreement={result.agreement:.2f} "
            yield "surviving themes: " + ", ".join(
                f"{w.value}" for w, text in result.kept.items() if text
            )
            if identity:
                yield "\n[observer has prior state, not used offline]"
            return

        context = "\n".join(
            f"[{w.value}] {text}" for w, text in result.kept.items() if text
        )
        # Static ZEROPOINT brief -> cacheable. Padded above 1024 tokens in
        # prompts.py so Anthropic's Sonnet/Opus cache floor is satisfied.
        system = [
            {
                "type": "text",
                "text": ZEROPOINT_SYSTEM,
                "cache_control": {"type": "ephemeral"},
            }
        ]
        user_parts = [f"Original prompt:\n{prompt}"]
        if identity:
            user_parts.append(f"Your accumulated observer state:\n{identity}")
        user_parts.append(f"Surviving fragments from this run:\n{context}")
        user = "\n\n".join(user_parts)
        # Opus 4.7 deprecated `temperature` — omit it; the distill is cold by
        # construction (it's summarising surviving fragments, not generating).
        async with self._client.messages.stream(
            model=self.distill_model,
            max_tokens=512,
            system=system,
            messages=[{"role": "user", "content": user}],
        ) as stream:
            async for chunk in stream.text_stream:
                if chunk:
                    yield chunk

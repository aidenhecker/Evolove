"""
Zeropoint — the a + b = 0 gate.

LOVE (alpha) emits chaos. EVOL (beta) emits cold analysis. A claim survives
only when both strands agree. Agreement here is deliberately not "token
identity" — they sample different distributions — but semantic overlap on
WHEM-tagged message buffers.

The gate runs in three passes:

    1. ALIGN.  Collect LOVE's buffer and EVOL's buffer into WHEM-bucketed sets.
    2. SCORE.  For each bucket (W, H, E, M), compute Jaccard(alpha_tokens, beta_tokens).
               Below threshold  -> disagreement (red on the viz, dropped).
               Above threshold  -> agreement  (green, kept).
    3. DISTILL. Emit a final synthesized answer from the Opus-tier model using
                only the kept buckets as context. That's the "surviving thought"
                the rest of the system treats as canonical.

The whole gate is ~80 lines because the thesis is structural, not algorithmic.
Every knob is tunable; sensible defaults ship.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import AsyncIterator

try:
    from anthropic import AsyncAnthropic
except ImportError:
    AsyncAnthropic = None  # type: ignore

from .prompts import ZEROPOINT_SYSTEM
from .strands import StrandEvent
from .whem import WHEM


WORD_RE = re.compile(r"[A-Za-z][A-Za-z\-']{2,}")

# Single source of truth for the a+b=0 gating threshold.
# CLI, server, and viz all reference this.
DEFAULT_THRESHOLD = 0.15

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
    kept: dict[WHEM, str]        # surviving text per WHEM bucket
    dropped: dict[WHEM, str]     # text rejected by the gate
    scores: dict[WHEM, float]    # Jaccard per bucket
    alpha_buf: str
    beta_buf: str
    overall: float = 0.0          # Jaccard over full buffers (bucket-free)

    @property
    def agreement(self) -> float:
        # Bucket-level signal is informative but brittle — LOVE tends to write
        # long unstructured prose and our classifier puts most of that in one
        # bucket, starving the others even when the CONTENT genuinely overlaps
        # with EVOL. Mix in the bucket-free overall Jaccard so the headline
        # number reflects actual semantic overlap.
        active = [s for s in self.scores.values() if s > 0]
        per_bucket = sum(active) / len(active) if active else 0.0
        # Weight overall Jaccard at 0.6, per-bucket mean at 0.4. If only one
        # signal is non-zero, it carries the full weight.
        if per_bucket == 0 and self.overall == 0:
            return 0.0
        if per_bucket == 0:
            return self.overall
        if self.overall == 0:
            return per_bucket
        return 0.6 * self.overall + 0.4 * per_bucket


class Zeropoint:
    def __init__(self, threshold: float = DEFAULT_THRESHOLD, distill_model: str = "claude-opus-4-7"):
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
        # the demo would see "no kept buckets" and refuse to distill. Force
        # the highest-scoring bucket into `kept` as a fallback so the distill
        # has material to work with.
        if not kept and overall >= self.threshold:
            top_w = max(scores, key=scores.get)
            kept[top_w] = dropped.pop(
                top_w,
                (" ".join(self.alpha_by_whem[top_w]) + " | "
                 + " ".join(self.beta_by_whem[top_w])).strip(),
            )
            if not kept[top_w].strip(" |"):
                # bucket itself is empty; use full buffers
                kept[top_w] = f"{alpha_buf} | {beta_buf}"
        return GateResult(
            kept=kept,
            dropped=dropped,
            scores=scores,
            alpha_buf=alpha_buf,
            beta_buf=beta_buf,
            overall=overall,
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

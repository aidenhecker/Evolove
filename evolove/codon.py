"""
Codon — the plugin seam between V1 (open) and V2+ (proprietary).

V1 ships a working `KeywordCodonEncoder` so the open release is useful on
its own. V2 ships a better classifier (`evolove-pro` package) that plugs
in via the `evolove.codon_encoder` entry point. Nothing in V1 references
V2 by name; V2 just has to be installed for it to take over.

    pip install evolove            # V1 only — keyword classifier
    pip install evolove evolove-pro # V2 — trained classifier wins automatically

Architecturally this is Windows 7 vs 11: V1 is the base OS with working
buttons. V2 is the shading + animation + polish layered on top. Strip
V2 and V1 still runs — that's the guarantee. No crippleware.

----

Design notes (public, read these if you're writing V2):

1. A `Codon` is `(primary, modifier, novelty)` — three WHEM tags,
   4³ = 64 possible thought-types.
2. `CodonEncoder.encode_claim(claim, strand_so_far) -> Codon` is the
   single method V2 must implement better than V1. Everything else in
   the harness treats codons as opaque 3-char tokens.
3. V2's encoder may be async, GPU-bound, LLM-calling — whatever. The
   interface is synchronous here; wrap your async implementation in
   `asyncio.run` at the V2 side if needed. Batching is your problem.
4. The keyword classifier below is deliberately honest about its
   limitations — if it looks coarse, that's because it is. The
   simplicity is the moat: V2 is valuable precisely because the
   keyword version isn't good enough at real scale.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol, runtime_checkable

from .whem import WHEM


# ---------------------------------------------------------------------------
# Codon — the atomic unit of compressed thought.
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Codon:
    """A 3-letter codon: primary WHEM + modifier + novelty axis.

    Wire encoding is 3 ASCII bytes. See docs/EVOLUTION.md Level 2 for
    the full 64-cell alphabet + reserved markers (WWW=START, MMM=STOP,
    EEE=COMPRESSION, HHH=IDENTITY).
    """
    primary: WHEM
    modifier: WHEM
    novelty: WHEM

    def __str__(self) -> str:
        return f"{self.primary.value}{self.modifier.value}{self.novelty.value}"

    @classmethod
    def from_str(cls, s: str) -> "Codon":
        if len(s) != 3:
            raise ValueError(f"codon must be 3 chars, got {len(s)}: {s!r}")
        return cls(WHEM(s[0]), WHEM(s[1]), WHEM(s[2]))

    @property
    def is_marker(self) -> bool:
        """Reserved structural codons — see EVOLUTION.md Level 2."""
        return str(self) in {"WWW", "MMM", "EEE", "HHH"}


# ---------------------------------------------------------------------------
# The plugin point.
# ---------------------------------------------------------------------------

@runtime_checkable
class CodonEncoder(Protocol):
    """The single method V2 must implement better than V1.

    Given a claim (text + primary WHEM tag) and the strand so far,
    return a 3-axis codon. V2's implementation can use any model,
    any classifier, any training data — the harness only cares about
    the 3 ASCII bytes that come out.
    """

    name: str  # short identifier; V1 = "keyword", V2 = "evolove-pro" etc.

    def encode_claim(self, claim_text: str, primary: WHEM,
                     strand_so_far: list[Codon]) -> Codon:
        ...


# ---------------------------------------------------------------------------
# V1 — the working keyword implementation. Ships in the open release.
# ---------------------------------------------------------------------------

# Modifier detection: cross-axis keyword groups. Each hits a WHEM other
# than the primary one — i.e. the modifier names HOW the primary claim
# is being made. If nothing hits, modifier defaults to primary (self-
# reinforcing claim).
_MODIFIER_W = frozenset({"because", "therefore", "hence", "thus", "proves",
                          "implies", "follows", "entails"})
_MODIFIER_H = frozenset({"next", "then", "first", "step", "after", "before",
                          "finally", "once", "while"})
_MODIFIER_E = frozenset({"order", "so", "purpose", "goal", "aim", "meant",
                          "intended", "wants", "for"})
_MODIFIER_M = frozenset({"again", "as", "like", "remember", "recall", "prior",
                          "before", "previous", "repeat"})


class KeywordCodonEncoder:
    """V1 codon classifier — deterministic, keyword-based.

    Good enough for the open release. V2 replaces this with a trained
    classifier; the harness doesn't notice the swap.
    """

    name = "keyword"

    def encode_claim(self, claim_text: str, primary: WHEM,
                     strand_so_far: list[Codon]) -> Codon:
        lower = claim_text.lower()

        # --- modifier: cross-axis keyword group ---
        def hits(bag: frozenset[str]) -> int:
            return sum(1 for w in lower.split() if w.strip(".,:;!?\"'()[]") in bag)

        scores = {
            WHEM.W: hits(_MODIFIER_W),
            WHEM.H: hits(_MODIFIER_H),
            WHEM.E: hits(_MODIFIER_E),
            WHEM.M: hits(_MODIFIER_M),
        }
        modifier = max(scores, key=scores.get) if max(scores.values()) > 0 else primary

        # --- novelty: content-word overlap with last N codons' rendered text ---
        # V1 only has codons (no text) so it checks primary-shape recurrence:
        #   - if last 3 codons share this primary → M-novelty (pattern)
        #   - else if primary appears anywhere in last 8 → H-novelty (extension)
        #   - else if primary == WHEM.E → E-novelty (restating thesis)
        #   - else W-novelty (new claim)
        tail = strand_so_far[-8:] if strand_so_far else []
        recent_3 = [c.primary for c in strand_so_far[-3:]] if len(strand_so_far) >= 3 else []
        if recent_3 and all(p == primary for p in recent_3):
            novelty = WHEM.M
        elif any(c.primary == primary for c in tail):
            novelty = WHEM.H
        elif primary == WHEM.E:
            novelty = WHEM.E
        else:
            novelty = WHEM.W

        return Codon(primary, modifier, novelty)


# ---------------------------------------------------------------------------
# Registry — entry-point discovery.
# ---------------------------------------------------------------------------

_DEFAULT: CodonEncoder = KeywordCodonEncoder()
_ACTIVE: CodonEncoder | None = None


def get_encoder() -> CodonEncoder:
    """Return the active CodonEncoder.

    Resolution order (first hit wins):
    1. Anything set via `set_encoder(...)` in this process.
    2. An `evolove.codon_encoder` entry point — V2 packages register here.
    3. The built-in `KeywordCodonEncoder`.
    """
    global _ACTIVE
    if _ACTIVE is not None:
        return _ACTIVE

    # Entry-point discovery — Python 3.10+ stdlib, no new deps.
    try:
        from importlib.metadata import entry_points
        eps = entry_points(group="evolove.codon_encoder")
        for ep in eps:
            try:
                factory = ep.load()
                enc = factory() if callable(factory) else factory
                if isinstance(enc, CodonEncoder):
                    _ACTIVE = enc
                    return _ACTIVE
            except Exception:
                continue
    except Exception:
        pass

    _ACTIVE = _DEFAULT
    return _ACTIVE


def set_encoder(enc: CodonEncoder | None) -> None:
    """Pin a specific encoder (tests / explicit override).
    Pass None to re-run entry-point discovery on next call."""
    global _ACTIVE
    _ACTIVE = enc


__all__ = [
    "Codon",
    "CodonEncoder",
    "KeywordCodonEncoder",
    "get_encoder",
    "set_encoder",
]

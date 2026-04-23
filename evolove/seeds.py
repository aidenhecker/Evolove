"""
The two seeds at the core.

An apple has two seed chambers. EVOLOVE has two model seeds. Everything
else — the cache-padded system prompts, the WHEM buckets, the observer
log, the viz, the port-7777 FastAPI surface — is flesh around these two
identities:

    SONNET   — the fast reader. Runs both chromatids.
               LOVE (α, forward, 5'→3', temp 1.0)
               EVOL (β, reverse, 3'→5', temp 0.15)
               Same weights, opposite sampling regimes.

    OPUS     — the deep synthesizer. Runs the centromere.
               Reads only the WHEM buckets that survived the Jaccard gate
               and rewrites them into one crisp answer.

Input enters at the prompt. Flesh wraps. Two seeds process. Output emerges.

Change a model here and every wiring site follows. Before this module
existed, the two ids were hardcoded in strands.py and zeropoint.py and
CLAUDE.md warned "update both sites." That warning is now a grep:

    grep -r 'from .seeds import' evolove/
"""
from __future__ import annotations

from typing import Final


# ---------------------------------------------------------------------------
# The seeds, named exactly as they appear on the pitch-slide apple diagram.
# ---------------------------------------------------------------------------

# NOTE: claude-sonnet-4-6 has a known cache-miss bug where
# cache_creation_input_tokens stays 0 even with a valid ephemeral block.
# claude-sonnet-4-5-20250929 caches correctly — ~10× cheaper on the hot
# path. Ride with 4-5 until 4-6 cache behavior is fixed upstream.
SONNET: Final[str] = "claude-sonnet-4-5-20250929"
OPUS: Final[str] = "claude-opus-4-7"


# ---------------------------------------------------------------------------
# Role-tagged aliases for wiring sites. Using these at call-sites instead of
# SONNET / OPUS directly makes the INTENT visible — "this call wants a
# chromatid reader" vs "this call wants the centromere synthesizer" —
# without coupling the role to the specific model id.
# ---------------------------------------------------------------------------

STRAND_MODEL: Final[str] = SONNET   # both LOVE and EVOL chromatids
DISTILL_MODEL: Final[str] = OPUS    # ZEROPOINT centromere


__all__ = ["SONNET", "OPUS", "STRAND_MODEL", "DISTILL_MODEL"]

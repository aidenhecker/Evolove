"""Zeropoint gate — Jaccard scoring, phase-agreement, kept/dropped bucketing."""
from __future__ import annotations

import asyncio
import math

import pytest

from evolove.strands import StrandEvent
from evolove.whem import WHEM
from evolove.zeropoint import (
    DEFAULT_THRESHOLD,
    GateResult,
    WHEM_ANGLES,
    Zeropoint,
    _jaccard,
    _strand_vector,
    _words,
)


class TestJaccard:
    def test_both_empty_is_zero(self):
        # Empty-both is absence of evidence, NOT agreement. A transient
        # stream failure must not flash "agreement 1.0" on stage.
        assert _jaccard(set(), set()) == 0.0

    def test_one_empty_is_zero(self):
        assert _jaccard({"x"}, set()) == 0.0
        assert _jaccard(set(), {"x"}) == 0.0

    def test_identical(self):
        assert _jaccard({"a", "b"}, {"a", "b"}) == 1.0

    def test_disjoint(self):
        assert _jaccard({"a"}, {"b"}) == 0.0

    def test_partial(self):
        # intersection {a,b}=2, union {a,b,c,d}=4 → 0.5
        assert _jaccard({"a", "b", "c"}, {"a", "b", "d"}) == pytest.approx(0.5)


class TestWords:
    def test_lowercases(self):
        assert _words("Foo BAR") == {"foo", "bar"}

    def test_filters_short(self):
        # regex demands [A-Za-z][A-Za-z\-']{2,} → min 3 chars
        assert _words("a bb ccc dddd") == {"ccc", "dddd"}

    def test_ignores_punctuation(self):
        assert _words("hello, world!") == {"hello", "world"}


class TestZeropointGate:
    def _ev(self, strand: str, whem: WHEM, text: str) -> StrandEvent:
        return StrandEvent(strand=strand, text=text, codon="***", whem=whem, index=0)

    def test_empty_gate_zero_agreement(self):
        """No input to either strand → agreement 0 (absence of evidence)."""
        zp = Zeropoint()
        r = zp.evaluate()
        # All 4 WHEM buckets present in scores; all 0.0 (empty-both rule)
        assert set(r.scores.keys()) == set(WHEM)
        assert all(s == 0.0 for s in r.scores.values())
        assert r.agreement == 0.0

    def test_full_agreement_keeps_all(self):
        zp = Zeropoint(threshold=0.2)
        for w in WHEM:
            zp.absorb(self._ev("LOVE", w, f"token-{w.value} shared"))
            zp.absorb(self._ev("EVOL", w, f"token-{w.value} shared"))
        r = zp.evaluate()
        assert all(s == 1.0 for s in r.scores.values())
        assert len(r.kept) == 4
        assert len(r.dropped) == 0

    def test_disjoint_words_same_bucket_kept_by_phase(self):
        # New thesis: disjoint vocabulary in the same WHEM bucket is still
        # agreement — both strands are pointing at the same quadrant, which
        # is the sum-of-angles signal we actually care about. The Jaccard
        # score stays 0, but the phase rescues the bucket into `kept` so
        # distillation has material.
        zp = Zeropoint(threshold=0.2)
        zp.absorb(self._ev("LOVE", WHEM.W, "apple banana cherry"))
        zp.absorb(self._ev("EVOL", WHEM.W, "xylophone yak zebra"))
        r = zp.evaluate()
        assert r.scores[WHEM.W] == 0.0          # no lexical overlap
        assert r.phase_cosine == pytest.approx(1.0, abs=1e-9)  # same quadrant
        assert WHEM.W in r.kept                 # phase rescues the bucket

    def test_disjoint_buckets_and_words_drops_all(self):
        # Genuine disagreement: different bucket (orthogonal quadrant) AND
        # no word overlap → phase cosine 0, Jaccard 0, nothing kept.
        zp = Zeropoint(threshold=0.2)
        zp.absorb(self._ev("LOVE", WHEM.W, "apple banana cherry"))
        zp.absorb(self._ev("EVOL", WHEM.H, "xylophone yak zebra"))
        r = zp.evaluate()
        assert r.phase_cosine == pytest.approx(0.0, abs=1e-9)
        assert r.kept == {}

    def test_threshold_boundary(self):
        # 2 shared out of 4 union = 0.5 agreement
        zp = Zeropoint(threshold=0.5)
        zp.absorb(self._ev("LOVE", WHEM.W, "aaa bbb ccc"))
        zp.absorb(self._ev("EVOL", WHEM.W, "aaa bbb ddd"))
        r = zp.evaluate()
        # 2/4 = 0.5, threshold is 0.5 → score >= threshold → kept
        assert r.scores[WHEM.W] == 0.5
        assert WHEM.W in r.kept

    def test_default_threshold_is_exported(self):
        # Mirrored in evolove/visual/index.html as ZP_THRESHOLD — tune both.
        assert DEFAULT_THRESHOLD == 0.15
        # Zeropoint uses this by default
        zp = Zeropoint()
        assert zp.threshold == DEFAULT_THRESHOLD

    def test_strand_routing(self):
        """LOVE events go to alpha bucket, anything-else goes to beta."""
        zp = Zeropoint()
        zp.absorb(self._ev("LOVE", WHEM.W, "alpha-word"))
        zp.absorb(self._ev("EVOL", WHEM.W, "beta-word"))
        zp.absorb(self._ev("ZEROPOINT", WHEM.W, "zp-word"))  # routed to beta per else branch
        assert "alpha-word" in " ".join(zp.alpha_by_whem[WHEM.W])
        assert "beta-word" in " ".join(zp.beta_by_whem[WHEM.W])
        # non-LOVE strings lane to beta
        assert "zp-word" in " ".join(zp.beta_by_whem[WHEM.W])


class TestPhaseGate:
    """The α+β=0 gate as a sum-of-angles identity on the WHEM compass.

    WHEM_ANGLES maps: W=0°, H=90°, E=180°, M=270°. Each strand becomes a 2D
    vector (sum of word-weighted phasors across buckets). Their cosine
    similarity is the phase-alignment scalar that replaces Jaccard as the
    primary agreement signal.
    """
    def _ev(self, strand: str, whem: WHEM, text: str) -> StrandEvent:
        return StrandEvent(strand=strand, text=text, codon="***", whem=whem, index=0)

    def test_compass_angles(self):
        assert WHEM_ANGLES[WHEM.W] == 0.0
        assert WHEM_ANGLES[WHEM.H] == pytest.approx(math.pi / 2)
        assert WHEM_ANGLES[WHEM.E] == pytest.approx(math.pi)
        assert WHEM_ANGLES[WHEM.M] == pytest.approx(3 * math.pi / 2)

    def test_strand_vector_single_bucket_east(self):
        buckets = {WHEM.W: ["reason analysis"], WHEM.H: [], WHEM.E: [], WHEM.M: []}
        x, y = _strand_vector(buckets)
        assert x > 0 and y == pytest.approx(0, abs=1e-9)  # due east

    def test_phase_locked_when_same_buckets(self):
        zp = Zeropoint()
        for _ in range(5):
            zp.absorb(self._ev("LOVE", WHEM.W, "reason analysis"))
            zp.absorb(self._ev("EVOL", WHEM.W, "therefore because"))
        r = zp.evaluate()
        assert r.phase_cosine == pytest.approx(1.0, abs=1e-9)

    def test_orthogonal_when_different_buckets(self):
        zp = Zeropoint()
        for _ in range(5):
            zp.absorb(self._ev("LOVE", WHEM.W, "reason analysis"))
            zp.absorb(self._ev("EVOL", WHEM.H, "first step next"))
        r = zp.evaluate()
        assert r.phase_cosine == pytest.approx(0.0, abs=1e-9)

    def test_anti_phase_when_opposite_buckets(self):
        zp = Zeropoint()
        for _ in range(5):
            zp.absorb(self._ev("LOVE", WHEM.W, "reason analysis"))
            zp.absorb(self._ev("EVOL", WHEM.E, "meaning whole"))
        r = zp.evaluate()
        assert r.phase_cosine == pytest.approx(-1.0, abs=1e-9)
        # Anti-phase pulls the public `agreement` to 0.
        assert r.agreement == pytest.approx(0.0, abs=1e-6)

    def test_empty_gate_yields_zero_cosine(self):
        """Empty strands must not score as agreement — avoids the 'flash green
        on a stream failure' stage hazard."""
        r = Zeropoint().evaluate()
        assert r.phase_cosine == 0.0
        assert r.phase_magnitude == 0.0
        assert r.agreement == 0.0

    def test_sum_vector_points_at_resultant(self):
        """Two strands both on NE quadrant (W+H) → sum points at 45°."""
        zp = Zeropoint()
        for chunk in ["alpha west-words one two three"]:
            zp.absorb(self._ev("LOVE", WHEM.W, chunk))
        for chunk in ["alpha north-words four five six"]:
            zp.absorb(self._ev("LOVE", WHEM.H, chunk))
        for chunk in ["beta west-words seven eight nine"]:
            zp.absorb(self._ev("EVOL", WHEM.W, chunk))
        for chunk in ["beta north-words ten eleven twelve"]:
            zp.absorb(self._ev("EVOL", WHEM.H, chunk))
        r = zp.evaluate()
        assert r.phase_angle_deg == pytest.approx(45.0, abs=1e-6)
        assert r.phase_cosine == pytest.approx(1.0, abs=1e-9)


class TestOfflineDistill:
    def test_offline_distill_yields_text(self):
        """With no API key, distill should yield a deterministic offline summary."""
        zp = Zeropoint()
        # Ensure offline
        zp._client = None
        r = GateResult(
            kept={WHEM.W: "thing"},
            dropped={},
            scores={WHEM.W: 1.0},
            alpha_buf="",
            beta_buf="",
        )

        async def collect():
            chunks = []
            async for c in zp.distill("prompt", r):
                chunks.append(c)
            return "".join(chunks)

        out = asyncio.run(collect())
        assert "offline zeropoint" in out
        assert "W" in out

"""Chromosome — the anatomy of one a+b=0 exchange."""
from __future__ import annotations

import pytest

from evolove.chromosome import Centromere, Chromatid, Chromosome
from evolove.whem import WHEM
from evolove.zeropoint import GateResult


class TestChromatid:
    def test_holds_raw_buffer_and_count(self):
        c = Chromatid(strand="LOVE", buf="alpha words", token_count=2)
        assert c.strand == "LOVE"
        assert c.buf == "alpha words"
        assert c.token_count == 2

    def test_frozen(self):
        c = Chromatid("LOVE", "x", 1)
        with pytest.raises((AttributeError, Exception)):
            c.strand = "EVOL"  # type: ignore[misc]


class TestCentromere:
    def test_agreement_averages_nonzero_scores(self):
        cm = Centromere(
            scores={WHEM.W: 0.5, WHEM.H: 0.0, WHEM.E: 0.3, WHEM.M: 0.0},
            kept={WHEM.W: "w-text", WHEM.E: "e-text"},
            dropped={WHEM.H: "", WHEM.M: ""},
            threshold=0.18,
        )
        # active = [0.5, 0.3] → mean 0.4
        assert cm.agreement == pytest.approx(0.4)

    def test_agreement_all_zero_is_zero(self):
        cm = Centromere(
            scores={w: 0.0 for w in WHEM},
            kept={},
            dropped={w: "" for w in WHEM},
            threshold=0.18,
        )
        assert cm.agreement == 0.0

    def test_shape_reads_TACG_in_whem_order(self):
        """Shape signature: kept bucket → base letter, dropped → '.'"""
        # W kept (T), H dropped (.), E kept (C), M dropped (.)
        cm = Centromere(
            scores={WHEM.W: 0.9, WHEM.H: 0.0, WHEM.E: 0.5, WHEM.M: 0.0},
            kept={WHEM.W: "w", WHEM.E: "e"},
            dropped={WHEM.H: "", WHEM.M: ""},
            threshold=0.18,
        )
        assert cm.shape == "T.C."

    def test_shape_all_kept_is_full_TACG(self):
        cm = Centromere(
            scores={w: 1.0 for w in WHEM},
            kept={w: str(w.value) for w in WHEM},
            dropped={},
            threshold=0.18,
        )
        assert cm.shape == "TACG"

    def test_shape_nothing_kept(self):
        cm = Centromere(
            scores={w: 0.0 for w in WHEM},
            kept={},
            dropped={w: "" for w in WHEM},
            threshold=0.18,
        )
        assert cm.shape == "...."


class TestChromosome:
    def _gate(self, scores: dict[WHEM, float], kept: dict[WHEM, str]) -> GateResult:
        dropped = {w: "" for w in WHEM if w not in kept}
        return GateResult(
            kept=kept,
            dropped=dropped,
            scores=scores,
            alpha_buf="alpha",
            beta_buf="beta",
        )

    def test_from_run_builds_complete_chromosome(self):
        gate = self._gate(
            scores={WHEM.W: 0.4, WHEM.H: 0.0, WHEM.E: 0.3, WHEM.M: 0.0},
            kept={WHEM.W: "w-kept", WHEM.E: "e-kept"},
        )
        chromo = Chromosome.from_run(
            prompt="why anti-parallel?",
            love_buf="love words here",
            evol_buf="evol words there",
            love_tokens=3,
            evol_tokens=3,
            gate=gate,
            threshold=0.18,
            distilled="because two readers",
            t_start=100.0,
            t_end=102.5,
            run_id=42,
            thermal_pj=0.015,
        )
        assert chromo.prompt == "why anti-parallel?"
        assert chromo.love.strand == "LOVE"
        assert chromo.evol.strand == "EVOL"
        assert chromo.long_arm == "because two readers"
        assert chromo.run_id == 42
        assert chromo.duration == pytest.approx(2.5)

    def test_agreement_passthrough(self):
        gate = self._gate(
            scores={WHEM.W: 0.6, WHEM.H: 0.0, WHEM.E: 0.4, WHEM.M: 0.0},
            kept={WHEM.W: "x", WHEM.E: "y"},
        )
        chromo = Chromosome.from_run(
            prompt="q", love_buf="", evol_buf="", love_tokens=0, evol_tokens=0,
            gate=gate, threshold=0.18, distilled="",
            t_start=0, t_end=1, run_id=1, thermal_pj=0,
        )
        assert chromo.agreement == pytest.approx(0.5)

    def test_shape_passthrough(self):
        gate = self._gate(
            scores={WHEM.W: 0.9, WHEM.H: 0.5, WHEM.E: 0.0, WHEM.M: 0.0},
            kept={WHEM.W: "w", WHEM.H: "h"},
        )
        chromo = Chromosome.from_run(
            prompt="q", love_buf="", evol_buf="", love_tokens=0, evol_tokens=0,
            gate=gate, threshold=0.18, distilled="",
            t_start=0, t_end=1, run_id=1, thermal_pj=0,
        )
        assert chromo.shape == "TA.."

    def test_to_summary_has_narrative_keys(self):
        gate = self._gate(
            scores={WHEM.W: 0.4, WHEM.H: 0.0, WHEM.E: 0.3, WHEM.M: 0.0},
            kept={WHEM.W: "w-kept", WHEM.E: "e-kept"},
        )
        chromo = Chromosome.from_run(
            prompt="p", love_buf="l", evol_buf="e", love_tokens=1, evol_tokens=1,
            gate=gate, threshold=0.18, distilled="d",
            t_start=0, t_end=1, run_id=3, thermal_pj=0.001,
        )
        s = chromo.to_summary()
        # Narrative-complete: shape, agreement, kept WHEMs, dropped WHEMs, long_arm
        for key in ("run_id", "prompt", "shape", "agreement", "threshold",
                    "love_tokens", "evol_tokens", "kept", "dropped_whem",
                    "long_arm", "duration_s", "thermal_pj"):
            assert key in s, f"missing narrative key: {key}"
        assert s["shape"] == "T.C."
        assert s["kept"] == {"W": "w-kept", "E": "e-kept"}
        assert set(s["dropped_whem"]) == {"H", "M"}

    def test_frozen_cannot_mutate(self):
        gate = self._gate(scores={w: 0.0 for w in WHEM}, kept={})
        chromo = Chromosome.from_run(
            prompt="p", love_buf="", evol_buf="", love_tokens=0, evol_tokens=0,
            gate=gate, threshold=0.18, distilled="",
            t_start=0, t_end=1, run_id=1, thermal_pj=0,
        )
        with pytest.raises((AttributeError, Exception)):
            chromo.run_id = 999  # type: ignore[misc]

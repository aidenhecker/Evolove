"""Seeds — the two model ids at the core of the apple."""
from __future__ import annotations

from evolove import seeds
from evolove.seeds import DISTILL_MODEL, OPUS, SONNET, STRAND_MODEL


class TestSeedInvariants:
    def test_sonnet_is_a_sonnet(self):
        assert "sonnet" in SONNET.lower()

    def test_opus_is_an_opus(self):
        assert "opus" in OPUS.lower()

    def test_two_distinct_seeds(self):
        """An apple has two seed chambers — not one."""
        assert SONNET != OPUS

    def test_strand_alias_points_at_sonnet(self):
        assert STRAND_MODEL == SONNET

    def test_distill_alias_points_at_opus(self):
        assert DISTILL_MODEL == OPUS


class TestDownstreamWiring:
    def test_strands_use_the_seed(self):
        """Both chromatids read from the strand seed."""
        from evolove.strands import EVOL, LOVE
        assert LOVE.model == STRAND_MODEL
        assert EVOL.model == STRAND_MODEL

    def test_zeropoint_defaults_to_the_seed(self):
        """Centromere distill defaults to the distill seed."""
        from evolove.zeropoint import Zeropoint
        zp = Zeropoint()
        assert zp.distill_model == DISTILL_MODEL

    def test_exports_match_all(self):
        """__all__ covers every public name so star-imports stay meaningful."""
        for name in ("SONNET", "OPUS", "STRAND_MODEL", "DISTILL_MODEL"):
            assert name in seeds.__all__

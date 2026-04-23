"""Codon plugin seam — V1 default + entry-point override mechanics."""
from __future__ import annotations

from evolove.codon import (
    Codon,
    CodonEncoder,
    KeywordCodonEncoder,
    get_encoder,
    set_encoder,
)
from evolove.whem import WHEM


class TestCodonBasics:
    def test_roundtrip(self):
        c = Codon(WHEM.W, WHEM.H, WHEM.E)
        assert str(c) == "WHE"
        assert Codon.from_str("WHE") == c

    def test_invalid_length(self):
        import pytest
        with pytest.raises(ValueError):
            Codon.from_str("WH")

    def test_reserved_markers(self):
        assert Codon.from_str("WWW").is_marker  # START
        assert Codon.from_str("MMM").is_marker  # STOP
        assert Codon.from_str("EEE").is_marker  # COMPRESSION
        assert Codon.from_str("HHH").is_marker  # IDENTITY
        assert not Codon.from_str("WHE").is_marker


class TestKeywordEncoder:
    def setup_method(self):
        self.enc = KeywordCodonEncoder()

    def test_analytical_claim_picks_W_modifier(self):
        c = self.enc.encode_claim(
            "this is true because of Rayleigh scattering",
            primary=WHEM.W,
            strand_so_far=[],
        )
        assert c.primary == WHEM.W
        assert c.modifier == WHEM.W  # "because" -> W-modifier

    def test_procedural_claim_picks_H_modifier(self):
        c = self.enc.encode_claim(
            "first boot the server then fire a prompt",
            primary=WHEM.H,
            strand_so_far=[],
        )
        assert c.primary == WHEM.H
        assert c.modifier == WHEM.H  # "first", "then" both hit H

    def test_novelty_W_when_new(self):
        c = self.enc.encode_claim("fresh analytical point", WHEM.W, [])
        assert c.novelty == WHEM.W

    def test_novelty_H_when_primary_recurs(self):
        prior = [Codon(WHEM.W, WHEM.W, WHEM.W)]
        c = self.enc.encode_claim("another analytical point", WHEM.W, prior)
        assert c.novelty == WHEM.H

    def test_novelty_M_when_three_in_a_row(self):
        prior = [
            Codon(WHEM.W, WHEM.W, WHEM.W),
            Codon(WHEM.W, WHEM.H, WHEM.H),
            Codon(WHEM.W, WHEM.E, WHEM.H),
        ]
        c = self.enc.encode_claim("fourth analytical", WHEM.W, prior)
        assert c.novelty == WHEM.M


class TestEncoderRegistry:
    def teardown_method(self):
        # Reset so entry-point discovery runs fresh on next get_encoder call
        set_encoder(None)

    def test_default_is_keyword(self):
        set_encoder(None)  # force re-discovery
        enc = get_encoder()
        assert enc.name == "keyword"
        assert isinstance(enc, CodonEncoder)  # Protocol check

    def test_explicit_override(self):
        class DummyEncoder:
            name = "dummy"
            def encode_claim(self, claim_text, primary, strand_so_far):
                return Codon(primary, primary, primary)

        set_encoder(DummyEncoder())
        enc = get_encoder()
        assert enc.name == "dummy"
        c = enc.encode_claim("anything", WHEM.E, [])
        assert str(c) == "EEE"

    def test_protocol_conformance(self):
        # KeywordCodonEncoder must satisfy the runtime_checkable Protocol
        assert isinstance(KeywordCodonEncoder(), CodonEncoder)

"""WHEM enum, classifier, and PACT codec round-trip."""
from __future__ import annotations

import pytest

from omnitron.whem import WHEM, Message, classify


class TestWHEM:
    def test_four_members(self):
        assert {w.value for w in WHEM} == {"W", "H", "E", "M"}

    def test_base_mapping(self):
        assert WHEM.W.base == "T"
        assert WHEM.H.base == "A"
        assert WHEM.E.base == "C"
        assert WHEM.M.base == "G"


class TestClassifier:
    @pytest.mark.parametrize("text,expected", [
        ("because of X", WHEM.W),
        ("therefore Y", WHEM.W),
        ("the analysis shows", WHEM.W),
        ("first A then B", WHEM.H),
        ("next step is", WHEM.H),
        ("after that", WHEM.H),
        ("the whole picture", WHEM.E),
        ("overall meaning", WHEM.E),
        ("why does it work", WHEM.E),
        ("random noise with no keywords", WHEM.M),
    ])
    def test_classify(self, text, expected):
        assert classify(text) == expected


class TestCodec:
    @pytest.mark.parametrize("tag,payload", [
        (WHEM.W, "analytical claim here"),
        (WHEM.H, "step by step"),
        (WHEM.E, "holistic meaning"),
        (WHEM.M, "pattern match"),
        (WHEM.W, ""),
        (WHEM.M, "unicode: ✨🧬α+β=0"),
        (WHEM.E, "x" * 10_000),
    ])
    def test_round_trip(self, tag, payload):
        m = Message(tag, payload)
        encoded = m.encode()
        decoded = Message.decode(encoded)
        assert decoded.tag == tag
        assert decoded.payload == payload

    def test_codon_length(self):
        for tag in WHEM:
            m = Message(tag, "x")
            assert len(m.to_codon()) == 3
            assert m.to_codon() == tag.base * 3

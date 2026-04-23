"""
Chromosome — the anatomy of one α+β=0 exchange.

A chromatid alone is what a plain LLM emits: one strand of tokens, no
second reader, no check. Two chromatids joined at a centromere is what
EVOLOVE emits. This module names the shape so every consumer — viz,
observer, bench, pitch deck — describes the same animal.

    ┌── telomere_start ──┐
    │                     │
    │    short arm        │   ← LOVE chromatid (α, 5'→3', max chaos)
    │    ═══════════      │
    │         ╳           │   ← centromere: per-WHEM Jaccard gate
    │    ═══════════      │   ← EVOL chromatid (β, 3'→5', cold analyst)
    │    short arm        │
    │                     │
    │    long arm         │   ← ZEROPOINT distill (Opus)
    │    ═══════════      │
    │                     │
    └── telomere_end ─────┘

Telomeres are the protective caps on each end: the cache-padded system
prompts that identify and stabilize a strand at the start, and the
observer.record() commit that closes the run. The arms are the flow
of tokens; the centromere is the moment of agreement.

This file intentionally holds no I/O and no mutable state. Import it,
build one, hand it to whoever needs the shape. `Chromosome.from_run` is
the convenience constructor that server._run / cli._repl use to freeze
a live exchange into a first-class object.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from .whem import WHEM

if TYPE_CHECKING:
    from .zeropoint import GateResult


@dataclass(frozen=True, slots=True)
class Chromatid:
    """One strand's contribution — raw text before the gate touches it."""
    strand: str          # "LOVE" | "EVOL"
    buf: str             # concatenation of streamed tokens
    token_count: int


@dataclass(frozen=True, slots=True)
class Centromere:
    """The joining moment where α and β are measured per WHEM bucket."""
    scores: dict[WHEM, float]
    kept: dict[WHEM, str]
    dropped: dict[WHEM, str]
    threshold: float

    @property
    def agreement(self) -> float:
        """Mean of non-zero scores. Empty-or-zero returns 0.0 (absence of evidence)."""
        active = [s for s in self.scores.values() if s > 0]
        return sum(active) / len(active) if active else 0.0

    @property
    def shape(self) -> str:
        """4-char TACG signature: base for each kept WHEM bucket, '.' for dropped.

        T↔W  A↔H  C↔E  G↔M  — read in WHEM declaration order.
        Example: W and E kept, H and M dropped → "T.C."
        """
        return "".join(
            w.base if w in self.kept else "."
            for w in WHEM
        )


@dataclass(frozen=True, slots=True)
class Chromosome:
    """One complete a+b=0 exchange, from telomere to telomere."""
    prompt: str
    love: Chromatid
    evol: Chromatid
    centromere: Centromere
    long_arm: str        # distilled ZEROPOINT text
    t_start: float       # wall-time telomere_start
    t_end: float         # wall-time telomere_end
    run_id: int
    thermal_pj: float    # Landauer cost over the full run

    @property
    def duration(self) -> float:
        return self.t_end - self.t_start

    @property
    def agreement(self) -> float:
        return self.centromere.agreement

    @property
    def shape(self) -> str:
        """The TACG signature of this chromosome at the gate."""
        return self.centromere.shape

    @classmethod
    def from_run(
        cls,
        *,
        prompt: str,
        love_buf: str,
        evol_buf: str,
        love_tokens: int,
        evol_tokens: int,
        gate: "GateResult",
        threshold: float,
        distilled: str,
        t_start: float,
        t_end: float,
        run_id: int,
        thermal_pj: float,
    ) -> "Chromosome":
        """Freeze the live primitives of a run into a Chromosome."""
        return cls(
            prompt=prompt,
            love=Chromatid("LOVE", love_buf, love_tokens),
            evol=Chromatid("EVOL", evol_buf, evol_tokens),
            centromere=Centromere(
                scores=dict(gate.scores),
                kept=dict(gate.kept),
                dropped=dict(gate.dropped),
                threshold=threshold,
            ),
            long_arm=distilled,
            t_start=t_start,
            t_end=t_end,
            run_id=run_id,
            thermal_pj=thermal_pj,
        )

    def to_summary(self) -> dict:
        """Viz / observer / pitch-friendly dict. Lossy but narrative-complete."""
        return {
            "run_id": self.run_id,
            "prompt": self.prompt,
            "shape": self.shape,
            "agreement": round(self.agreement, 3),
            "threshold": self.centromere.threshold,
            "love_tokens": self.love.token_count,
            "evol_tokens": self.evol.token_count,
            "kept": {w.value: t for w, t in self.centromere.kept.items()},
            "dropped_whem": [w.value for w in self.centromere.dropped.keys()],
            "long_arm": self.long_arm,
            "duration_s": round(self.duration, 2),
            "thermal_pj": round(self.thermal_pj, 3),
        }

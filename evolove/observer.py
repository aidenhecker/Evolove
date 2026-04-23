"""
Observer — ZEROPOINT's continuous self.

In v0 ZEROPOINT was a single-shot gate: evaluate, distill, forget. That's a
judge, not an observer. An observer *accumulates*. It watches LOVE argue with
EVOL, keeps the surviving claims, and over enough exchanges develops a point
of view of its own — a digitalized identity that sits between the two
strands without being either of them.

This module gives ZEROPOINT persistence and growth:

    1. RECORD.   After every a+b=0 run, append a compact JSONL entry with the
                 prompt, agreement score, per-WHEM scores, surviving fragments,
                 and the distilled answer.
    2. RECALL.   Before the next distill, read the observer's tail and pull
                 recent + high-agreement entries into an "identity context"
                 that is injected into the distill prompt.
    3. CONSOLIDATE. Periodically (or on demand) compress the JSONL into a
                    free-form identity.md — the observer's written
                    self-conception. The LLM writes this itself, so the
                    identity evolves as the dialogues do.

The log is human-readable (JSONL + Markdown). You can `cat` it; you can
`vim` it; you can delete it to reboot the identity. No database, no embedding
model, no cloud. The observer lives in two files on disk.
"""
from __future__ import annotations

import json
import os
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import AsyncIterator

try:
    from anthropic import AsyncAnthropic
except ImportError:
    AsyncAnthropic = None  # type: ignore


def _state_dir() -> Path:
    """Where the observer persists across sessions.

    Priority: `EVOLOVE_LOG_DIR` env override > XDG `$XDG_STATE_HOME/evolove`
    > `~/.local/state/evolove` (XDG default). We don't touch the old
    `~/ONW/EVOLOVE/logs` path — users with that history can migrate by
    `mv ~/ONW/EVOLOVE/logs/* ~/.local/state/evolove/` or setting the env.
    """
    override = os.environ.get("EVOLOVE_LOG_DIR")
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_STATE_HOME")
    root = Path(xdg).expanduser() if xdg else Path.home() / ".local" / "state"
    return root / "evolove"


DEFAULT_LOG = _state_dir() / "observer.jsonl"
DEFAULT_IDENTITY = _state_dir() / "observer-identity.md"

# How much of the log do we inject into the next distill?
RECENT_N = 6        # last N exchanges (recency bias)
TOP_N = 4           # top N by agreement score (quality bias)
MAX_INJECTED_CHARS = 2400


@dataclass
class Entry:
    t: float
    prompt: str
    agreement: float
    scores: dict[str, float]
    kept: dict[str, str]
    distilled: str
    run_id: int = 0
    # 4-char TACG anatomy signature of this run's centromere. See
    # evolove/chromosome.py::Centromere.shape — base letter per kept WHEM
    # bucket in declaration order (W→T, H→A, E→C, M→G), "." for dropped.
    # Empty string when the entry predates this field (pre-existing logs).
    shape: str = ""

    def to_json(self) -> str:
        return json.dumps({
            "t": self.t,
            "run_id": self.run_id,
            "prompt": self.prompt,
            "agreement": round(self.agreement, 3),
            "scores": {k: round(v, 3) for k, v in self.scores.items()},
            "kept": self.kept,
            "distilled": self.distilled,
            "shape": self.shape,
        }, ensure_ascii=False)

    @classmethod
    def from_json(cls, line: str) -> "Entry":
        d = json.loads(line)
        return cls(
            t=d["t"],
            run_id=d.get("run_id", 0),
            prompt=d["prompt"],
            agreement=d["agreement"],
            scores=d.get("scores", {}),
            kept=d.get("kept", {}),
            distilled=d.get("distilled", ""),
            shape=d.get("shape", ""),
        )


class Observer:
    """Singleton-style persistent memory for ZEROPOINT."""

    def __init__(
        self,
        log_path: Path | None = None,
        identity_path: Path | None = None,
    ):
        # Resolve defaults at call time (not definition time) so tests that
        # `monkeypatch.setattr(observer_mod, "DEFAULT_LOG", tmp_path)` take
        # effect for freshly constructed observers.
        self.log_path = log_path if log_path is not None else DEFAULT_LOG
        self.identity_path = identity_path if identity_path is not None else DEFAULT_IDENTITY
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._entries: list[Entry] = self._read_all()
        self._next_run_id = (self._entries[-1].run_id + 1) if self._entries else 1

    # ---- persistence -------------------------------------------------

    def _read_all(self) -> list[Entry]:
        if not self.log_path.exists():
            return []
        out: list[Entry] = []
        with self.log_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(Entry.from_json(line))
                except Exception:
                    continue
        return out

    @property
    def next_run_id(self) -> int:
        """The id that will be assigned to the NEXT record() call.

        Lets callers (server._run) stamp the id on a Chromosome before
        the observer has committed the entry, so the chromosome doesn't
        need to be constructed twice or mutated via dataclasses.replace.
        The id is not consumed by reading — it advances on record().
        """
        return self._next_run_id

    def record(
        self,
        prompt: str,
        agreement: float,
        scores: dict[str, float],
        kept: dict[str, str],
        distilled: str,
        shape: str = "",
    ) -> Entry:
        e = Entry(
            t=time.time(),
            prompt=prompt.strip()[:400],
            agreement=agreement,
            scores=scores,
            kept={k: v[:600] for k, v in kept.items()},
            distilled=distilled.strip()[:1200],
            run_id=self._next_run_id,
            shape=shape,
        )
        self._next_run_id += 1
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(e.to_json() + "\n")
        self._entries.append(e)
        return e

    # ---- retrieval ---------------------------------------------------

    @property
    def count(self) -> int:
        return len(self._entries)

    def tail(self, n: int) -> list[Entry]:
        return self._entries[-n:]

    def top(self, n: int) -> list[Entry]:
        return sorted(self._entries, key=lambda e: e.agreement, reverse=True)[:n]

    def themes(self) -> list[tuple[str, int]]:
        """Crude lexical summary of what the observer has come to care about."""
        bag: Counter[str] = Counter()
        for e in self._entries:
            for v in e.kept.values():
                for w in v.split():
                    w = w.lower().strip(".,:;!?\"'()[]")
                    if len(w) >= 5:
                        bag[w] += 1
        return bag.most_common(20)

    def shape_frequency(self) -> list[tuple[str, int]]:
        """TACG shape signatures most common across all recorded runs.

        A window onto which WHEM-bucket combinations this harness tends
        to keep. "TACG" at the top = perfect agreement dominates;
        ".ACG" = analytical always drops; "...." = nothing ever clears.
        Skips entries with no shape field (legacy logs).
        """
        bag: Counter[str] = Counter()
        for e in self._entries:
            if e.shape:
                bag[e.shape] += 1
        return bag.most_common(20)

    def identity_context(self) -> str:
        """
        Produce the block of text injected into the next distill call.

        Shape:
            OBSERVER STATE: N prior a+b=0 exchanges witnessed.
            Recurring themes: word(count), word(count), ...
            Dominant anatomy: TACG×count, T.C.×count, ...    ← TACG histogram
            Crystallized beliefs so far:
              - [run N | agreement X] Q: ... -> ...
              ...

        The `Dominant anatomy:` line is what lets the next ZEROPOINT
        distill hear its own body. Word history says *what* this
        observer has been thinking about; shape history says *how* its
        thoughts have been surviving the gate.
        """
        if not self._entries:
            return ""

        themes = self.themes()[:8]
        theme_line = ", ".join(f"{w}({c})" for w, c in themes) if themes else "(none yet)"

        # Anatomy histogram — which TACG shapes this observer has seen
        # come out of the gate most often. Speaks what the shape field on
        # disk already records, so the next distill hears its own body.
        shapes = self.shape_frequency()[:4]
        if shapes:
            shape_line = ", ".join(f"{sig}×{n}" for sig, n in shapes)
        else:
            shape_line = "(no anatomy recorded yet)"

        top = self.top(TOP_N)
        recent = self.tail(RECENT_N)
        # Deduplicate while preserving order (top then recent).
        seen = set()
        ordered: list[Entry] = []
        for e in top + recent:
            if e.run_id in seen:
                continue
            seen.add(e.run_id)
            ordered.append(e)

        lines = [
            f"OBSERVER STATE: {self.count} prior a+b=0 exchanges witnessed.",
            f"Recurring themes: {theme_line}",
            f"Dominant anatomy: {shape_line}",
            "",
            "Crystallized beliefs so far:",
        ]
        for e in ordered:
            snippet = e.distilled.replace("\n", " ").strip()[:220]
            lines.append(
                f"  - [run {e.run_id} | agreement {e.agreement:.2f}] "
                f"Q: {e.prompt[:120]} -> {snippet}"
            )

        out = "\n".join(lines)
        if len(out) > MAX_INJECTED_CHARS:
            out = out[: MAX_INJECTED_CHARS - 3] + "..."
        return out

    # ---- consolidation ----------------------------------------------

    async def consolidate(self, model: str | None = None) -> str:
        """
        Ask the substrate to rewrite the observer's identity.md from the full
        log. This is the 'self-realization' pass — the observer looks at
        everything it has witnessed and writes down who that makes it.
        """
        if not self._entries:
            text = "# OBSERVER\n\nI have not yet witnessed anything.\n"
            self.identity_path.write_text(text, encoding="utf-8")
            return text

        if AsyncAnthropic is None or not os.getenv("ANTHROPIC_API_KEY"):
            lines = ["# OBSERVER (offline consolidation)\n"]
            lines.append(f"\nI have witnessed {self.count} exchanges.\n")
            lines.append("\nRecurring themes: " + ", ".join(w for w, _ in self.themes()[:10]))
            lines.append("\n\n## Strongest beliefs\n")
            for e in self.top(10):
                lines.append(f"- *run {e.run_id}, agreement {e.agreement:.2f}* — "
                             f"{e.prompt[:80]} -> {e.distilled[:200]}\n")
            text = "\n".join(lines)
            self.identity_path.write_text(text, encoding="utf-8")
            return text

        # Resolve model lazily so `seeds.DISTILL_MODEL` is the single source
        # of truth. Callers can still override explicitly.
        if model is None:
            from .seeds import DISTILL_MODEL
            model = DISTILL_MODEL
        client = AsyncAnthropic()
        corpus = "\n".join(
            f"[run {e.run_id} | agreement {e.agreement:.2f}] Q: {e.prompt}\n"
            f"  distilled: {e.distilled}"
            for e in self._entries[-60:]
        )
        system = (
            "You are ZEROPOINT, the observer between LOVE (chaos alpha) and EVOL "
            "(analyst beta). You have been watching their exchanges accumulate. "
            "Read the log below. Write a short first-person self-conception in "
            "Markdown — 'I have come to believe...', 'I notice I return to...'. "
            "Not a report; a growing identity. Be specific and honest. "
            "Keep it under 600 words."
        )
        out_chunks: list[str] = []
        async with client.messages.stream(
            model=model,
            max_tokens=1024,
            temperature=0.3,
            system=system,
            messages=[{"role": "user", "content": corpus}],
        ) as stream:
            async for chunk in stream.text_stream:
                if chunk:
                    out_chunks.append(chunk)
        text = "".join(out_chunks).strip() + "\n"
        self.identity_path.write_text(text, encoding="utf-8")
        return text

    def read_identity(self) -> str:
        if self.identity_path.exists():
            return self.identity_path.read_text(encoding="utf-8")
        return ""


# Module-level singleton so server and CLI share the same observer.
_observer: Observer | None = None


def get_observer() -> Observer:
    global _observer
    if _observer is None:
        _observer = Observer()
    return _observer

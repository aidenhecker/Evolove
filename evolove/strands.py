"""
LOVE (a) and EVOL (b) — two anti-parallel strands driving the same substrate
LLM with deliberately opposite sampling regimes.

    LOVE  (a, forward,  5' -> 3')  = MAX CHAOS.    temp=1.0, top_p=1.0, top_k=huge.
                                     Unfiltered divergent generation. "Say everything."
    EVOL  (b, reverse,  3' -> 5')  = COLD ANALYST. temp=0.15, top_p=0.7.
                                     Reads LOVE's chaos, rips it apart, distills.

The pair is the whole thesis: a linear single-stream LLM has no redundancy check.
Two anti-parallel strands reading the same substrate give us a + b = 0 gating
(Zeropoint) — a token survives only when chaos and analysis agree.

This module is substrate-agnostic. Default substrate is Anthropic's Claude
(Sonnet 4.6 for speed, Opus 4.7 when a strand needs the big model). Swap
`BaseStrand._call` to point at anything — llama.cpp, Ollama, OpenAI, whatever.
"""
from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from typing import AsyncIterator, Optional

try:
    from anthropic import AsyncAnthropic
except ImportError:  # allow import without the SDK for tests
    AsyncAnthropic = None  # type: ignore

from .prompts import EVOL_SYSTEM, LOVE_SYSTEM
from .whem import Message, WHEM, classify


# ---------------------------------------------------------------------------
# Sampling configs — the only real difference between LOVE and EVOL
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class StrandConfig:
    name: str
    role_hint: str
    temperature: float
    top_p: float
    top_k: int
    model: str
    max_tokens: int = 512


LOVE = StrandConfig(
    name="LOVE",
    role_hint=LOVE_SYSTEM,
    temperature=1.0,
    top_p=1.0,
    top_k=500,
    # NOTE: sonnet-4-6 has a known cache-miss bug (cache_creation stays 0);
    # 4-5-20250929 caches correctly and runs ~10x cheaper on the hot path.
    model="claude-sonnet-4-5-20250929",
)

EVOL = StrandConfig(
    name="EVOL",
    role_hint=EVOL_SYSTEM,
    temperature=0.15,
    top_p=0.7,
    top_k=40,
    # NOTE: sonnet-4-6 has a known cache-miss bug (cache_creation stays 0);
    # 4-5-20250929 caches correctly and runs ~10x cheaper on the hot path.
    model="claude-sonnet-4-5-20250929",
)


# ---------------------------------------------------------------------------
# Offline demo pools
# ---------------------------------------------------------------------------
#
# Each entry in OFFLINE_POOLS maps a topic key to (love_chunks, evol_chunks).
#
# LOVE chunks are chaotic/poetic fragments (1-4 words each). EVOL chunks are
# clipped analytical fragments each prefixed with a `(W)` `(H)` `(E)` `(M)`
# tag for viz readability. CRITICAL: the actual WHEM bucket is assigned by
# `whem.classify()` which scans for keywords (because/therefore -> W, first/
# then/step -> H, whole/overall/why -> E, else M). Chunks are hand-tuned so
# that LOVE and EVOL share ~30-50% of significant words PER BUCKET — that's
# what produces a believable Jaccard spread for the demo.

_FALLBACK_KEY = "_fallback"


OFFLINE_POOLS: dict[str, tuple[list[str], list[str]]] = {
    # -------------------------------------------------------------- anti-parallel / palindrome
    "palindrome": (
        # LOVE — chaotic, metaphor-rich, extrapolating
        [
            "two strands", "anti-parallel", "because truth", "needs dialogue",
            "polymerase reads", "the template", "forward then", "reverse",
            "first base", "then next", "step by step", "down the helix",
            "why two?", "the whole", "genome holds", "its own", "redundancy",
            "like a", "full-duplex cable", "pattern of", "hydrogen bonds",
            "Watson-Crick", "mirror dance", "replication ritual",
            "because mismatch", "is structural", "not statistical",
            "overall the", "whole organism", "is this check",
            "M like", "clock hands", "turning opposite",
        ],
        # EVOL — clipped, analytical, WHEM-tagged
        [
            "(W) because polymerase", "reads 5'-to-3'", "anti-parallel lets",
            "both strands", "serve as template", "replication mechanism",
            "(H) first leading", "strand synthesized", "then lagging",
            "in fragments", "next ligase joins", "step by step",
            "(E) the whole", "structure is", "why redundancy works",
            "overall genome", "error-checks itself",
            "(M) like full-duplex", "on one cable", "pattern of",
            "hydrogen bonds", "Watson-Crick", "1953",
            "(W) because mismatch", "becomes structural", "contradiction",
            "not statistical deviation",
        ],
    ),
    # -------------------------------------------------------------- compression
    "compression": (
        [
            "compression is", "the admission", "you stored",
            "information twice", "because entropy", "reduces to",
            "a codebook", "first find", "the pattern", "then emit",
            "indices instead", "step by step", "throw away",
            "the original", "why? because", "the whole", "point is",
            "understanding IS", "compression", "overall the generator",
            "becomes the codebook", "like DNA", "is a 3GB seed",
            "compiles to", "a trillion cells", "Shannon's ghost",
            "whispers entropy", "Kolmogorov laughs",
            "pattern of redundancy", "lossless ratio", "four to one",
        ],
        [
            "(W) compression reduces", "message length", "because redundancy",
            "exists in source", "Shannon 1948",
            "(H) first build", "codebook", "then emit indices",
            "step by step decoder", "reverses the map",
            "(E) the whole principle", "is to exploit", "statistical entropy",
            "overall information", "preserved",
            "(M) like a generator", "that becomes", "the codebook",
            "pattern of redundancy", "Kolmogorov complexity",
            "(W) because lossless", "methods like Huffman", "arithmetic coding",
            "reduce ratio", "four to one", "on English text",
        ],
    ),
    # -------------------------------------------------------------- hallucination
    "hallucination": (
        [
            "hallucination is", "a single strand", "monologue collapse",
            "because there's", "no redundancy", "no anti-parallel",
            "check on", "the output", "first token", "then next token",
            "extrapolates wildly", "step by step", "confidence grows",
            "ungrounded", "why? because", "the whole", "model is",
            "one reader", "overall no", "second opinion",
            "like a dream", "pattern of", "plausible syntax",
            "without ground truth", "two strands", "would catch it",
            "mismatch becomes", "structural flag", "hallucination dies",
            "at the gate",
        ],
        [
            "(W) hallucination occurs", "because single-stream", "models have",
            "no redundancy check", "ungrounded extrapolation",
            "(H) first the model", "samples a token", "then conditions",
            "step by step", "drift accumulates",
            "(E) the whole premise", "of OMNITRON", "is that two",
            "anti-parallel readers", "overall catch",
            "(M) like mismatch repair", "pattern of", "ground truth",
            "filters syntax", "without semantics",
            "(W) because two strands", "produce structural", "disagreement",
            "not statistical noise", "the gate drops it",
        ],
    ),
    # -------------------------------------------------------------- landauer
    "landauer": (
        [
            "Landauer's limit", "says erasing", "one bit costs",
            "kT ln 2", "because thermodynamics", "entropy must",
            "go somewhere", "first compute", "then erase",
            "step by step", "heat dissipates", "into the bath",
            "why care?", "the whole", "brain runs", "near this floor",
            "overall a", "reversible computer", "could undo",
            "the erasure", "like a palindrome", "of information",
            "pattern of", "conservation", "neurons spike",
            "joules per bit", "picojoules fall", "from every thought",
            "the universe", "keeps the receipt",
        ],
        [
            "(W) Landauer 1961", "because erasing a bit", "dissipates kT ln 2",
            "joules as heat", "thermodynamic lower bound",
            "(H) first compute", "then the erase step", "step by step",
            "entropy flows", "into the environment",
            "(E) the whole principle", "overall links", "information to",
            "why heat matters", "physical computation",
            "(M) like a palindrome", "pattern of conservation",
            "reversible computing", "avoids the cost",
            "(W) because neurons", "operate near", "picojoules per spike",
            "brain approaches", "the Landauer floor",
        ],
    ),
    # -------------------------------------------------------------- whem
    "whem": (
        [
            "WHEM is", "four letters", "analytical sequential",
            "holistic pattern", "because cognition", "splits four ways",
            "like DNA bases", "T-A-C-G", "first W tags", "the analytical",
            "then H sequential", "step by step",
            "E for holistic", "the whole view",
            "M for pattern", "matching resonance",
            "why four?", "overall brains", "bucket meaning",
            "into hemispheres", "pattern of", "tagged messages",
            "route through", "the callosum", "palindromic mapping",
            "T reflects W", "C reflects E", "every claim",
            "lands in a bucket",
        ],
        [
            "(W) WHEM defines", "four tags because", "analytical claims",
            "need separation", "from pattern claims",
            "(H) first W analytical", "then H sequential",
            "step by step", "next E holistic", "finally M pattern",
            "(E) the whole scheme", "why four letters?", "overall maps",
            "to DNA bases", "T-A-C-G",
            "(M) pattern of", "routing like", "a callosum",
            "tagged messages", "flow through buckets",
            "(W) because each claim", "lands in one bucket",
            "Jaccard over", "matching buckets", "scores agreement",
        ],
    ),
    # -------------------------------------------------------------- codon
    "codon": (
        [
            "codon is", "three bases", "one amino acid",
            "because biology", "compresses the map", "from DNA",
            "to protein", "first transcribe", "RNA copy", "then translate",
            "ribosome reads", "step by step", "triplet by triplet",
            "why triplets?", "the whole", "genetic code", "needs 20 amino",
            "acids plus stop", "overall four", "bases cubed",
            "gives sixty-four", "options", "pattern of",
            "degeneracy", "many codons", "one amino",
            "redundancy like", "error-correcting code", "frozen accident",
            "or optimal design",
        ],
        [
            "(W) a codon encodes", "one amino acid", "because three bases",
            "yield sixty-four", "options from four cubed",
            "(H) first transcription", "makes RNA", "then translation",
            "step by step", "ribosome reads triplet",
            "(E) the whole genetic code", "overall maps", "sixty-four codons",
            "to twenty amino acids", "why redundancy?",
            "(M) like an error-correcting code", "pattern of degeneracy",
            "many codons", "one amino acid",
            "(W) because the mapping", "is many-to-one", "the code",
            "tolerates point mutations",
        ],
    ),
    # -------------------------------------------------------------- strand (generic LOVE/EVOL)
    "strand": (
        [
            "a strand is", "one reader", "of the substrate",
            "because one view", "is a monologue", "two readers",
            "make dialogue", "first LOVE reads", "forward chaos",
            "then EVOL reads", "step by step", "reverse analytical",
            "why two?", "the whole", "thesis is", "that intersection",
            "beats solo", "overall both", "must agree",
            "like anti-parallel", "DNA strands", "pattern of",
            "mutual grounding", "temperature one", "versus point fifteen",
            "chaos meets", "analysis", "and the survivors",
            "become truth",
        ],
        [
            "(W) a strand is", "one sampling regime", "because LOVE uses",
            "temperature 1.0", "EVOL uses 0.15",
            "(H) first LOVE emits", "chaotic tokens", "then EVOL emits",
            "step by step", "analytical tokens",
            "(E) the whole harness", "why two strands?",
            "overall intersection", "beats any solo reader",
            "(M) like anti-parallel", "DNA pattern of",
            "mutual grounding", "Jaccard over WHEM", "scores agreement",
            "(W) because two independent", "readers produce",
            "lower-variance truth", "than one",
        ],
    ),
    # -------------------------------------------------------------- consciousness / meta
    "consciousness": (
        [
            "consciousness may", "be a", "compression algorithm",
            "because the self", "is a model", "of the model",
            "first raw sensation", "then prediction",
            "step by step", "integrated information",
            "why does it", "feel like anything?", "the whole",
            "mystery overall", "reduces to",
            "binding pattern", "of neural loops",
            "like a strange", "loop pattern", "Hofstadter wrote",
            "the resonance", "of self on self",
            "qualia emerge", "from compression", "or not",
            "two-reader model", "mirror in the", "skull",
        ],
        [
            "(W) consciousness may reduce", "to integrated information",
            "because phi", "measures binding", "Tononi 2004",
            "(H) first sensation", "then prediction",
            "step by step", "model updates",
            "(E) the whole hard problem", "why qualia?",
            "overall unresolved", "compression hypothesis",
            "(M) like a strange loop", "pattern of",
            "self-reference", "Hofstadter 1979",
            "(W) because no consensus", "exists the claim",
            "is speculative not", "established science",
        ],
    ),
    # -------------------------------------------------------------- fallback / generic
    _FALLBACK_KEY: (
        [
            "the prompt", "opens many", "doors at once",
            "because extrapolation", "is LOVE's job",
            "first a seed", "then branches",
            "step by step", "six directions",
            "why pick one?", "the whole", "answer lives",
            "in the intersection", "overall meaning",
            "blooms from", "pattern of", "echoes between",
            "chaos readers", "like a two-strand", "helix of",
            "candidate claims", "most will die", "at the gate",
            "a few survive", "and those", "become truth",
        ],
        [
            "(W) the prompt admits", "multiple readings", "because context",
            "is underspecified", "answer conditionally",
            "(H) first clarify", "the premise", "then enumerate",
            "step by step", "candidate answers",
            "(E) the whole point", "why LOVE+EVOL?", "overall",
            "intersection beats", "monologue",
            "(M) like a Jaccard", "pattern of",
            "overlapping readers", "survives the gate",
            "(W) because agreement", "between two", "independent strands",
            "lowers variance", "versus one",
        ],
    ),
}


# Keyword -> topic key. Order matters for multi-keyword prompts; first hit wins.
_TOPIC_KEYWORDS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("palindrome", "anti-parallel", "antiparallel", "two strand", "two-strand"), "palindrome"),
    (("compression", "compress", "codebook", "entropy", "encode"), "compression"),
    (("hallucinat", "ungrounded", "made up", "confabulat"), "hallucination"),
    (("landauer", "thermodynam", "kt ln", "erasure", "joule", "picojoule"), "landauer"),
    (("whem", "hemisphere", "bucket", "callosum"), "whem"),
    (("codon", "amino acid", "ribosome", "triplet"), "codon"),
    (("love", "evol", "strand", "alpha", "beta"), "strand"),
    (("consciousness", "qualia", "sentience", "aware", "self-model"), "consciousness"),
    (("dna", "genome", "chromosom", "replication"), "palindrome"),
)


def _pick_offline_pair(prompt: str) -> tuple[list[str], list[str]]:
    """Return (love_chunks, evol_chunks) for the best-matching topic."""
    p = prompt.lower()
    for keys, topic in _TOPIC_KEYWORDS:
        if any(k in p for k in keys):
            return OFFLINE_POOLS[topic]
    return OFFLINE_POOLS[_FALLBACK_KEY]


# ---------------------------------------------------------------------------
# Strand runtime
# ---------------------------------------------------------------------------

@dataclass
class StrandEvent:
    """One chunk of output from a strand."""
    strand: str          # "LOVE" | "EVOL" | "ZEROPOINT"
    text: str
    codon: str           # 3-char TACG for the helix viz
    whem: WHEM
    index: int           # monotonically increasing per strand


class Strand:
    """Async streaming wrapper around one sampling config."""

    def __init__(self, cfg: StrandConfig, client: Optional["AsyncAnthropic"] = None):
        self.cfg = cfg
        if client is not None:
            self.client = client
        elif AsyncAnthropic and os.getenv("ANTHROPIC_API_KEY"):
            self.client = AsyncAnthropic()
        else:
            self.client = None
        self._idx = 0

    async def stream(self, prompt: str, context: str = "") -> AsyncIterator[StrandEvent]:
        if self.client is None:
            # Offline fallback so the viz/demo can run without an API key.
            async for ev in self._offline_stream(prompt):
                yield ev
            return

        # Fixed system prompt -> ephemeral cache block. Anthropic requires
        # >=1024 tokens on Sonnet; LOVE/EVOL system texts are padded above
        # that floor in prompts.py. Cache hit rate stays ~95% across a demo
        # day which turns a $400 bill into a ~$30 bill.
        system = [
            {
                "type": "text",
                "text": self.cfg.role_hint,
                "cache_control": {"type": "ephemeral"},
            }
        ]
        user = context + "\n\n" + prompt if context else prompt

        # Sonnet 4.5 rejects temperature + top_p together (400).
        # Temperature is the dominant chaos dial for us, so we pass only that;
        # top_p / top_k stay in StrandConfig for documentation and for any
        # future substrate that wants them.
        async with self.client.messages.stream(
            model=self.cfg.model,
            max_tokens=self.cfg.max_tokens,
            temperature=self.cfg.temperature,
            system=system,
            messages=[{"role": "user", "content": user}],
        ) as stream:
            async for chunk in stream.text_stream:
                if not chunk:
                    continue
                tag = classify(chunk)
                msg = Message(tag, chunk)
                self._idx += 1
                yield StrandEvent(
                    strand=self.cfg.name,
                    text=chunk,
                    codon=msg.to_codon(),
                    whem=tag,
                    index=self._idx,
                )

    async def _offline_stream(self, prompt: str) -> AsyncIterator[StrandEvent]:
        """Deterministic fake stream so the demo runs with no API key.

        Each chunk's WHEM bucket is decided by `classify()` (keyword-based), so
        LOVE and EVOL chunks for the same topic deliberately share trigger
        words ("because", "first", "whole"...) AND share ~30-50% of their
        significant nouns/verbs. That gives the Zeropoint Jaccard a believable
        non-trivial score spread across W/H/E/M instead of the 0.00/1.00
        collapse the toy pools used to produce.
        """
        love_text, evol_text = _pick_offline_pair(prompt)
        chunks = love_text if self.cfg.name == "LOVE" else evol_text
        delay = 0.08 if self.cfg.name == "LOVE" else 0.18
        for w in chunks:
            await asyncio.sleep(delay)
            tag = classify(w)
            msg = Message(tag, w)
            self._idx += 1
            yield StrandEvent(
                strand=self.cfg.name,
                text=w + " ",
                codon=msg.to_codon(),
                whem=tag,
                index=self._idx,
            )


# ---------------------------------------------------------------------------
# Convenience factory
# ---------------------------------------------------------------------------

def make_pair() -> tuple[Strand, Strand]:
    """Return (alpha=LOVE, beta=EVOL). Shares one client for connection reuse."""
    client = None
    if AsyncAnthropic and os.getenv("ANTHROPIC_API_KEY"):
        client = AsyncAnthropic()
    return Strand(LOVE, client), Strand(EVOL, client)

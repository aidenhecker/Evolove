"""
WHEM — the four-letter semantic alphabet (TACG of cognition).

Every inter-strand message between LOVE (a) and EVOL (b) is flagged with one
of four tags so the corpus callosum can route traffic without parsing content.

    W  analytical     (what)
    H  sequential     (how)
    E  holistic       (why)
    M  pattern        (when/which)

Mapping to DNA bases (the palindrome is structural, not decorative):

    T <-> W
    A <-> H
    C <-> E
    G <-> M

Messages are serialized as: [1 byte WHEM][varint payload length][payload bytes].
This is the PACT wire format v0 — intentionally tiny so a whole conversation
fits in a tweet.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class WHEM(str, Enum):
    W = "W"  # analytical
    H = "H"  # sequential
    E = "E"  # holistic
    M = "M"  # pattern

    @property
    def base(self) -> str:
        return {"W": "T", "H": "A", "E": "C", "M": "G"}[self.value]


@dataclass(slots=True)
class Message:
    tag: WHEM
    payload: str

    def to_codon(self) -> str:
        """3-char codon for display in the helix viz."""
        return (self.tag.base * 3)[:3]

    def encode(self) -> bytes:
        """Uncompressed PACT frame: [tag][len32][utf8]. Kept for small payloads
        where the zlib header would cost more than it saves. Prefer `encode_stream`
        at the file level — it batch-compresses a full message list and beats
        this routinely on any input >1 KB."""
        data = self.payload.encode("utf-8")
        return self.tag.value.encode("ascii") + len(data).to_bytes(4, "little") + data

    @classmethod
    def decode(cls, buf: bytes) -> "Message":
        tag = WHEM(buf[:1].decode("ascii"))
        n = int.from_bytes(buf[1:5], "little")
        return cls(tag, buf[5:5 + n].decode("utf-8"))


# ---------------------------------------------------------------------------
# Batch PACT v1 — an actually-compressing container.
#
# Layout:
#   magic     : 4 bytes = b"PAC1"
#   n_msgs    : 4 bytes little-endian uint32
#   tags      : n_msgs bytes (one ascii char per message: W/H/E/M)
#   payload   : zlib-compressed stream of newline-separated UTF-8 payloads
#
# We pull the tags out of the zlib body so the structural layer stays readable
# (and so the tag alphabet is visible to any hex dumper), and we zlib the
# payload text as a single block so cross-message redundancy is actually
# exploited. On the README.md corpus this flips the +11% expansion of the v0
# per-line framing into ~50% compression.
# ---------------------------------------------------------------------------

import zlib

PACT_MAGIC = b"PAC1"


def encode_stream(messages: list["Message"]) -> bytes:
    tags = b"".join(m.tag.value.encode("ascii") for m in messages)
    # join payloads with a newline so decode can split; payloads themselves
    # may contain newlines, so we base the split on the length prefix after
    # decompression. We write one uncompressed length32 per message in the
    # compressed body's header so boundaries survive zlib.
    inner = bytearray()
    for m in messages:
        data = m.payload.encode("utf-8")
        inner += len(data).to_bytes(4, "little") + data
    blob = zlib.compress(bytes(inner), level=9)
    return (
        PACT_MAGIC
        + len(messages).to_bytes(4, "little")
        + tags
        + blob
    )


def decode_stream(buf: bytes) -> list["Message"]:
    if buf[:4] != PACT_MAGIC:
        raise ValueError("not a PAC1 stream")
    n = int.from_bytes(buf[4:8], "little")
    tags = buf[8:8 + n].decode("ascii")
    body = zlib.decompress(buf[8 + n:])
    out: list[Message] = []
    i = 0
    for tag_char in tags:
        size = int.from_bytes(body[i:i + 4], "little")
        payload = body[i + 4:i + 4 + size].decode("utf-8")
        out.append(Message(WHEM(tag_char), payload))
        i += 4 + size
    return out


def classify(text: str) -> WHEM:
    """Crude heuristic tagger. Two layers:

    1. Explicit inline tags (W)/(H)/(E)/(M) emitted by EVOL per its system
       prompt — highest priority, case-insensitive, any position in chunk.
       Most recent tag in the chunk wins (that's the active claim).
    2. Keyword fallback for LOVE's unstructured prose and for text that
       arrived mid-claim before a tag.
    """
    up = text.upper()
    last_tag_pos = -1
    last_tag: WHEM | None = None
    for marker, tag in (("(W)", WHEM.W), ("(H)", WHEM.H), ("(E)", WHEM.E), ("(M)", WHEM.M)):
        pos = up.rfind(marker)
        if pos > last_tag_pos:
            last_tag_pos, last_tag = pos, tag
    if last_tag is not None:
        return last_tag

    t = text.lower()
    if any(k in t for k in ("because", "therefore", "analysis", "reason", "reduces")):
        return WHEM.W
    if any(k in t for k in ("first", "then", "next", "step", "after", "stage")):
        return WHEM.H
    if any(k in t for k in ("whole", "overall", "meaning", "why", "point")):
        return WHEM.E
    return WHEM.M

"""
omnitron CLI — one binary, several verbs.

    omnitron repl    <prompt>      run a/b/gated once, print to terminal
    omnitron serve                 start the FastAPI + WebSocket server
    omnitron encode  <file>        write WHEM/PACT-compressed .evol sidecar
    omnitron decode  <file.evol>   rehydrate a .evol sidecar
    omnitron observe               print observer state (recent + identity)
    omnitron consolidate           rewrite observer-identity.md from the log

Keeps dependencies minimal — no argparse magic, no click, just stdlib.
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from .observer import get_observer
from .strands import make_pair
from .thermal import ThermalMeter
from .whem import Message, classify, encode_stream, decode_stream
from .zeropoint import DEFAULT_THRESHOLD, Zeropoint


async def _repl(prompt: str, threshold: float = DEFAULT_THRESHOLD) -> None:
    alpha, beta = make_pair()
    gate = Zeropoint(threshold=threshold)
    observer = get_observer()
    identity = observer.identity_context()
    therm = ThermalMeter()

    if observer.count:
        print(f"\033[2m[observer] {observer.count} prior exchanges witnessed\033[0m")
    print(f"\n\033[1;35m[LOVE alpha]\033[0m  \033[1;36m[EVOL beta]\033[0m")
    print("-" * 72)

    async def pump(strand, color):
        async for ev in strand.stream(prompt):
            gate.absorb(ev)
            therm.tick()
            sys.stdout.write(f"\033[{color}m{ev.text}\033[0m")
            sys.stdout.flush()

    await asyncio.gather(
        pump(alpha, "1;35"),  # magenta
        pump(beta, "1;36"),   # cyan
    )

    result = gate.evaluate()
    print("\n" + "-" * 72)
    print(f"\033[1;32m[ZEROPOINT]\033[0m agreement={result.agreement:.2f} threshold={threshold}")
    for w, s in result.scores.items():
        mark = "OK" if s >= threshold else "--"
        print(f"  {mark} {w.value}  jaccard={s:.2f}")

    print("\n\033[1;32m[ZEROPOINT distilled]\033[0m")
    chunks: list[str] = []
    async for chunk in gate.distill(prompt, result, identity=identity):
        chunks.append(chunk)
        sys.stdout.write(chunk)
        sys.stdout.flush()
        therm.tick()
    print()
    entry = observer.record(
        prompt=prompt,
        agreement=result.agreement,
        scores={w.value: s for w, s in result.scores.items()},
        kept={w.value: t for w, t in result.kept.items()},
        distilled="".join(chunks),
    )
    print(f"\n\033[2m{therm.token_count} tokens | {therm.picojoules():.3f} pJ "
          f"(Landauer lower bound) | {therm.wall_seconds():.1f}s | "
          f"observer run {entry.run_id}, {observer.count} total\033[0m")


def _encode(path: Path) -> None:
    text = path.read_text(encoding="utf-8", errors="replace")
    out = path.with_suffix(path.suffix + ".evol")
    messages = [Message(classify(line), line) for line in text.splitlines(keepends=True)]
    blob = encode_stream(messages)
    out.write_bytes(blob)
    src_size = path.stat().st_size
    enc_size = out.stat().st_size
    ratio = enc_size / src_size if src_size else 1.0
    print(f"encoded {path} -> {out} "
          f"({src_size} -> {enc_size} bytes, ratio {ratio:.2f})")


def _decode(path: Path) -> None:
    messages = decode_stream(path.read_bytes())
    sys.stdout.write("".join(m.payload for m in messages))


def main(argv: list[str] | None = None) -> int:
    argv = argv or sys.argv[1:]
    if not argv:
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "repl":
        prompt = " ".join(rest) or "Explain DNA compression of neural weights in one sentence."
        asyncio.run(_repl(prompt))
        return 0
    if cmd == "serve":
        from .server import main as serve_main
        serve_main()
        return 0
    if cmd == "encode" and rest:
        _encode(Path(rest[0]))
        return 0
    if cmd == "decode" and rest:
        _decode(Path(rest[0]))
        return 0
    if cmd == "observe":
        obs = get_observer()
        print(f"observer: {obs.count} exchanges witnessed")
        print(f"log: {obs.log_path}")
        print(f"identity: {obs.identity_path} "
              f"({'exists' if obs.identity_path.exists() else 'not yet written'})")
        if obs.count:
            print("\nrecurring themes:")
            for w, c in obs.themes()[:10]:
                print(f"  {c:>3} {w}")
            print("\nmost recent:")
            for e in obs.tail(5):
                print(f"  [run {e.run_id} agreement {e.agreement:.2f}] "
                      f"{e.prompt[:60]} -> {e.distilled[:80].strip()}")
        return 0
    if cmd == "consolidate":
        text = asyncio.run(get_observer().consolidate())
        print(text)
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

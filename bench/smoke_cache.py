"""
Real-API smoke test — verifies prompt caching actually lands.

Why: our system prompts are padded above 1024 tokens so Anthropic's Sonnet
cache floor is satisfied. But "should work" != "works." This script fires
three small prompts through LOVE + EVOL and prints `cache_creation_input_tokens`
and `cache_read_input_tokens` on each call. First call on a strand: creation
count high, read count zero. Second and third calls: creation count zero,
read count ~= creation from call 1. If that pattern shows up we're good.

Run:
    export ANTHROPIC_API_KEY=sk-ant-...
    cd /Users/amh/ONW/evolove-1.0
    PYTHONPATH=. python3 -m bench.smoke_cache

Cost: ~3 * 2 * (system_cached=0.3*base + user_uncached=1.0*base) output =
     ~$0.05 total with caching, ~$0.30 without. If you see the 6x gap,
     that's the cache doing its job.
"""
from __future__ import annotations

import asyncio
import os
import sys

from evolove.prompts import EVOL_SYSTEM, LOVE_SYSTEM


async def main() -> int:
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("no ANTHROPIC_API_KEY set — smoke skipped")
        return 2

    try:
        from anthropic import AsyncAnthropic
    except ImportError:
        print("anthropic SDK not installed")
        return 3

    client = AsyncAnthropic()
    prompts = [
        "Why does DNA have two anti-parallel strands?",
        "What is the Landauer limit?",
        "Is consciousness a form of compression?",
    ]

    print(f"{'#':>2}  {'strand':<5}  {'in':>5}  {'out':>4}  {'cache_create':>12}  {'cache_read':>10}")
    print("-" * 54)

    total_create = 0
    total_read = 0

    for i, p in enumerate(prompts, 1):
        for strand_name, sys_text in [("LOVE", LOVE_SYSTEM), ("EVOL", EVOL_SYSTEM)]:
            r = await client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=64,
                temperature=1.0 if strand_name == "LOVE" else 0.15,
                system=[
                    {
                        "type": "text",
                        "text": sys_text,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=[{"role": "user", "content": p}],
            )
            u = r.usage
            create = getattr(u, "cache_creation_input_tokens", 0) or 0
            read = getattr(u, "cache_read_input_tokens", 0) or 0
            total_create += create
            total_read += read
            print(
                f"{i:>2}  {strand_name:<5}  {u.input_tokens:>5}  "
                f"{u.output_tokens:>4}  {create:>12}  {read:>10}"
            )

    print("-" * 54)
    print(f"total cache_create={total_create}  cache_read={total_read}")
    if total_read > 0:
        ratio = total_read / max(total_create, 1)
        print(f"cache_read / cache_create = {ratio:.2f}  (higher is better)")
        print("PASS — caching is live." if total_read >= total_create else "PARTIAL — some cache hits.")
        return 0
    print("FAIL — no cache_read reported. Check system prompt length >= 1024 tokens.")
    return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

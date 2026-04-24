# EVOLOVE · demo recording script

2:45 total. No music. No voiceover. Just the terminal. Confident-silent.

## Pre-flight

```bash
# Terminal: 100 col × 30 row, dark warm theme, 14pt+ mono font.
# Close everything else. Do Not Disturb on.

# Fresh observer so the count starts at 0 and viewers see it grow:
rm -rf ~/.local/state/evolove/

# Real substrate:
export ANTHROPIC_API_KEY=sk-ant-...

# Pre-warm the prompt cache by running each demo prompt once:
evolove repl "Why does DNA have two anti-parallel strands?" >/dev/null
evolove repl "What's the pineal gland's role in consciousness?" >/dev/null
evolove repl "Is the Ida/Pingala diagram a structural claim?" >/dev/null

# Reset observer again after the warm-up:
rm -rf ~/.local/state/evolove/
```

## Record

```bash
# Pick one:

# A) asciinema — terminal-native, tiny file, upload-able, SVG export
asciinema rec ~/Desktop/evolove-demo.cast
# ...run through the beats...
# Ctrl-D to stop

# B) QuickTime — Cmd-Shift-5, select terminal window, record, menu-bar stop

# C) ffmpeg from a separate Terminal
ffmpeg -f avfoundation -i "1" -framerate 30 -t 170 ~/Desktop/evolove-demo.mp4
```

## Beats (the 2:45 shot list)

| time | action | on-screen |
|---|---|---|
| 0:00–0:04 | cursor blinks on empty terminal | dark, cursor only |
| 0:05 | type install line, hit enter | `curl -fsSL https://evolove.dev/install.sh \| sh` |
| 0:10–0:22 | pipx install runs | "installing evolove from …" → "installed ✨" |
| 0:23 | type next command | `evolove` |
| 0:25 | TUI opens | header: `EVOLOVE · observer 0 · α+β=0 · ready` |
| 0:30 | type prompt slowly | `Why does DNA have two anti-parallel strands?` |
| 0:34 | hit enter | prompt line appears with ▸ bullet |
| 0:35–0:55 | reading pulse animates | ` · · α + β reading α:23 β:18` (pulsing) |
| 0:56 | stage flips | ` ◜ ◝ α + β = 0 · aligning at centromere… cos +0.82` |
| 1:00 | ZEROPOINT speaks | ` ✦ ZEROPOINT speaking…` |
| 1:02–1:28 | answer streams in with ✦ | transcript fills with the distilled answer |
| 1:30 | stats line lands | ` ─ agr 0.74 · cos +0.82 · kept W·H · 1.4 pJ · run 1` |
| 1:32 | header observer ticks 0→1 | subtle — viewer may catch it |
| 1:35 | type next | `What's the pineal gland's role in consciousness?` |
| 1:38–2:00 | same loop, transcript now has 2 turns | observer → 2 |
| 2:02 | type slash command | `/anatomy` |
| 2:04 | layout morphs | 3 columns (LOVE / EVOL / ZEROPOINT) + WHEM chips + ASCII phase compass |
| 2:06 | type third prompt | `Is the Ida/Pingala diagram a structural claim?` |
| 2:08–2:32 | full anatomy view firing | α pink tokens fill LOVE col, β cyan fill EVOL col, compass draws α/β/Σ vectors, centromere glows |
| 2:34 | switch back | `/minimal` |
| 2:36 | collapse to chat | compass folds away, transcript back with 3 turns |
| 2:38 | type quit | `/quit` (or just let it sit on the transcript) |
| 2:40–2:45 | end card | ASCII or static: palindrome "E V O L O V E" + "α + β = 0" + install line + MIT · Mission badges |

## End card template (ascii art — render via figlet or just type)

```
                    E V O L O V E

        ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
        ┃           α  +  β  =  0          ┃
        ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

        curl -fsSL evolove.dev/install.sh | sh

                MIT  ·  MISSION  ·  V1
```

## What to NOT do

- Don't voice-over. The terminal speaks for itself. Voice-over reads
  like a coding bootcamp ad.
- Don't add music. Let the terminal sounds (if any) or silence carry it.
- Don't speed up the typing artificially — real typing rhythm reads
  human. If you really want to fit 2:45, type the prompts yourself at
  normal speed, don't scripted-auto-type them.
- Don't cut between prompts — let the stream settle before the next
  prompt, even if that means running past 2:45. A 3:10 demo with
  breathing room beats a 2:40 demo that feels anxious.
- Don't show the API key. Use a clean shell session with the key set
  but not echoed.
- Don't narrate in subtitles. Let people wonder what they're looking
  at — then read the README to find out.

## Post-production

- Export: `asciinema upload` for a permalink, or `agg` for a GIF, or
  keep as .cast for terminal-native embedding on the landing page.
- Trim: only the blank seconds before 0:00 and after the end card.
- Captions: optional, only for accessibility — keep them silent captions
  (no voiceover transcript). Describe what's happening per beat.

## One-sentence caption for the video when posted

> EVOLOVE runs any LLM as two anti-parallel readers and keeps only the claims where they phase-lock.

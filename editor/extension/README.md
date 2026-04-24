# EVOLOVE · PACT — VS Code Extension

WHEM/TACG codon compression + LOVE/EVOL harness, right in your editor.

This extension is a thin UI shim over the EVOLOVE Python harness. All of the
interesting behavior (encoding, decoding, LOVE/EVOL reasoning, thermal
accounting) lives in the Python server. The extension shells out to the local
`evolove` CLI or talks HTTP to the harness.

## Requirements

- A running EVOLOVE server on `http://127.0.0.1:7777`
  (start with `evolove serve` from the repo root).
- Python 3 on `PATH` for `encode` / `decode` commands.

## Commands

| Command | What it does |
| --- | --- |
| `EVOLOVE: Encode file to .evol codons` | Runs `python3 -m evolove.cli encode <file>` on the active file. |
| `EVOLOVE: Decode .evol -> original` | Runs `python3 -m evolove.cli decode <file>` and opens the result in a new editor. |
| `EVOLOVE: Ask LOVE + EVOL about selection` | POSTs the current selection to `/prompt` on the harness. |
| `EVOLOVE: Open helix visualizer` | Opens `visual/index.html` from the EVOLOVE root in your browser. |

A status bar item on the right polls `/thermal` once a second and shows the
current token count and picojoule draw, or `offline` if the harness is down.
Click it to open the helix visualizer.

## Install

```bash
code --install-extension evolove-pact-0.1.0.vsix
```

Then reload VS Code. The status bar item should appear on the right.

## Configuration

- `evolove.root` (string) — path to the EVOLOVE repo checkout.
  Falls back to `$OMNITRON_ROOT`, then `/Users/amh/ONW/evolove-1.0`.

## License

MIT.

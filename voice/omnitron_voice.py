"""
Talon voice bindings for OMNITRON.

Drop this file into your Talon user directory (e.g. `~/.talon/user/omnitron/`)
next to `omnitron_voice.talon`. Talon auto-loads both.

Voice commands (three wired today; see omnitron_voice.talon):
    "align"           ->  no-op hook for refocusing the prompt box
    "speak <phrase>"  ->  fire a prompt through the alpha+beta+zeropoint run
    "snapshot"        ->  save current result + thermal state to logs/snapshot-*.json

Implementation detail: Talon side calls into tiny HTTP endpoints that already
exist on the server (/prompt, /result, /thermal). No new IPC is needed.
"""
from __future__ import annotations

# Talon imports — only resolve inside Talon; wrapped so the file imports in CPython too.
try:  # pragma: no cover
    from talon import Module, Context, actions
except ImportError:  # running outside Talon, e.g. for linting
    class _Stub:
        def __getattr__(self, _): return lambda *a, **kw: None
        def __call__(self, *a, **kw): return self
    Module = Context = actions = _Stub()  # type: ignore

import json
import urllib.request

OMNITRON_URL = "http://127.0.0.1:7777"

mod = Module()
ctx = Context()


def _post(path: str, body: dict) -> dict:
    req = urllib.request.Request(
        OMNITRON_URL + path,
        data=json.dumps(body).encode("utf-8"),
        headers={"content-type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read().decode("utf-8"))


def _get(path: str) -> dict:
    with urllib.request.urlopen(OMNITRON_URL + path, timeout=5) as r:
        return json.loads(r.read().decode("utf-8"))


@mod.action_class
class Actions:
    def omnitron_speak(phrase: str):  # type: ignore[no-untyped-def]
        """Send a prompt through the alpha+beta harness."""
        _post("/prompt", {"prompt": phrase})

    def omnitron_align():
        """No-op hook; Talon scripts use this to refocus the browser prompt."""
        pass

    def omnitron_snapshot():
        """Dump the last result + current thermal state to logs/snapshot.json."""
        import time
        snap = {
            "t": time.time(),
            "thermal": _get("/thermal"),
            "result": _get("/result"),
        }
        from pathlib import Path
        p = Path.home() / "ONW" / "OMNITRON" / "logs" / f"snapshot-{int(snap['t'])}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(snap, indent=2))

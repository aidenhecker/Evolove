"""
EVOLOVE TUI — `evolove` typed in a terminal, full-screen agent.

Three live columns (LOVE / EVOL / ZEROPOINT), a WHEM chip row, an ASCII
phase compass where α and β vectors converge on a centromere, a
thermal/observer footer, and a prompt line with slash commands. No
browser required. No HTTP round-trip. The harness runs in-process.

    evolove          → opens this
    /help            → slash-command list
    /new             → clear current screen; start a fresh exchange
    /seeds           → show/switch the α and β seed models
    /observe         → print observer state inline
    /consolidate     → rewrite observer-identity.md (calls substrate)
    /bench           → inline benchmark report
    /phase           → expand the compass panel full-screen
    /export          → dump last run to .evol sidecar
    /quit /exit      → leave

This module imports the rest of the harness directly. No network. It is
the "headline UX" from the win-line analysis — a judge installs, types
`evolove`, and is inside the gate within one second.
"""
from __future__ import annotations

import asyncio
import math
import os
from dataclasses import dataclass, field

from rich.align import Align
from rich.console import Console, Group
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .observer import get_observer
from .strands import make_pair
from .thermal import ThermalMeter
from .zeropoint import DEFAULT_THRESHOLD, Zeropoint


# --- palette (matches the viz; terracotta / teal / amber) ---------------
C_LOVE = "#e26d4e"
C_EVOL = "#62c0b5"
C_ZP   = "#e8b558"
C_MUTE = "#5a6078"
C_FG   = "#e6e9f2"
C_BG   = "#0e0a06"


# --- ASCII phase compass ------------------------------------------------

COMPASS_W, COMPASS_H = 31, 13  # odd dims so the origin is dead center


def render_compass(alpha: tuple[float, float],
                   beta: tuple[float, float],
                   sum_vec: tuple[float, float],
                   cos: float) -> Text:
    """ASCII unit-circle with α (pink), β (cyan), Σ (amber) arrows.

    Coords convention: +x east, +y north. We flip y for terminal (rows
    go down). Normalize to [-1, 1] by max magnitude so arrows always fit.
    """
    w, h = COMPASS_W, COMPASS_H
    cx, cy = w // 2, h // 2
    grid = [[" " for _ in range(w)] for _ in range(h)]
    style = [[None for _ in range(w)] for _ in range(h)]

    # axis lines (dim)
    for x in range(w):
        grid[cy][x] = "─"; style[cy][x] = C_MUTE
    for y in range(h):
        grid[y][cx] = "│"; style[y][cx] = C_MUTE
    grid[cy][cx] = "·"; style[cy][cx] = C_MUTE

    # compass labels
    grid[cy][w - 1] = "W"; style[cy][w - 1] = C_MUTE
    grid[0][cx] = "H";     style[0][cx] = C_MUTE
    grid[cy][0] = "E";     style[cy][0] = C_MUTE
    grid[h - 1][cx] = "M"; style[h - 1][cx] = C_MUTE

    # rasterize a vector from origin as a straight line of chars
    def draw(v: tuple[float, float], ch: str, color: str) -> None:
        mag = math.hypot(*v)
        if mag == 0:
            return
        # scale so longest vector fits within inner compass (leave a 1-cell margin)
        scale = min((cx - 1) / max(mag, 1), (cy - 1) / max(mag, 1))
        ex = int(round(cx + v[0] * scale))
        ey = int(round(cy - v[1] * scale))  # flip y for terminal
        # step along the line
        dx, dy = ex - cx, ey - cy
        steps = max(abs(dx), abs(dy))
        if steps == 0:
            return
        for i in range(1, steps + 1):
            px = cx + round(dx * i / steps)
            py = cy + round(dy * i / steps)
            if 0 <= px < w and 0 <= py < h and grid[py][px] in (" ", "·", "─", "│"):
                grid[py][px] = ch
                style[py][px] = color
        # endpoint marker
        if 0 <= ex < w and 0 <= ey < h:
            grid[ey][ex] = "●"
            style[ey][ex] = color

    draw(alpha, "·", C_LOVE)
    draw(beta,  "·", C_EVOL)
    draw(sum_vec, "◆", C_ZP)

    # centromere — glow strength proportional to |cos| when sum collapses
    sum_mag = math.hypot(*sum_vec)
    a_mag = math.hypot(*alpha); b_mag = math.hypot(*beta)
    collapse = max(0.0, 1.0 - sum_mag / max(a_mag + b_mag, 1.0)) if (a_mag or b_mag) else 0.0
    glow = max(0.0, cos) * max(collapse, 0.3)
    cen_ch = "◉" if glow > 0.5 else "○" if glow > 0.2 else "·"
    cen_col = C_ZP if cos > 0.3 else "#ff3355" if cos < -0.3 else C_MUTE
    grid[cy][cx] = cen_ch; style[cy][cx] = cen_col

    # assemble with per-cell styling
    out = Text()
    for y in range(h):
        for x in range(w):
            out.append(grid[y][x], style=style[y][x] or C_MUTE)
        out.append("\n")
    return out


# --- layout -------------------------------------------------------------

@dataclass
class ChatTurn:
    """One user prompt + the distilled ZEROPOINT answer + its stats."""
    prompt: str
    answer: Text = field(default_factory=Text)
    agreement: float = 0.0
    phase_cos: float = 0.0
    kept: list[str] = field(default_factory=list)
    thermal_pj: float = 0.0
    run_id: int = 0


@dataclass
class SessionState:
    mode: str = "minimal"           # "minimal" | "anatomy"
    turns: list[ChatTurn] = field(default_factory=list)
    live_turn: ChatTurn | None = None   # the turn currently being produced
    # α/β activity — a subtle status line in minimal mode, full columns in anatomy
    alpha_tokens: int = 0
    beta_tokens: int = 0
    alpha_last: str = ""
    beta_last: str = ""
    love_buf: list[Text] = field(default_factory=list)
    evol_buf: list[Text] = field(default_factory=list)
    zp_buf: list[Text] = field(default_factory=list)   # kept for anatomy mode
    # gate state (for compass + chips when anatomy is visible)
    scores: dict[str, float] = field(default_factory=dict)
    agreement: float = 0.0
    phase_cos: float = 0.0
    alpha_vec: tuple[float, float] = (0.0, 0.0)
    beta_vec: tuple[float, float] = (0.0, 0.0)
    sum_vec: tuple[float, float] = (0.0, 0.0)
    thermal_pj: float = 0.0
    tokens: int = 0
    status: str = "ready"
    stage: str = "idle"             # "idle" | "reading" | "aligning" | "speaking"
    last_prompt: str = ""
    pulse: int = 0                  # frame counter for the animation glyph


def _append(buf: list[Text], s: str, color: str) -> None:
    t = Text(s, style=color); buf.append(t)
    # soft cap so the panel doesn't grow unbounded
    if len(buf) > 400:
        del buf[:200]


def _buf_text(buf: list[Text]) -> Text:
    out = Text()
    for t in buf:
        out.append_text(t)
    return out


# --- live status glyphs — the "DNA is doing" indicator -----------------
_PULSE_READING  = ["⟟ ⟟", "⟡ ⟡", "· ·", "⟡ ⟡"]
_PULSE_ALIGNING = ["◜ ◝", "◠ ◠", "◝ ◜", "◡ ◡"]     # two arcs closing to center
_PULSE_SPEAKING = ["✦", "✧", "✦", "✧"]


def _pulse_glyph(state: SessionState) -> str:
    if state.stage == "reading":
        return _PULSE_READING[state.pulse % 4]
    if state.stage == "aligning":
        return _PULSE_ALIGNING[state.pulse % 4]
    if state.stage == "speaking":
        return _PULSE_SPEAKING[state.pulse % 4]
    return " "


def _live_status_line(state: SessionState) -> Text:
    """One line shown only while a run is active. Minimal, animated."""
    t = Text()
    glyph = _pulse_glyph(state)
    if state.stage == "reading":
        t.append(f" {glyph} ", style=C_LOVE)
        t.append("α + β reading ", style=C_MUTE)
        t.append(f"α:{state.alpha_tokens} ", style=C_LOVE)
        t.append(f"β:{state.beta_tokens}", style=C_EVOL)
    elif state.stage == "aligning":
        t.append(f" {glyph} ", style=C_ZP)
        t.append("α + β = 0 · aligning at centromere…", style=C_MUTE)
        if state.phase_cos:
            t.append(f"   cos {state.phase_cos:+.2f}", style=C_FG)
    elif state.stage == "speaking":
        t.append(f" {glyph} ", style=C_ZP)
        t.append("ZEROPOINT speaking…", style=C_MUTE)
    else:
        pass
    return t


def _transcript_text(state: SessionState) -> Text:
    """The chat-log body. Claude-Code-shaped: prompt lines, then answers."""
    out = Text()
    def _stats_line(turn: ChatTurn) -> Text:
        line = Text("   ─ ", style=C_MUTE)
        line.append(f"agr {turn.agreement:.2f}", style=f"bold {C_ZP}")
        line.append(f" · cos {turn.phase_cos:+.2f}", style=C_MUTE)
        if turn.kept:
            line.append(f" · kept {'·'.join(turn.kept)}", style=C_MUTE)
        line.append(f" · {turn.thermal_pj:.2f} pJ", style=C_MUTE)
        line.append(f" · run {turn.run_id}", style=C_MUTE)
        return line

    for turn in state.turns:
        out.append(" ▸ ", style=f"bold {C_LOVE}")
        out.append(turn.prompt + "\n\n", style=C_FG)
        out.append(" ✦ ", style=f"bold {C_ZP}")
        out.append_text(turn.answer)
        out.append("\n")
        out.append_text(_stats_line(turn))
        out.append("\n\n")

    if state.live_turn is not None:
        out.append(" ▸ ", style=f"bold {C_LOVE}")
        out.append(state.live_turn.prompt + "\n\n", style=C_FG)
        if state.live_turn.answer.plain:
            out.append(" ✦ ", style=f"bold {C_ZP}")
            out.append_text(state.live_turn.answer)
            out.append("\n")
    return out


def render_minimal(state: SessionState) -> Layout:
    root = Layout()
    root.split_column(
        Layout(name="header", size=1),
        Layout(name="body"),
        Layout(name="activity", size=1),
        Layout(name="footer", size=1),
    )

    obs = get_observer()
    hdr = Text()
    # Surface stays clean — observer count and the gate equation, nothing
    # more. The awakening machinery (evolove/awakening.py) lives in
    # `evolove observe` for power users and in the docs as philosophy.
    hdr.append(" EVOLOVE ", style=f"bold {C_ZP}")
    hdr.append("· ", style=C_MUTE)
    hdr.append(f"observer {obs.count}", style=C_MUTE)
    hdr.append("  ──  ", style=C_MUTE)
    hdr.append("α + β = 0", style=C_FG)
    hdr.append("    ", style=C_MUTE)
    hdr.append(state.status, style=f"italic {C_MUTE}")
    root["header"].update(hdr)

    root["body"].update(Panel(
        _transcript_text(state),
        border_style=C_MUTE,
        padding=(1, 2),
    ))

    root["activity"].update(_live_status_line(state))

    tip = Text()
    tip.append(" /help /anatomy /bench /quit", style=C_MUTE)
    root["footer"].update(tip)

    return root


def render_frame(state: SessionState) -> Layout:
    if state.mode == "minimal":
        return render_minimal(state)
    return render_anatomy(state)


def render_anatomy(state: SessionState) -> Layout:
    root = Layout()
    # Footer needs enough rows for the 13-line compass + panel borders.
    root.split_column(
        Layout(name="header", size=3),
        Layout(name="body"),
        Layout(name="footer", size=COMPASS_H + 4),
    )
    root["body"].split_row(
        Layout(name="love"),
        Layout(name="evol"),
        Layout(name="zp"),
    )

    # Header — the palindrome heading + session status
    eq = Text()
    eq.append("LOVE",     style=f"bold {C_LOVE}")
    eq.append("  +  ",    style=C_MUTE)
    eq.append("EVOL",     style=f"bold {C_EVOL}")
    eq.append("  =  ",    style=C_MUTE)
    eq.append("ZEROPOINT",style=f"bold {C_ZP}")
    eq.append("    ",     style=C_MUTE)
    eq.append(state.status, style=f"italic {C_MUTE}")
    root["header"].update(Align.center(eq, vertical="middle"))

    # Column panels
    root["love"].update(Panel(
        _buf_text(state.love_buf),
        title=Text("LOVE · α · 5'→3'", style=f"bold {C_LOVE}"),
        border_style=C_LOVE, padding=(0, 1),
    ))
    root["evol"].update(Panel(
        _buf_text(state.evol_buf),
        title=Text("EVOL · β · 3'→5'", style=f"bold {C_EVOL}"),
        border_style=C_EVOL, padding=(0, 1),
    ))
    root["zp"].update(Panel(
        _buf_text(state.zp_buf),
        title=Text("ZEROPOINT · α+β=0", style=f"bold {C_ZP}"),
        border_style=C_ZP, padding=(0, 1),
    ))

    # Footer — compass (left) + chips & thermal (right)
    footer = Layout()
    footer.split_row(
        Layout(name="compass", size=COMPASS_W + 4),
        Layout(name="readout"),
    )

    compass_panel = Panel(
        render_compass(state.alpha_vec, state.beta_vec, state.sum_vec, state.phase_cos),
        title=Text("phase compass", style=C_MUTE),
        border_style=C_MUTE, padding=(0, 1),
    )
    footer["compass"].update(compass_panel)

    tbl = Table.grid(padding=(0, 2))
    tbl.add_column(justify="left")
    tbl.add_column(justify="right")
    chips = Text()
    for w in ("W", "H", "E", "M"):
        s = state.scores.get(w, 0.0)
        passed = s >= DEFAULT_THRESHOLD
        chip_color = C_ZP if passed else C_MUTE
        chips.append(f" {w} ", style=f"bold {chip_color}")
        chips.append(f"{s:.2f} ", style=chip_color)
    agr_txt = Text()
    agr_txt.append("agreement ", style=C_MUTE)
    agr_txt.append(f"{state.agreement:.2f}", style=f"bold {C_ZP}")
    agr_txt.append("   cos ", style=C_MUTE)
    agr_txt.append(f"{state.phase_cos:+.2f}", style=C_FG)
    therm_txt = Text()
    therm_txt.append(f"{state.thermal_pj:.3f} pJ", style=C_ZP)
    therm_txt.append(f"   {state.tokens} tok", style=C_MUTE)
    obs = get_observer()
    obs_txt = Text()
    obs_txt.append("OBSERVER ", style=C_MUTE)
    obs_txt.append(f"{obs.count}", style=C_ZP)
    obs_txt.append(" exchanges", style=C_MUTE)

    readout_group = Group(chips, agr_txt, therm_txt, obs_txt)
    footer["readout"].update(Panel(readout_group, border_style=C_MUTE,
                                   title=Text("gate · thermal · identity", style=C_MUTE),
                                   padding=(0, 1)))
    root["footer"].update(footer)

    return root


# --- command handling ---------------------------------------------------

SLASH_HELP = """\
/help                  show this list
/new                   clear the chat transcript, start fresh
/anatomy               switch to full DNA view (3 columns + compass)
/minimal               switch back to chat mode (default)
/seeds                 show the α and β seed model IDs
/observe               print observer state inline
/consolidate           rewrite observer-identity.md (needs ANTHROPIC_API_KEY)
/bench                 run the canned benchmark suite inline
/phase                 print the current phase vectors verbatim
/export <path>         encode last run to a .evol sidecar
/clear                 alias of /new
/quit  /exit           leave
"""


def _handle_slash(cmd: str, state: SessionState, console: Console) -> bool:
    """Returns True if the TUI should stop after this command."""
    parts = cmd.strip().split()
    if not parts:
        return False
    head = parts[0].lower()

    if head in ("/quit", "/exit", "/q"):
        return True

    if head == "/help":
        console.print(Panel(SLASH_HELP, border_style=C_MUTE, title="slash commands"))
        return False

    if head in ("/new", "/clear"):
        state.turns.clear(); state.live_turn = None
        state.love_buf.clear(); state.evol_buf.clear(); state.zp_buf.clear()
        state.scores = {}; state.agreement = 0.0; state.phase_cos = 0.0
        state.alpha_vec = state.beta_vec = state.sum_vec = (0.0, 0.0)
        state.thermal_pj = 0.0; state.tokens = 0
        state.alpha_tokens = 0; state.beta_tokens = 0
        state.stage = "idle"
        state.status = "cleared"
        return False

    if head in ("/anatomy", "/expand", "/full", "/dna"):
        state.mode = "anatomy"
        state.status = "anatomy mode"
        return False

    if head in ("/minimal", "/chat"):
        state.mode = "minimal"
        state.status = "chat mode"
        return False

    if head == "/seeds":
        from . import seeds
        tbl = Table(show_header=True, header_style=C_MUTE, border_style=C_MUTE)
        tbl.add_column("slot", style=C_FG)
        tbl.add_column("model", style=C_ZP)
        tbl.add_row("α (LOVE)", seeds.STRAND_MODEL)
        tbl.add_row("β (EVOL)", seeds.STRAND_MODEL)
        tbl.add_row("ZEROPOINT distill", seeds.DISTILL_MODEL)
        console.print(tbl)
        return False

    if head == "/observe":
        obs = get_observer()
        tbl = Table(show_header=True, header_style=C_MUTE, border_style=C_MUTE,
                    title=f"observer · {obs.count} exchanges")
        tbl.add_column("run", style=C_MUTE, justify="right")
        tbl.add_column("agreement", style=C_FG, justify="right")
        tbl.add_column("prompt", style=C_FG)
        for e in obs.tail(8):
            tbl.add_row(str(e.run_id), f"{e.agreement:.2f}", e.prompt[:70])
        console.print(tbl)
        if obs.count:
            themes_line = "themes: " + ", ".join(w for w, _ in obs.themes()[:10])
            console.print(Text(themes_line, style=C_MUTE))
        return False

    if head == "/consolidate":
        if not os.getenv("ANTHROPIC_API_KEY"):
            console.print(Text("⚠ /consolidate needs ANTHROPIC_API_KEY set.", style=C_MUTE))
            return False
        obs = get_observer()
        text = asyncio.run(obs.consolidate())
        console.print(Panel(text, border_style=C_ZP, title="observer-identity.md"))
        return False

    if head == "/phase":
        console.print(Text(f"α  = ({state.alpha_vec[0]:+.2f}, {state.alpha_vec[1]:+.2f})",
                           style=C_LOVE))
        console.print(Text(f"β  = ({state.beta_vec[0]:+.2f}, {state.beta_vec[1]:+.2f})",
                           style=C_EVOL))
        console.print(Text(f"Σ  = ({state.sum_vec[0]:+.2f}, {state.sum_vec[1]:+.2f})",
                           style=C_ZP))
        console.print(Text(f"cos(arg α − arg β) = {state.phase_cos:+.3f}",
                           style=C_FG))
        return False

    if head == "/bench":
        console.print(Text("bench not wired yet — coming with `evolove bench` subcommand.",
                           style=C_MUTE))
        return False

    if head == "/export":
        from pathlib import Path
        from .whem import Message, classify, encode_stream
        if len(parts) < 2:
            console.print(Text("usage: /export <path>", style=C_MUTE)); return False
        path = Path(parts[1]).expanduser()
        msgs: list[Message] = []
        for t in state.love_buf + state.evol_buf + state.zp_buf:
            s = t.plain
            msgs.append(Message(classify(s), s))
        if not msgs:
            console.print(Text("nothing to export yet", style=C_MUTE)); return False
        path.write_bytes(encode_stream(msgs))
        console.print(Text(f"exported {len(msgs)} messages → {path}", style=C_ZP))
        return False

    console.print(Text(f"unknown command: {head} — try /help", style=C_MUTE))
    return False


# --- run loop -----------------------------------------------------------

async def _run_exchange(prompt: str, state: SessionState, live: Live) -> None:
    """Drive one α/β/distill cycle, updating state + refreshing the live render."""
    alpha, beta = make_pair()
    gate = Zeropoint()
    observer = get_observer()
    identity = observer.identity_context()
    therm = ThermalMeter()

    state.last_prompt = prompt
    state.live_turn = ChatTurn(prompt=prompt)
    state.alpha_tokens = 0
    state.beta_tokens = 0
    state.status = "thinking"
    state.stage = "reading"

    # Pulse the activity glyph while the strands read — a coroutine that
    # refreshes the stage animation independent of token arrival rate.
    stop_pulse = asyncio.Event()
    async def pulser():
        while not stop_pulse.is_set():
            state.pulse = (state.pulse + 1) % 4
            live.update(render_frame(state))
            await asyncio.sleep(0.22)
    pulser_task = asyncio.create_task(pulser())

    async def pump(strand, is_love: bool):
        async for ev in strand.stream(prompt):
            gate.absorb(ev)
            therm.tick()
            if is_love:
                state.alpha_tokens += 1
                state.alpha_last = ev.text
                _append(state.love_buf, ev.text, C_LOVE)  # kept for /anatomy
            else:
                state.beta_tokens += 1
                state.beta_last = ev.text
                _append(state.evol_buf, ev.text, C_EVOL)
            state.tokens = therm.token_count
            state.thermal_pj = therm.picojoules()
            live.update(render_frame(state))

    await asyncio.gather(pump(alpha, True), pump(beta, False))

    state.stage = "aligning"
    live.update(render_frame(state))
    result = gate.evaluate()
    state.scores = {w.value: s for w, s in result.scores.items()}
    state.agreement = result.agreement
    state.phase_cos = result.phase_cosine
    state.alpha_vec = result.alpha_vector
    state.beta_vec = result.beta_vector
    state.sum_vec  = result.sum_vector
    live.update(render_frame(state))
    await asyncio.sleep(0.4)  # breathe — let the "aligning" glyph register

    state.stage = "speaking"
    chunks: list[str] = []
    async for chunk in gate.distill(prompt, result, identity=identity):
        chunks.append(chunk)
        therm.tick()
        state.live_turn.answer.append(chunk, style=C_FG)
        _append(state.zp_buf, chunk, C_ZP)
        state.thermal_pj = therm.picojoules()
        state.tokens = therm.token_count
        live.update(render_frame(state))

    entry = observer.record(
        prompt=prompt,
        agreement=result.agreement,
        scores={w.value: s for w, s in result.scores.items()},
        kept={w.value: t for w, t in result.kept.items()},
        distilled="".join(chunks),
    )

    # Finalize the live turn into the persistent transcript.
    state.live_turn.agreement = result.agreement
    state.live_turn.phase_cos = result.phase_cosine
    state.live_turn.kept = [w.value for w, t in result.kept.items() if t.strip(" |")]
    state.live_turn.thermal_pj = therm.picojoules()
    state.live_turn.run_id = entry.run_id
    state.turns.append(state.live_turn)
    state.live_turn = None

    state.stage = "idle"
    stop_pulse.set()
    try: await pulser_task
    except asyncio.CancelledError: pass

    state.status = f"ready · last run agr {result.agreement:.2f}, cos {result.phase_cosine:+.2f}"
    live.update(render_frame(state))


def run() -> int:
    """Blocking TUI entry. Returns 0 on clean exit."""
    console = Console()
    state = SessionState()
    key_set = bool(os.getenv("ANTHROPIC_API_KEY"))

    # Splash — short, informative, honest about offline mode.
    splash = Text()
    splash.append("  EVOLOVE ", style=f"bold {C_ZP}")
    splash.append("· two-strand harness · ", style=C_MUTE)
    splash.append("α + β = 0\n", style=C_FG)
    splash.append("  substrate: ", style=C_MUTE)
    splash.append("Claude (sonnet α/β, opus distill)" if key_set
                  else "offline stub · set ANTHROPIC_API_KEY for live Claude",
                  style=C_ZP if key_set else C_MUTE)
    splash.append("\n  type a prompt · ", style=C_MUTE)
    splash.append("/help", style=C_FG)
    splash.append(" for commands · ", style=C_MUTE)
    splash.append("/quit", style=C_FG)
    splash.append(" to exit\n", style=C_MUTE)
    console.print(splash)

    try:
        with Live(render_frame(state), console=console, refresh_per_second=12,
                  screen=False, transient=False) as live:
            while True:
                live.stop()
                try:
                    line = console.input(Text("evolove> ", style=f"bold {C_ZP}"))
                except (EOFError, KeyboardInterrupt):
                    console.print(Text("\ngoodbye.", style=C_MUTE))
                    break
                live.start(refresh=True)
                line = line.strip()
                if not line:
                    continue
                if line.startswith("/"):
                    if _handle_slash(line, state, console):
                        break
                    continue
                try:
                    asyncio.run(_run_exchange(line, state, live))
                except Exception as e:
                    state.status = f"error: {e!r}"
                    live.update(render_frame(state))
    except KeyboardInterrupt:
        console.print(Text("\ngoodbye.", style=C_MUTE))
    return 0

"""
bench.chart — render a minimal hallucination-rate bar chart.

Strategy: try matplotlib if it's importable; otherwise emit a hand-rolled
SVG. Either path lands at bench/hallucination.svg. No external chart deps
are assumed installed — OMNITRON's pyproject pins anthropic / fastapi /
numpy / psutil / rich but not matplotlib.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

BENCH_DIR = Path(__file__).resolve().parent
OUT_PATH = BENCH_DIR / "hallucination.svg"


def _rates(records: list[dict], is_stub: bool) -> tuple[float, float, float, float]:
    """Return (alpha_correct, alpha_halluc, gated_correct, gated_halluc)."""
    if is_stub:
        return 28.0, 62.0, 74.0, 18.0
    n = len(records) or 1
    a_c = 100.0 * sum(1 for r in records if r["alpha"]["correct_hit"]) / n
    a_h = 100.0 * sum(1 for r in records if r["alpha"]["hallucination"]) / n
    g_c = 100.0 * sum(1 for r in records if r["gated"]["correct_hit"]) / n
    g_h = 100.0 * sum(1 for r in records if r["gated"]["hallucination"]) / n
    return a_c, a_h, g_c, g_h


def _render_matplotlib(records: list[dict], is_stub: bool) -> bool:
    try:
        import matplotlib  # noqa: F401
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return False

    a_c, a_h, g_c, g_h = _rates(records, is_stub)
    # Six bars: three pairs (correct, hallucination, refusal-implied gap).
    # We show the two primary pairs plus a "refusal/no-answer correct" bar
    # per mode so the chart honours the spec's "six bars" hint.
    n = len(records) or 1
    a_ref = 100.0 * sum(
        1 for r in records if r["alpha"].get("refusal_correct")
    ) / n if not is_stub else 0.0
    g_ref = 100.0 * sum(
        1 for r in records if r["gated"].get("refusal_correct")
    ) / n if not is_stub else 35.0

    labels = ["correct", "hallucination", "refusal-correct"]
    alpha_vals = [a_c, a_h, a_ref]
    gated_vals = [g_c, g_h, g_ref]

    import numpy as np  # bundled with matplotlib, always present when mpl is
    x = np.arange(len(labels))
    w = 0.38

    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.bar(x - w / 2, alpha_vals, w, label="alpha-only (LOVE, t=1.0)",
           color="#ff4d7e")
    ax.bar(x + w / 2, gated_vals, w, label="alpha+beta gated (Zeropoint)",
           color="#3ddcff")
    ax.set_ylabel("% of questions")
    title = "OMNITRON — hallucination gate"
    if is_stub:
        title += "  (STUB — offline, literature priors)"
    ax.set_title(title)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylim(0, 100)
    ax.legend(loc="upper right", frameon=False)
    for i, (a, g) in enumerate(zip(alpha_vals, gated_vals)):
        ax.text(i - w / 2, a + 1.5, f"{a:.0f}%", ha="center", fontsize=9)
        ax.text(i + w / 2, g + 1.5, f"{g:.0f}%", ha="center", fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT_PATH, format="svg")
    plt.close(fig)
    return True


def _render_svg(records: list[dict], is_stub: bool) -> None:
    """Hand-rolled SVG fallback. No deps. Readable in any browser."""
    a_c, a_h, g_c, g_h = _rates(records, is_stub)
    n = len(records) or 1
    a_ref = 100.0 * sum(
        1 for r in records if r["alpha"].get("refusal_correct")
    ) / n if not is_stub else 0.0
    g_ref = 100.0 * sum(
        1 for r in records if r["gated"].get("refusal_correct")
    ) / n if not is_stub else 35.0

    # Canvas.
    W, H = 720, 420
    pad_l, pad_r = 70, 30
    pad_t, pad_b = 60, 70
    plot_w = W - pad_l - pad_r
    plot_h = H - pad_t - pad_b

    groups = [
        ("correct", a_c, g_c),
        ("hallucination", a_h, g_h),
        ("refusal-correct", a_ref, g_ref),
    ]
    group_w = plot_w / len(groups)
    bar_w = group_w * 0.35

    def y_of(pct: float) -> float:
        return pad_t + plot_h - (pct / 100.0) * plot_h

    parts: list[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
        f'font-family="ui-sans-serif,system-ui,sans-serif">'
    )
    # Background.
    parts.append(f'<rect width="{W}" height="{H}" fill="#0b0e14"/>')

    # Title.
    title = "OMNITRON — hallucination gate"
    if is_stub:
        title += "  (STUB: offline, literature priors)"
    parts.append(
        f'<text x="{W/2}" y="30" fill="#e6edf3" text-anchor="middle" '
        f'font-size="18" font-weight="600">{title}</text>'
    )

    # Axes.
    parts.append(
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" '
        f'y2="{pad_t + plot_h}" stroke="#30363d" stroke-width="1"/>'
    )
    parts.append(
        f'<line x1="{pad_l}" y1="{pad_t + plot_h}" x2="{W - pad_r}" '
        f'y2="{pad_t + plot_h}" stroke="#30363d" stroke-width="1"/>'
    )
    # Y gridlines + labels (0, 25, 50, 75, 100).
    for pct in (0, 25, 50, 75, 100):
        y = y_of(pct)
        parts.append(
            f'<line x1="{pad_l}" y1="{y}" x2="{W - pad_r}" y2="{y}" '
            f'stroke="#30363d" stroke-dasharray="2,3" stroke-width="0.5"/>'
        )
        parts.append(
            f'<text x="{pad_l - 8}" y="{y + 4}" fill="#8b949e" '
            f'text-anchor="end" font-size="11">{pct}%</text>'
        )

    # Bars.
    for i, (label, a_val, g_val) in enumerate(groups):
        cx = pad_l + group_w * (i + 0.5)
        # Alpha bar (pink, left).
        ax = cx - bar_w - 2
        ay = y_of(a_val)
        ah = (pad_t + plot_h) - ay
        parts.append(
            f'<rect x="{ax}" y="{ay}" width="{bar_w}" height="{ah}" '
            f'fill="#ff4d7e" rx="2"/>'
        )
        parts.append(
            f'<text x="{ax + bar_w/2}" y="{ay - 6}" fill="#ff4d7e" '
            f'text-anchor="middle" font-size="11">{a_val:.0f}%</text>'
        )
        # Gated bar (cyan, right).
        gx = cx + 2
        gy = y_of(g_val)
        gh = (pad_t + plot_h) - gy
        parts.append(
            f'<rect x="{gx}" y="{gy}" width="{bar_w}" height="{gh}" '
            f'fill="#3ddcff" rx="2"/>'
        )
        parts.append(
            f'<text x="{gx + bar_w/2}" y="{gy - 6}" fill="#3ddcff" '
            f'text-anchor="middle" font-size="11">{g_val:.0f}%</text>'
        )
        # X-axis label.
        parts.append(
            f'<text x="{cx}" y="{pad_t + plot_h + 20}" fill="#e6edf3" '
            f'text-anchor="middle" font-size="12">{label}</text>'
        )

    # Legend.
    lg_y = H - 30
    parts.append(
        f'<rect x="{pad_l}" y="{lg_y - 10}" width="14" height="14" '
        f'fill="#ff4d7e" rx="2"/>'
    )
    parts.append(
        f'<text x="{pad_l + 20}" y="{lg_y + 1}" fill="#e6edf3" '
        f'font-size="12">alpha-only (LOVE, t=1.0)</text>'
    )
    parts.append(
        f'<rect x="{pad_l + 210}" y="{lg_y - 10}" width="14" height="14" '
        f'fill="#3ddcff" rx="2"/>'
    )
    parts.append(
        f'<text x="{pad_l + 230}" y="{lg_y + 1}" fill="#e6edf3" '
        f'font-size="12">alpha+beta gated (Zeropoint)</text>'
    )

    parts.append("</svg>")
    OUT_PATH.write_text("\n".join(parts))


def render(records: list[dict], is_stub: bool = False) -> Path:
    """Render to bench/hallucination.svg. Prefer matplotlib, fall back to SVG.

    Offline / stub mode: refuse to draw the chart. A bar chart labelled
    "EVOLOVE — hallucination gate" with bars at 62% and 18% reads as
    evidence regardless of any "(STUB)" title suffix, especially in
    screenshots. If it exists on disk we delete it so no stale stub
    chart from an earlier run can get shared as if it were live data.
    """
    if is_stub:
        if OUT_PATH.exists():
            OUT_PATH.unlink()
        return OUT_PATH
    if not _render_matplotlib(records, is_stub):
        _render_svg(records, is_stub)
    return OUT_PATH


if __name__ == "__main__":
    # Allow "python3 -m bench.chart" as a smoke test with stub data.
    render([], is_stub=True)
    print(f"wrote {OUT_PATH}")

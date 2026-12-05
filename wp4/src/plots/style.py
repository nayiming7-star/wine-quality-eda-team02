"""Unified figure style for the project (mirrors the WP5.1 style sheet).

Colour palette: Okabe-Ito (colour-blind safe), no other saturated colours.
Canvas: single column 8.6 cm, double column 16.6 cm, height <= 11 cm.
Typography: title 10 pt, axis label 9 pt, tick 8 pt.
Every figure carries its own sample size and statistical note so that it can
be read without the text.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

CM = 1 / 2.54
SINGLE = 8.6 * CM          # 8.6 cm
DOUBLE = 16.6 * CM         # 16.6 cm
MAX_H = 11.0 * CM          # 11 cm
DPI = 300

# --- Okabe-Ito palette, semantic assignments -------------------------------
PALETTE = {
    "primary": "#0072B2",   # high tier, main series
    "contrast": "#D55E00",  # low tier, negatives / warnings
    "third": "#009E73",     # mid tier, third series
    "fourth": "#CC79A7",    # molecular SO2
    "accent": "#E69F00",    # annotation lines, thresholds
    "band": "#56B4E9",      # background bands, reference ranges
    "grey": "#7F7F7F",      # baselines, zero lines
}
TIER_COLORS = {"low": PALETTE["contrast"], "mid": PALETTE["third"], "high": PALETTE["primary"]}


def apply() -> None:
    """Install the rcParams used by every figure in the project."""
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
            "font.size": 8,
            "axes.titlesize": 10,
            "axes.titleweight": "bold",
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 7.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.6,
            "axes.axisbelow": True,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "grid.linestyle": "--",
            "grid.linewidth": 0.5,
            "grid.color": "#BBBBBB",
            "grid.alpha": 0.3,
            "figure.facecolor": "white",
            "figure.dpi": 120,
            "savefig.facecolor": "white",
            "savefig.dpi": DPI,
            # exact canvas: the width must stay 16.6 cm, so no tight-bbox expansion
            "savefig.bbox": None,
            "savefig.pad_inches": 0.02,
            "axes.prop_cycle": mpl.cycler(
                color=[
                    PALETTE["primary"],
                    PALETTE["contrast"],
                    PALETTE["third"],
                    PALETTE["fourth"],
                    PALETTE["accent"],
                ]
            ),
        }
    )


def diverging() -> LinearSegmentedColormap:
    """Two-hue diverging map (negative = orange, positive = blue)."""
    return LinearSegmentedColormap.from_list(
        "okabe_div", [PALETTE["contrast"], "#F7F7F7", PALETTE["primary"]]
    )


def sequential() -> LinearSegmentedColormap:
    """Light-to-primary sequential map."""
    return LinearSegmentedColormap.from_list("okabe_seq", ["#F7F7F7", PALETTE["primary"]])


def save(fig: mpl.figure.Figure, path: str | Path) -> Path:
    """Save a finished figure at 300 dpi on a white background."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
    return path


def footnote(fig: mpl.figure.Figure, text: str, y: float = 0.005) -> None:
    """Add the standalone-readability note (n, method, CI definition)."""
    fig.text(0.01, y, text, ha="left", va="bottom", fontsize=6.5, color="#444444")


def fmt_p(p: float) -> str:
    """Compact p-value formatting used in annotations and captions."""
    if p < 1e-15:
        return "p < 1e-15"
    if p < 1e-3:
        return f"p = {p:.1e}"
    return f"p = {p:.3f}"

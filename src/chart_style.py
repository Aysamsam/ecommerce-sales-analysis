"""One consistent chart style for every figure in the project."""
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "images"

BLUE = "#257de0"        # main series colour
ORANGE = "#f47230"      # second series (only when comparing two things)
GREY = "#c8c8c8"        # de-emphasised bars
TEXT = "#191919"
TEXT_2 = "#666666"

# Light-to-dark single-hue ramp for heatmaps (more = darker)
BLUES = LinearSegmentedColormap.from_list(
    "blues", ["#f4f8fe", "#cce3fd", "#84b9f3", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
)


def apply_style() -> None:
    plt.rcParams.update({
        "figure.figsize": (10, 5),
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "font.size": 11,
        "text.color": TEXT,
        "axes.labelcolor": TEXT_2,
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 14,
        "axes.edgecolor": "#d9d9d9",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": "#ececec",
        "grid.linewidth": 0.8,
        "xtick.color": TEXT_2,
        "ytick.color": TEXT_2,
        "legend.frameon": False,
    })


def save(fig, name: str) -> None:
    """Save a figure into images/ so the README can show it."""
    IMAGES.mkdir(exist_ok=True)
    fig.savefig(IMAGES / f"{name}.png", facecolor="white")


def money(x, _pos=None) -> str:
    """Axis formatter: 1500000 -> £1.5M, 25000 -> £25K."""
    if abs(x) >= 1e6:
        return f"£{x / 1e6:.1f}M"
    if abs(x) >= 1e3:
        return f"£{x / 1e3:.0f}K"
    return f"£{x:.0f}"

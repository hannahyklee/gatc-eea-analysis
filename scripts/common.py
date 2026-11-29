"""Shared paths and style for the plotting scripts. Run scripts from the repo's analysis/ folder."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results" / "analysis_queries"
FIGURES = ROOT / "results" / "figures"
FIGURES.mkdir(exist_ok=True)

CATEGORIES = [  # (BigQuery value, label, color)
    ("PROHIBITED_PRACTICES", "Prohibited practices", "#2a78d6"),
    ("EDITORIAL_AND_TECHNICAL", "Editorial & technical", "#eb6834"),
    ("RESTRICTED_CONTENT_AND_FEATURES", "Restricted content & features", "#1baf7a"),
    ("PROHIBITED_CONTENT", "Prohibited content", "#eda100"),
]

def column_style():
    """Single-column figure style for a two-column paper (~3.4 in wide)."""
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7})

def top_legend(ax, ncol=2, **kw):
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncol=ncol, fontsize=6.5,
              frameon=False, columnspacing=1.0, borderaxespad=0, **kw)

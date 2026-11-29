"""Days from last shown to first listed, for ads newly listed during collection, by category.
Input: results/analysis_queries/query_6.csv   Output: figures/listing_delay.png"""
import pandas as pd
from matplotlib.ticker import FuncFormatter
from common import plt, RESULTS, FIGURES, CATEGORIES, column_style, top_legend

column_style()
df = pd.read_csv(RESULTS / "query_6.csv")
df = df[df.delay < 180]   # the query stops at 180 days

fig, ax = plt.subplots(figsize=(3.4, 2.3))
for key, label, color in CATEGORIES:
    s = df[df.violation_category == key].set_index("delay").ads.reindex(range(0, 180), fill_value=0)
    ax.plot(s.index, s.values, color=color, linewidth=1.2,
            label=label.replace(" & features", ""))
ax.set_yscale("log")
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v/1e3:g}K" if v >= 1e3 else f"{v:g}"))
ax.set_xlim(0, 180); ax.set_xticks([0, 30, 60, 90, 120, 150, 180])
ax.set_xlabel("Days from last shown to first listed")
ax.set_ylabel("Newly listed ads (log scale)")
ax.grid(alpha=0.3)
top_legend(ax, ncol=2, handlelength=1.5)
fig.tight_layout()
fig.savefig(FIGURES / "listing_delay.png", dpi=300, bbox_inches="tight")

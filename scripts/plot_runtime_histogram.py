"""Run time of removed ads (reliable window), 1-60 days, by violation category.
Two panels for a full-width figure*: (a) stacked counts, (b) per category on a log scale.
Input: results/analysis_queries/query_4.csv   Output: figures/hist_window.png"""
import pandas as pd
from matplotlib.ticker import FuncFormatter
from common import plt, RESULTS, FIGURES, CATEGORIES

df = pd.read_csv(RESULTS / "query_4.csv")
xs = list(range(1, 61))
counts = {k: df[df.violation_category == k].set_index("run_days").ads.reindex(xs, fill_value=0)
          for k, _, _ in CATEGORIES}
kfmt = FuncFormatter(lambda v, _: (f"{v/1e6:g}M" if v >= 1e6 else f"{v/1e3:g}K") if v else "0")

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"wspace": 0.25})

bottom = pd.Series(0, index=xs)
for key, label, color in CATEGORIES:
    a1.bar(xs, counts[key], bottom=bottom, width=0.9, color=color, linewidth=0, label=label)
    bottom = bottom + counts[key]
a1.set_ylabel("Number of ads")
a1.yaxis.set_major_formatter(kfmt)
a1.set_title("(a) Stacked", loc="left", fontsize=11)

for key, label, color in CATEGORIES:
    a2.plot(xs, counts[key], color=color, linewidth=2)
a2.set_yscale("log")
a2.set_ylabel("Number of ads (log scale)")
a2.yaxis.set_major_formatter(kfmt)
a2.set_title("(b) By category, log scale", loc="left", fontsize=11)

for ax in (a1, a2):
    ax.set_xlim(0, 61); ax.set_xticks([0, 10, 20, 30, 40, 50, 60])
    ax.set_xlabel("Run time (days)")
    ax.grid(axis="y", color="#d9d9d9", linewidth=0.8); ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

h, l = a1.get_legend_handles_labels()
fig.legend(h, l, loc="lower center", bbox_to_anchor=(0.5, 0.98), ncol=4, frameon=False, fontsize=10)
fig.savefig(FIGURES / "hist_window.png", dpi=300, bbox_inches="tight", facecolor="white")

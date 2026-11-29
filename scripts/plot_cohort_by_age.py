"""Status of tracked new ads by days since first observed.
Input: results/analysis_queries/query_9.csv   Output: figures/cohort_by_age.png"""
import pandas as pd
from common import plt, RESULTS, FIGURES, column_style, top_legend

column_style()
df = pd.read_csv(RESULTS / "query_9.csv")
df = df[df.age_days <= 15]   # older ages rest on a single cohort

fig, ax = plt.subplots(figsize=(3.4, 2.2))
ax.plot(df.age_days, df.pct_stopped, "o-", color="tab:blue", markersize=2.5, linewidth=1.2,
        label="Stopped serving (still listed)")
ax.plot(df.age_days, df.pct_left_live, "s-", color="tab:orange", markersize=2.5, linewidth=1.2,
        label="Left the live table")
ax.plot(df.age_days, df.pct_removed, "^-", color="tab:red", markersize=2.5, linewidth=1.2,
        label="Listed as removed")
ax.set_xlim(-0.5, 15.5); ax.set_xticks(range(0, 16, 3))
ax.set_ylim(0, 65)
ax.set_xlabel("Days since first observed")
ax.set_ylabel("Share of new ads (%)")
ax.grid(alpha=0.3)
top_legend(ax, ncol=2, handlelength=1.8)
fig.tight_layout()
fig.savefig(FIGURES / "cohort_by_age.png", dpi=300, bbox_inches="tight")

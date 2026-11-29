"""Removed ads and median run time by month first shown, with the reliable window shaded.
Input: results/analysis_queries/a_removed_by_month.csv   Output: figures/retention_window.png"""
import pandas as pd
import matplotlib.dates as mdates
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter
from common import plt, RESULTS, FIGURES, column_style

column_style()
df = pd.read_csv(RESULTS / "a_removed_by_month.csv")
df["month"] = pd.to_datetime(df["first_month"] + "-01")
win_start, win_end = pd.Timestamp("2025-10-18"), pd.Timestamp("2026-07-31")

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(3.4, 3.4), sharex=True)
for ax in (ax1, ax2):
    ax.axvspan(win_start, win_end, color="0.9", zorder=0)
    ax.grid(alpha=0.3)

ax1.bar(df["month"], df["ads"], width=22, color="tab:blue")
ax1.set_ylabel("Removed ads")
ax1.yaxis.set_major_formatter(FuncFormatter(
    lambda v, _: f"{v/1e6:.1f}M" if v >= 1e6 else (f"{v/1e3:.0f}K" if v else "0")))

ax2.plot(df["month"], df["median_run"], "o-", color="tab:orange", markersize=2)
ax2.set_yscale("log")
ax2.set_ylabel("Median run time\n(days, log scale)")
ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax2.set_ylim(1, 2500)
ax2.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1]))
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax2.set_xlabel("Month first shown")

handles = [Patch(color="tab:blue", label="Removed ads"),
           Line2D([], [], color="tab:orange", marker="o", markersize=2, label="Median run time"),
           Patch(color="0.9", label="Reliable window")]
ax1.legend(handles=handles, loc="lower left", bbox_to_anchor=(0, 1.02), ncol=3, fontsize=6.5,
           frameon=False, handlelength=1.2, handletextpad=0.4, columnspacing=1.0, borderaxespad=0)
fig.tight_layout()
fig.savefig(FIGURES / "retention_window.png", dpi=300, bbox_inches="tight")

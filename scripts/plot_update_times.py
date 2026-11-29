"""Time of day Google last updated the removed table before each of our 20:00 UTC snapshots.
Input: results/analysis_queries/b_snapshot_update_times.csv   Output: figures/removed_table_updates.png"""
import pandas as pd
import matplotlib.dates as mdates
from common import plt, RESULTS, FIGURES, column_style, top_legend

column_style()
df = pd.read_csv(RESULTS / "b_snapshot_update_times.csv")
df["snap"] = pd.to_datetime(df["snapshot_date"])
df["mod"] = pd.to_datetime(df["removed_modified"].str.replace(" UTC", ""))
df["hour"] = df["mod"].dt.hour + df["mod"].dt.minute / 60
df["fresh"] = df["mod"].dt.normalize() == df["snap"]

fresh = df[df.fresh]
stale = df[~df.fresh]
# Updates first seen by a later snapshot but made on an earlier day (i.e. after that day's run)
late = stale.drop_duplicates("mod")
late = late[~late["mod"].isin(fresh["mod"])]

fig, ax = plt.subplots(figsize=(3.4, 2.3))
ax.plot(fresh["snap"], fresh["hour"], "o", color="tab:blue", markersize=3.5, label="Table updated")
ax.plot(late["mod"].dt.normalize(), late["hour"], "o", mfc="none", color="tab:blue",
        markersize=3.5, label="Updated after snapshot")
ax.plot(stale["snap"], [21.5] * len(stale), "x", color="tab:red", markersize=4, label="No update")
ax.axhline(20, color="gray", linestyle="--", linewidth=1, label="Snapshot (20:00)")

ax.set_ylim(11, 22.5)
ax.set_yticks([12, 16, 20])
ax.set_yticklabels(["12:00", "16:00", "20:00"])
ax.set_ylabel("Update time (UTC)")
ax.xaxis.set_major_locator(mdates.DayLocator(bymonthday=[11, 15, 19, 23, 27]))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %-d"))
ax.set_xlabel("Snapshot date")
ax.grid(alpha=0.3)
top_legend(ax, ncol=2, handletextpad=0.3)
fig.tight_layout()
fig.savefig(FIGURES / "removed_table_updates.png", dpi=300, bbox_inches="tight")

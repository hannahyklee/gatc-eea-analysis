# Removed-ads analyses

BigQuery SQL for the removed-ads analyses. This directory is separate from the existing `sql/analysis/` and `sql/snapshot/` directories. Each file contains one read-only GoogleSQL query. Set the BigQuery processing location to `US`.

| File | Purpose | Inputs |
| --- | --- | --- |
| `01_public_table_update_time.sql` | Check the public removed table update time for the historical availability comparison | Public dataset metadata |
| `02_public_table_absence_by_age.sql` | Compare a frozen November 15 removed-ads snapshot with the later public table in 30-day age bins | Frozen removed table; public removed table |
| `03_public_table_absence_by_last_shown.sql` | Examine the same comparison by exact last-shown date near one year | Frozen removed table; public removed table |
| `04_duration_standardized_by_first_shown_month.sql` | Compare short observed durations across three removal reasons after standardizing first-shown month | Frozen removed table; derived `ad_lifecycle_20261115` table |
| `05_removed_ads_without_live_snapshot.sql` | Summarize removed ads not captured in the live-ad cohort by reason, observed duration, and listing delay | `cmsc614-ads.gatc.removed_log`; `cmsc614-ads.gatc.cohort` |

The first three queries were used for the November 30, 2026 availability experiment. At that time, the public removed table was last updated on November 25, 2026. That table changes over time, so rerunning these queries later does **not** reproduce the historical comparison unless the November 25 version has been archived. `01` reports the update time of the current table, not necessarily that historical time.

`04` was executed on December 1, 2026. It depends on the preexisting `ad_lifecycle_20261115` table, whose creation SQL is not included here. `05` was used for the 1,058-ad analysis with the November 28, 2026 cutoff. Ads with multiple removal reasons contribute to more than one reason row, so the reason counts may sum above the overall count.

The fully qualified source table names are kept in each query. Choose a billing project with access to those tables before running a query.

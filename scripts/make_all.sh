#!/bin/sh
# Regenerate every figure from the CSVs in results/.
cd "$(dirname "$0")"
for s in plot_retention_window plot_update_times plot_runtime_histogram plot_listing_delay plot_cohort_by_age; do
  python3 "$s.py" && echo "ok: $s"
done

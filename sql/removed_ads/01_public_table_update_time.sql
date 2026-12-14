-- BigQuery Standard SQL; location US. Read-only.
-- Historical comparison ran 2026-11-30 against the public table last updated 2026-11-25.
-- The public comparison table is mutable; rerunning now may produce different values.

-- 1. Confirm the comparison table's update time.
SELECT
  table_id,
  TIMESTAMP_MILLIS(last_modified_time) AS last_modified_at
FROM `bigquery-public-data.google_ads_transparency_center.__TABLES__`
WHERE table_id = 'removed_creative_stats';

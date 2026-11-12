-- captures_setup.sql
-- Run once in the BigQuery console (location US). One row per capture attempt.

CREATE TABLE IF NOT EXISTS gatc.captures (
  creative_id         STRING,
  capture_ts          TIMESTAMP,
  capture_date        DATE,
  status              STRING,          -- 'ok' or 'error'
  error               STRING,
  ad_format_type      STRING,
  variations_expected INT64,
  variations_captured INT64,
  gcs_prefix          STRING,
  screenshot_sha256   ARRAY<STRING>
)
PARTITION BY capture_date
CLUSTER BY creative_id;
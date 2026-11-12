-- gatc_setup.sql
-- RUN ONCE, manually, in the BigQuery console (query editor location must be US).
-- Creates the dataset and the four tables the daily script writes to.

CREATE SCHEMA IF NOT EXISTS gatc OPTIONS (location = 'US');

-- One row per daily run: records when the public tables were last refreshed,
-- so a late or skipped upstream refresh is visible later.
CREATE TABLE IF NOT EXISTS gatc.snapshot_log (
  snapshot_date    DATE,
  run_ts           TIMESTAMP,
  live_modified    TIMESTAMP,
  removed_modified TIMESTAMP,
  live_rows        INT64,
  removed_rows     INT64
);

-- Every ad ever seen in removed_creative_stats, stamped with the first day WE saw it there.
-- Rows from the very first run are the baseline (is_baseline = TRUE), not new removals.
CREATE TABLE IF NOT EXISTS gatc.removed_log (
  creative_id             STRING,
  creative_page_url       STRING,
  first_seen_removed_date DATE,
  is_baseline             BOOL,
  first_shown             DATE,
  last_shown              DATE,
  disapproval ARRAY<STRUCT<
    removal_reason STRING,
    violation_category STRING,
    use_of_automated_means BOOL,
    removal_location ARRAY<STRING>,
    decision_type STRING>>,
  audience_selection_approach_info STRUCT<
    demographic_info STRING,
    geo_location STRING,
    contextual_signals STRING,
    customer_lists STRING,
    topics_of_interest STRING>
)
CLUSTER BY creative_id;

-- Live ads first shown on/after the study start date, added the first day we see them.
CREATE TABLE IF NOT EXISTS gatc.cohort (
  creative_id                    STRING,
  creative_page_url              STRING,
  first_observed_date            DATE,
  first_shown                    DATE,
  regions                        ARRAY<STRING>,
  advertiser_id                  STRING,
  advertiser_disclosed_name      STRING,
  advertiser_legal_name          STRING,
  advertiser_location            STRING,
  advertiser_verification_status STRING,
  ad_format_type                 STRING,
  ad_funded_by                   STRING,
  topic                          STRING,
  is_funded_by_google_ad_grants  BOOL,
  audience_selection_approach_info STRUCT<
    demographic_info STRING,
    geo_location STRING,
    contextual_signals STRING,
    customer_lists STRING,
    topics_of_interest STRING>
)
CLUSTER BY creative_id;

-- One row per cohort ad per day.
CREATE TABLE IF NOT EXISTS gatc.cohort_daily (
  snapshot_date    DATE,
  creative_id      STRING,
  in_live_table    BOOL,
  last_shown       DATE,
  in_removed_table BOOL
)
PARTITION BY snapshot_date
CLUSTER BY creative_id;
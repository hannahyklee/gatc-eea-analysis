#!/bin/sh
# Download the screenshot and text of each sampled ad from Cloud Storage.
# Usage: ./download_sample.sh sample_with_prefixes.csv out_dir
# The CSV is the output of sql/12_capture_sample.sql. Run where gcloud is logged in (e.g. Cloud Shell).
# Screenshots are not committed to the repo.
set -e
CSV="$1"; OUT="${2:-sample}"
for g in stopped serving; do
  awk -F, -v g="$g" 'NR>1 && $4==g {print $2}' "$CSV" | tr -d '\r"' > "/tmp/$g.txt"
  mkdir -p "$OUT/$g"
  gcloud storage cp -r $(cat "/tmp/$g.txt") "$OUT/$g/"
done
find "$OUT" -name screenshot.jpg | wc -l

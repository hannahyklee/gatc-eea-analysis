#!/usr/bin/env python3
"""
Capture GATC ad-detail pages for cohort ads first observed on a given day.

UNTESTED v2.

For each ad: loads the creative_page_url in headless Chromium, saves ONE screenshot (the
first variation, as shown on page load) and the rendered text (main page + frames), uploads
them to a private GCS bucket, and logs one row per ad to gatc.captures.

Video ads are captured as a screenshot only; the video is not downloaded. The screenshot shows
the thumbnail as the page displays it. Before the screenshot the script waits for any video's
poster image to load and pauses the video. It only seeks into the video if --video-seek is given.
If the page says an ad has several variations, only the first is captured; the total count is
logged in variations_expected so we know what we skipped.

M2 constraints honored here:
  - Only the GATC page is loaded. Nothing on the page is clicked.
  - Rate limited; stops after several consecutive failures (possible block).
"""
import argparse
import datetime as dt
import hashlib
import json
import random
import re
import sys
import time
import urllib.parse

from google.cloud import bigquery, storage
from playwright.sync_api import TimeoutError as PWTimeout
from playwright.sync_api import sync_playwright

VARIATION_RE = re.compile(r"(\d+)\s+of\s+(\d+)\s+variations?", re.I)
MAX_CONSECUTIVE_FAILURES = 5


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--project", default="cmsc614-ads")
    p.add_argument("--bucket", required=True, help="private GCS bucket for captures")
    p.add_argument("--date", help="cohort first_observed_date (YYYY-MM-DD); default today (UTC)")
    p.add_argument("--limit", type=int, default=0, help="max ads (0 = all)")
    p.add_argument("--sample-pct", type=int, default=100, help="0-100, deterministic by creative_id")
    p.add_argument("--daily-sample", type=int, default=0,
                   help="Fix the day's sample to N ads (0 = no cap): the N eligible ads with the lowest "
                        "hash of creative_id, a uniform random draw. The sample is chosen BEFORE skipping "
                        "already-captured ads, so a re-run retries failures from the same N ads.")
    p.add_argument("--video-seek", type=float, default=None,
                   help="OPTIONAL: seek this many seconds into videos before the screenshot. "
                        "Off by default, so the screenshot shows the thumbnail as the page does")
    p.add_argument("--settle", type=float, default=2.5,
                   help="seconds to wait after the page loads, before touching videos / screenshotting")
    p.add_argument("--render-timeout", type=float, default=20.0,
                   help="seconds to wait for the ad details to appear (retried once by reloading)")
    p.add_argument("--region", default="anywhere",
                   help="value for the page's ?region= parameter, e.g. 'anywhere' or an EEA country "
                        "code like 'DE'. Without it GATC picks a region from where the browser runs "
                        "(the US from Cloud Shell/Cloud Run), and EEA-only ads say 'not found in your "
                        "region'. Pass an empty string to leave the URL unchanged")
    p.add_argument("--creative-timeout", type=float, default=15.0,
                   help="seconds to wait for the ad creative itself to appear inside the page")
    p.add_argument("--channel", default=None,
                   help="use an installed browser instead of bundled Chromium, e.g. 'chrome' "
                        "(real Chrome includes the H.264/AAC codecs Chromium lacks)")
    p.add_argument("--formats", default="IMAGE,TEXT",
                   help="comma-separated ad_format_type values to capture. Default skips VIDEO, "
                        "whose player does not render reliably in the headless browser yet. "
                        "Use IMAGE,TEXT,VIDEO to include videos")
    p.add_argument("--recapture", action="store_true",
                   help="include ads that already have a successful capture (for comparing settings "
                        "on the same ads). Ads are always listed in the same order.")
    p.add_argument("--out-prefix", default="captures",
                   help="folder in the bucket. Use something like test_settle8 for experiments")
    p.add_argument("--no-log", action="store_true",
                   help="do not write rows to gatc.captures (use for experiments)")
    p.add_argument("--min-delay", type=float, default=3.0)
    p.add_argument("--max-delay", type=float, default=6.0)
    return p.parse_args()


def fetch_targets(bq, project, target_date, limit, sample_pct, formats, recapture, daily_sample):
    # 1) Fix the day's sample (independent of capture success).
    # 2) By default skip ads already captured successfully, so re-runs only retry the rest.
    sql = f"""
    WITH day_sample AS (
      SELECT creative_id, creative_page_url, ad_format_type
      FROM `{project}.gatc.cohort`
      WHERE first_observed_date = @d
        AND ad_format_type IN UNNEST(@formats)
        AND MOD(ABS(FARM_FINGERPRINT(creative_id)), 100) < @pct
      ORDER BY FARM_FINGERPRINT(creative_id)
      {"LIMIT " + str(daily_sample) if daily_sample else ""}
    )
    SELECT s.creative_id, s.creative_page_url, s.ad_format_type
    FROM day_sample s
    LEFT JOIN (
      SELECT DISTINCT creative_id FROM `{project}.gatc.captures` WHERE status = 'ok'
    ) k USING (creative_id)
    {"" if recapture else "WHERE k.creative_id IS NULL"}
    ORDER BY FARM_FINGERPRINT(s.creative_id)
    {"LIMIT " + str(limit) if limit else ""}
    """
    params = [
        bigquery.ScalarQueryParameter("d", "DATE", target_date),
        bigquery.ScalarQueryParameter("pct", "INT64", sample_pct),
        bigquery.ArrayQueryParameter("formats", "STRING", formats),
    ]
    job = bq.query(sql, job_config=bigquery.QueryJobConfig(query_parameters=params))
    return [dict(r) for r in job.result()]


# Runs inside every frame. For each <video>: wait for its poster image and metadata, pause it,
# and seek a few seconds in so the screenshot shows real content instead of a blank first frame.
VIDEO_JS = """
async (seekTo) => {
  const out = [];
  for (const v of document.querySelectorAll('video')) {
    const info = {poster: v.poster || null};
    try {
      v.pause();
      if (v.poster) {
        await new Promise(res => {
          const img = new Image();
          img.onload = img.onerror = res;
          setTimeout(res, 4000);
          img.src = v.poster;
        });
      }
      if (v.readyState < 1) {
        await new Promise(res => {
          v.addEventListener('loadedmetadata', res, {once: true});
          setTimeout(res, 3000);
        });
      }
      const d = Number.isFinite(v.duration) ? v.duration : 0;
      if (seekTo !== null && d > 0) {
        const t = Math.min(seekTo, d / 2);
        await new Promise(res => {
          v.addEventListener('seeked', res, {once: true});
          setTimeout(res, 3000);
          v.currentTime = t;
        });
      }
      Object.assign(info, {duration: d, readyState: v.readyState,
                           currentTime: v.currentTime, videoWidth: v.videoWidth});
    } catch (e) {
      info.error = String(e);
    }
    out.push(info);
  }
  return out;
}
"""


def settle_videos(page, seek_to):
    """Prepare every video in every frame for a screenshot; returns info about each video found."""
    info = []
    for fr in page.frames:
        try:
            info.extend(fr.evaluate(VIDEO_JS, seek_to))
        except Exception:
            pass
    if info:
        page.wait_for_timeout(800)  # let the browser paint the seeked frame
    return info


def frame_texts(page):
    """Rendered text of the main page and every frame (ad copy may live in an iframe)."""
    out = []
    for fr in page.frames:
        try:
            out.append({"url": fr.url, "text": fr.inner_text("body", timeout=3000)})
        except Exception:
            pass
    return out


# Resolves as soon as the page shows either the ad details or GATC's "not found in your region" message.
PAGE_STATE_JS = """
() => {
  const t = document.body ? document.body.innerText : '';
  if (t.includes('Last shown')) return 'ok';
  if (/not found in your region/i.test(t)) return 'not_found_in_region';
  return false;
}
"""


def wait_for_ad_details(page, timeout_s):
    """Returns 'ok', 'not_found_in_region', or None if neither appeared in time."""
    try:
        return page.wait_for_function(PAGE_STATE_JS, timeout=int(timeout_s * 1000)).json_value()
    except PWTimeout:
        return None


def with_region(url, region):
    """Set the ?region= parameter on a GATC page URL. region='' leaves the URL unchanged."""
    if not region:
        return url
    parts = urllib.parse.urlsplit(url)
    query = dict(urllib.parse.parse_qsl(parts.query, keep_blank_values=True))
    query["region"] = region
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(query)))


# The ad creative is drawn inside embedded frames. A frame counts as "has creative" if it holds a
# reasonably large image, a <video>/<canvas>, or some text (the tiny AdChoices icon is none of these).
CREATIVE_JS = """
() => {
  const imgs = [...document.images].filter(
    i => i.complete && i.naturalWidth >= 100 && i.naturalHeight >= 50).length;
  const media = document.querySelectorAll('video, canvas').length;
  const text = (document.body ? document.body.innerText : '').trim().length;
  return {imgs, media, text};
}
"""


def wait_for_creative(page, timeout_s):
    """Poll the non-main frames until one shows creative content. Returns (found, per-frame stats)."""
    deadline = time.time() + timeout_s
    while True:
        found, stats = False, []
        for fr in page.frames:
            if fr == page.main_frame:
                continue
            try:
                s = fr.evaluate(CREATIVE_JS)
            except Exception:
                continue
            stats.append({"url": fr.url[:150], **s})
            if s["imgs"] or s["media"] or s["text"] >= 20:
                found = True
        if found or time.time() >= deadline:
            return found, stats
        page.wait_for_timeout(500)


def capture_one(page, row, bucket, out_prefix, target_date, video_seek, settle_ms,
                render_timeout, creative_timeout, region):
    cid = row["creative_id"]
    prefix = f"{out_prefix}/{target_date}/{cid}"
    url = with_region(row["creative_page_url"], region)

    # Collect what went wrong in the page, so a blank capture can be explained.
    diag = {"url": url, "main_status": None, "console_errors": [], "failed_requests": [],
            "bad_responses": []}
    cap = 20

    def on_console(msg):
        if msg.type == "error" and len(diag["console_errors"]) < cap:
            diag["console_errors"].append(msg.text[:200])

    def on_failed(req):
        if len(diag["failed_requests"]) < cap:
            diag["failed_requests"].append(f"{req.url[:150]} :: {req.failure}")

    def on_response(resp):
        if resp.status >= 400 and len(diag["bad_responses"]) < cap:
            diag["bad_responses"].append(f"{resp.status} {resp.url[:150]}")

    page.on("console", on_console)
    page.on("requestfailed", on_failed)
    page.on("response", on_response)
    try:
        resp = page.goto(url, wait_until="domcontentloaded", timeout=45000)
        diag["main_status"] = resp.status if resp else None
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except PWTimeout:
            pass

        state = wait_for_ad_details(page, render_timeout)
        if state is None:  # one retry: reload and wait again
            diag["reloaded"] = True
            page.reload(wait_until="domcontentloaded", timeout=45000)
            state = wait_for_ad_details(page, render_timeout)

        if state != "ok":
            # Record what the page said, including any "N of M variations" badge, so failures
            # can be compared against ads that worked.
            try:
                body = page.inner_text("body")
            except Exception:
                body = ""
            fm = VARIATION_RE.search(body)
            diag["variations_expected"] = int(fm.group(2)) if fm else None
            diag["page_text"] = body[:1000]
            fail_shot = page.screenshot(type="jpeg", quality=60)
            bucket.blob(f"{prefix}/failed.jpg").upload_from_string(fail_shot, content_type="image/jpeg")
            bucket.blob(f"{prefix}/diagnostics.json").upload_from_string(
                json.dumps(diag, ensure_ascii=False), content_type="application/json"
            )
            if state == "not_found_in_region":
                # Fails fast (no reload). Try a different --region.
                raise RuntimeError(f"ad not found in region '{region or 'default'}' "
                                   f"(variations badge: {diag['variations_expected']})")
            raise RuntimeError(f"ad details did not render (main status {diag['main_status']})")

        creative_ok, frame_stats = wait_for_creative(page, creative_timeout)
        diag["creative_rendered"] = creative_ok
        diag["creative_frames"] = frame_stats

        page.wait_for_timeout(settle_ms)
        m = VARIATION_RE.search(page.inner_text("body"))
        expected = int(m.group(2)) if m else 1  # logged only; we capture the first variation

        videos = settle_videos(page, video_seek)
        shot = page.screenshot(type="jpeg", quality=80, full_page=True)
        bucket.blob(f"{prefix}/screenshot.jpg").upload_from_string(shot, content_type="image/jpeg")
        bucket.blob(f"{prefix}/text.json").upload_from_string(
            json.dumps({"frames": frame_texts(page), "videos": videos, "diagnostics": diag},
                       ensure_ascii=False),
            content_type="application/json",
        )
    finally:
        page.remove_listener("console", on_console)
        page.remove_listener("requestfailed", on_failed)
        page.remove_listener("response", on_response)

    result = {
        "variations_expected": expected,
        "variations_captured": 1,
        "gcs_prefix": f"gs://{bucket.name}/{prefix}",
        "screenshot_sha256": [hashlib.sha256(shot).hexdigest()],
    }
    if not creative_ok:
        # Page loaded but the ad itself did not show. Not 'ok', so a later run retries it.
        result["status"] = "partial"
        result["error"] = "page rendered but ad creative did not (see diagnostics in text.json)"
    return result


def main():
    args = parse_args()
    target_date = args.date or dt.datetime.now(dt.timezone.utc).date().isoformat()
    video_seek = args.video_seek

    bq = bigquery.Client(project=args.project)
    bucket = storage.Client(project=args.project).bucket(args.bucket)
    formats = [f.strip().upper() for f in args.formats.split(",") if f.strip()]
    targets = fetch_targets(bq, args.project, target_date, args.limit, args.sample_pct,
                            formats, args.recapture, args.daily_sample)
    print(f"{len(targets)} ads to capture for first_observed_date={target_date} "
          f"(formats: {', '.join(formats)})")

    rows, failures_in_a_row = [], 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, channel=args.channel)
        context = browser.new_context(locale="en-US", viewport={"width": 1280, "height": 1400})
        page = context.new_page()
        context.on("page", lambda p: p.close())  # close any popup; never follow it

        for n, row in enumerate(targets, 1):
            now = dt.datetime.now(dt.timezone.utc)
            rec = {
                "creative_id": row["creative_id"],
                "capture_ts": now.isoformat(),
                "capture_date": now.date().isoformat(),
                "ad_format_type": row["ad_format_type"],
            }
            try:
                rec.update(capture_one(page, row, bucket, args.out_prefix, target_date,
                                       video_seek, int(args.settle * 1000),
                                       args.render_timeout, args.creative_timeout, args.region))
                rec.setdefault("status", "ok")
                failures_in_a_row = 0
            except Exception as e:  # keep going; log the failure
                rec["status"] = "error"
                rec["error"] = f"{type(e).__name__}: {str(e)[:300]}"
                failures_in_a_row += 1
            rows.append(rec)
            extra = rec.get("error") or f"variations={rec.get('variations_expected')}"
            print(f"[{n}/{len(targets)}] {rec['creative_id']} {rec['ad_format_type']} {rec['status']} {extra}")

            if failures_in_a_row >= MAX_CONSECUTIVE_FAILURES:
                print("Too many consecutive failures; stopping (possible block).", file=sys.stderr)
                break
            time.sleep(random.uniform(args.min_delay, args.max_delay))
        browser.close()

    if rows and not args.no_log:
        errors = bq.load_table_from_json(rows, f"{args.project}.gatc.captures").result().errors
        print("logged", len(rows), "rows", errors or "")


if __name__ == "__main__":
    main()
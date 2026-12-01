"""Make a blinded copy of the sample for coding: shuffled, renamed ad_001..ad_150, no group or ad ID.
Usage: python make_blind_set.py SAMPLE_DIR TEXT.csv BLIND_DIR KEY.csv
TEXT.csv is the output of extract_text.py. KEY.csv (blind_id -> creative_id, group) must be kept
away from coders until coding is finished."""
import csv, os, random, shutil, sys

sample_dir, text_csv, blind_dir, key_csv = sys.argv[1:5]
rows = list(csv.DictReader(open(text_csv)))
random.Random(2026).shuffle(rows)
os.makedirs(f"{blind_dir}/ads", exist_ok=True)
with open(key_csv, "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["blind_id", "creative_id", "group"])
    for i, r in enumerate(rows, 1):
        bid = f"ad_{i:03d}"; dst = f"{blind_dir}/ads/{bid}"; os.makedirs(dst)
        shutil.copy(f"{sample_dir}/{r['group']}/{r['creative_id']}/screenshot.jpg", dst)
        with open(f"{dst}/ad_text.txt", "w") as t:
            t.write(f"Advertiser: {r['advertiser']}\nFormat: {r['format']}\n"
                    f"Text extracted from the ad frames (may be empty or partial):\n{r['ad_text']}\n")
        w.writerow([bid, r["creative_id"], r["group"]])
shutil.copy(os.path.join(os.path.dirname(__file__), "codebook.md"), blind_dir)
print(len(rows), "ads written to", blind_dir)

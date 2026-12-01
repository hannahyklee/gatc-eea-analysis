"""Pull the advertiser name, format and ad text out of each capture's text.json.
Usage: python extract_text.py SAMPLE_DIR OUT.csv
SAMPLE_DIR has stopped/<creative_id>/ and serving/<creative_id>/ folders (from download_sample.sh)."""
import csv, json, re, sys
from pathlib import Path

root, out = Path(sys.argv[1]), sys.argv[2]
JS = re.compile(r"function\(|document\.|window\.|\{[^}]*:[^}]*;|var\(--|mys\.")   # skip script/CSS frames
rows = []
for grp in ("stopped", "serving"):
    for d in sorted((root / grp).iterdir()):
        j = json.loads((d / "text.json").read_text())
        main = next((f["text"] for f in j["frames"] if "/advertiser/" in f["url"]), "")
        lines = [l.strip() for l in main.split("\n") if l.strip()]
        idx = [k for k, l in enumerate(lines) if l == "Ad details"]
        adv = lines[idx[1] + 1] if len(idx) >= 2 and idx[1] + 1 < len(lines) else ""
        fmt = next((l.split(": ", 1)[1] for l in lines if l.startswith("Format:")), "")
        texts = []
        for f in j["frames"]:
            if "adframe" not in f["url"]:
                continue
            t = f["text"].strip()
            if t and not JS.search(t):
                t = re.sub(r"\s*\n\s*", " | ", t)
                if t not in texts:
                    texts.append(t)
        rows.append(dict(creative_id=d.name, group=grp, advertiser=adv, format=fmt,
                         ad_text=" || ".join(texts)[:700]))
with open(out, "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), "ads;", sum(1 for r in rows if r["ad_text"]), "with ad text")

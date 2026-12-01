"""Example captured ads, cropped to the ad (Figure: example_ads, full-width figure*).
Needs the downloaded screenshots, which are not in the repo:
    python plot_example_ads.py SAMPLE_DIR
where SAMPLE_DIR has stopped/<creative_id>/screenshot.jpg and serving/<creative_id>/screenshot.jpg."""
import sys
from PIL import Image
from common import plt, FIGURES

SAMPLE = sys.argv[1]
PANELS = [  # (group, creative_id, crop box in screenshot pixels, title)
    ("serving", "CR12684535453118889985", (282, 584, 1000, 770), "(a) Ordinary ad"),
    ("stopped", "CR14691086999205445633", (400, 532, 880, 852), "(b) Crypto event"),
    ("stopped", "CR10142446977514733569", (490, 540, 790, 1140), "(c) Free offer"),
]

def fit(im, W=900, H=700, pad=20):
    s = min((W - 2 * pad) / im.width, (H - 2 * pad) / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    canvas = Image.new("RGB", (W, H), "white")
    canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
    return canvas

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
fig, axes = plt.subplots(1, 3, figsize=(12, 3.4), gridspec_kw={"wspace": 0.06})
for ax, (grp, cid, box, title) in zip(axes, PANELS):
    im = Image.open(f"{SAMPLE}/{grp}/{cid}/screenshot.jpg").convert("RGB").crop(box)
    ax.imshow(fit(im))
    ax.set_title(title, loc="left", fontsize=11)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#bbbbbb"); s.set_linewidth(0.8)
fig.savefig(FIGURES / "example_ads.png", dpi=300, bbox_inches="tight", facecolor="white")

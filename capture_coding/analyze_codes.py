"""Reproduce the numbers reported for the captured-ad content analysis.
Run from analysis/capture_coding/: python analyze_codes.py"""
import pandas as pd
from scipy.stats import fisher_exact
from sklearn.metrics import cohen_kappa_score as kappa

D = "data/"
blind = pd.read_csv(D + "codes_blind.csv", dtype=str).fillna("")
key = pd.read_csv(D + "blind_key.csv")
first = pd.read_csv(D + "codes_first_pass.csv", dtype=str).fillna("")
human = pd.read_csv(D + "codes_human_40.csv", dtype=str).fillna("")

b = blind.merge(key, on="blind_id")
b["warn"] = b.warning_sign != ""
b["no_content"] = b.content_shown.isin(["minimal", "none"])
fmt = first[["creative_id", "format"]]
b = b.merge(fmt, on="creative_id")

print("== Blind coding, all 150 ads ==")
print("retail share:", round((b.category == "retail").mean() * 100, 1), "%")
for col, label in [("warn", "warning sign"), ("no_content", "little or no ad content")]:
    t = pd.crosstab(b.group, b[col])
    print(f"{label}: stopped {t.loc['stopped', True]}/75, serving {t.loc['serving', True] if True in t.columns else 0}/75,",
          "Fisher p =", round(fisher_exact(t.reindex(columns=[False, True], fill_value=0).values)[1], 3))
print("image ads by group (%):", (b[b.format == "Image"].groupby("group").size() / 75 * 100).round(0).to_dict())

print("\n== Unblinded first pass vs blind coding ==")
m = b.merge(first, on="creative_id", suffixes=("_b", "_f"))
for c in ["category", "content_shown", "sale_promo"]:
    print(f"{c}: kappa = {kappa(m[c + '_b'], m[c + '_f']):.2f}")
print(f"any warning: kappa = {kappa(m.warning_sign_b != '', m.warning_sign_f != ''):.2f}")
print(f"advertiser_relation (not reported): kappa = {kappa(m.advertiser_relation_b, m.advertiser_relation_f):.2f}")

print("\n== Human coder (40 ads) vs blind coding ==")
h = human.copy()
for c in ["content_shown", "category", "advertiser_relation"]:
    h[c] = h[c].str.strip().str.lower()
h["sale_promo"] = h.sale_promo.replace("", "0")
h["warn"] = h.warning_sign != ""
h["readable"] = ~h.notes.str.contains("language")
x = h.merge(blind.assign(warn=blind.warning_sign != ""), on="blind_id", suffixes=("_h", "_b"))
for name, sub in [("readable ads", x[x.readable]), ("all 40", x)]:
    ks = {c: round(kappa(sub[c + "_h"], sub[c + "_b"]), 2) for c in ["category", "content_shown", "sale_promo"]}
    print(f"{name} (n={len(sub)}): warning kappa = {kappa(sub.warn_h, sub.warn_b):.2f};", ks)

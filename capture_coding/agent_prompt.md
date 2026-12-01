# Prompt given to the blind AI coder

Model: Claude Opus 5.5, run as a fresh agent with no other context. It received only the
blinded folder (`ad_001`–`ad_150`, each with `screenshot.jpg` and `ad_text.txt`) and `codebook.md`.

> You are coding screenshots of online ads for a research project. Work only with the files in
> the blind folder. Do not open, list, or search any other directory, and do not use the web.
>
> For every one of the 150 ads, read ad_text.txt and look at screenshot.jpg. Then assign:
> content_shown, category, advertiser_relation, sale_promo (0 or 1), warning_sign (one of the
> listed values, or empty if none). Add a short note (under 15 words) for any ad where you
> assigned a warning_sign, used advertiser_relation = unclear, or were unsure. Judge each ad on
> its own; there is no target share for any code.
>
> Output: blind_codes.csv with columns
> blind_id,content_shown,category,advertiser_relation,sale_promo,warning_sign,notes
>
> Check that the file has 150 rows, every value is allowed by the codebook, and no ad was skipped.
> Do not try to guess anything about how the ads were sampled.

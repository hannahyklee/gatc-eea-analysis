# Codebook for captured ad pages

Code each ad from its screenshot (and text.json if needed). Use only what is visible on the page.

**content_shown**
- `full`: the ad's text or image is visible.
- `minimal`: only a logo, domain and button are visible.
- `none`: no ad is shown ("unable to show this variation", or an empty template with "undefined").

**category** (what the ad promotes)
`retail` (any product for sale, including cars), `travel`, `finance` (banking, insurance,
mortgages, payments), `software_telecom` (apps, software, mobile plans), `health_beauty`
(cosmetics, supplements, health devices, beauty services), `services` (local, professional or
business services), `media` (streaming, books, magazines, games), `events`, `jobs`,
`nonprofit_political`, `other`, `none` (nothing visible).

**advertiser_relation** (the advertiser name on the page vs. the brand or site in the ad)
- `brand`: the advertiser plausibly is the brand or site shown.
- `intermediary`: an agency, marketplace, reseller, comparison site or ad network.
- `individual_own`: a person's name or sole trader advertising what looks like their own business.
- `individual_unrelated`: a person's name advertising a brand or site they show no link to.
- `unclear`: cannot tell.

**sale_promo**: 1 if the ad advertises a sale or discount (e.g., Black Friday, "-30%"), else 0.

**warning_sign** (leave empty if none; these are signals, not proof of a scam)
- `clickbait`: a curiosity hook with no clear product (e.g., "photos they never show you"), or a quiz.
- `free_offer`: a physical product offered for free, or a price that is implausibly low.
- `search_arbitrage`: an ad that sends users to a page of search results (e.g., Yahoo "Research ..." ads).
- `crypto`: cryptocurrency, trading or investment schemes, including crypto events.
- `unrelated_individual`: same as advertiser_relation = individual_unrelated.

# DECISIONS

Every analytical call in this project, with its value, reasoning, a sensitivity
check, and a confidence level. Constants live in [`src/config.py`](src/config.py)
and are tagged `# see DECISIONS.md § <name>`. This file is what makes the
project defensible in an interview — if a number here is wrong, the analysis is
wrong, so each is tied to the real data.

All figures below are from the **April 2024 Kaggle/Bayut export** (73,742 UAE
listings). These are **asking rents, not contract rents** — they overstate what
tenants actually pay. That caveat colours every conclusion.

Pipeline funnel (real counts):

| stage | rows |
|---|---:|
| raw (all UAE) | 73,742 |
| Dubai only | 34,250 |
| − non-dwelling types | −23 |
| − rent out of bounds | −26 |
| − area out of bounds | −15 |
| − rent/sqft out of bounds | −33 |
| − duplicate re-posts | −4,213 |
| **final analytic sample** | **29,959** |
| distinct communities | 119 (82 with ≥30 listings) |

---

## § dubai_filter — keep City == 'Dubai'

**Value:** drop the 39,492 non-Dubai rows (Abu Dhabi, Sharjah, Ajman, …); keep 34,250 Dubai.

**Reasoning:** the dataset spans 8 emirates. "Fair rent" is only meaningful
*within* one structurally similar market — a fair-rent model pooled across
emirates would treat Abu Dhabi's Corniche and Dubai Marina as interchangeable,
which they are not. A single-city story is also sharper for a portfolio reader.

**Sensitivity:** pooling all emirates roughly doubles n but muddies the residual
(now part location, part emirate). The Dubai-internal ranking is what we report;
adding other emirates would not change which *Dubai* communities are over/under.

**Confidence:** high. Standard scoping choice, clearly documented.

---

## § outlier_rule — explicit bounds, never silent

**Value:** keep rows where
`Rent ∈ [10,000, 5,000,000]` AED/yr, `Area ∈ [200, 50,000]` sqft,
`Rent/sqft ∈ [10, 1,000]`, and `Type ∈ {Apartment, Villa, Townhouse, Penthouse,
Hotel Apartment, Villa Compound}`. Total dropped in Dubai: **97 rows (0.28%)**.

**Reasoning:** scraped data carries `Rent = 0` placeholders, whole-building
listings (a 129,576-sqft "Residential Building" at AED 55M), and impossible
areas (a 74-sqft "apartment"). The type filter removes `Residential
Building/Floor/Plot`, which are not comparable dwellings and are the source of
the largest rent/area errors. The numeric bounds are deliberately wide — they
catch typos, not genuine luxury: real Palm villas at AED 3–5M/yr and 300+
AED/sqft prime towers survive.

**Sensitivity:** the sample is extremely clean — only 0.28% is affected, so no
plausible tightening/loosening of the bounds moves any community ranking. The
bounds exist to remove nonsense, not to shape the result.

**Confidence:** high.

---

## § dedup — collapse identical re-posts

**Value:** drop rows identical on `[Address, Type, Beds, Baths, Area, Rent,
Furnishing]`, keeping the first. Removes **4,213 rows (12.3%)**.

**Reasoning:** the same unit is listed many times; left in, a heavily-relisted
unit would dominate its community's residual and understate variance. The key is
a full listing *fingerprint*, so only indistinguishable rows collapse. This does
not bias the residual: identical rows share the same residual by construction, so
removing copies changes the *weight*, never the *value*.

**Sensitivity:** a looser key (`Address+Rent+Beds+Area` only, as the brief
suggested) removes slightly more; a tighter key removes fewer. Community medians
are robust either way because de-dup does not move the residual of any surviving
listing.

**Confidence:** high on direction; medium on the exact key. Documented as a
judgement call — building-level addresses mean two genuinely distinct identical
units also collapse, which is acceptable for a median-based residual.

---

## § min_listings_per_community — floor of 30

**Value:** rank only communities with **≥ 30** listings → 82 of 119 communities,
retaining 98.4% of listings.

**Reasoning:** a median residual over <30 listings is noisy. 30 balances coverage
against stability; below it the tail is dominated by 1–5-listing communities.

**Sensitivity (the important one):** at a floor of **50** (69 communities) the
**top-5 over-priced list is identical** — Bluewaters Island, Jumeirah Islands,
Al Barari, Dubai Harbour, Palm Jumeirah. The most-underpriced *tail* is less
stable: Al Awir (n=38), Al Khawaneej (n=45) and Al Qusais (n=49) drop out at
floor 50, leaving International City and Al Nahda as the extremes. So the
head-line (over-priced prime cluster) is rock-stable; the extreme under-priced
names carry a small-sample caveat, stated in the memo.

**Confidence:** high for the over-priced ranking, medium for the deepest
under-priced names.

---

## § fair_rent_features — physical fundamentals only, community EXCLUDED

**Value:** model `log(Rent)` on `log_area, Beds, Baths, Type (one-hot),
is_furnished`. **Community is deliberately NOT a feature.**

**Reasoning:** this is the single most important call in the project. Fair rent
answers *"given only the bricks, what should this unit rent for, ignoring where
it is?"* The residual (actual − fair) is therefore the **location premium** — how
much a community charges over and above its physical stock. If community were a
feature, the OLS residual would sum to ~zero *within* each community by
construction, and "aggregate the residual by community" — the entire headline —
would return nothing. We recover the community effect as the aggregated residual
instead, which is mathematically the community fixed-effect and, as a sanity
check, tracks the raw rent/sqft ranking. `area_tier` is likewise **not** a model
input (it would leak location); it is used only for slicing.

Each feature: `log_area` (elasticity 0.66 — the dominant driver); `Beds` (+22%
per bedroom holding size fixed); `Baths` (~0, absorbed by area+beds — kept for
completeness); `Type` (villas/townhouses rent ~34–41% below a same-size
apartment); `is_furnished` (see § furnished_handling).

**Sensitivity:** dropping `Baths` (near-zero coefficient) changes nothing.
Adding community as a feature collapses the residual — verified conceptually and
the reason it is excluded.

**Confidence:** high — this is a defensible, standard hedonic-residual design.

---

## § model_choice — OLS on log(rent), with a smearing correction

**Value:** ordinary least squares on `log(Rent)`. Fair rent per listing is the
5-fold `cross_val_predict` estimate (no listing predicts itself), rescaled by a
**Duan smearing factor of 1.088** to de-bias the log→AED retransformation.
In-sample R² = out-of-fold R² = **0.725**.

**Reasoning:** an explainable model beats an opaque one here — you must defend
every driver in an interview. Log target because rents are multiplicative and
right-skewed, which also makes the residual a natural percentage. The smearing
factor corrects the well-known bias that `exp(mean-zero log residual)` has a
mean above 1; without it the "fair" line sits ~9% low and every community looks
over-priced. In-sample ≈ out-of-fold R² shows no overfitting.

**Sensitivity:** a shallow decision tree reaches similar accuracy but gives
importances, not signed % effects, and is harder to defend line-by-line. Smearing
is a single global constant, so it shifts the zero line but leaves every
community's *rank* unchanged.

**Confidence:** high.

---

## § mispricing_metric — median residual %, with spread and rank

**Value:** a community's mispricing = **median `residual_pct`** of its listings;
reported with the p25–p75 spread, listing count, and a `RANK()`.

**Reasoning:** medians are robust to the skew and to the few extreme listings
per community. The spread is reported so a wide, uncertain community isn't read
as precisely as a tight one. We report ranges ("~+26%"), never false precision.

**Sensitivity:** mean residual gives a similar ranking but is pulled by luxury
outliers (e.g. a single AED 5M penthouse); trimmed mean lands between the two.
Median is the conservative, defensible choice.

**Confidence:** high.

---

## § furnished_handling — a model feature, not a split

**Value:** `is_furnished` enters the fair-rent model as a binary feature.
Like-for-like furnished premium from the coefficient: **+34%**.

**Reasoning:** furnished commands a premium (11,557 furnished vs 18,402
unfurnished in Dubai). Making it a feature keeps the sample and community
coverage intact and stops a community's residual from being an artefact of its
furnished mix. Splitting the dataset would halve n and break thin communities.

**Sensitivity / caveat:** the *raw* per-community furnished premium (analysis 03)
is much larger in a few places — Culture Village +163%, Deira +129% — because
furnished stock there is a different segment (small serviced apartments), not the
same unit with a sofa added. The model's +34% is the like-for-like figure and is
the one to trust; the raw premiums are compositional and flagged as such.

**Confidence:** high for the model treatment; the raw premium is explicitly
labelled composition-confounded.

---

## § area_tier — subjective, for slicing only

**Value:** each community hand-labelled prime / mid / outer in
[`src/community_names.py`](src/community_names.py) (analysed set: 22 prime, 39
mid, 21 outer).

**Reasoning:** a reader-orientation and dashboard-slicing device based on market
positioning (established prestige, waterfront/central premium, price level). It
is **not** a model input. It doubles as a sanity check: prime-tier communities
should dominate the top of the rent/sqft league — and they do (9 of the top 10).

**Confidence:** medium — inherently subjective; documented as such.

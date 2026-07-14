# CLAUDE.md — Dubai Rent Reality Check

## Project

A data analyst portfolio project for UAE job applications, built on **real scraped Bayut.com rental listings** (Kaggle: "Dubai Real Estate Goldmine — UAE Rental Market Data", ~73,000 real UAE rental listings).

**Thesis:** What actually drives rent in Dubai — and which communities are *overpriced* for what they offer, and which are *hidden value*?

**Primary deliverable:** a one-page decision memo naming over- and under-priced communities relative to fundamentals, plus a dashboard. The pipeline, SQL, and charts support it.

**This is an analytics project with one supporting model.** The model exists only to define a "fair rent" baseline so mispricing can be measured — it is not the deliverable. The deliverable is the mispricing finding and the recommendation.

Build it end to end. Make the analytical calls yourself; document every one in `DECISIONS.md`.

---

## Hard rules

1. **Never fabricate, synthesise, or mock data.** Use only the real Kaggle dataset. If a field is missing or unusable, report it — do not invent values. Do not pad the dataset with generated rows.
2. **This is asking-rent data, not contract rent.** Every output — memo, README, chart captions — must state this. It reflects what landlords *list*, which overstates achieved rent. Treating it as ground-truth market rent is the one error that discredits the whole project.
3. **The "fair rent" model is a baseline, not a prediction product.** No hyperparameter-tuning theatre, no leaderboard chasing. A transparent, explainable model (linear regression or a shallow tree) is *better* here than a black box, because you must explain every driver in an interview.
4. **Report ranges and confidence, not false precision.** "Community X rents ~18–24% above fair value" not "23.7%".
5. **Cite the source.** Kaggle dataset + Bayut origin in the README.

---

## The angle (this is what makes the project non-obvious)

A weak version of this project just charts "where is rent highest" — that's expected and unmemorable. **Do not build the weak version.**

The strong version finds where the market is *mispriced*:

1. Model **expected ("fair") rent** for each listing from its fundamentals — area, bedrooms, bathrooms, property type, furnishing, and community.
2. Compare **actual asking rent vs. fair rent** for every listing.
3. Aggregate the residual by community: where do landlords consistently ask **above** what fundamentals justify (overpriced), and where **below** (hidden value)?
4. The finding is the list of over- and under-priced communities, with the *size* of the gap — something a broker or relocating tenant could act on and that isn't obvious from a raw price chart.

The residual — actual minus expected — is the entire point. Surface it; don't bury it under a price ranking.

---

## Decisions you must make and document

Make each call, then write it into `DECISIONS.md` with value, one paragraph of reasoning, and a sensitivity check.

| Decision | Guidance |
|---|---|
| `outlier_rule` | Scraped data has absurd rents (AED 1, AED 50M typos), 0-sqft, 20-bedroom errors. Define explicit bounds; show how many rows drop and why. |
| `min_listings_per_community` | Communities with few listings give noisy residuals. Look at the count distribution; pick a floor and justify it. |
| `fair_rent_features` | Which fundamentals enter the baseline model. Justify each. Location must be community-level, not a single city dummy. |
| `model_choice` | Linear regression (interpretable coefficients) vs. shallow tree. Prefer the one you can fully explain. State why. |
| `mispricing_metric` | Median residual %? Mean? Trimmed? Define how a community's over/under-pricing is scored. |
| `furnished_handling` | Furnished commands a premium — is it a feature in the model, or do you split the dataset? Decide and justify. |

`DECISIONS.md` is a first-class deliverable — it is what makes this defensible in an interview.

---

## Known data problems (expect these)

- **Asking vs. contract rent** — the headline caveat. State everywhere.
- **Outliers** — typo rents and areas. Handle via `outlier_rule`, documented, never silently.
- **Duplicate listings** — the same unit posted multiple times. Detect and de-duplicate (address + area + rent + beds); document how many removed.
- **Community name inconsistencies** — build an explicit canonical mapping in `src/community_names.py`, not regex.
- **Mixed emirates** — dataset spans UAE, not just Dubai. Decide whether to focus on Dubai only (recommended for a sharper story) and document the filter.
- **Stale listings** — `days on market` may be large; a listing sitting 300 days is itself a signal (overpriced), not noise. Keep it; use it.
- **Area units** — confirm sqft throughout; normalise if mixed.

---

## Stack

- Python 3.11+
- `pandas`, `scikit-learn` (baseline model only), `matplotlib`, `python-dotenv` (for Kaggle creds if using the API)
- **DuckDB** for the SQL aggregation and window functions
- Data acquisition: Kaggle API (`kaggle datasets download -d azharsaleem/real-estate-goldmine-dubai-uae-rental-market`) or a manual download the user places in `data/raw/`. Save the raw file unmodified.
- Power BI for the dashboard (`.pbix`; or a Power BI–ready CSV star schema + documented DAX list, with equivalent matplotlib charts)

---

## Repo structure

```
dubai-rent-reality-check/
├── README.md
├── DECISIONS.md
├── INTERVIEW_PREP.md
├── requirements.txt
├── data/
│   ├── raw/               # original Kaggle CSV, never edited
│   └── processed/         # tidy parquet/csv + duckdb
├── src/
│   ├── load.py            # read raw, basic validation
│   ├── community_names.py # canonical mapping
│   ├── clean.py           # outliers, dedupe, dubai filter, units
│   ├── fair_rent_model.py  # the baseline model + residuals
│   ├── build_db.py         # star schema + run sql/*, sanity asserts
│   ├── make_charts.py
│   └── build_dashboard.py
├── sql/
│   ├── 01_rent_per_sqft.sql
│   ├── 02_bedroom_premium.sql
│   ├── 03_furnishing_premium.sql
│   ├── 04_community_mispricing.sql   # the headline
│   └── 05_days_on_market.sql
├── notebooks/
│   └── exploration.ipynb
├── charts/
├── dashboard/
│   └── dubai_rent_reality.pbix
└── memo/
    └── recommendation.md   # the deliverable
```

---

## Schema (star)

```sql
fact_listing (
    listing_id, community_id, prop_type, bedrooms, bathrooms,
    area_sqft, annual_rent_aed, rent_per_sqft,      -- derived
    is_furnished, days_on_market, posted_date,
    fair_rent_aed,                                   -- MODELLED
    residual_pct                                     -- (actual - fair) / fair
)

dim_community (
    community_id, community_name_clean, emirate, area_tier
)
```

`area_tier` (prime / mid / outer) is your own classification — document the basis.
`fair_rent_aed` and `residual_pct` are clearly labelled as model outputs everywhere.

---

## Analyses (write the SQL yourself; comment the arithmetic)

### 01 — Rent per sqft league table
Median rent-per-sqft by community. Use **medians** (rents are skewed). This is the descriptive baseline — necessary, but NOT the headline.

### 02 — Bedroom premium
What each additional bedroom actually adds to rent, controlling for area. Is a 2BR really worth the jump over a 1BR per sqft, or are you paying for a name?

### 03 — Furnishing premium
The real AED and % premium for furnished vs. unfurnished, by community. Where is furnishing worth it and where is it a rip-off?

### 04 — Community mispricing (the headline)
Join each listing's actual rent to its `fair_rent_aed` from the model. Aggregate `residual_pct` by community. Rank communities from most-overpriced to most-underpriced. `RANK()`; report the median residual and the spread. **This is the finding the memo leads with.**

### 05 — Days on market
Correlate `days_on_market` with `residual_pct`. Hypothesis: overpriced listings sit longer. If it holds, it's independent corroboration of the mispricing finding from a totally different field — a strong, credible result. If it doesn't hold, report that honestly.

**Sanity checks that must pass:** rent-per-sqft ranking puts known-prime areas (Downtown, Marina, Palm) at the top; the fair-rent model's community coefficients broadly track the raw price ranking; residuals are centered near zero overall (the model isn't globally biased). If these fail, the model or join is wrong — stop and fix.

---

## Charts (`charts/`, PNG, readable at 800px)

1. **The money shot** — community mispricing bar chart: over-priced (residual > 0) in one colour, under-priced (< 0) in another, sorted. The single image that says "here's where the market is wrong."
2. Rent-per-sqft league table, top/bottom 15.
3. Furnishing premium by community.
4. Days-on-market vs. residual scatter (the corroboration).

---

## Dashboard

Single page.

- KPI cards: listings analysed, communities covered, median rent/sqft, most over- and under-priced community
- Community table: name, tier, median rent/sqft, median residual %, listing count, avg days on market
- The mispricing bar chart
- Slicers: property type, bedrooms, furnished/unfurnished, tier

DAX: `MEDIAN`, `DIVIDE`, `RANKX`.

---

## `memo/recommendation.md`

One page. This is the deliverable.

```markdown
# Where is Dubai rent out of line with the fundamentals? — [dataset date]

## The question
[Two sentences. Whose decision this informs — a relocating tenant, a broker, an investor.]

## What I did
[Three sentences. Bayut listing data, fair-rent baseline, residual by community.]
[STATE: asking rents, not contract rents.]

## What I found
1. [Most over-/under-priced communities, with the gap size. Lead with this.]
2. [Bedroom or furnishing premium finding.]
3. [Days-on-market corroboration.]

## What I'd recommend
- [For a tenant/broker: where the value is, where to negotiate hardest]
- [Which "prestige" areas charge a premium the fundamentals don't support]
- [What to watch]

## What I could not determine
- Asking rents, not registered contracts — actual achieved rents run lower.
- Listing snapshot, not a time series — limited trend analysis.
- [One further honest limit.]

## Assumptions
[Table. Model features, outlier bounds, tiering.]
```

The **"What I could not determine"** section stays. With asking-rent data it is essential, not optional.

---

## `DECISIONS.md`

For each decision: value, one-paragraph reasoning, sensitivity (how the top over/under-priced list changes if you'd chosen differently), confidence level. Where a choice is arbitrary, say so.

---

## `INTERVIEW_PREP.md`

Answer each from the **actual results**, real numbers, 2–4 sentences, plain spoken language:

1. This is asking-rent, not contract-rent data — how does that limit your conclusions, and why is the analysis still useful?
2. How did you define "fair rent," and why that model over a fancier one?
3. Community X shows as overpriced — how confident are you, and what could explain it besides mispricing? (prestige, newer stock, amenities the data doesn't capture)
4. How did you handle outliers and duplicate listings?
5. Does days-on-market support the mispricing finding? What if it didn't?
6. Why medians, not means?
7. If you had DLD contract data instead, what would change?
8. What surprised you?

Question 3 is the one that separates you — a real analyst knows a positive residual might be a real amenity the data misses, not mispricing. Have that answer ready. Question 8 matters most.

---

## README

1. Title with keywords: `Dubai Rent Analysis | Proptech Analytics | Python, SQL, Power BI`
2. Executive summary — four sentences: question, finding, recommendation, the asking-rent caveat.
3. The mispricing chart, embedded immediately.
4. Business problem — who cares (tenants, brokers, relocation firms).
5. Method — name techniques: fair-rent baseline, residual analysis, median aggregation, days-on-market corroboration. State asking-rent limitation here too.
6. Findings — three bullets, numbers.
7. Limitations.
8. Reproduce.
9. Data source & credit — Kaggle / Bayut.

---

## Conventions

- Type hints; no bare `except:`
- Every derived column and model output commented
- Constants tied to a decision carry `# see DECISIONS.md § <name>`
- Charts: matplotlib, axis units labelled (AED, %, sqft)
- Explainable model over accurate-but-opaque — you must defend every driver
- Boring readable code over clever code

---

## Definition of done

- [ ] Real Kaggle CSV in `data/raw/`, unmodified
- [ ] `data/processed/` regenerable from raw
- [ ] Duplicates removed, outliers handled per documented rules, Dubai filter applied
- [ ] Fair-rent model is explainable; coefficients/importances reported in DECISIONS
- [ ] All five SQL files run against DuckDB
- [ ] Sanity checks pass (prime areas top rent/sqft; residuals centered near zero)
- [ ] Four charts exported
- [ ] Mispricing reported as ranges with confidence
- [ ] Asking-rent limitation stated in memo, README, and INTERVIEW_PREP
- [ ] `DECISIONS.md` covers all six decisions with sensitivity
- [ ] `INTERVIEW_PREP.md` answers all eight questions with real numbers
- [ ] `memo/recommendation.md` includes "What I could not determine"
- [ ] No fabricated values anywhere

---

## Reminders

- Do NOT build the "where is rent highest" version. The residual/mispricing angle is the entire reason this project is worth doing.
- The model is a means to the residual, not the product. If you catch yourself optimising model accuracy, stop.
- A positive residual is not automatically "mispricing" — it may be a real amenity the data doesn't capture. Say so honestly; it's the most senior point in the whole project.
- If the mispricing signal is weak or the days-on-market corroboration fails, report that truthfully rather than forcing a story.

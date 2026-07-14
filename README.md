# Dubai Rent Analysis | Proptech Analytics | Python, SQL, Power BI

**Which Dubai communities charge more than their apartments physically justify —
and which quietly offer more space per dirham than their price suggests?**

Using **29,959 real Dubai rental listings** (Bayut, via Kaggle), I model a "fair
rent" from each unit's physical fundamentals — area, beds, baths, type,
furnishing — then measure how far each community's **actual** asking rent sits
above or below that baseline. The gap is the **location premium**, and ranking
communities by it is the finding. A prestige cluster (Bluewaters +116%, Palm
+27%, Downtown +25%) asks well above fundamentals; affordable eastern communities
(International City −53%, Al Nahda −57%) sit well below.

> ⚠️ **Asking rents, not contract rents.** This is Bayut *listing* data — what
> landlords ask, which overstates achieved rent. Treating it as registered market
> rent would be the one mistake that discredits the analysis, so the caveat is
> stated throughout.

![Community mispricing — the money shot](charts/01_community_mispricing.png)

## Business problem — who cares

- **Relocating tenants** deciding where to live: is a community's premium buying
  location, or just a name?
- **Brokers & relocation firms** setting client expectations: the *residual*, not
  the headline rent, tells you where asking prices have room to negotiate.
- **Small landlords/investors** benchmarking an asking price against what the
  fundamentals — and the wider market — actually support.

## Method

- **Fair-rent baseline** — OLS regression on `log(rent)` from physical features
  only, with **location deliberately excluded** so the location premium surfaces
  in the residual (see [DECISIONS](DECISIONS.md) § fair_rent_features). R² = 0.72,
  in-sample ≈ out-of-fold (no overfitting). Duan smearing corrects the log→AED
  retransformation bias.
- **Residual analysis** — `residual_pct = (actual − fair) / fair`, aggregated by
  community as a skew-robust **median** with p25–p75 spread.
- **DuckDB** star schema + SQL for the five aggregations (rent/sqft league,
  bedroom premium, furnishing premium, community mispricing, days-on-market).
- **Days-on-market corroboration** — an independent field: do over-priced
  listings sit longer? (Weakly but consistently — 54 vs 43 days.)

*Asking-rent limitation applies to every result below.*

## Findings

- **Over-priced (location premium):** Bluewaters Island **+116%**, Jumeirah
  Islands **+87%**, Al Barari **+50%**, Dubai Harbour **+47%**, Palm **+27%**,
  Downtown **+25%** — a waterfront/prestige cluster.
- **Under-priced (space per dirham):** International City **−53%**, Al Nahda
  **−57%**, Al Qusais **−58%**, Mirdif **−49%**.
- **Furnishing** costs **~+34%** like-for-like; **+22%** per bedroom (holding size
  fixed); rent/sqft **falls** from ~126 (1BR) to ~85 (4–5BR) — economies of scale.

See the one-page decision memo: [`memo/recommendation.md`](memo/recommendation.md).

## Limitations

- Asking rents, not registered contracts — achieved rents run lower.
- A single April-2024 snapshot — no trend/seasonality.
- A positive residual can be a real amenity (sea view, beach access, new build)
  the physical model can't see — "priced for location," not necessarily
  over-charging.
- The deepest under-priced names (Al Awir, Al Khawaneej) are large-plot villa
  areas where a linear model over-predicts from square footage — directional
  only.

## Reproduce

```bash
pip install -r requirements.txt
# place the Kaggle CSV at data/raw/dubai_properties.csv (see Data source below)
python -m src.pipeline        # load → clean → model → SQL+sanity → charts
```

Outputs: `data/processed/analysis_*.csv`, `charts/*.png`, a DuckDB database, and
the Power BI–ready star schema in `dashboard/`. Individual stages also run
standalone (`python -m src.clean`, `.fair_rent_model`, `.build_db`, `.make_charts`).

Repo layout:

```
src/        load, clean, community_names, fair_rent_model, build_db, make_charts, pipeline
sql/        01_rent_per_sqft … 05_days_on_market
charts/     four exported PNGs
dashboard/  Power BI star-schema CSVs + DAX measures
memo/       recommendation.md  (the deliverable)
DECISIONS.md  INTERVIEW_PREP.md
```

## Data source & credit

[Real Estate Goldmine — Dubai/UAE Rental Market](https://www.kaggle.com/datasets/azharsaleem/real-estate-goldmine-dubai-uae-rental-market)
by *azharsaleem* on Kaggle — ~73k rental listings scraped from **Bayut.com**
(April 2024). Raw file used unmodified; all processing is in `src/`.

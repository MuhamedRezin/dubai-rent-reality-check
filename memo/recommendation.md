# Where is Dubai rent out of line with the fundamentals? — April 2024 snapshot

## The question

For a tenant choosing where to live, or a broker advising one, *which Dubai
communities charge more than their apartments physically justify, and which
quietly offer more space and quality per dirham than their price suggests?* This
memo ranks communities by that gap.

## What I did

I took **29,959 Dubai rental listings** (Bayut, via Kaggle, posted 2021–2024)
and built a "fair rent" baseline: a regression predicting each unit's annual rent
from its **physical fundamentals only** — floor area, bedrooms, bathrooms,
property type, and furnishing — **deliberately ignoring location**. The gap
between a listing's actual asking rent and this fair rent is its *location
premium*. Aggregating that gap by community (median) shows where the market
consistently asks above, or below, what the bricks justify.

> **These are asking rents, not signed contracts.** Landlords list high; achieved
> rents run lower. Every number here is a *listing-price* signal, not registered
> market rent.

## What I found

1. **A prestige cluster charges far above fundamentals.** Bluewaters Island asks
   a median **+116%** over fair rent, Jumeirah Islands **+87%**, Al Barari
   **+50%**, Dubai Harbour **+47%**, Palm Jumeirah **+27%**, Downtown Dubai
   **+25%**. These are waterfront/island and prestige addresses — the premium is
   real, but it is paid for *location and amenities the floorplan doesn't show*,
   not for the apartment itself.

2. **Affordable eastern and inland communities offer the most space per dirham.**
   International City (**−53%**), Al Nahda (**−57%**), Al Qusais (**−58%**) and
   Mirdif (**−49%**) rent well below what their unit sizes would predict — the
   "hidden value" end for a space-driven tenant. (The very deepest names — Al
   Awir −71%, Al Khawaneej −60% — are large-plot villa areas where a linear model
   over-predicts rent from sheer square footage; treat those two as directional.)

3. **Furniture, done like-for-like, costs about +34%.** The same unit furnished
   rents ~34% above unfurnished. Headline per-community premiums of +100%+
   (Culture Village, Deira) are a different, smaller serviced-apartment segment,
   not a fair furniture comparison.

4. **Over-priced listings sit longer — weak but consistent corroboration.**
   Listings priced >10% above fair rent stay on the market a median **54 days**
   vs **43 days** for under-priced ones. The listing-level correlation is modest
   (+0.07), but at community level the pattern is clear and comes from an
   entirely separate field (listing age), so it independently supports the
   mispricing signal rather than restating it.

## What I'd recommend

- **Tenant who wants location:** the Palm/Downtown/Bluewaters premium is genuine,
  but negotiate hardest there — those listings carry the widest gap to
  fundamentals *and* sit on the market longest, so asking prices have room.
- **Tenant who wants space per dirham:** International City, Al Nahda, Al Qusais
  and Mirdif deliver materially more area for the money; the "discount" is the
  location trade-off, not a hidden defect.
- **Broker/relocation adviser:** use the residual, not the headline rent, to set
  expectations — two AED 200k listings can sit on opposite ends of the fairness
  scale.
- **Watch:** furnished pricing — insist on a like-for-like (same building, same
  layout) comparison before paying a "furnished" premium above ~34%.

## What I could not determine

- **Asking, not achieved.** These are listing prices; registered contract rents
  (e.g. via DLD/Ejari) run lower and would compress every premium somewhat.
- **A snapshot, not a time series.** Listings span 2021–2024 but this is one
  April-2024 pull — no clean rent-trend or seasonality read.
- **A positive residual may be a real amenity, not mispricing.** The physical
  model can't see sea views, beach access, or brand-new construction. Bluewaters'
  +116% is partly (maybe mostly) a genuine island-lifestyle premium — the honest
  reading is "priced for location," not "over-charging."

## Assumptions

| Choice | Value |
|---|---|
| Scope | Dubai only; dwellings only; asking rents (annual, AED) |
| Outlier bounds | rent 10k–5M, area 200–50k sqft, rent/sqft 10–1,000 (0.28% dropped) |
| De-duplication | identical fingerprint listings collapsed (12.3% removed) |
| Community floor | ≥30 listings (82 of 119 communities) |
| Fair-rent model | OLS on log(rent) from physical features; **location excluded**; R²=0.72; Duan-smeared |
| Mispricing metric | median residual %, reported with p25–p75 spread |

*Full reasoning and sensitivity for each in [`DECISIONS.md`](../DECISIONS.md).*

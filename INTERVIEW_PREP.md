# Interview prep

Answers from the actual results, in plain spoken language. Numbers are real
(April-2024 Bayut/Kaggle export, 29,959 Dubai listings).

### 1. This is asking-rent, not contract-rent data — how does that limit your conclusions, and why is it still useful?

These are prices landlords *list* on Bayut, not rents that were actually signed,
so every level is biased high and the real achieved rents run lower. But my
finding isn't a rent *level* — it's a *relative* gap: which communities ask more
than their apartments' physical fundamentals justify. That comparison holds up
even with an across-the-board asking-rent premium, because the bias is roughly
common to all listings. If I had DLD contract data the premiums would compress,
but the ranking of over- vs under-priced communities would very likely survive.

### 2. How did you define "fair rent," and why that model over a fancier one?

Fair rent is an OLS regression of `log(rent)` on physical fundamentals only —
area, beds, baths, type, furnishing — with **location deliberately left out**.
That's the whole trick: because location isn't in the model, the leftover
(actual minus fair) *is* the location premium, and I aggregate it by community.
I used a transparent linear model, not a boosted tree, because I have to defend
every driver — I can tell you a bedroom adds ~22% holding size fixed, or a villa
rents ~34% below a same-size apartment — and because at R² 0.72 with no
overfitting, accuracy wasn't the bottleneck. The model is a means to the
residual, not the product.

### 3. Community X shows as over-priced — how confident are you it's mispricing and not something else?

I'd push back on calling it "mispricing" at all. Bluewaters Island sits +116%
over fair rent, but Bluewaters is a man-made island with beachfront and Ain Dubai
views — my model only sees area, beds and baths, so everything that makes
Bluewaters *Bluewaters* lands in the residual. The honest reading is "priced for
location and amenities the data can't measure," not "landlords over-charging."
Where I'd be more suspicious of genuine over-pricing is a community with a big
positive residual, no obvious amenity story, *and* long days on market — that
combination is the real tell.

### 4. How did you handle outliers and duplicate listings?

Explicit, documented bounds — rent 10k–5M AED, area 200–50k sqft, rent/sqft
10–1,000 — plus dropping whole-building "Residential Building/Plot" types that
caused the AED-55M, 130k-sqft nonsense. That removed just 0.28% of Dubai rows;
the data was cleaner than I expected. For duplicates I collapsed rows identical on
a full fingerprint (address, type, beds, baths, area, rent, furnishing), which
removed 12.3% — the same unit re-posted. De-duping doesn't bias the residual
because identical rows carry the same residual; it just stops one relisted unit
from dominating its community.

### 5. Does days-on-market support the mispricing finding? What if it didn't?

Yes, weakly but consistently. Listings priced more than 10% above fair rent sit a
median 54 days versus 43 for under-priced ones, and the effect is monotonic
across bands. The listing-level correlation is only +0.07 — there's a lot of
noise per listing — but it comes from listing *age*, a completely separate field
from anything in the rent model, so even a weak agreement is real corroboration
rather than circular. If it had gone the other way I'd have reported that
plainly; a null result there wouldn't have broken the main finding, it just
wouldn't have reinforced it.

### 6. Why medians, not means?

Rents are right-skewed and every community has a few luxury listings that drag a
mean around — one AED 5M penthouse can flip a community's average. The median
residual is stable against those, and I report the p25–p75 spread alongside it so
a wide, uncertain community isn't read as confidently as a tight one. Same reason
the rent/sqft league uses medians.

### 7. If you had DLD contract data instead, what would change?

The premiums would shrink — contract rents are below asking — and I could finally
say something about *achieved* rent and about trends over time, which asking
snapshots can't support. I could also drop the asking-rent caveat that currently
qualifies every conclusion. What probably wouldn't change is the core ranking:
the physical fundamentals and the location premium are structural, so Palm and
Downtown would still sit well above International City and Al Nahda.

### 8. What surprised you?

Two things. First, how clean the data was once filtered — only 0.28% were genuine
outliers; I'd budgeted for far more. Second, the large-villa communities: Al Awir
and Al Khawaneej show as the *most* under-priced (−71%, −60%), but that's the
model tripping over itself — they're huge-plot villa areas, and a linear
area elasticity predicts a wildly high rent from 10,000+ sqft that the market
doesn't pay. It's a good reminder that a residual is only as trustworthy as the
model's fit in that corner of the data, which is exactly why I flag those two as
directional rather than headline.

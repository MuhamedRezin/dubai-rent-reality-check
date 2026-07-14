"""
Central configuration for the Dubai Rent Reality Check pipeline.

Every constant here that encodes an analytical choice carries a
`# see DECISIONS.md § <name>` tag. If you change one of these, update
DECISIONS.md (value + reasoning + sensitivity) in the same commit — the
defensibility of the whole project lives in that file.

Nothing in this file fabricates data. These are filter bounds and model
settings applied to the real Kaggle/Bayut CSV.
"""
from __future__ import annotations

from pathlib import Path

# --------------------------------------------------------------------------
# Paths
# --------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
CHARTS_DIR = ROOT / "charts"
DASHBOARD_DIR = ROOT / "dashboard"
SQL_DIR = ROOT / "sql"

RAW_CSV = DATA_RAW / "dubai_properties.csv"          # unmodified Kaggle export
CLEAN_PARQUET = DATA_PROCESSED / "listings_clean.parquet"
SCORED_PARQUET = DATA_PROCESSED / "listings_scored.parquet"   # clean + fair_rent + residual
MODEL_COEF_CSV = DATA_PROCESSED / "model_coefficients.csv"    # for DECISIONS/INTERVIEW_PREP
FACT_PARQUET = DATA_PROCESSED / "fact_listing.parquet"
DIM_PARQUET = DATA_PROCESSED / "dim_community.parquet"
DUCKDB_PATH = DATA_PROCESSED / "dubai_rent.duckdb"

# --------------------------------------------------------------------------
# Raw schema (as delivered by Kaggle — verified in profiling, 2024-04 export)
# --------------------------------------------------------------------------
# Address, Rent, Beds, Baths, Type, Area_in_sqft, Rent_per_sqft, Rent_category,
# Frequency, Furnishing, Purpose, Posted_date, Age_of_listing_in_days,
# Location, City, Latitude, Longitude
#
# Verified invariants (see profiling): Frequency is 'Yearly' for ALL rows,
# Purpose is 'For Rent' for ALL rows, and Rent_per_sqft == Rent / Area_in_sqft
# exactly. We therefore treat Rent as an ANNUAL asking rent in AED and recompute
# rent_per_sqft ourselves rather than trusting the supplied column blindly.
EXPECTED_RAW_COLUMNS = [
    "Address", "Rent", "Beds", "Baths", "Type", "Area_in_sqft",
    "Rent_per_sqft", "Rent_category", "Frequency", "Furnishing", "Purpose",
    "Posted_date", "Age_of_listing_in_days", "Location", "City",
    "Latitude", "Longitude",
]

# --------------------------------------------------------------------------
# DECISIONS.md § dubai_filter
# The dataset spans 8 UAE emirates/cities. We keep Dubai only for a sharper,
# single-market story and because "fair rent" is only comparable within one
# structurally similar market.
# --------------------------------------------------------------------------
CITY_FILTER = "Dubai"

# --------------------------------------------------------------------------
# DECISIONS.md § outlier_rule
# Scraped listings carry typo rents (AED 0), whole-building listings priced in
# the millions over 100k+ sqft, and impossible areas (74 sqft "apartments").
# Explicit, documented bounds — never silent. Rows outside these are dropped
# and counted in clean.py's report.
# --------------------------------------------------------------------------
RENT_MIN_AED = 10_000        # below this a *yearly* Dubai rent is implausible (typo / mislabel)
RENT_MAX_AED = 5_000_000     # above this we are looking at whole buildings, not a home
AREA_MIN_SQFT = 200          # a real studio is ~300-450 sqft; <200 is a data error
AREA_MAX_SQFT = 50_000       # largest genuine villas ~30k sqft; above = building-scale error
RPS_MIN = 10                 # rent/sqft cross-check: catches residual rent or area typos
RPS_MAX = 1_000              # prime Dubai tops out ~350-400/sqft; >1000 signals an area typo

# Whole-building / plot listing types are not comparable dwellings — drop them.
# (Residential Building / Residential Floor / Residential Plot are the source of
# the millions-of-AED, 100k-sqft outliers.)
DWELLING_TYPES = [
    "Apartment", "Villa", "Townhouse", "Penthouse",
    "Hotel Apartment", "Villa Compound",
]

# --------------------------------------------------------------------------
# DECISIONS.md § dedup
# The same unit is re-posted many times. We collapse rows that are identical on
# a full listing fingerprint (same building address, type, beds, baths, area,
# rent, furnishing). This is conservative: it only removes rows that are
# indistinguishable, so no residual signal is biased — identical rows share the
# same residual by construction.
# --------------------------------------------------------------------------
DEDUP_KEYS = [
    "Address", "Type", "Beds", "Baths", "Area_in_sqft", "Rent", "Furnishing",
]

# --------------------------------------------------------------------------
# DECISIONS.md § min_listings_per_community
# Communities with few listings give noisy median residuals. Floor of 30
# retains 82 of 119 Dubai communities and 98.4% of listings. The ranking
# extremes are stable at a floor of 50 (robustness check in DECISIONS.md).
# --------------------------------------------------------------------------
MIN_LISTINGS_PER_COMMUNITY = 30

# --------------------------------------------------------------------------
# DECISIONS.md § fair_rent_features / model_choice
# Fair rent is modelled from PHYSICAL fundamentals only. Community is
# DELIBERATELY EXCLUDED so that the location premium surfaces in the residual —
# aggregating the residual by community is the whole point of the project. If
# community were a model feature, the per-community residual would be ~0 by
# construction and the headline analysis would vanish.
#   target      = log(Rent)          (log => residuals are multiplicative / %)
#   numeric     = log(Area), Beds, Baths
#   categorical = Type (one-hot, Apartment as base), Furnishing (binary)
# --------------------------------------------------------------------------
MODEL_NUMERIC_FEATURES = ["log_area", "Beds", "Baths"]
MODEL_CATEGORICAL_FEATURES = ["Type", "Furnishing"]
RANDOM_STATE = 42

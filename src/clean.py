"""
Clean the raw listings into the Dubai analytic sample.

Order of operations (each step counted and reported — never silent):
  1. Dubai filter          (City == 'Dubai')                # see DECISIONS § dubai_filter
  2. Dwelling-type filter   (drop whole-building/plot types) # see DECISIONS § outlier_rule
  3. Numeric outlier bounds (rent, area, rent/sqft)          # see DECISIONS § outlier_rule
  4. Fingerprint de-dup     (identical re-posted listings)   # see DECISIONS § dedup
  5. Derive analysis columns (rent_per_sqft, log_area, tier, ...)

No values are imputed or fabricated. Rows that fail a rule are DROPPED and
counted, not patched. The function returns both the clean frame and a report
dict so DECISIONS.md can quote exact drop counts.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import config
from .community_names import area_tier, canonicalise
from .load import load_raw, summarise


@dataclass
class CleanReport:
    """Row counts at each stage — the audit trail for DECISIONS.md."""
    raw_rows: int = 0
    after_dubai: int = 0
    dropped_non_dubai: int = 0
    dropped_non_dwelling: int = 0
    dropped_rent_bounds: int = 0
    dropped_area_bounds: int = 0
    dropped_rps_bounds: int = 0
    after_outliers: int = 0
    dropped_duplicates: int = 0
    final_rows: int = 0
    communities_total: int = 0
    stages: list[str] = field(default_factory=list)

    def line(self, msg: str) -> None:
        self.stages.append(msg)

    def __str__(self) -> str:
        return "\n".join(self.stages)


def clean(df: pd.DataFrame | None = None) -> tuple[pd.DataFrame, CleanReport]:
    """Return (clean_df, report). Loads raw if df is None."""
    if df is None:
        df = load_raw()
    rep = CleanReport(raw_rows=len(df))
    rep.line(f"raw rows                         : {len(df):>7,}")

    # 1) Dubai only ------------------------------------------------------
    is_dubai = df["City"] == config.CITY_FILTER
    rep.dropped_non_dubai = int((~is_dubai).sum())
    df = df[is_dubai].copy()
    rep.after_dubai = len(df)
    rep.line(f"  - dropped non-Dubai            : {rep.dropped_non_dubai:>7,}")
    rep.line(f"after Dubai filter               : {len(df):>7,}")

    # 2) dwelling types only --------------------------------------------
    is_dwelling = df["Type"].isin(config.DWELLING_TYPES)
    rep.dropped_non_dwelling = int((~is_dwelling).sum())
    df = df[is_dwelling].copy()
    rep.line(f"  - dropped non-dwelling types   : {rep.dropped_non_dwelling:>7,}")

    # 3) numeric outlier bounds -----------------------------------------
    # Recompute rent/sqft from source rather than trusting the supplied column.
    rps = df["Rent"] / df["Area_in_sqft"]
    ok_rent = df["Rent"].between(config.RENT_MIN_AED, config.RENT_MAX_AED)
    ok_area = df["Area_in_sqft"].between(config.AREA_MIN_SQFT, config.AREA_MAX_SQFT)
    ok_rps = rps.between(config.RPS_MIN, config.RPS_MAX)
    # Count each bound's contribution independently (rows may fail more than one).
    rep.dropped_rent_bounds = int((~ok_rent).sum())
    rep.dropped_area_bounds = int((~ok_area).sum())
    rep.dropped_rps_bounds = int((~ok_rps).sum())
    keep = ok_rent & ok_area & ok_rps
    df = df[keep].copy()
    rep.after_outliers = len(df)
    rep.line(f"  - fail rent bounds [{config.RENT_MIN_AED:,},{config.RENT_MAX_AED:,}] : {rep.dropped_rent_bounds:>7,}")
    rep.line(f"  - fail area bounds [{config.AREA_MIN_SQFT},{config.AREA_MAX_SQFT:,}]       : {rep.dropped_area_bounds:>7,}")
    rep.line(f"  - fail rent/sqft  [{config.RPS_MIN},{config.RPS_MAX:,}]         : {rep.dropped_rps_bounds:>7,}")
    rep.line(f"after outlier bounds             : {len(df):>7,}")

    # 4) fingerprint de-dup ---------------------------------------------
    before = len(df)
    df = df.drop_duplicates(subset=config.DEDUP_KEYS, keep="first").copy()
    rep.dropped_duplicates = before - len(df)
    rep.line(f"  - dropped duplicate re-posts   : {rep.dropped_duplicates:>7,}")

    # 5) derive analysis columns ----------------------------------------
    df["community"] = df["Location"].map(canonicalise)
    df["area_tier"] = df["community"].map(area_tier)
    df["rent_per_sqft"] = (df["Rent"] / df["Area_in_sqft"]).round(4)   # derived
    df["log_area"] = np.log(df["Area_in_sqft"])                        # model input
    df["is_furnished"] = (df["Furnishing"] == "Furnished").astype(int)
    df["days_on_market"] = df["Age_of_listing_in_days"]               # rename for clarity
    df["posted_date"] = pd.to_datetime(df["Posted_date"], errors="coerce")

    df = df.reset_index(drop=True)
    df.insert(0, "listing_id", df.index + 1)

    rep.final_rows = len(df)
    rep.communities_total = df["community"].nunique()
    rep.line(f"final analytic rows              : {len(df):>7,}")
    rep.line(f"distinct Dubai communities       : {rep.communities_total:>7,}")
    return df, rep


def run() -> pd.DataFrame:
    """Full clean + persist to parquet. Returns the clean frame."""
    raw = load_raw()
    print("[clean]", summarise(raw))
    df, rep = clean(raw)
    print(rep)
    config.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    df.to_parquet(config.CLEAN_PARQUET, index=False)
    print(f"[clean] wrote {config.CLEAN_PARQUET}")
    return df


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:  # noqa: BLE001 - top-level CLI guard, re-raises
        print(f"[clean] FAILED: {exc}", file=sys.stderr)
        raise

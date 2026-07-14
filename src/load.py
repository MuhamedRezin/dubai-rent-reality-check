"""
Load the raw Kaggle/Bayut CSV and validate it before any cleaning happens.

Hard rule: this module NEVER fabricates or fills data. If the raw file is
missing or its shape is not what the pipeline expects, it raises and stops —
it does not invent a substitute. Validation failures are surfaced loudly so a
silently-changed upstream file can never slip into the analysis unnoticed.
"""
from __future__ import annotations

import sys

import pandas as pd

from . import config


class RawDataError(RuntimeError):
    """Raised when the raw file is absent or structurally unexpected."""


def load_raw() -> pd.DataFrame:
    """Read the unmodified Kaggle CSV and assert its basic shape.

    Returns the raw DataFrame exactly as read (no cleaning). Raises
    RawDataError with an actionable message if anything is off.
    """
    if not config.RAW_CSV.exists():
        raise RawDataError(
            f"Raw dataset not found at {config.RAW_CSV}.\n"
            "Download 'Real Estate Goldmine - Dubai/UAE Rental Market' from Kaggle "
            "(azharsaleem/real-estate-goldmine-dubai-uae-rental-market) and place "
            "dubai_properties.csv in data/raw/. Do NOT substitute synthetic data."
        )

    df = pd.read_csv(config.RAW_CSV)

    # --- structural validation -------------------------------------------
    missing = [c for c in config.EXPECTED_RAW_COLUMNS if c not in df.columns]
    if missing:
        raise RawDataError(
            f"Raw file is missing expected columns: {missing}. "
            f"Got columns: {list(df.columns)}. The upstream schema may have "
            "changed; re-check the pipeline before trusting any output."
        )
    if len(df) == 0:
        raise RawDataError("Raw file loaded but contains zero rows.")

    # --- invariants we rely on downstream (verified in profiling) --------
    # These are asserts, not fixes: if they fail, our assumptions (annual rent,
    # rentals only) are wrong and the whole analysis needs revisiting.
    freqs = set(df["Frequency"].dropna().unique())
    if freqs - {"Yearly"}:
        raise RawDataError(
            f"Expected all rents to be Yearly, found frequencies: {freqs}. "
            "Rent is treated as annual AED throughout — mixed periods would "
            "silently corrupt every comparison. Stop and handle Frequency first."
        )
    purposes = set(df["Purpose"].dropna().unique())
    if purposes - {"For Rent"}:
        raise RawDataError(
            f"Expected all rows to be 'For Rent', found: {purposes}. "
            "Sale listings would contaminate a rental analysis."
        )

    return df


def summarise(df: pd.DataFrame) -> str:
    """Return a short human-readable summary of the raw load for logging."""
    lat_missing = df["Latitude"].isna().sum()
    return (
        f"Loaded {len(df):,} raw rows x {df.shape[1]} columns from "
        f"{config.RAW_CSV.name}. Cities: {df['City'].nunique()} "
        f"(Dubai = {(df['City'] == config.CITY_FILTER).sum():,}). "
        f"Lat/Lon missing on {lat_missing:,} rows "
        f"({lat_missing / len(df) * 100:.1f}%)."
    )


if __name__ == "__main__":
    try:
        _df = load_raw()
    except RawDataError as exc:
        print(f"[load] FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)
    print("[load]", summarise(_df))

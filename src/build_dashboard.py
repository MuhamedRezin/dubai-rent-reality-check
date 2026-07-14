"""
Export the Power BI–ready star schema as CSVs.

Power BI (.pbix) is a binary format that can't be authored from a script, so the
reproducible artefact is the **star-schema CSV pair** plus a documented DAX
measure list (dashboard/DAX_measures.md) and a page layout spec
(dashboard/README.md). The equivalent visuals already exist as charts/*.png.

Import into Power BI:
  1. Get Data -> Text/CSV -> dashboard/fact_listing.csv and dim_community.csv
  2. Model view: relate fact_listing[community_id] *→1 dim_community[community_id]
  3. Paste the measures from DAX_measures.md
  4. Build the single page described in dashboard/README.md
"""
from __future__ import annotations

import sys

import pandas as pd

from . import config


def run() -> None:
    if not (config.FACT_PARQUET.exists() and config.DIM_PARQUET.exists()):
        raise FileNotFoundError(
            "fact/dim parquet not found — run `python -m src.build_db` first."
        )
    config.DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    fact = pd.read_parquet(config.FACT_PARQUET)
    dim = pd.read_parquet(config.DIM_PARQUET)

    # residual_pct as a rounded percentage column is friendlier for Power BI users
    fact = fact.copy()
    fact["residual_pct"] = (fact["residual_pct"] * 100).round(2)  # now in %

    fact_csv = config.DASHBOARD_DIR / "fact_listing.csv"
    dim_csv = config.DASHBOARD_DIR / "dim_community.csv"
    fact.to_csv(fact_csv, index=False)
    dim.to_csv(dim_csv, index=False)
    print(f"[dashboard] wrote {fact_csv.name} ({len(fact):,} rows) and "
          f"{dim_csv.name} ({len(dim)} rows)")
    print("[dashboard] see dashboard/DAX_measures.md and dashboard/README.md")


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:  # noqa: BLE001 - top-level CLI guard
        print(f"[dashboard] FAILED: {exc}", file=sys.stderr)
        raise

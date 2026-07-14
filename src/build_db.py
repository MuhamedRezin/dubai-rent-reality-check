"""
Build the star schema, load DuckDB, run the five SQL analyses, and assert the
sanity checks that must pass for the analysis to be trustworthy.

  dim_community (community_id, community_name_clean, emirate, area_tier)
  fact_listing  (listing_id, community_id, prop_type, bedrooms, bathrooms,
                 area_sqft, annual_rent_aed, rent_per_sqft, is_furnished,
                 days_on_market, posted_date, fair_rent_aed, residual_pct)

fair_rent_aed and residual_pct are MODEL OUTPUTS and are labelled as such
wherever they surface. If a sanity check fails the script raises — a wrong join
or a broken model should stop the pipeline, not quietly ship.
"""
from __future__ import annotations

import sys

import duckdb
import pandas as pd

from . import config


# Canonical ultra-prime areas that must sit high in any rent/sqft ranking.
# (Dubai Marina is prime too but its median is dragged down by huge, mixed-age
# tower supply, so we don't require it specifically — instead we check that the
# top of the league is dominated by prime-tier communities.)
MUST_BE_TOP10 = ["Downtown Dubai", "Palm Jumeirah"]


def build_star(scored: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (fact_listing, dim_community) from the scored listings."""
    dim = (
        scored[["community", "area_tier"]]
        .drop_duplicates()
        .sort_values("community")
        .reset_index(drop=True)
    )
    dim.insert(0, "community_id", dim.index + 1)
    dim = dim.rename(columns={"community": "community_name_clean"})
    dim["emirate"] = "Dubai"
    dim = dim[["community_id", "community_name_clean", "emirate", "area_tier"]]

    id_map = dict(zip(dim["community_name_clean"], dim["community_id"]))
    fact = pd.DataFrame(
        {
            "listing_id": scored["listing_id"],
            "community_id": scored["community"].map(id_map),
            "prop_type": scored["Type"],
            "bedrooms": scored["Beds"],
            "bathrooms": scored["Baths"],
            "area_sqft": scored["Area_in_sqft"],
            "annual_rent_aed": scored["Rent"],
            "rent_per_sqft": scored["rent_per_sqft"],
            "is_furnished": scored["is_furnished"],
            "days_on_market": scored["days_on_market"],
            "posted_date": scored["posted_date"],
            "fair_rent_aed": scored["fair_rent_aed"],   # MODELLED
            "residual_pct": scored["residual_pct"],     # MODELLED
        }
    )
    assert fact["community_id"].notna().all(), "every listing must map to a community"
    return fact, dim


def _load_duckdb(fact: pd.DataFrame, dim: pd.DataFrame) -> duckdb.DuckDBPyConnection:
    if config.DUCKDB_PATH.exists():
        config.DUCKDB_PATH.unlink()
    con = duckdb.connect(str(config.DUCKDB_PATH))
    con.register("fact_df", fact)
    con.register("dim_df", dim)
    con.execute("CREATE TABLE fact_listing AS SELECT * FROM fact_df")
    con.execute("CREATE TABLE dim_community AS SELECT * FROM dim_df")
    con.unregister("fact_df")
    con.unregister("dim_df")
    return con


def _run_sql_files(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    results: dict[str, pd.DataFrame] = {}
    for path in sorted(config.SQL_DIR.glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        df = con.execute(sql).fetchdf()
        results[path.stem] = df
        out_csv = config.DATA_PROCESSED / f"analysis_{path.stem}.csv"
        df.to_csv(out_csv, index=False)
        print(f"[build_db] ran {path.name:32} -> {len(df):>4} rows -> {out_csv.name}")
    return results


def _sanity_checks(fact: pd.DataFrame, results: dict[str, pd.DataFrame]) -> None:
    problems: list[str] = []

    # (a) nothing empty
    for name, df in results.items():
        if len(df) == 0:
            problems.append(f"{name} returned zero rows")

    # (b) mean residual centered near zero overall (model not globally biased)
    mean_resid = fact["residual_pct"].mean()
    if abs(mean_resid) > 0.02:
        problems.append(f"mean residual {mean_resid:+.3f} not centered near zero")

    # (c) rent/sqft league: canonical ultra-prime in the top 10, and the top 10
    #     dominated by prime-tier communities (data + joins are sane).
    top10 = results["01_rent_per_sqft"].head(10)
    league = top10["community"].tolist()
    for area in MUST_BE_TOP10:
        if area not in league:
            problems.append(f"expected ultra-prime {area!r} in top-10 rent/sqft")
    prime_share = (top10["area_tier"] == "prime").mean()
    if prime_share < 0.7:
        problems.append(f"top-10 rent/sqft only {prime_share:.0%} prime-tier (<70%)")

    # (d) mispricing spread: top rank overpriced (>0), bottom underpriced (<0)
    mis = results["04_community_mispricing"]
    if mis["median_residual_pct"].iloc[0] <= 0:
        problems.append("most-overpriced community has non-positive residual")
    if mis["median_residual_pct"].iloc[-1] >= 0:
        problems.append("most-underpriced community has non-negative residual")

    if problems:
        raise AssertionError(
            "SANITY CHECKS FAILED (analysis is not trustworthy):\n  - "
            + "\n  - ".join(problems)
        )
    print("[build_db] sanity checks passed:")
    print(f"           mean residual = {mean_resid:+.4f} (~0 expected)")
    print(f"           rent/sqft top-10 is {prime_share:.0%} prime-tier; "
          f"includes {MUST_BE_TOP10}")
    print(f"           mispricing range: {mis['median_residual_pct'].iloc[0]:+.1f}% "
          f"({mis['community'].iloc[0]}) .. {mis['median_residual_pct'].iloc[-1]:+.1f}% "
          f"({mis['community'].iloc[-1]})")


def run() -> dict[str, pd.DataFrame]:
    if not config.SCORED_PARQUET.exists():
        raise FileNotFoundError(
            f"{config.SCORED_PARQUET} not found — run `python -m src.fair_rent_model` first."
        )
    scored = pd.read_parquet(config.SCORED_PARQUET)
    fact, dim = build_star(scored)
    fact.to_parquet(config.FACT_PARQUET, index=False)
    dim.to_parquet(config.DIM_PARQUET, index=False)
    print(f"[build_db] star schema: {len(fact):,} facts x {len(dim)} communities")

    con = _load_duckdb(fact, dim)
    try:
        results = _run_sql_files(con)
        _sanity_checks(fact, results)
    finally:
        con.close()
    return results


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:  # noqa: BLE001 - top-level CLI guard
        print(f"[build_db] FAILED: {exc}", file=sys.stderr)
        raise

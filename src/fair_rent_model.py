"""
The fair-rent baseline model — the analytical heart of the project.

WHAT IT DOES
------------
Predicts an "expected" (fair) annual rent for each listing from its PHYSICAL
fundamentals only, then measures how far the actual asking rent sits above or
below that baseline. Aggregating that residual by community (in build_db.py) is
the headline finding.

THE ONE DECISION THAT MATTERS  (see DECISIONS.md § fair_rent_features)
---------------------------------------------------------------------
Community is DELIBERATELY EXCLUDED from the model. Fair rent answers: "given
only the bricks — size, beds, baths, type, furnishing — what should this unit
rent for, ignoring where it is?" The residual (actual - fair) is therefore the
*location premium*: how much a community charges over and above its physical
stock. If community were a feature, the per-community residual would collapse to
~zero by construction and there would be no story to tell.

    target      = log(annual_rent_aed)   # log => residual is multiplicative (a %)
    numeric     = log_area, Beds, Baths
    categorical = Type (one-hot, Apartment base), is_furnished (0/1)
    estimator   = OLS linear regression (fully interpretable; see § model_choice)

Fair rent for each listing is produced by 5-fold `cross_val_predict`, so no
listing contributes to its own fair-rent estimate (no leakage). A second model
is fit on all rows purely to report coefficients.

This module models real data only. It never invents rents; residuals are a
transform of the real asking rent and the modelled baseline, both clearly
labelled as such downstream.
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from . import config


def _build_pipeline() -> Pipeline:
    """OLS on log(rent): one-hot the categoricals, pass numerics through."""
    pre = ColumnTransformer(
        transformers=[
            (
                "cat",
                OneHotEncoder(drop="first", handle_unknown="ignore"),
                config.MODEL_CATEGORICAL_FEATURES,
            ),
        ],
        remainder="passthrough",  # numeric features pass straight through
    )
    return Pipeline([("pre", pre), ("ols", LinearRegression())])


def _feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    cols = config.MODEL_CATEGORICAL_FEATURES + config.MODEL_NUMERIC_FEATURES
    return df[cols].copy()


def fit_and_score(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Add fair_rent_aed + residual_pct to df; return (df, report).

    report holds R^2 (out-of-fold and in-sample) and the coefficient table.
    """
    X = _feature_frame(df)
    y_log = np.log(df["Rent"].to_numpy())

    # --- out-of-fold fair rent (no listing predicts itself) --------------
    cv = KFold(n_splits=5, shuffle=True, random_state=config.RANDOM_STATE)
    log_fair_oof = cross_val_predict(_build_pipeline(), X, y_log, cv=cv)

    # --- Duan's smearing: de-bias the log->AED retransformation ----------
    # log(rent) = log_fair + e. On the raw scale E[rent|X] = exp(log_fair)*E[e^e],
    # so exp() alone underestimates. S = mean(exp(residual)) rescales fair rent
    # to be unbiased in AED. It is a single global constant, so community
    # rankings are untouched; it only sets an honest zero line for over/under.
    log_resid_oof = y_log - log_fair_oof
    smearing = float(np.mean(np.exp(log_resid_oof)))
    fair_oof = np.exp(log_fair_oof) * smearing

    # --- full-data fit for coefficients + in-sample R^2 ------------------
    pipe = _build_pipeline().fit(X, y_log)
    log_fair_full = pipe.predict(X)
    r2_in = r2_score(y_log, log_fair_full)
    r2_oof = r2_score(y_log, log_fair_oof)

    out = df.copy()
    out["fair_rent_aed"] = np.round(fair_oof).astype(int)      # MODELLED (smeared)
    out["residual_pct"] = (out["Rent"] - out["fair_rent_aed"]) / out["fair_rent_aed"]

    report = {
        "r2_in_sample": r2_in,
        "r2_out_of_fold": r2_oof,
        "smearing_factor": smearing,
        "n": len(out),
        "coefficients": _coefficient_table(pipe),
        "residual_mean": float(out["residual_pct"].mean()),
        "residual_median": float(out["residual_pct"].median()),
    }
    return out, report


def _coefficient_table(pipe: Pipeline) -> pd.DataFrame:
    """Human-readable coefficients: log-space beta and its % effect on rent.

    For log(rent) OLS, exp(beta) - 1 is the multiplicative effect of a one-unit
    change in the feature (holding others fixed). For log_area, beta is an
    elasticity (a 1% larger unit rents ~beta% higher).
    """
    ols: LinearRegression = pipe.named_steps["ols"]
    pre: ColumnTransformer = pipe.named_steps["pre"]
    names = list(pre.get_feature_names_out())
    rows = []
    for name, beta in zip(names, ols.coef_):
        clean_name = name.replace("cat__", "").replace("remainder__", "")
        if clean_name == "log_area":
            # log feature => beta is an elasticity; report per-doubling effect.
            interp = f"elasticity {beta:.2f}; doubling area => {2 ** beta - 1:+.0%} rent"
            pct = 2 ** beta - 1.0
        else:
            # dummy / count feature => exp(beta)-1 is the multiplicative effect.
            pct = np.exp(beta) - 1.0
            interp = f"{pct:+.1%} vs base"
        rows.append(
            {
                "feature": clean_name,
                "beta_log": beta,
                "pct_effect_on_rent": pct,
                "interpretation": interp,
            }
        )
    rows.append(
        {
            "feature": "(intercept)",
            "beta_log": ols.intercept_,
            "pct_effect_on_rent": np.nan,
            "interpretation": "baseline: unfurnished Apartment",
        }
    )
    return pd.DataFrame(rows)


def run() -> pd.DataFrame:
    """Load clean parquet, score it, persist scored parquet + coefficients."""
    if not config.CLEAN_PARQUET.exists():
        raise FileNotFoundError(
            f"{config.CLEAN_PARQUET} not found — run `python -m src.clean` first."
        )
    df = pd.read_parquet(config.CLEAN_PARQUET)
    scored, report = fit_and_score(df)

    scored.to_parquet(config.SCORED_PARQUET, index=False)
    report["coefficients"].to_csv(config.MODEL_COEF_CSV, index=False)

    print("[model] fair-rent baseline: OLS on log(rent), community EXCLUDED")
    print(f"[model] n = {report['n']:,}")
    print(f"[model] R^2 in-sample     : {report['r2_in_sample']:.3f}")
    print(f"[model] R^2 out-of-fold   : {report['r2_out_of_fold']:.3f}")
    print(f"[model] smearing factor   : {report['smearing_factor']:.4f}")
    print(f"[model] residual mean/med : {report['residual_mean']:+.4f} / "
          f"{report['residual_median']:+.4f}  (mean ~0 after smearing)")
    print("[model] coefficients:")
    print(report["coefficients"][["feature", "beta_log", "interpretation"]].to_string(index=False))
    print(f"[model] wrote {config.SCORED_PARQUET} and {config.MODEL_COEF_CSV}")
    return scored


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:  # noqa: BLE001 - top-level CLI guard
        print(f"[model] FAILED: {exc}", file=sys.stderr)
        raise

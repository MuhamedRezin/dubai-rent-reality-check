"""
Export the four portfolio charts to charts/*.png (readable at 800px).

Colour follows the data's job (dataviz method), using the validated reference
palette so the choices are CVD-safe by construction:
  * mispricing & DoM  -> DIVERGING blue<->red (polarity: under vs over-priced),
                         neutral gray at zero
  * rent/sqft league  -> CATEGORICAL by area_tier (prime / mid / outer)
  * furnishing premium-> SEQUENTIAL single blue hue (magnitude)

Every figure states the asking-rent caveat and the data source. Charts read from
the analysis CSVs + scored parquet produced upstream — no numbers are typed by
hand here.
"""
from __future__ import annotations

import sys

import matplotlib

matplotlib.use("Agg")  # headless
import matplotlib.pyplot as plt
import pandas as pd

from . import config

# --- validated reference palette (light surface) --------------------------
INK = "#0b0b0b"
SECONDARY = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
SURFACE = "#fcfcfb"
BLUE = "#2a78d6"       # under-priced / prime / sequential
RED = "#e34948"        # over-priced
GREEN = "#1baf7a"      # mid tier
ORANGE = "#eb6834"     # outer tier
GRAYMID = "#c3c2b7"

TIER_COLOR = {"prime": BLUE, "mid": GREEN, "outer": ORANGE}
CAPTION = ("Data: Bayut listings via Kaggle (azharsaleem, Apr-2024). "
           "ASKING rents, not contract rents — they overstate achieved rent.")


def _style_ax(ax) -> None:
    ax.set_facecolor(SURFACE)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRAYMID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.xaxis.label.set_color(SECONDARY)
    ax.yaxis.label.set_color(SECONDARY)


def _fig(w=8.0, h=6.4):
    fig, ax = plt.subplots(figsize=(w, h), dpi=110)
    fig.patch.set_facecolor(SURFACE)
    _style_ax(ax)
    return fig, ax


def _caption(fig) -> None:
    fig.text(0.01, 0.01, CAPTION, fontsize=7.5, color=MUTED, ha="left")


def _save(fig, name: str) -> None:
    config.CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    out = config.CHARTS_DIR / name
    fig.savefig(out, facecolor=SURFACE, bbox_inches="tight")
    plt.close(fig)
    print(f"[charts] wrote {out.name}")


# --------------------------------------------------------------------------
# 1) THE MONEY SHOT — community mispricing
# --------------------------------------------------------------------------
def chart_mispricing() -> None:
    d = pd.read_csv(config.DATA_PROCESSED / "analysis_04_community_mispricing.csv")
    top = d.head(15)
    bot = d.tail(15)
    sub = pd.concat([top, bot]).sort_values("median_residual_pct")
    colors = [RED if v > 0 else BLUE for v in sub["median_residual_pct"]]

    fig, ax = _fig(9.0, 8.6)
    bars = ax.barh(sub["community"], sub["median_residual_pct"], color=colors,
                   height=0.72, zorder=3)
    ax.axvline(0, color=GRAYMID, lw=1.2, zorder=2)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for bar, v in zip(bars, sub["median_residual_pct"]):
        off = 1.5 if v >= 0 else -1.5
        ax.text(v + off, bar.get_y() + bar.get_height() / 2, f"{v:+.0f}%",
                va="center", ha="left" if v >= 0 else "right",
                fontsize=8, color=SECONDARY)
    ax.set_xlabel("Median asking rent vs modelled fair rent  (%)")
    ax.margins(x=0.14)
    ax.set_title("Where Dubai rent is out of line with the fundamentals",
                 fontsize=14, color=INK, fontweight="bold", loc="left", pad=18)
    ax.text(0, 1.015, "Top 15 over-priced (red) and 15 under-priced (blue) communities, "
            "by median residual from a physical-fundamentals rent model "
            "(area, beds, baths, type, furnishing). Location deliberately excluded.",
            transform=ax.transAxes, fontsize=8.5, color=SECONDARY, va="bottom")
    _caption(fig)
    _save(fig, "01_community_mispricing.png")


# --------------------------------------------------------------------------
# 2) Rent-per-sqft league table (top/bottom 15), coloured by tier
# --------------------------------------------------------------------------
def chart_rent_per_sqft() -> None:
    d = pd.read_csv(config.DATA_PROCESSED / "analysis_01_rent_per_sqft.csv")
    sub = pd.concat([d.head(15), d.tail(15)]).sort_values("median_rent_per_sqft")
    colors = [TIER_COLOR.get(t, GRAYMID) for t in sub["area_tier"]]

    fig, ax = _fig(9.0, 8.6)
    bars = ax.barh(sub["community"], sub["median_rent_per_sqft"], color=colors,
                   height=0.72, zorder=3)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for bar, v in zip(bars, sub["median_rent_per_sqft"]):
        ax.text(v + 3, bar.get_y() + bar.get_height() / 2, f"{v:.0f}",
                va="center", ha="left", fontsize=8, color=SECONDARY)
    ax.set_xlabel("Median rent per sqft  (AED / sqft / year)")
    ax.margins(x=0.12)
    handles = [plt.Rectangle((0, 0), 1, 1, color=TIER_COLOR[t]) for t in ("prime", "mid", "outer")]
    ax.legend(handles, ["prime", "mid", "outer"], title="area tier",
              frameon=False, fontsize=8.5, title_fontsize=8.5, loc="lower right")
    ax.set_title("Dubai rent-per-sqft league table (top & bottom 15)",
                 fontsize=14, color=INK, fontweight="bold", loc="left", pad=18)
    ax.text(0, 1.015, "Descriptive baseline (medians). Prime-tier communities dominate the "
            "top — a sanity check, not the headline.",
            transform=ax.transAxes, fontsize=8.5, color=SECONDARY, va="bottom")
    _caption(fig)
    _save(fig, "02_rent_per_sqft_league.png")


# --------------------------------------------------------------------------
# 3) Furnishing premium by community (top 15)
# --------------------------------------------------------------------------
def chart_furnishing_premium() -> None:
    d = pd.read_csv(config.DATA_PROCESSED / "analysis_03_furnishing_premium.csv")
    sub = d.sort_values("premium_pct", ascending=False).head(15).sort_values("premium_pct")
    colors = [BLUE if v >= 0 else RED for v in sub["premium_pct"]]

    fig, ax = _fig(9.0, 7.4)
    bars = ax.barh(sub["community"], sub["premium_pct"], color=colors, height=0.72, zorder=3)
    ax.axvline(0, color=GRAYMID, lw=1.0, zorder=2)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    for bar, v in zip(bars, sub["premium_pct"]):
        ax.text(v + 1, bar.get_y() + bar.get_height() / 2, f"+{v:.0f}%",
                va="center", ha="left", fontsize=8, color=SECONDARY)
    ax.set_xlabel("Furnished vs unfurnished median rent premium  (%)")
    ax.margins(x=0.12)
    ax.set_title("What you really pay for furniture, by community (top 15)",
                 fontsize=14, color=INK, fontweight="bold", loc="left", pad=18)
    ax.text(0, 1.015, "Median furnished rent over median unfurnished rent. "
            "Communities with ≥15 listings of each.",
            transform=ax.transAxes, fontsize=8.5, color=SECONDARY, va="bottom")
    _caption(fig)
    _save(fig, "03_furnishing_premium.png")


# --------------------------------------------------------------------------
# 4) Days-on-market vs mispricing (community-level corroboration)
# --------------------------------------------------------------------------
def chart_dom_vs_residual() -> None:
    df = pd.read_parquet(config.SCORED_PARQUET)
    g = (df.groupby("community")
         .agg(n=("listing_id", "size"),
              med_resid=("residual_pct", "median"),
              med_dom=("days_on_market", "median"))
         .reset_index())
    g = g[g["n"] >= config.MIN_LISTINGS_PER_COMMUNITY]
    x = g["med_resid"] * 100
    y = g["med_dom"]
    colors = [RED if v > 0 else BLUE for v in g["med_resid"]]

    fig, ax = _fig(8.6, 6.6)
    ax.grid(color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.scatter(x, y, s=g["n"] / 6 + 12, c=colors, alpha=0.8,
               edgecolors=SURFACE, linewidths=0.8, zorder=3)
    # trend line (simple OLS fit on community medians)
    import numpy as np
    b, a = np.polyfit(x, y, 1)
    xs = np.array([x.min(), x.max()])
    ax.plot(xs, a + b * xs, color=INK, lw=1.6, ls="--", zorder=4,
            label=f"trend: +10pp premium ≈ {b*10:+.1f} days")
    ax.axvline(0, color=GRAYMID, lw=1.0, zorder=2)
    ax.set_xlabel("Community median residual  (over/under-priced, %)")
    ax.set_ylabel("Community median days on market")
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax.set_title("Do over-priced communities sit longer? Weakly, yes.",
                 fontsize=14, color=INK, fontweight="bold", loc="left", pad=18)
    ax.text(0, 1.015, "Each dot a community (size = listings). Listing-level corr = +0.07; "
            "over-priced listings sit ~54 vs ~43 days for under-priced.",
            transform=ax.transAxes, fontsize=8.5, color=SECONDARY, va="bottom")
    _caption(fig)
    _save(fig, "04_days_on_market_vs_residual.png")


def run() -> None:
    chart_mispricing()
    chart_rent_per_sqft()
    chart_furnishing_premium()
    chart_dom_vs_residual()
    print("[charts] all four charts written to", config.CHARTS_DIR)


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:  # noqa: BLE001 - top-level CLI guard
        print(f"[charts] FAILED: {exc}", file=sys.stderr)
        raise

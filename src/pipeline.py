"""
Run the whole pipeline end to end:

    python -m src.pipeline

load (validate) -> clean -> fair-rent model -> star schema + SQL + sanity
checks -> charts. Any failure raises and stops the run; nothing downstream is
produced from a broken upstream step.
"""
from __future__ import annotations

import sys

from . import build_db, clean, fair_rent_model, make_charts


def main() -> None:
    print("=" * 70)
    print("Dubai Rent Reality Check — full pipeline")
    print("=" * 70)
    print("\n[1/4] clean")
    clean.run()
    print("\n[2/4] fair-rent model")
    fair_rent_model.run()
    print("\n[3/4] star schema + SQL + sanity checks")
    build_db.run()
    print("\n[4/4] charts")
    make_charts.run()
    print("\nDone. See charts/ and data/processed/analysis_*.csv")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001 - top-level CLI guard
        print(f"\n[pipeline] FAILED: {exc}", file=sys.stderr)
        raise SystemExit(1)

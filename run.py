"""
run.py
======
Entry point for the Renuity Ridge correlation study.

Usage
-----
  # Default paths (input: pandas DataFrame, output: ./outputs/):
  python run.py --input data.csv

  # With Spark (Databricks):
  python run.py --spark-table sales_detail.renuity_insights_portal.user_renuity_bath_kpis_weekly_consolidated

  # Custom output dir:
  python run.py --input data.csv --output ./my_outputs

  # Limit to specific targets:
  python run.py --input data.csv --targets cost_per_lead set_rate
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

from renuity_ridge.pipeline import run_all_models
from renuity_ridge.report import write_coefficient_report


def load_data(args) -> pd.DataFrame:
    """Load the weekly KPI DataFrame."""
    if args.spark_table:
        try:
            from pyspark.sql import SparkSession
        except ImportError:
            sys.exit("pyspark not available — use --input instead")
        spark = SparkSession.builder.getOrCreate()
        df = spark.table(args.spark_table).toPandas()
    elif args.input:
        path = Path(args.input)
        if not path.exists():
            sys.exit(f"Input file not found: {path}")
        df = pd.read_csv(path)
    else:
        sys.exit("Provide either --input or --spark-table")

    # ── Standard sorting / typing ──────────────────────────────────
    if "Week_YearWeek" in df.columns:
        df = df.sort_values("Week_YearWeek").reset_index(drop=True)
    if "Week_Start_Date" in df.columns:
        df["Week_Start_Date"] = pd.to_datetime(df["Week_Start_Date"])

    # ── Optional trim (last N rows often incomplete) ───────────────
    if args.trim_last and args.trim_last > 0:
        df = df.head(df.shape[0] - args.trim_last).reset_index(drop=True)
        print(f"✓ Trimmed last {args.trim_last} rows — {len(df)} remaining")

    return df


def main():
    parser = argparse.ArgumentParser(
        description="Renuity KPI Ridge correlation study"
    )
    parser.add_argument(
        "--input", type=str,
        help="Path to CSV with weekly KPIs",
    )
    parser.add_argument(
        "--spark-table", type=str,
        help="Fully-qualified Spark table name",
    )
    parser.add_argument(
        "--output", type=str, default="./outputs",
        help="Output directory (default: ./outputs)",
    )
    parser.add_argument(
        "--targets", type=str, nargs="+", default=None,
        help="Subset of targets (space-separated)",
    )
    parser.add_argument(
        "--trim-last", type=int, default=0,
        help="Trim N trailing rows (useful for incomplete weeks)",
    )
    parser.add_argument(
        "--no-standardize", action="store_true",
        help="Skip z-score standardization — coefficients become true log-log "
             "elasticities (1%% change in feature → coef%% change in target).",
    )
    parser.add_argument(
        "--quiet", action="store_true",
        help="Suppress per-model prints",
    )
    args = parser.parse_args()

    # ── Load ────────────────────────────────────────────────────────
    print("\n" + "=" * 80)
    print("Renuity KPI Ridge Correlation Study")
    print("=" * 80)
    df = load_data(args)
    print(f"✓ Loaded {len(df)} rows")

    # ── Fit all models ──────────────────────────────────────────────
    long_df, diagnostics = run_all_models(
        df,
        targets=args.targets,
        standardize=not args.no_standardize,
        verbose=not args.quiet,
    )

    # ── Write CSV ───────────────────────────────────────────────────
    path = write_coefficient_report(long_df, output_dir=args.output)

    # ── Summary ────────────────────────────────────────────────────
    print("\n" + "=" * 80)
    print("Summary")
    print("=" * 80)
    n_models = long_df["target_kpi"].nunique() if len(long_df) else 0
    n_sig = (long_df["p_value"] < 0.05).sum() if len(long_df) else 0
    print(f"  Models fitted:          {n_models}")
    print(f"  Total coefficient rows: {len(long_df)}")
    print(f"  Significant (p<0.05):   {n_sig}")
    print(f"  Output file:            {path}")
    print()


if __name__ == "__main__":
    main()

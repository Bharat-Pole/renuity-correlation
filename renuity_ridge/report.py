"""
report.py
=========
Write the consolidated correlation coefficient table to CSV.

Output filename pattern:
  renuity_kpi_correlation_coefficient_YYYY_MM_DD.csv
"""
from datetime import date
from pathlib import Path

import pandas as pd


def write_coefficient_report(
    long_df: pd.DataFrame,
    output_dir: str = "./outputs",
    filename_stem: str = "renuity_kpi_correlation_coefficient",
) -> Path:
    """
    Write the consolidated coefficient DataFrame to CSV.

    Parameters
    ----------
    long_df : pd.DataFrame
        Concatenated coefficients from run_all_models().
    output_dir : str
        Directory to write the CSV into (created if missing).
    filename_stem : str

    Returns
    -------
    Path
        Path to the written file.
    """
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)

    today = date.today().strftime("%Y_%m_%d")
    filename = f"{filename_stem}_{today}.csv"
    path = output / filename

    long_df.to_csv(path, index=False)
    print(f"\n✓ Written: {path}  ({len(long_df)} rows)")
    return path

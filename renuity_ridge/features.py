"""
features.py
===========
Feature engineering for Renuity KPI models.

Produces:
  - Logit-transformed rate columns
  - Engineered ratios and spreads
  - Capacity and mix features
"""
import numpy as np
import pandas as pd
from scipy.special import logit as scipy_logit


RATE_COLS = [
    "set_rate",
    "issue_rate",
    "demo_rate",
    "gross_close_rate",
    "net_close_rate",
]


def safe_logit(series: pd.Series) -> pd.Series:
    """
    Apply logit to a proportion column.

    Auto-detects scale: divides by 100 if values look like percentages.
    Clips to [0.001, 0.999] to avoid -inf/+inf at the boundaries.
    """
    p = series.astype(float).copy()
    if p.max() > 1:
        p = p / 100
    p = p.clip(0.001, 0.999)
    return scipy_logit(p)


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add engineered features needed for downstream modelling.

    Parameters
    ----------
    df : pd.DataFrame
        Raw weekly KPIs DataFrame.

    Returns
    -------
    pd.DataFrame
        Copy of df with engineered columns appended.
    """
    df = df.copy()

    # ── Logit transforms for all rate KPIs ────────────────────────────
    for col in RATE_COLS:
        if col in df.columns:
            df[f"{col}_logit"] = safe_logit(df[col])

    # ── Funnel quality signals on logit scale ─────────────────────────
    if all(c in df.columns for c in [
        "set_rate_logit", "issue_rate_logit", "demo_rate_logit"
    ]):
        df["funnel_conversion_logit"] = (
            df["set_rate_logit"] +
            df["issue_rate_logit"] +
            df["demo_rate_logit"]
        )

    if all(c in df.columns for c in [
        "gross_close_rate_logit", "net_close_rate_logit"
    ]):
        df["gcr_ncr_logit_spread"] = (
            df["gross_close_rate_logit"] - df["net_close_rate_logit"]
        )

    # ── Funnel leak ratios (logit differences) ────────────────────────
    df["set_to_issue_logit_ratio"] = _diff(df, "issue_rate_logit", "set_rate_logit")
    df["issue_to_demo_logit_ratio"] = _diff(df, "demo_rate_logit", "issue_rate_logit")
    df["demo_to_close_logit_ratio"] = _diff(df, "gross_close_rate_logit", "demo_rate_logit")

    # ── CPL × set-logit interaction ───────────────────────────────────
    if "cost_per_lead" in df.columns and "set_rate_logit" in df.columns:
        df["cpl_set_logit_interaction"] = (
            np.log(df["cost_per_lead"].clip(0.001)) * df["set_rate_logit"]
        )

    # ── Capacity pressure ─────────────────────────────────────────────
    df["leads_per_rep"] = _safe_divide(df, "raw_lead_count_mrk", "sales_rep_count")
    df["demos_per_rep"] = _safe_divide(df, "demo_count_mrk", "sales_rep_count")

    # ── Fallout rate ─────────────────────────────────────────────────
    if all(c in df.columns for c in ["cancel_count_mrk", "btd_count_mrk", "sold_count_mrk"]):
        df["fallout_rate"] = (
            (df["cancel_count_mrk"] + df["btd_count_mrk"]) /
            df["sold_count_mrk"].replace(0, np.nan)
        )

    # ── Channel mix ratios ───────────────────────────────────────────
    df["digital_mix_ratio"] = _safe_divide(df, "mrkt_cost_digital_ads", "mrkt_cost_all")
    df["affiliate_mix_ratio"] = _safe_divide(df, "mrkt_cost_affiliate", "mrkt_cost_all")

    # ── CPL/CPD ratio — mid-funnel leak signal ───────────────────────
    df["cpl_cpd_ratio"] = _safe_divide(df, "cost_per_lead", "cost_per_demo")

    # ── Ticket fallout spread ─────────────────────────────────────────
    if all(c in df.columns for c in [
        "gross_sales_amount_mrk", "net_sales_amount_mrk", "sold_count_mrk"
    ]):
        df["ticket_fallout_spread"] = (
            (df["gross_sales_amount_mrk"] - df["net_sales_amount_mrk"]) /
            df["sold_count_mrk"].replace(0, np.nan)
        )

    return df


# ── Helper functions ──────────────────────────────────────────────────
def _safe_divide(df, num_col, den_col):
    """Divide two columns, returning NaN where denominator is zero or column missing."""
    if num_col not in df.columns or den_col not in df.columns:
        return pd.Series(np.nan, index=df.index)
    return df[num_col] / df[den_col].replace(0, np.nan)


def _diff(df, col_a, col_b):
    """Subtract two columns, returning NaN if either missing."""
    if col_a not in df.columns or col_b not in df.columns:
        return pd.Series(np.nan, index=df.index)
    return df[col_a] - df[col_b]

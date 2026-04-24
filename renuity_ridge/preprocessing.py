"""
preprocessing.py
================
Log/log1p transform and standardization pipeline.

Replaces the repeated transformation boilerplate across the 8 model blocks
with a single deterministic function.
"""
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from .config import LOG1P_COLUMNS, SKIP_TRANSFORM


def apply_transforms(df: pd.DataFrame, columns: list) -> pd.DataFrame:
    """
    Apply log / log1p / no-op transforms per column.

    Rules:
      - Columns in SKIP_TRANSFORM           → unchanged (already ratios/logits)
      - Columns in LOG1P_COLUMNS            → np.log1p (can be zero)
      - Everything else                     → np.log1p (safe default —
                                              always positive KPIs still
                                              work, zero values handled)

    Parameters
    ----------
    df : pd.DataFrame
    columns : list of str
        Columns to transform in place.

    Returns
    -------
    pd.DataFrame
        Copy with transformed columns.
    """
    out = df.copy()
    for col in columns:
        if col not in out.columns:
            continue
        if col in SKIP_TRANSFORM:
            continue
        # log1p is safe for both strictly-positive and zero-inclusive columns
        out[col] = np.log1p(out[col])
    return out


def prepare_model_frame(
    df: pd.DataFrame,
    target: str,
    features: list,
    id_cols: list,
    fillna_value: float = 0.0,
    standardize: bool = True,
) -> tuple:
    """
    Build the X / y matrices ready for Ridge fitting.

    Steps:
      1. Fillna with fillna_value on the source df
      2. Create target_log column (log1p of target)
      3. Log1p transform feature columns (where applicable)
      4. Optionally StandardScaler-transform the resulting numeric matrix

    Parameters
    ----------
    df : pd.DataFrame
    target : str
        Name of the target KPI column (untransformed).
    features : list of str
        Feature column names.
    id_cols : list of str
        Columns to retain in the scaled frame for reference.
    fillna_value : float
    standardize : bool
        If True → z-score the log-transformed matrix (coefs in σ units).
        If False → leave features on log scale (coefs = log-log elasticity,
        i.e. 1% change in X → coef% change in Y).

    Returns
    -------
    X : pd.DataFrame
        Feature matrix (standardized if `standardize=True`, else log-scale).
    y : pd.Series
        Log-transformed target (standardized if `standardize=True`).
    target_log_name : str
        Column name of the log-transformed target (for reference).
    """
    working = df.fillna(fillna_value).copy()

    # ── Log transform target ──────────────────────────────────────────
    target_log_name = f"{target}_log"
    working[target_log_name] = np.log1p(working[target])

    # ── Log transform features ────────────────────────────────────────
    working = apply_transforms(working, features)

    # ── Build X, y ───────────────────────────────────────────────────
    numeric_cols = list(set(features + [target_log_name]))

    if standardize:
        scaler = StandardScaler()
        scaled = working[id_cols].copy() if id_cols else pd.DataFrame(index=working.index)
        scaled[numeric_cols] = scaler.fit_transform(working[numeric_cols])
        X = scaled[features].copy()
        y = scaled[target_log_name].copy()
    else:
        X = working[features].copy()
        y = working[target_log_name].copy()

    y = y.fillna(y.mean())
    return X, y, target_log_name


def get_feature_transform_label(col: str) -> str:
    """Return 'log1p', 'log', 'ratio/normal' for reporting."""
    if col in SKIP_TRANSFORM:
        return "normal"
    if col in LOG1P_COLUMNS:
        return "log1p"
    return "log1p"  # our default transform

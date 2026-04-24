"""
pipeline.py
===========
End-to-end orchestration:
  1. Engineer features
  2. Loop over targets, preprocess, fit Ridge
  3. Collect coefficients and diagnostics into a single long DataFrame
  4. Hand off to report writer
"""
from typing import Optional

import pandas as pd

from .config import (
    FEATURE_SETS, ID_COLS, RIDGE_ALPHAS, RIDGE_CV_FOLDS,
    TARGET_CONFIG, get_interpretation,
)
from .features import engineer_features
from .model import RidgeModel
from .preprocessing import get_feature_transform_label, prepare_model_frame


def run_single_model(
    df: pd.DataFrame,
    target: str,
    features: Optional[list] = None,
    standardize: bool = True,
    verbose: bool = True,
) -> tuple:
    """
    Fit one Ridge model for a given target.

    Parameters
    ----------
    df : pd.DataFrame
        Dataset with features already engineered.
    target : str
        Key from TARGET_CONFIG.
    features : list, optional
        Override the default feature set from config.
    standardize : bool
        If True — z-score features (coefficients in σ units).
        If False — use log-scale only (coefficients = log-log elasticity,
        i.e. 1% change in X → coef% change in Y).
    verbose : bool

    Returns
    -------
    coef_df : pd.DataFrame
        Long-form DataFrame with coefficient details.
    diag : dict
        Model diagnostics.
    """
    if target not in TARGET_CONFIG:
        raise ValueError(f"Unknown target: {target}")

    features = features or FEATURE_SETS[target]

    # ── Preprocess ────────────────────────────────────────────────────
    X, y, target_log_name = prepare_model_frame(
        df,
        target=target,
        features=features,
        id_cols=[],
        standardize=standardize,
    )

    # ── Fit ──────────────────────────────────────────────────────────
    model = RidgeModel(
        target_name=target_log_name,
        alphas=RIDGE_ALPHAS,
        cv=RIDGE_CV_FOLDS,
    )
    model.fit(X, y)
    coef_df = model.summary()
    diag = model.diagnostics()

    if verbose:
        print(
            f"✓ {target:22s}  "
            f"α={diag['best_alpha']:<8.4g}  "
            f"R²={diag['r2']:.4f}  "
            f"DW={diag['dw']:.2f}  "
            f"cond#={diag['cond_num']:.1f}"
        )

    # ── Enrich coefficient DataFrame with business interpretation ────
    coef_df = coef_df.copy()
    coef_df["target_kpi"] = target
    coef_df["target_formula"] = TARGET_CONFIG[target]["formula"]
    coef_df["target_transform"] = TARGET_CONFIG[target]["target_transform"]
    coef_df["regressor_transform"] = coef_df["feature"].apply(get_feature_transform_label)
    coef_df["business_interpretation"] = coef_df.apply(
        lambda r: get_interpretation(
            target, r["feature"], r["coef"], r["p_value"],
            standardized=standardize,
        ),
        axis=1,
    )

    # Attach model-level diagnostics so they're visible in long-form
    for key in ("best_alpha", "r2", "adj_r2", "dw", "jb_p", "adf_p", "cond_num"):
        coef_df[f"model_{_nice_key(key)}"] = diag[key]

    # ── Reorder columns ──────────────────────────────────────────────
    ordered = [
        "target_kpi", "target_formula", "target_transform",
        "feature", "regressor_transform",
        "coef", "se", "t_stat", "p_value", "sig", "ci_low", "ci_high",
        "business_interpretation",
        "model_alpha", "model_r2", "model_adj_r2",
        "model_dw", "model_jb_p", "model_adf_p", "model_cond_num",
    ]
    coef_df = coef_df.rename(columns={"feature": "regressor"})
    ordered = [c.replace("feature", "regressor") for c in ordered]
    coef_df = coef_df[[c for c in ordered if c in coef_df.columns]]

    return coef_df, diag


def run_all_models(
    df: pd.DataFrame,
    targets: Optional[list] = None,
    engineer: bool = True,
    standardize: bool = True,
    verbose: bool = True,
) -> tuple:
    """
    Fit all 8 (or a subset of) Ridge models.

    Parameters
    ----------
    df : pd.DataFrame
        Raw KPI DataFrame.
    targets : list, optional
        Subset of targets to model. Defaults to all in TARGET_CONFIG.
    engineer : bool
        Whether to run feature engineering first.
    standardize : bool
        If False — log-scale only (elasticity interpretation).
    verbose : bool

    Returns
    -------
    long_df : pd.DataFrame
        Concatenated coefficient rows across all models.
    diag_list : list of dict
        Per-model diagnostics.
    """
    if engineer:
        df = engineer_features(df)

    targets = targets or list(TARGET_CONFIG.keys())

    all_coefs = []
    diag_list = []

    if verbose:
        mode = "log-log elasticity" if not standardize else "standardized (σ)"
        print(f"\nFitting Ridge models — {mode}\n" + "─" * 80)
    for target in targets:
        try:
            coefs, diag = run_single_model(
                df, target, standardize=standardize, verbose=verbose,
            )
            all_coefs.append(coefs)
            diag_list.append(diag)
        except Exception as e:
            if verbose:
                print(f"✗ {target:22s}  FAILED — {e}")

    long_df = pd.concat(all_coefs, ignore_index=True) if all_coefs else pd.DataFrame()
    return long_df, diag_list


# ── Helpers ──────────────────────────────────────────────────────────
def _nice_key(k):
    mapping = {
        "best_alpha": "alpha",
        "r2": "r2",
        "adj_r2": "adj_r2",
        "dw": "dw",
        "jb_p": "jb_p",
        "adf_p": "adf_p",
        "cond_num": "cond_num",
    }
    return mapping.get(k, k)

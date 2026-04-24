"""
model.py
========
RidgeModel — Ridge regression with OLS-style inference.

Streamlined from the original class: only fit + inference.
Plotting and prediction-on-test-set methods removed
(not needed for correlation-coefficient export).
"""
import warnings

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import RidgeCV

warnings.filterwarnings("ignore")

try:
    from statsmodels.stats.diagnostic import het_breuschpagan
    from statsmodels.tsa.stattools import adfuller
    HAS_STATSMODELS = True
except ImportError:
    HAS_STATSMODELS = False


class RidgeModel:
    """
    Ridge regression with OLS-style inference and diagnostics.

    Parameters
    ----------
    target_name : str
        Used in prints and coefficient DataFrame.
    alphas : list
        Candidate alphas for RidgeCV.
    cv : int
        CV folds for alpha selection.
    """

    def __init__(
        self,
        target_name: str = "target",
        alphas=(0.01, 0.1, 1, 10, 100, 1000),
        cv: int = 5,
    ):
        self.target_name = target_name
        self.alphas = list(alphas)
        self.cv = cv

        # Set after fit
        self.model_ = None
        self.feature_names_ = None
        self.coef_df_ = None
        self.diag_ = None

    # ───────────────────────────────────────────────────────────────────
    # FIT
    # ───────────────────────────────────────────────────────────────────
    def fit(self, X, y, feature_names=None) -> "RidgeModel":
        """Fit RidgeCV and compute inference statistics."""
        if isinstance(X, pd.DataFrame):
            feature_names = list(X.columns)
            X = X.values
        if isinstance(y, pd.Series):
            y = y.values

        self.feature_names_ = (
            feature_names or [f"x{i}" for i in range(X.shape[1])]
        )

        self.model_ = RidgeCV(alphas=self.alphas, cv=self.cv)
        self.model_.fit(X, y)

        residuals = y - self.model_.predict(X)
        self.coef_df_, self.diag_ = self._compute_inference(X, y, residuals)
        return self

    # ───────────────────────────────────────────────────────────────────
    # INFERENCE
    # ───────────────────────────────────────────────────────────────────
    def _compute_inference(self, X, y, residuals):
        """OLS-style inference from Ridge fit (approximate p-values)."""
        n, p = X.shape
        coefs = self.model_.coef_
        alpha = self.model_.alpha_

        # ── Core metrics ─────────────────────────────────────────────
        ss_res = float(np.sum(residuals ** 2))
        ss_tot = float(np.sum((y - np.mean(y)) ** 2))
        r2 = 1 - ss_res / ss_tot if ss_tot > 0 else np.nan
        adj_r2 = 1 - (1 - r2) * (n - 1) / max(n - p - 1, 1)

        # ── Effective df via hat-matrix trace ────────────────────────
        XtX = X.T @ X
        A_inv = np.linalg.pinv(XtX + alpha * np.eye(p))
        H_diag = np.diag(X @ A_inv @ X.T)
        df_eff = float(np.sum(H_diag))
        df_res = max(n - df_eff - 1, 1)

        # ── Sandwich standard errors ─────────────────────────────────
        sigma2 = ss_res / df_res
        var_cov = sigma2 * (A_inv @ XtX @ A_inv)
        se = np.sqrt(np.diag(var_cov))

        t_stats = coefs / np.where(se > 1e-10, se, np.nan)
        p_vals = np.array([
            2 * (1 - stats.t.cdf(abs(t), df=df_res))
            if not np.isnan(t) else np.nan
            for t in t_stats
        ])
        t_crit = stats.t.ppf(0.975, df=df_res)
        ci_low = coefs - t_crit * se
        ci_high = coefs + t_crit * se

        # ── F-stat ───────────────────────────────────────────────────
        if ss_res > 0 and df_eff > 0:
            ms_model = (ss_tot - ss_res) / max(df_eff, 1)
            ms_res = ss_res / df_res
            f_stat = ms_model / ms_res if ms_res > 0 else np.nan
            f_pval = (
                1 - stats.f.cdf(f_stat, df_eff, df_res)
                if not np.isnan(f_stat) else np.nan
            )
        else:
            f_stat, f_pval = np.nan, np.nan

        # ── Information criteria ─────────────────────────────────────
        log_lik = -n / 2 * (1 + np.log(2 * np.pi * ss_res / n)) if ss_res > 0 else np.nan
        aic = 2 * df_eff - 2 * log_lik
        bic = np.log(n) * df_eff - 2 * log_lik

        # ── Durbin-Watson ────────────────────────────────────────────
        dw = float(np.sum(np.diff(residuals) ** 2) / ss_res) if ss_res > 0 else np.nan

        # ── Normality & stationarity ─────────────────────────────────
        jb_stat, jb_p = stats.jarque_bera(residuals)

        adf_stat, adf_p = np.nan, np.nan
        bp_stat, bp_p = np.nan, np.nan
        if HAS_STATSMODELS:
            try:
                adf_stat, adf_p, *_ = adfuller(residuals, autolag="AIC")
            except Exception:
                pass
            try:
                bp_stat, bp_p, _, _ = het_breuschpagan(residuals, X)
            except Exception:
                pass

        cond_num = float(np.linalg.cond(X))

        # ── Coefficient DataFrame ────────────────────────────────────
        coef_df = pd.DataFrame({
            "feature": self.feature_names_,
            "coef": np.round(coefs, 6),
            "se": np.round(se, 6),
            "t_stat": np.round(t_stats, 4),
            "p_value": np.round(p_vals, 4),
            "sig": [self._stars(pv) for pv in p_vals],
            "ci_low": np.round(ci_low, 6),
            "ci_high": np.round(ci_high, 6),
        }).sort_values("p_value").reset_index(drop=True)

        diag = {
            "target": self.target_name,
            "r2": float(r2), "adj_r2": float(adj_r2),
            "f_stat": float(f_stat) if not np.isnan(f_stat) else np.nan,
            "f_pval": float(f_pval) if not np.isnan(f_pval) else np.nan,
            "log_lik": float(log_lik) if not np.isnan(log_lik) else np.nan,
            "aic": float(aic) if not np.isnan(aic) else np.nan,
            "bic": float(bic) if not np.isnan(bic) else np.nan,
            "dw": dw,
            "jb_stat": float(jb_stat), "jb_p": float(jb_p),
            "bp_stat": float(bp_stat) if not np.isnan(bp_stat) else np.nan,
            "bp_p": float(bp_p) if not np.isnan(bp_p) else np.nan,
            "adf_stat": float(adf_stat) if not np.isnan(adf_stat) else np.nan,
            "adf_p": float(adf_p) if not np.isnan(adf_p) else np.nan,
            "cond_num": cond_num,
            "best_alpha": float(alpha),
            "df_eff": df_eff, "df_res": df_res,
            "n": n, "p": p,
        }
        return coef_df, diag

    # ───────────────────────────────────────────────────────────────────
    # REPORTING HELPERS
    # ───────────────────────────────────────────────────────────────────
    def summary(self) -> pd.DataFrame:
        """Return coefficient DataFrame (sorted by p_value)."""
        self._check_fitted()
        return self.coef_df_.copy()

    def diagnostics(self) -> dict:
        """Return diagnostics dict."""
        self._check_fitted()
        return dict(self.diag_)

    # ───────────────────────────────────────────────────────────────────
    # INTERNAL
    # ───────────────────────────────────────────────────────────────────
    def _check_fitted(self):
        if self.model_ is None:
            raise RuntimeError("Model not fitted. Call fit() first.")

    @staticmethod
    def _stars(p):
        if p is None or (isinstance(p, float) and np.isnan(p)):
            return ""
        if p < 0.001:
            return "***"
        if p < 0.01:
            return "**"
        if p < 0.05:
            return "*"
        if p < 0.1:
            return "."
        return ""

    def __repr__(self):
        status = "fitted" if self.model_ is not None else "not fitted"
        return f"RidgeModel(target='{self.target_name}', status={status})"

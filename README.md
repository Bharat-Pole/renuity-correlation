# Renuity KPI Ridge Correlation Study

Ridge regression pipeline for 8 Renuity KPIs with log-log elasticity interpretation.

## Structure

```
renuity_ridge/
├── renuity_ridge/
│   ├── __init__.py
│   ├── config.py            # All constants: targets, features, interpretations
│   ├── features.py          # Feature engineering (logit, ratios, spreads)
│   ├── preprocessing.py     # Log transform + standardization pipeline
│   ├── model.py             # RidgeModel class (fit, summary, diagnostics)
│   ├── report.py            # CSV writer for correlation coefficients
│   └── pipeline.py          # End-to-end orchestration
├── run.py                   # Main entry point
├── outputs/                 # Generated CSV files land here
└── requirements.txt
```

## Install

```bash
pip install -r requirements.txt
```

## Usage

```bash
# Default — reads CSV, writes to ./outputs/:
python run.py --input path/to/data.csv

# From a Spark table (Databricks):
python run.py --spark-table sales_detail.renuity_insights_portal.user_renuity_bath_kpis_weekly_consolidated

# Subset of targets:
python run.py --input data.csv --targets cost_per_lead set_rate

# Trim last N rows (incomplete weeks):
python run.py --input data.csv --trim-last 2

# True log-log elasticity (no z-score standardization):
python run.py --input data.csv --no-standardize
```

Output: `outputs/renuity_kpi_correlation_coefficient_YYYY_MM_DD.csv`

## Two interpretation modes

**Default (standardized):**
Coefficients in σ units — `1σ increase in X → coefσ change in log(Y)`.
Features are directly comparable in magnitude within a model.

**`--no-standardize` (log-log elasticity):**
Coefficients are true elasticities — `1% increase in X → coef% change in Y`.
Better for business narratives that reference percentage movements.

## Output columns

| Column | Description |
|---|---|
| `target_kpi` | Which KPI is being modelled |
| `target_formula` | Formula of the KPI |
| `target_transform` | Transform applied to target (always log) |
| `regressor` | Feature name |
| `regressor_transform` | Transform applied to feature |
| `coef`, `se`, `t_stat`, `p_value`, `sig` | Ridge inference |
| `ci_low`, `ci_high` | 95% confidence interval |
| `business_interpretation` | Plain-English interpretation |
| `model_alpha` | Ridge α selected via CV |
| `model_r2`, `model_adj_r2` | Fit quality |
| `model_dw`, `model_jb_p`, `model_adf_p`, `model_cond_num` | Diagnostics |

## Editing the pipeline

All configuration — feature sets, interpretations, Ridge settings — lives in `renuity_ridge/config.py`.
To add a target, edit `TARGET_CONFIG` and `FEATURE_SETS`.
To refine an interpretation, edit the `INTERPRETATIONS` dict.

## Programmatic API

```python
from renuity_ridge import run_all_models, run_single_model
from renuity_ridge.report import write_coefficient_report
import pandas as pd

df = pd.read_csv("data.csv")

# Run all 8 models
long_df, diagnostics = run_all_models(df, standardize=False)
write_coefficient_report(long_df, output_dir="./outputs")

# Or run a single model
coef_df, diag = run_single_model(df, "set_rate", standardize=False)
```


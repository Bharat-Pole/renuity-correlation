"""Renuity KPI Ridge correlation pipeline."""
from .model import RidgeModel
from .pipeline import run_all_models, run_single_model

__version__ = "1.0.0"
__all__ = ["RidgeModel", "run_all_models", "run_single_model"]

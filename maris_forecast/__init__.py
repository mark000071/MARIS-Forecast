"""MARIS-Forecast: utilities for a multi-region AIS trajectory dataset with
temporally aligned maritime context for vessel trajectory forecasting.

Data:  https://doi.org/10.5281/zenodo.21224009  (Zenodo, frozen record)
Mirror: https://huggingface.co/datasets/mark000071/envship_v2_datasets
Code:  https://github.com/mark000071/MARIS-Forecast
"""
from . import schema, loader, metrics, taxonomy  # noqa: F401

__version__ = "1.0.0"
__all__ = ["schema", "loader", "metrics", "taxonomy"]

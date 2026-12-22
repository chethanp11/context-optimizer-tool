"""Convert JSON to TOON at the model-context boundary."""

from ._core import json_file_to_toon, json_to_toon
from .optimizer import OptimizationResult, optimize_file, optimize_json

__all__ = [
    "OptimizationResult", "json_file_to_toon", "json_to_toon",
    "optimize_file", "optimize_json",
]

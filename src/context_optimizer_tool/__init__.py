"""Convert JSON data to TOON at the model-context boundary."""

import json
import math
from pathlib import Path

from toon_format import dumps

__all__ = ["json_to_toon", "json_file_to_toon"]


def _reject_constant(value: str) -> None:
    raise ValueError(f"{value} is not a valid JSON number")


def _parse_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("JSON number exceeds finite float range")
    return number


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        result[key] = value
    return result


def json_to_toon(source: str) -> str:
    """Parse JSON text and return TOON. Invalid input raises ValueError."""
    data = json.loads(
        source, parse_constant=_reject_constant, parse_float=_parse_float,
        object_pairs_hook=_unique_object,
    )
    return dumps(data)


def json_file_to_toon(path: str | Path) -> str:
    """Read a local UTF-8 JSON file and return TOON, without modifying it."""
    return json_to_toon(Path(path).read_text(encoding="utf-8"))

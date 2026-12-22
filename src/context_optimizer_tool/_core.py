"""Convert JSON data to TOON at the model-context boundary."""

import json
import math
from pathlib import Path

from toon_format import dumps, loads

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


def parse_json(source: str) -> object:
    return json.loads(
        source, parse_constant=_reject_constant, parse_float=_parse_float,
        object_pairs_hook=_unique_object,
    )


def encode_toon(data: object, *, verify: bool = False) -> str:
    encoded = dumps(data)
    if verify:
        decoded = loads(encoded, strict=True, object_pairs_hook=_unique_object)
        if not _same_json(data, decoded):
            raise ValueError("TOON round-trip changed the JSON value")
    return encoded


def _same_json(left: object, right: object) -> bool:
    # JSON has one number type, but booleans are not numbers.
    if type(left) in (int, float) and type(right) in (int, float):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(
            _same_json(value, right[key]) for key, value in left.items()
        )
    if isinstance(left, list):
        return len(left) == len(right) and all(
            _same_json(a, b) for a, b in zip(left, right)
        )
    return left == right


def json_to_toon(source: str, *, verify: bool = False) -> str:
    """Parse JSON text and return TOON. Set verify to check the round-trip."""
    return encode_toon(parse_json(source), verify=verify)


def json_file_to_toon(path: str | Path, *, verify: bool = False) -> str:
    """Read a local UTF-8 JSON file without changing it."""
    return json_to_toon(Path(path).read_text(encoding="utf-8"), verify=verify)

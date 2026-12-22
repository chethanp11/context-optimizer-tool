"""Choose between compact JSON and TOON using an explicit size metric."""

from collections.abc import Callable
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Literal

from ._core import encode_toon, parse_json

OutputFormat = Literal["json", "toon"]


@dataclass(frozen=True)
class OptimizationResult:
    """Payload plus the comparison facts; sizes exclude any message framing."""

    text: str
    format: OutputFormat
    unit: Literal["bytes", "tokens"]
    json_size: int
    toon_size: int | None
    reason: str

    @property
    def savings(self) -> int:
        """Size saved versus compact JSON; negative if forced TOON is larger."""
        if self.format == "json":
            return 0
        assert self.toon_size is not None
        return self.json_size - self.toon_size


def _bytes(text: str) -> int:
    return len(text.encode("utf-8"))


def optimize_json(
    source: str, *,
    count_tokens: Callable[[str], int] | None = None,
    min_savings: int = 1,
    mode: Literal["auto", "toon", "json"] = "auto",
) -> OptimizationResult:
    """Compare both payloads. Auto uses JSON on ties or a failed TOON check."""
    if mode not in ("auto", "toon", "json"):
        raise ValueError("mode must be auto, toon, or json")
    if type(min_savings) is not int or min_savings < 1:
        raise ValueError("min_savings must be a positive integer")

    data = parse_json(source)
    compact = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    compact_bytes = _bytes(compact)  # Reject values that cannot be emitted as UTF-8.
    unit = "tokens" if count_tokens is not None else "bytes"

    def measure(text: str, size_bytes: int) -> int:
        if count_tokens is None:
            return size_bytes
        size = count_tokens(text)
        if type(size) is not int or size < 0:
            raise ValueError("count_tokens must return a non-negative integer")
        return size

    json_size = measure(compact, compact_bytes)
    try:
        toon = encode_toon(data, verify=True)
        toon_bytes = _bytes(toon)
    except (ValueError, RecursionError):
        if mode == "toon":
            raise
        return OptimizationResult(compact, "json", unit, json_size, None, "toon_check_failed")

    toon_size = measure(toon, toon_bytes)
    if mode == "toon":
        return OptimizationResult(toon, "toon", unit, json_size, toon_size, "forced_toon")
    if mode == "json":
        return OptimizationResult(compact, "json", unit, json_size, toon_size, "forced_json")
    if json_size - toon_size >= min_savings:
        return OptimizationResult(toon, "toon", unit, json_size, toon_size, "smaller_toon")
    return OptimizationResult(compact, "json", unit, json_size, toon_size, "below_threshold")


def optimize_file(
    path: str | Path, *,
    count_tokens: Callable[[str], int] | None = None,
    min_savings: int = 1,
    mode: Literal["auto", "toon", "json"] = "auto",
) -> OptimizationResult:
    """Compare a local UTF-8 JSON file without modifying it."""
    return optimize_json(
        Path(path).read_text(encoding="utf-8"),
        count_tokens=count_tokens, min_savings=min_savings, mode=mode,
    )

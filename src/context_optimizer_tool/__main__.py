"""Command line entry point."""

import argparse
import json
from pathlib import Path
import sys

from . import json_to_toon, optimize_json
from ._core import parse_json


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert UTF-8 JSON to TOON.")
    parser.add_argument("file", help="Input file path, or - to read from stdin")
    parser.add_argument("--format", choices=("toon", "json", "auto"), default="toon",
                        help="Output format; auto selects the smaller payload")
    parser.add_argument("--encoding", metavar="NAME",
                        help="Use this tiktoken encoding instead of UTF-8 bytes")
    parser.add_argument("--min-savings", type=int, default=1,
                        help="Minimum units saved for auto mode (default: 1)")
    parser.add_argument("--verify", action="store_true",
                        help="Check plain TOON output by decoding it")
    parser.add_argument("--stats", action="store_true",
                        help="Write comparison metadata as JSON on stderr")
    args = parser.parse_args()
    if args.min_savings < 1:
        parser.error("--min-savings must be positive")
    if args.min_savings != 1 and args.format != "auto":
        parser.error("--min-savings requires --format auto")
    if args.encoding and not (args.stats or args.format == "auto"):
        parser.error("--encoding requires --stats or --format auto")
    if args.verify and args.format == "json":
        parser.error("--verify applies only to TOON output")

    try:
        source = (sys.stdin.buffer.read().decode("utf-8") if args.file == "-"
                  else Path(args.file).read_text(encoding="utf-8"))
        if args.stats or args.format == "auto":
            count = None
            if args.encoding:
                try:
                    import tiktoken
                except ImportError as exc:
                    raise ValueError("Install the optional token support with pip install '.[tokens]'") from exc
                tokenizer = tiktoken.get_encoding(args.encoding)

                def count(text: str) -> int:
                    return len(tokenizer.encode_ordinary(text))

            result = optimize_json(source, count_tokens=count, min_savings=args.min_savings,
                                   mode=args.format)
            output = result.text
            if args.stats:
                print(json.dumps({
                    "format": result.format, "unit": result.unit, "encoding": args.encoding,
                    "json_size": result.json_size, "toon_size": result.toon_size,
                    "savings": result.savings, "reason": result.reason,
                }), file=sys.stderr)
        elif args.format == "json":
            output = json.dumps(parse_json(source), ensure_ascii=False, separators=(",", ":"),
                                allow_nan=False)
        else:
            output = json_to_toon(source, verify=args.verify)
        sys.stdout.buffer.write((output + "\n").encode("utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"context-optimizer: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

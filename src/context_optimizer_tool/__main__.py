"""Command line entry point."""

import argparse
import sys

from . import json_file_to_toon


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert a UTF-8 JSON file to TOON.")
    parser.add_argument("file", help="Path to the input JSON file")
    args = parser.parse_args()
    try:
        encoded = json_file_to_toon(args.file)
        sys.stdout.buffer.write((encoded + "\n").encode("utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(1, f"context-optimizer: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

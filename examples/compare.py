"""Compare six reproducible inputs without sending any data to a model."""
import argparse
import json
from pathlib import Path

from context_optimizer_tool import optimize_json


def samples():
    yield "queues", Path(__file__).with_name("queues.json").read_text(encoding="utf-8")
    yield "list", "[1,2,3]"
    yield "portfolio", json.dumps({"queues": [
        {"desk": f"D{i:02d}", "received": 20 + i, "held": i % 5}
        for i in range(1, 51)
    ]})
    yield "mixed", json.dumps([{"channel": "ATM"}, {"alerts": 20}, {"reviewed": False}])
    yield "codes", json.dumps({"items": [
        {"code": "0012", "name": "Card, debit", "held": 0},
        {"code": "0013", "name": "Card, credit", "held": None}
    ]})
    yield "nested", json.dumps({"claim": {"id": "C7", "files": [
        {"type": "bill", "pages": 2}, {"type": "form", "pages": 1}
    ], "review": {"team": "claims", "complete": False}}})


def run(encoding=None, show=None, minimum=1):
    count = None
    if encoding:
        import tiktoken

        tokenizer = tiktoken.get_encoding(encoding)

        def count(text):
            return len(tokenizer.encode_ordinary(text))

    for label, source in samples():
        if show and label != show:
            continue
        result = optimize_json(source, count_tokens=count, min_savings=minimum)
        print(f"{label:<10} {result.unit:<6} JSON {result.json_size} / "
              f"TOON {result.toon_size} -> {result.format} ({result.reason})")
        if show:
            print("Compact JSON")
            print(optimize_json(source, mode="json").text)
            if result.toon_size is not None:
                print("Verified TOON")
                print(optimize_json(source, mode="toon").text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--encoding", help="Optional tiktoken encoding name")
    parser.add_argument("--show", choices=[name for name, _ in samples()])
    parser.add_argument("--minimum", type=int, default=1)
    args = parser.parse_args()
    run(args.encoding, args.show, args.minimum)

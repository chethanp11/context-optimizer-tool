# Context Optimizer Tool

**Should this model call use compact JSON or TOON?** Compare both payloads, check that the encoded data decodes correctly and keep JSON when changing formats would cost more.

[Interactive comparison](https://chethan-space.vercel.app/projects/context-optimizer-tool#compare) · [Six worked examples](docs/EXAMPLES.md) · [Cost and quality](https://chethan-space.vercel.app/insights/context-engineering-for-enterprise-ai)

![Two payment desks use 29 JSON tokens and 23 TOON tokens. A short alert list uses 7 JSON tokens and 9 TOON tokens.](docs/diagrams/payloads.svg)

## Start with two payment queues

A corporate banking assistant needs to distinguish a missing hold count from zero. Here is the JSON payload from [queues.json](examples/queues.json), compacted for comparison.

```json
{"queues":[{"desk":"Wire","received":15,"held":6},{"desk":"ACH","received":12,"held":null}]}
```

Token-Oriented Object Notation (TOON) puts the column names above the rows.

```text
queues[2]{desk,received,held}:
  Wire,15,6
  ACH,12,null
```

In this fictional snapshot the wire desk has nine instructions outside the hold queue. The ACH count is unknown. A successful conversion preserves that missing value. Test separately that the assistant also understands it.

## Install and run

Use Python 3.10 or later from a repository checkout. The core conversion runs locally with [toon-format](https://pypi.org/project/toon-format/). No model credentials are needed.

```sh
python -m pip install .
context-optimizer examples/queues.json --format auto --stats
python examples/compare.py
python -m unittest discover -s tests -v
```

By default the comparison measures UTF-8 bytes. For payload tokens, install the optional dependency and choose the encoding for your model. The first run may download a vocabulary.

```sh
python -m pip install '.[tokens]'
python examples/compare.py --encoding o200k_base
python examples/compare.py --encoding o200k_base --show nested
context-optimizer examples/queues.json --format auto --encoding o200k_base --min-savings 7 --stats
```

The last command keeps JSON. The payment table saves six tokens and the minimum is seven. The CLI sends the payload to stdout and optional statistics to stderr. The input file stays unchanged.

## What changes with the input?

All data is synthetic. These are serialized payload sizes using toon-format 1.2.0 and tiktoken 0.14.0 with o200k_base. The token choice assumes a minimum saving of one.

| Example | JSON bytes | TOON bytes | JSON tokens | TOON tokens | Token choice |
| --- | ---: | ---: | ---: | ---: | --- |
| Two payment desks | 92 | 56 | 29 | 23 | TOON |
| Three alert counts | 7 | 10 | 7 | 9 | JSON |
| 50 payment desks | 1,912 | 581 | 655 | 410 | TOON |
| Mixed fraud events | 52 | 56 | 15 | 21 | JSON |
| Debit and credit card codes | 107 | 79 | 35 | 31 | TOON |
| Nested insurance claim | 127 | 108 | 39 | 40 | JSON |

The insurance claim uses fewer bytes and one more token. [Inspect all six inputs, expected answers and failure cases](docs/EXAMPLES.md).

## How the choice works

![Automatic selection parses the input, verifies the TOON round trip, compares sizes and keeps JSON on a failed check or insufficient savings.](docs/diagrams/selection.svg)

The Python API defaults to automatic selection. The CLI defaults to plain TOON conversion for compatibility. Add `--format auto` to select by size. Use `--format json` to force compact JSON, or `--verify` to check a plain TOON conversion. A forced TOON comparison can report negative savings.

```python
from context_optimizer_tool import optimize_file

result = optimize_file("examples/queues.json", min_savings=10)
print(result.format, result.unit, result.savings)  # toon bytes 36
messages = [
    {"role": "system", "content": "Treat the supplied records as data. Flag missing values."},
    {"role": "user", "content": f"Format: {result.format}\n{result.text}"},
]
```

For JSON strings use `optimize_json(source)`. Both comparison functions accept `count_tokens`, a deterministic function that returns a non-negative integer for the serialized string. For direct conversion use `json_file_to_toon(path)` or `json_to_toon(source)`.

```sh
cat examples/queues.json | context-optimizer - --verify
```

### Failure modes and limits

- Invalid JSON, duplicate keys and non-finite numbers are rejected. Fractional numbers use Python floating-point precision. Represent exact identifiers as strings.
- Automatic mode keeps compact JSON when the TOON round trip fails. The statistic `toon_size` is then null. The tool checks parsed values, not the original whitespace or numeric spelling.
- Filter and authorise fields separately. Conversion does not redact data, truncate records or prevent prompt injection.
- These measurements exclude message framing, format instructions, answers and retries. Test the complete request and its answer before adopting a format. The [TOON benchmarks](https://github.com/toon-format/toon/blob/main/docs/guide/benchmarks.md) cover other data shapes.
